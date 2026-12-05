"""Xuất tín hiệu EEG gốc của tệp A0sE.mat ra Excel/CSV để xem trực tiếp các con số.

  python xuat_du_lieu.py --luot 51             → du_lieu/Tin_hieu_luot_thu_51.xlsx  (1 lượt thử, 6,5 s × 25 kênh)
  python xuat_du_lieu.py --toan-bo             → du_lieu/Tin_hieu_toan_bo_A03E.csv  (6 run có lượt thử, mọi mẫu)
  thêm --doi-tuong 1..9 để chọn đối tượng khác.

Giá trị là đúng số liệu trong trường X của tệp .mat (đơn vị µV), không lọc, không chuẩn hóa.
"""
import argparse, os, sys

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
from mo_hinh import DU_LIEU, FS, TEN_KENH, TEN_LOP, PhienE   # noqa: E402

TEN_EOG = ["EOG-trái", "EOG-giữa", "EOG-phải"]
DO_DAI = int(6.5 * FS)  # 0–6,5 s tính từ đầu lượt thử


def giai_doan(t):
    if t < 2: return "Chuẩn bị (dấu +)"
    if t < 3.25: return "Gợi ý"
    if t < 6: return "Tưởng tượng"
    return "Thu thêm 0,5 s"


def xuat_luot(ph: PhienE, i: int, doi_tuong: int):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    run, j, s0, nhan = ph.luot[i]
    X = ph.runs[run].X[s0:s0 + DO_DAI]                       # (mẫu, 25) đúng như trong tệp
    wb = Workbook(write_only=False); ws = wb.active; ws.title = "Tín hiệu (µV)"
    ws.append(["Mẫu trong lượt", "Mẫu trong run", "Thời gian (s)", "Giai đoạn", "Trong cửa sổ mô hình (1001 mẫu)"]
              + TEN_KENH + TEN_EOG)
    for m in range(len(X)):
        t = m / FS
        ws.append([m, s0 + m, round(t, 3), giai_doan(t), "Có" if 500 <= m <= 1500 else ""]
                  + [float(v) for v in X[m]])
    hd, fill, xanh = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="1F5FBF"), PatternFill("solid", fgColor="E3F2E5")
    for c in ws[1]: c.font = hd; c.fill = fill; c.alignment = Alignment(wrap_text=True, horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 45
    for r in range(502, 1503): ws.cell(r, 5).fill = xanh
    for k, w in enumerate([9, 10, 10, 16, 14] + [9] * 25, 1): ws.column_dimensions[ws.cell(1, k).column_letter].width = w
    ws.freeze_panes = "F2"
    tt = wb.create_sheet("Thông tin")
    for r in [["Tệp gốc", f"du_lieu/A0{doi_tuong}E.mat (trường X)"], ["Đối tượng", doi_tuong],
              ["Lượt thử (STT 0–287)", i], ["Run có lượt thử", f"{run + 1} (run {run + 4} trong tệp .mat)"],
              ["Lượt trong run", j + 1], ["Mẫu bắt đầu trong run (0-based)", s0],
              ["Nhãn thật", f"{nhan + 1} – {TEN_LOP[nhan]}"], ["Tần số lấy mẫu", "250 Hz"],
              ["Số mẫu xuất", f"{len(X)} (0–6,5 s từ đầu lượt thử)"],
              ["Cửa sổ đưa vào mô hình", "mẫu 500–1500 trong lượt (0–4 s sau gợi ý) – cột E tô xanh; chỉ dùng 22 kênh EEG, sau khi lọc 8–30 Hz, EA và chuẩn hóa"],
              ["Đơn vị", "µV, giá trị gốc chưa lọc"]]:
        tt.append(r)
    for c in tt["A"]: c.font = Font(bold=True)
    tt.column_dimensions["A"].width = 32; tt.column_dimensions["B"].width = 100
    p = os.path.join(DU_LIEU, f"Tin_hieu_luot_thu_{i}.xlsx"); wb.save(p); return p


def xuat_toan_bo(ph: PhienE, doi_tuong: int):
    p = os.path.join(DU_LIEU, f"Tin_hieu_toan_bo_A0{doi_tuong}E.csv")
    import csv
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["run_trong_tep", "run_co_luot_thu", "mau_trong_run", "thoi_gian_s", "luot_thu",
                    "giai_doan", "nhan_that"] + TEN_KENH + TEN_EOG)
        for run, r in enumerate(ph.runs):
            n = len(r.X)
            luot = np.full(n, -1); pha = np.full(n, "", dtype=object); nhan = np.full(n, "", dtype=object)
            for i, (rr, j, s0, y) in enumerate(ph.luot):
                if rr != run: continue
                e = min(s0 + DO_DAI, n)
                luot[s0:e] = i; nhan[s0:e] = TEN_LOP[y]
                for m in range(s0, e): pha[m] = giai_doan((m - s0) / FS)
            for m in range(n):
                w.writerow([run + 4, run + 1, m, f"{m / FS:.3f}", "" if luot[m] < 0 else int(luot[m]), pha[m], nhan[m]]
                           + [f"{v:.4f}" for v in r.X[m]])
            print(f"  đã ghi run {run + 1}/6")
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--doi-tuong", type=int, default=3)
    ap.add_argument("--luot", type=int, nargs="*", default=[])
    ap.add_argument("--toan-bo", action="store_true")
    a = ap.parse_args()
    ph = PhienE(a.doi_tuong)
    for i in a.luot: print("Đã tạo", xuat_luot(ph, i, a.doi_tuong))
    if a.toan_bo: print("Đã tạo", xuat_toan_bo(ph, a.doi_tuong))


if __name__ == "__main__":
    main()
