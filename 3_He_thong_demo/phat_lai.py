"""Mô-đun 1–3 (Hình 5.1): nguồn tín hiệu mô phỏng → suy luận → ánh xạ.

Thay cho thiết bị EEG thật, chương trình đọc lần lượt các lượt thử của phiên kiểm thử E theo thứ tự
thời gian. Đầu ra của mô hình (vector xác suất p̂) được lấy từ tệp xác suất đã lưu khi huấn luyện
(1_Huan_luyen/ket_qua/xac_suat_du_doan, trung bình theo các seed), nên không cần GPU hay huấn luyện lại.
Mỗi lượt thử được ánh xạ theo Thuật toán 5.1 với bảng ánh xạ cau_hinh/bang_anh_xa.json rồi gửi lên
máy chủ REST.

Ví dụ:
  python phat_lai.py --doi-tuong 3 --chu-ky 3            # gửi lần lượt, mỗi 3 giây một lượt thử
  python phat_lai.py --kiem-tra                          # chỉ tính tỷ lệ hiển thị, đối chiếu Bảng 6.9
"""
import argparse, json, os, sys, time

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")   # để cửa sổ PowerShell/cmd in được tiếng Việt

THU_MUC = os.path.dirname(os.path.abspath(__file__))
PROBS = os.path.join(THU_MUC, "..", "1_Huan_luyen", "ket_qua", "xac_suat_du_doan")
BANG = json.load(open(os.path.join(THU_MUC, "cau_hinh", "bang_anh_xa.json"), encoding="utf-8"))


def doc_xac_suat(doi_tuong: int, mo_hinh: str) -> np.ndarray:
    """Trả về ma trận (số lượt thử × K): xác suất trung bình của các seed (mô hình tổng hợp)."""
    p = np.load(os.path.join(PROBS, f"bci2a_{doi_tuong}_{mo_hinh}.npy"))   # (seed, lượt thử, K)
    return p.mean(axis=0)


def anh_xa(p_hat: np.ndarray, rho: float) -> dict:
    """Thuật toán 5.1: k* = argmax p̂, s = p̂[k*]; hiển thị nhu cầu nếu s ≥ ρ, ngược lại 'chưa xác định'."""
    k = int(np.argmax(p_hat)); s = float(p_hat[k])
    muc = BANG["lop"][k] if s >= rho else BANG["chua_xac_dinh"]
    return {"k": k, "do_tin_cay": round(s, 4), "hien_thi": s >= rho, "nhu_cau": muc["nhu_cau"],
            "bieu_tuong": muc["bieu_tuong"], "muc_do": muc["muc_do"], "lenh_iot": muc["lenh_iot"],
            "xac_suat": [round(float(v), 4) for v in p_hat]}


def kiem_tra(mo_hinh: str):
    print(f"Tỷ lệ lượt thử được hiển thị theo ρ – {mo_hinh}, 9 đối tượng × 288 lượt thử (đối chiếu cột 2 của Bảng 6.9)")
    P = np.concatenate([doc_xac_suat(s, mo_hinh) for s in range(1, 10)])
    for rho in (0.0, 0.4, 0.5, 0.6, 0.7):
        print(f"  ρ = {rho:.1f}: {100 * np.mean(P.max(1) >= rho):5.1f}%")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--doi-tuong", type=int, default=3)
    ap.add_argument("--mo-hinh", default="M4c_EEGNet_EA")
    ap.add_argument("--rho", type=float, default=BANG["nguong_rho"])
    ap.add_argument("--chu-ky", type=float, default=3.0, help="số giây giữa hai lượt thử")
    ap.add_argument("--so-luot", type=int, default=40, help="số lượt thử gửi đi (tối đa 288)")
    ap.add_argument("--may-chu", default="http://127.0.0.1:8000")
    ap.add_argument("--kiem-tra", action="store_true")
    a = ap.parse_args()
    if a.kiem_tra: return kiem_tra(a.mo_hinh)

    import requests
    P = doc_xac_suat(a.doi_tuong, a.mo_hinh)
    print(f"Đối tượng {a.doi_tuong}, mô hình {a.mo_hinh}, ρ = {a.rho}, {min(a.so_luot, len(P))} lượt thử, chu kỳ {a.chu_ky} s")
    for i in range(min(a.so_luot, len(P))):
        kq = anh_xa(P[i], a.rho) | {"luot_thu": i, "doi_tuong": a.doi_tuong, "mo_hinh": a.mo_hinh}
        r = requests.post(f"{a.may_chu}/api/ket-qua", json=kq, timeout=5).json()
        print(f"  #{r['id']:>3}  lượt {i:>3}  k*={kq['k']}  s={kq['do_tin_cay']:.2f}  →  {kq['nhu_cau']}")
        time.sleep(a.chu_ky)


if __name__ == "__main__":
    main()
