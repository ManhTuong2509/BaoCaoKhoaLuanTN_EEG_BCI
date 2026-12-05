"""Mô-đun 4 – Máy chủ REST (Hình 5.1).

Nhận kết quả từ mô-đun ánh xạ, lưu kết quả mới nhất và lịch sử, cung cấp API cho ứng dụng Android.
Độ trễ hiển thị được đo hoàn toàn bằng đồng hồ của máy chủ: từ lúc lưu kết quả (t_luu) đến lúc
ứng dụng báo đã hiển thị (t_xac_nhan). Giá trị này gồm cả thời gian chờ của chu kỳ hỏi (polling).

Chạy:  python -m uvicorn may_chu:app --host 0.0.0.0 --port 8000
"""
import csv, os, threading, time
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

THU_MUC = os.path.dirname(os.path.abspath(__file__))
NHAT_KY = os.path.join(THU_MUC, "nhat_ky")
os.makedirs(NHAT_KY, exist_ok=True)

app = FastAPI(title="Máy chủ REST – hệ thống hỗ trợ giao tiếp EEG",
              telemetry={"tracing": False, "metrics": False, "logs": False})  # tắt OpenTelemetry, không cần cho demo
khoa = threading.Lock()
lich_su: list[dict] = []          # toàn bộ kết quả đã nhận, mới nhất ở cuối


class KetQua(BaseModel):
    luot_thu: int                 # chỉ số lượt thử trong tập kiểm thử
    doi_tuong: int
    mo_hinh: str
    k: int                        # lớp có xác suất lớn nhất (k*)
    do_tin_cay: float             # s = max p̂
    hien_thi: bool                # s ≥ ρ
    nhu_cau: str
    bieu_tuong: str
    muc_do: str
    lenh_iot: Optional[str] = None
    xac_suat: list[float]


class XacNhan(BaseModel):
    id: int
    thiet_bi: str = "android"


def ghi_csv(ten, dong: dict):
    duong_dan = os.path.join(NHAT_KY, ten)
    moi = not os.path.exists(duong_dan)
    with open(duong_dan, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(dong.keys()))
        if moi: w.writeheader()
        w.writerow(dong)


@app.post("/api/ket-qua")
def nhan_ket_qua(kq: KetQua):
    with khoa:
        ban_ghi = kq.model_dump() | {"id": len(lich_su) + 1, "t_luu": time.time(), "t_xac_nhan": None, "do_tre_ms": None}
        lich_su.append(ban_ghi)
    ghi_csv("ket_qua.csv", {k: ban_ghi[k] for k in ("id", "t_luu", "doi_tuong", "mo_hinh", "luot_thu", "k", "do_tin_cay", "hien_thi", "nhu_cau")})
    return {"id": ban_ghi["id"]}


@app.get("/api/moi-nhat")
def ket_qua_moi_nhat():
    with khoa:
        if not lich_su: return {"co_ket_qua": False, "t_may_chu": time.time()}
        return {"co_ket_qua": True, "t_may_chu": time.time(), **lich_su[-1]}


@app.get("/api/lich-su")
def xem_lich_su(so_luong: int = 30):
    with khoa:
        return list(reversed(lich_su[-so_luong:]))


@app.post("/api/xac-nhan-hien-thi")
def xac_nhan_hien_thi(xn: XacNhan):
    """Ứng dụng gọi ngay sau khi vẽ xong kết quả lên màn hình."""
    t = time.time()
    with khoa:
        if not 1 <= xn.id <= len(lich_su): raise HTTPException(404, "Không có kết quả này")
        bg = lich_su[xn.id - 1]
        if bg["t_xac_nhan"] is not None: return {"do_tre_ms": bg["do_tre_ms"], "lap_lai": True}
        bg["t_xac_nhan"] = t; bg["do_tre_ms"] = round((t - bg["t_luu"]) * 1000, 1)
    ghi_csv("hien_thi.csv", {"id": bg["id"], "thiet_bi": xn.thiet_bi, "hien_thi": bg["hien_thi"], "do_tre_ms": bg["do_tre_ms"]})
    return {"do_tre_ms": bg["do_tre_ms"], "lap_lai": False}


@app.get("/api/thong-ke")
def thong_ke():
    with khoa:
        n = len(lich_su); tre = sorted(b["do_tre_ms"] for b in lich_su if b["do_tre_ms"] is not None)
        hien = sum(b["hien_thi"] for b in lich_su)
    tb = round(sum(tre) / len(tre), 1) if tre else None
    return {"so_ket_qua": n, "so_hien_thi": hien, "so_xac_nhan": len(tre), "do_tre_tb_ms": tb,
            "do_tre_trung_vi_ms": tre[len(tre) // 2] if tre else None, "do_tre_max_ms": tre[-1] if tre else None}


@app.post("/api/dat-lai")
def dat_lai():
    with khoa: lich_su.clear()
    return {"ok": True}


@app.get("/", response_class=HTMLResponse)
def trang_thu():
    """Trang web đơn giản để kiểm tra luồng dữ liệu khi chưa chạy ứng dụng Android."""
    return open(os.path.join(THU_MUC, "trang_thu.html"), encoding="utf-8").read()
