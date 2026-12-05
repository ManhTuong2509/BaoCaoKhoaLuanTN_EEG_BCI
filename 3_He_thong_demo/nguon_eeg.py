"""Mô-đun 1–3 (Hình 5.1) chạy THỜI GIAN THỰC: nguồn tín hiệu EEG → EEGNet+EA → ánh xạ → máy chủ REST.

Thay cho mũ EEG thật, chương trình phát lại tín hiệu thô của phiên E (BCI IV-2a) đúng tốc độ 250 mẫu/giây.
Mỗi lượt thử diễn ra như khi thu thật:
  0–2 s chuẩn bị (dấu +) → 2 s gợi ý → 2–6 s tưởng tượng vận động → thêm 0,5 s (cho bộ lọc)
  → lọc 8–30 Hz, EA, chuẩn hóa, EEGNet 5 seed (CPU) → Thuật toán 5.1 → gửi máy chủ REST
  → tạm dừng: chờ người điều khiển bấm "Lượt tiếp theo" (chế độ thủ công), hoặc nghỉ vài giây (tự động);
    nếu nhu cầu là "Điều khiển thiết bị" thì chờ đến khi mô-đun IoT nhận được lệnh.

Trang điều khiển (sóng EEG, giai đoạn, xác suất 4 lớp, nhãn thật): http://127.0.0.1:8002/

Chạy:  python nguon_eeg.py --doi-tuong 3
       python nguon_eeg.py --doi-tuong 3 --ea ca_phien     (tái lập đúng kết quả báo cáo)
"""
import argparse, os, sys, threading, time

import numpy as np
import requests
import uvicorn
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from scipy.signal import butter, sosfilt, sosfilt_zi

sys.stdout.reconfigure(encoding="utf-8")
from mo_hinh import FS, GOI_Y, N_MAU, SAU, TEN_KENH, TEN_LOP, BoPhanLoai, PhienE   # noqa: E402
from phat_lai import BANG, anh_xa                                                    # noqa: E402

THU_MUC = os.path.dirname(os.path.abspath(__file__))
KENH_HIEN = ["Fz", "C3", "Cz", "C4", "CP3", "CPz", "CP4", "Pz"]      # 8 kênh vẽ trên trang điều khiển
I_HIEN = [TEN_KENH.index(k) for k in KENH_HIEN]
HE_SO_HIEN = 2                                                       # vẽ ở 125 Hz cho nhẹ
DO_DAI_LUOT = GOI_Y + N_MAU + SAU                                    # 1626 mẫu = 6,5 s


class BoPhat:
    def __init__(self, a):
        self.a = a
        self.khoa = threading.Lock()
        self.su_kien = threading.Event()
        self.che_do = "thu_cong"
        self.pha, self.mo_ta = "khoi_dong", "Đang nạp mô hình…"
        self.hien: list[list[float]] = []      # mẫu để vẽ (125 Hz, 8 kênh)
        self.n_hien = 0                         # tổng số mẫu vẽ đã phát ra
        self.moc_luot = None                    # chỉ số mẫu vẽ lúc bắt đầu lượt thử hiện tại
        self.luot_hien_tai = None
        self.ket_qua = None
        self.lich_su: list[dict] = []
        self.dem = {"so_luot": 0, "dung": 0, "hien_thi": 0, "dung_khi_hien_thi": 0}
        self.loi = ""

    # ---------- trạng thái cho trang điều khiển ----------
    def dat(self, pha, mo_ta):
        with self.khoa: self.pha, self.mo_ta = pha, mo_ta

    def trang_thai(self):
        with self.khoa:
            return {"pha": self.pha, "mo_ta": self.mo_ta, "che_do": self.che_do, "luot": self.luot_hien_tai,
                    "moc_luot": self.moc_luot, "fs_hien": FS // HE_SO_HIEN, "ket_qua": self.ket_qua,
                    "lich_su": self.lich_su[-12:][::-1], "dem": dict(self.dem), "loi": self.loi,
                    "doi_tuong": self.a.doi_tuong, "ea": self.a.ea, "rho": self.a.rho,
                    "con_lai": len(self.phien.luot) - self.chi_so if hasattr(self, "phien") else None}

    def tin_hieu(self, tu: int):
        with self.khoa:
            moi = max(0, min(self.n_hien - tu, 5 * FS // HE_SO_HIEN))
            return {"n": self.n_hien, "kenh": KENH_HIEN, "du_lieu": self.hien[len(self.hien) - moi:] if moi else []}

    # ---------- luồng chính ----------
    def chay(self):
        a = self.a
        try:
            self.phien = PhienE(a.doi_tuong)
            self.bpl = BoPhanLoai(a.doi_tuong)
        except Exception as e:
            self.loi = f"Không nạp được dữ liệu/mô hình: {e}"; self.dat("loi", self.loi); return
        # Hiệu chỉnh EA (không dùng nhãn)
        if a.ea == "ca_phien":
            ds, self.chi_so = self.phien.luot, a.bat_dau
            mo_ta = "EA ước lượng từ cả 288 lượt thử của phiên E (giống lúc huấn luyện)"
        else:
            ds, self.chi_so = self.phien.luot[:48], max(48, a.bat_dau)
            mo_ta = "Hiệu chỉnh EA từ 48 lượt thử đầu phiên (run 1), không dùng nhãn"
        self.dat("hieu_chinh", mo_ta + "…")
        self.bpl.hieu_chinh_ea(np.array([self.bpl.cua_so(self._doan(r, s)) for r, _, s, _ in ds]))
        self.dat("cho", f"{mo_ta}. Sẵn sàng – bấm “Lượt tiếp theo” hoặc “Tự động”.")
        self.su_kien.wait(); self.su_kien.clear()

        while self.chi_so < len(self.phien.luot):
            self._mot_luot(*self.phien.luot[self.chi_so])
            self.chi_so += 1
            self._cho_sau_luot()
        self.dat("ket_thuc", "Đã phát hết các lượt thử của phiên E.")

    def _doan(self, run, s0):
        x = self.phien.eeg(run)[:, s0:s0 + DO_DAI_LUOT]
        if x.shape[1] < DO_DAI_LUOT:                  # lượt cuối run thiếu mẫu: lặp lại mẫu cuối
            x = np.pad(x, ((0, 0), (0, DO_DAI_LUOT - x.shape[1])), mode="edge")
        return x

    def _mot_luot(self, run, j, s0, nhan):
        a, i = self.a, self.chi_so
        doan = self._doan(run, s0)
        # Lọc để VẼ (nhân quả, 1–40 Hz) – chỉ phục vụ hiển thị, không dùng cho mô hình
        sos = butter(2, [1.0, 40.0], btype="bandpass", fs=FS, output="sos")
        hien, _ = sosfilt(sos, doan[I_HIEN], axis=-1, zi=sosfilt_zi(sos)[:, None, :] * doan[I_HIEN, :1][None])
        with self.khoa:
            self.luot_hien_tai = {"chi_so": i, "run": run + 1, "trong_run": j + 1, "nhan_that": TEN_LOP[nhan]}
            self.moc_luot = self.n_hien
        buoc, t_goc = 10, time.perf_counter()        # phát 10 mẫu (40 ms) mỗi lần, đúng tốc độ 250 Hz
        for k in range(0, DO_DAI_LUOT, buoc):
            t = k / FS
            if t < 2: self.dat("chuan_bi", "Chuẩn bị – người dùng nhìn dấu +")
            elif t < 3.25: self.dat("goi_y", f"Gợi ý cho người dùng: {TEN_LOP[nhan]}")
            elif t < 6: self.dat("tuong_tuong", "Người dùng đang tưởng tượng vận động (cửa sổ 0–4 s)")
            else: self.dat("thu_them", "Thu thêm 0,5 s cho bộ lọc")
            with self.khoa:
                for m in range(k, min(k + buoc, DO_DAI_LUOT), HE_SO_HIEN):
                    self.hien.append([round(float(v), 1) for v in hien[:, m]]); self.n_hien += 1
                if len(self.hien) > 20 * FS: del self.hien[:len(self.hien) - 10 * FS]
            cho = t_goc + (k + buoc) / FS / a.toc_do - time.perf_counter()
            if cho > 0: time.sleep(cho)

        # Đủ dữ liệu → tiền xử lý + suy luận + ánh xạ + gửi
        self.dat("xu_ly", "Đang lọc 8–30 Hz, căn chỉnh EA và chạy EEGNet…")
        t0 = time.perf_counter()
        p, t_suy_luan = self.bpl.du_doan(self.bpl.cua_so(doan))
        kq = anh_xa(p, a.rho) | {"luot_thu": i, "doi_tuong": a.doi_tuong, "mo_hinh": "EEGNet+EA thời gian thực"}
        t_xu_ly = (time.perf_counter() - t0) * 1000
        self.iot_truoc = self._dem_iot()
        try:
            id_ = requests.post(f"{a.may_chu}/api/ket-qua", json=kq, timeout=3).json()["id"]; self.loi = ""
        except Exception as e:
            id_ = None; self.loi = f"Không gửi được tới máy chủ REST ({a.may_chu}): {e}"
        t_gui = (time.perf_counter() - t0) * 1000
        dung = kq["k"] == nhan
        ban_ghi = kq | {"id": id_, "nhan_that": TEN_LOP[nhan], "lop_du_doan": TEN_LOP[kq["k"]], "dung": dung,
                        "t_suy_luan_ms": round(t_suy_luan, 1), "t_xu_ly_ms": round(t_xu_ly, 1),
                        "t_den_may_chu_ms": round(t_gui, 1)}
        with self.khoa:
            self.ket_qua = ban_ghi; self.lich_su.append(ban_ghi)
            self.dem["so_luot"] += 1; self.dem["dung"] += dung
            self.dem["hien_thi"] += kq["hien_thi"]; self.dem["dung_khi_hien_thi"] += dung and kq["hien_thi"]
        self._ghi_csv(ban_ghi)
        print(f"Lượt {i:3d} | thật: {TEN_LOP[nhan]:8s} | dự đoán: {TEN_LOP[kq['k']]:8s} s={kq['do_tin_cay']:.2f} "
              f"{'ĐÚNG' if dung else 'sai '} → {kq['nhu_cau']:20s} | suy luận {t_suy_luan:.0f} ms, xử lý+gửi {t_gui:.0f} ms")

    def _dem_iot(self):
        try: return requests.get(f"{self.a.iot}/api/trang-thai", timeout=1).json()["tong"]
        except Exception: return None

    def _cho_sau_luot(self):
        kq = self.ket_qua
        if kq["lenh_iot"] and self.iot_truoc is not None:
            self.dat("cho_iot", "Chờ người chăm sóc chọn lệnh IoT trên điện thoại…")
            han = time.time() + self.a.cho_iot
            while not self.su_kien.is_set() and time.time() < han:
                if (self._dem_iot() or 0) > self.iot_truoc: break
                time.sleep(0.3)
            self.su_kien.clear()
            if self.che_do == "thu_cong":
                self.dat("cho", "Đã nhận lệnh IoT. Bấm “Lượt tiếp theo” để tiếp tục.")
                self.su_kien.wait(); self.su_kien.clear()
            return
        if self.che_do == "tu_dong":
            self.dat("nghi", f"Nghỉ {self.a.nghi:g} s giữa hai lượt thử…")
            self.su_kien.wait(self.a.nghi)
        else:
            self.dat("cho", "Đã gửi kết quả. Bấm “Lượt tiếp theo” khi sẵn sàng.")
            self.su_kien.wait()
        self.su_kien.clear()

    def _ghi_csv(self, b):
        import csv
        p = os.path.join(THU_MUC, "nhat_ky", "suy_luan.csv"); moi = not os.path.exists(p)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        cot = ["id", "luot_thu", "doi_tuong", "nhan_that", "lop_du_doan", "dung", "do_tin_cay", "hien_thi",
               "nhu_cau", "t_suy_luan_ms", "t_xu_ly_ms", "t_den_may_chu_ms"]
        with open(p, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cot, extrasaction="ignore")
            if moi: w.writeheader()
            w.writerow(b)


class DieuKhien(BaseModel):
    lenh: str     # "tiep" | "tu_dong" | "thu_cong"


def tao_app(bp: BoPhat) -> FastAPI:
    app = FastAPI(title="Nguồn EEG thời gian thực", telemetry={"tracing": False, "metrics": False, "logs": False})

    @app.get("/", response_class=HTMLResponse)
    def trang():
        return open(os.path.join(THU_MUC, "bang_dieu_khien.html"), encoding="utf-8").read()

    @app.get("/api/trang-thai")
    def tt(): return bp.trang_thai()

    @app.get("/api/tin-hieu")
    def th(tu: int = 0): return bp.tin_hieu(tu)

    @app.post("/api/dieu-khien")
    def dk(d: DieuKhien):
        if d.lenh in ("tu_dong", "thu_cong"): bp.che_do = d.lenh
        if d.lenh in ("tiep", "tu_dong"): bp.su_kien.set()
        return {"che_do": bp.che_do}
    return app


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--doi-tuong", type=int, default=3)
    ap.add_argument("--ea", choices=["hieu_chinh", "ca_phien"], default="hieu_chinh")
    ap.add_argument("--bat-dau", type=int, default=0, help="chỉ số lượt thử bắt đầu (0–287)")
    ap.add_argument("--rho", type=float, default=BANG["nguong_rho"])
    ap.add_argument("--nghi", type=float, default=4.0, help="số giây nghỉ giữa hai lượt (chế độ tự động)")
    ap.add_argument("--cho-iot", type=float, default=60.0, help="thời gian tối đa chờ lệnh IoT (giây)")
    ap.add_argument("--toc-do", type=float, default=1.0, help="1 = đúng thời gian thực")
    ap.add_argument("--may-chu", default="http://127.0.0.1:8000")
    ap.add_argument("--iot", default="http://127.0.0.1:8001")
    ap.add_argument("--cong", type=int, default=8002)
    a = ap.parse_args()
    bp = BoPhat(a)
    threading.Thread(target=bp.chay, daemon=True).start()
    print(f"Trang điều khiển: http://127.0.0.1:{a.cong}/")
    uvicorn.run(tao_app(bp), host="127.0.0.1", port=a.cong, log_level="warning")


if __name__ == "__main__":
    main()
