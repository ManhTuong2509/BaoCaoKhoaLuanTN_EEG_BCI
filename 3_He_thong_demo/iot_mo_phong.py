"""Mô-đun IoT mô phỏng (Hình 5.1).

Không điều khiển phần cứng thật: giữ trạng thái của các thiết bị (đèn, quạt) trong bộ nhớ,
kiểm tra lệnh có thuộc danh sách lệnh hợp lệ hay không, cập nhật trạng thái và trả lại trạng thái mới.
Mỗi yêu cầu được ghi vào nhat_ky/iot.csv (thời điểm, lệnh, hợp lệ, trạng thái, thời gian xử lý),
làm cơ sở tính tỷ lệ lệnh thực thi đúng.

Chạy:  python -m uvicorn iot_mo_phong:app --host 0.0.0.0 --port 8001
"""
import csv, os, threading, time

from fastapi import FastAPI
from pydantic import BaseModel

NHAT_KY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "nhat_ky")
os.makedirs(NHAT_KY, exist_ok=True)

THIET_BI_HOP_LE = {"den", "quat"}
HANH_DONG_HOP_LE = {"bat", "tat"}

app = FastAPI(title="Mô-đun IoT mô phỏng",
              telemetry={"tracing": False, "metrics": False, "logs": False})  # tắt OpenTelemetry, không cần cho demo
# Cho phép trang thử (cổng 8000) gọi sang cổng 8001; ứng dụng Android không cần điều này.
from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
khoa = threading.Lock()
trang_thai = {"den": "tat", "quat": "tat"}
dem = {"tong": 0, "hop_le": 0, "tu_choi": 0}


class Lenh(BaseModel):
    thiet_bi: str          # "den" | "quat"
    hanh_dong: str         # "bat" | "tat"
    nguon: str = "android"
    id_ket_qua: int | None = None   # kết quả dự đoán đã dẫn tới lệnh này (nếu có)


@app.post("/api/lenh")
def nhan_lenh(l: Lenh):
    t0 = time.perf_counter()
    hop_le = l.thiet_bi in THIET_BI_HOP_LE and l.hanh_dong in HANH_DONG_HOP_LE
    with khoa:
        dem["tong"] += 1
        if hop_le:
            trang_thai[l.thiet_bi] = l.hanh_dong; dem["hop_le"] += 1
        else:
            dem["tu_choi"] += 1
        hien_tai = dict(trang_thai)
    xu_ly_ms = round((time.perf_counter() - t0) * 1000, 3)
    duong_dan = os.path.join(NHAT_KY, "iot.csv"); moi = not os.path.exists(duong_dan)
    with open(duong_dan, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if moi: w.writerow(["thoi_diem", "nguon", "id_ket_qua", "thiet_bi", "hanh_dong", "hop_le", "den", "quat", "xu_ly_ms"])
        w.writerow([time.time(), l.nguon, l.id_ket_qua, l.thiet_bi, l.hanh_dong, hop_le, hien_tai["den"], hien_tai["quat"], xu_ly_ms])
    return {"hop_le": hop_le, "trang_thai": hien_tai, "xu_ly_ms": xu_ly_ms,
            "thong_bao": "Đã thực hiện" if hop_le else "Lệnh không hợp lệ, không thực hiện"}


@app.get("/api/trang-thai")
def xem_trang_thai():
    with khoa:
        return {"trang_thai": dict(trang_thai), **dem}
