# 2. Dữ liệu

Các bộ dữ liệu đều công khai. Kho mã không chứa dữ liệu gốc; notebook và hệ thống demo tự tải về khi chạy.

## BCI Competition IV-2a (tưởng tượng vận động)

- 9 đối tượng, 22 kênh EEG và 3 kênh EOG, 250 Hz, 4 lớp (tay trái, tay phải, hai chân, lưỡi).
- Mỗi đối tượng có 2 phiên (T: huấn luyện, E: kiểm thử), mỗi phiên 288 lượt thử; tổng cộng 5.184 lượt thử.
- Nguồn:
  - BNCI Horizon 2020: http://bnci-horizon-2020.eu/database/data-sets, bộ 001-2014, các tệp `A0sT.mat` và `A0sE.mat`;
  - qua thư viện MOABB với mã `BNCI2014_001` (cách dùng trong notebook).
- Hệ thống demo tự tải `A0sE.mat` vào `3_He_thong_demo/du_lieu/` ở lần chạy đầu.

## BCI Competition 2020 – Track 3 (tưởng tượng lời nói)

- 15 đối tượng, 64 kênh, 256 Hz, 5 cụm từ ("hello", "help me", "stop", "thank you", "yes").
- Mỗi đối tượng có 300 / 50 / 50 lượt thử (huấn luyện / kiểm định / kiểm thử); tổng cộng 6.000 lượt thử, mỗi lượt 64 × 795 mẫu.
- Nguồn: kho NEMAR theo chuẩn BIDS, mã `nm000113`, tải bằng `nemar-py`.

## EEGIS (thử nghiệm thăm dò)

- 14 kênh, 128 Hz, 8 từ tiếng Tây Ban Nha và trạng thái nghỉ.
- Nguồn: Mendeley Data, DOI 10.17632/73g4fw884c.1.

## vi_du_A03E/

Các tệp ví dụ xuất từ phiên E của đối tượng 3 (bằng `3_He_thong_demo/xuat_du_lieu.py`):

| Tệp | Nội dung |
|---|---|
| `Danh_sach_288_luot_thu_A03E.xlsx` | 288 lượt thử: nhãn thật, dự đoán, độ tin cậy, đánh dấu nhiễu |
| `Tin_hieu_luot_thu_51.xlsx` | Giá trị tín hiệu gốc (µV) của lượt thử 51: 1625 mẫu × 22 kênh EEG và 3 kênh EOG |
| `Song_EEG_luot_thu_51.png` | Dạng sóng 22 kênh của lượt thử 51 |

Tệp tín hiệu toàn phiên (CSV khoảng 140 MB, vượt giới hạn 100 MB của GitHub) được tạo lại bằng lệnh:

```bash
cd 3_He_thong_demo
python xuat_du_lieu.py --toan-bo           # thêm --luot 10 120 để xuất lượt khác, --doi-tuong 1..9 để đổi đối tượng
```
