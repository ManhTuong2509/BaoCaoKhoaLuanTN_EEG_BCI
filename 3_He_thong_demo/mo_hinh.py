"""Mô-đun 2 (Hình 5.1) – Suy luận EEGNet + EA trên CPU, dùng đúng trọng số đã huấn luyện (M4c).

Tái lập chính xác tiền xử lý của code_bo_sung.ipynb:
  lọc thông dải Butterworth bậc 4, pha 0 (8–30 Hz) → cửa sổ 0–4 s sau gợi ý (1001 mẫu, 250 Hz)
  → căn chỉnh Euclid (EA) → chuẩn hóa z-score (mu, sd lưu khi huấn luyện) → EEGNet, 5 seed → trung bình softmax.
Đã kiểm tra: lọc toàn run + EA cả phiên cho xác suất trùng với tệp probs đã lưu (sai khác tối đa < 1e-4).

Khác với lúc huấn luyện, khi chạy thời gian thực:
  * chỉ lọc đoạn đã thu được: từ 2 s trước gợi ý đến 0,5 s sau cửa sổ (kết quả trùng 100% với lọc toàn run);
  * ma trận EA được ước lượng từ một đoạn hiệu chỉnh đầu buổi (mặc định: run đầu tiên, 48 lượt, không dùng nhãn).
"""
import os, time

import numpy as np
import scipy.io as sio
import torch
import torch.nn as nn
import torch.nn.functional as F
from safetensors.torch import load_model
from scipy.linalg import fractional_matrix_power
from scipy.signal import butter, sosfiltfilt

THU_MUC = os.path.dirname(os.path.abspath(__file__))
CKPT = os.path.join(THU_MUC, "..", "1_Huan_luyen", "mo_hinh")
DU_LIEU = os.path.join(THU_MUC, "du_lieu")

FS = 250
N_KENH = 22
N_MAU = 1001                 # 0–4 s sau gợi ý, gồm cả hai đầu mút
GOI_Y = 2 * FS               # gợi ý xuất hiện ở giây thứ 2 của mỗi lượt thử
TRUOC = 2 * FS               # lọc thêm 2 s trước gợi ý
SAU = FS // 2                # và 0,5 s sau cửa sổ (phải chờ thêm 0,5 s)
TEN_KENH = ["Fz", "FC3", "FC1", "FCz", "FC2", "FC4", "C5", "C3", "C1", "Cz", "C2", "C4", "C6",
            "CP3", "CP1", "CPz", "CP2", "CP4", "P1", "Pz", "P2", "POz"]
TEN_LOP = ["Tay trái", "Tay phải", "Hai chân", "Lưỡi"]

torch.set_num_threads(2)


class EEGNet(nn.Module):
    """EEGNet-8,2, giống hệt lớp trong code_bo_sung.ipynb (để nạp được trọng số safetensors)."""
    def __init__(self, n_ch=22, n_t=1001, n_cls=4, F1=8, D=2, F2=16, kern=64, sep_k=16, p=0.5):
        super().__init__()
        self.conv1 = nn.Conv2d(1, F1, (1, kern), padding=(0, kern // 2), bias=False)
        self.bn1 = nn.BatchNorm2d(F1)
        self.dw = nn.Conv2d(F1, F1 * D, (n_ch, 1), groups=F1, bias=False)
        self.bn2 = nn.BatchNorm2d(F1 * D)
        self.pool1, self.drop1 = nn.AvgPool2d((1, 4)), nn.Dropout(p)
        self.sep_dw = nn.Conv2d(F1 * D, F1 * D, (1, sep_k), padding=(0, sep_k // 2), groups=F1 * D, bias=False)
        self.sep_pw = nn.Conv2d(F1 * D, F2, 1, bias=False)
        self.bn3 = nn.BatchNorm2d(F2)
        self.pool2, self.drop2 = nn.AvgPool2d((1, 8)), nn.Dropout(p)
        self.eval()
        with torch.no_grad():
            n_feat = self._features(torch.zeros(1, 1, n_ch, n_t)).shape[1]
        self.fc = nn.Linear(n_feat, n_cls)

    def _features(self, x):
        x = self.bn1(self.conv1(x))
        x = self.drop1(self.pool1(F.elu(self.bn2(self.dw(x)))))
        x = self.drop2(self.pool2(F.elu(self.bn3(self.sep_pw(self.sep_dw(x))))))
        return x.flatten(1)

    def forward(self, x):
        return self.fc(self._features(x))


def tai_du_lieu(doi_tuong: int) -> str:
    """Trả về đường dẫn tệp A0sE.mat (phiên kiểm thử E); tải từ BNCI Horizon nếu chưa có."""
    os.makedirs(DU_LIEU, exist_ok=True)
    p = os.path.join(DU_LIEU, f"A0{doi_tuong}E.mat")
    if not os.path.exists(p):
        import urllib.request
        url = f"http://bnci-horizon-2020.eu/database/data-sets/001-2014/A0{doi_tuong}E.mat"
        print(f"Đang tải {url} …")
        urllib.request.urlretrieve(url, p + ".tmp"); os.replace(p + ".tmp", p)
    return p


class PhienE:
    """Tín hiệu liên tục của phiên E: 6 run có lượt thử, mỗi run 48 lượt thử."""
    def __init__(self, doi_tuong: int):
        d = sio.loadmat(tai_du_lieu(doi_tuong), squeeze_me=True, struct_as_record=False)["data"]
        self.runs = [r for r in d if np.size(r.trial) > 0]
        assert len(self.runs) == 6, "Phiên E phải có 6 run có lượt thử"
        # (run, chỉ số lượt trong run, mẫu bắt đầu lượt thử (0-based), nhãn thật 0..3)
        self.luot = [(i, j, int(t) - 1, int(y) - 1)
                     for i, r in enumerate(self.runs) for j, (t, y) in enumerate(zip(r.trial, r.y))]

    def eeg(self, run: int) -> np.ndarray:
        """(22, số mẫu) µV."""
        return self.runs[run].X[:, :N_KENH].T.astype(np.float64)


class BoPhanLoai:
    def __init__(self, doi_tuong: int, mo_hinh="M4c", n_seed=5):
        self.sos = butter(4, [8.0, 30.0], btype="bandpass", fs=FS, output="sos")
        nz = np.load(os.path.join(CKPT, f"bci2a_s{doi_tuong}_{mo_hinh}_norm.npz"))
        self.mu, self.sd = nz["mu"], nz["sd"]
        self.mang = []
        for k in range(n_seed):
            m = EEGNet()
            load_model(m, os.path.join(CKPT, f"bci2a_s{doi_tuong}_{mo_hinh}_seed{k}.safetensors"), device="cpu")
            m.eval(); self.mang.append(m)
        self.W = np.eye(N_KENH)

    def cua_so(self, doan: np.ndarray) -> np.ndarray:
        """doan: (22, TRUOC + N_MAU + SAU) mẫu thô bắt đầu 2 s trước gợi ý → cửa sổ đã lọc (22, 1001)."""
        loc = sosfiltfilt(self.sos, doan, axis=-1)
        return loc[:, TRUOC:TRUOC + N_MAU]

    def hieu_chinh_ea(self, cac_cua_so: np.ndarray):
        """Ước lượng ma trận EA: W = (trung bình hiệp phương sai)^(-1/2). Không dùng nhãn."""
        R = np.mean([np.cov(x) for x in cac_cua_so], axis=0)
        self.W = np.real(fractional_matrix_power(R, -0.5))

    @torch.no_grad()
    def du_doan(self, x: np.ndarray) -> tuple[np.ndarray, float]:
        """x: cửa sổ đã lọc (22, 1001) → (p̂ trung bình 5 seed, thời gian suy luận ms)."""
        t0 = time.perf_counter()
        z = ((self.W @ x - self.mu[0]) / self.sd[0]).astype(np.float32)
        t = torch.from_numpy(z)[None, None]
        p = np.mean([F.softmax(m(t), 1)[0].numpy() for m in self.mang], axis=0)
        return p, (time.perf_counter() - t0) * 1000
