# Hệ thống hỗ trợ giao tiếp dựa trên phân loại tín hiệu EEG

Mã nguồn khóa luận tốt nghiệp ngành Khoa học máy tính – Trường Đại học Công nghiệp TP. Hồ Chí Minh (2026).

**Đề tài:** Hệ thống hỗ trợ giao tiếp cho người bị hạn chế vận động và ngôn ngữ, dựa trên phân loại tín hiệu EEG và biểu diễn ý định thông qua hình ảnh.

## Tóm tắt

Khóa luận so sánh hai phương pháp phân loại tín hiệu EEG, **CSP + LDA** và **EEGNet**, trên hai loại tín hiệu:
- tưởng tượng vận động: BCI Competition IV-2a, 9 đối tượng, 4 lớp;
- tưởng tượng lời nói: BCI Competition 2020 – Track 3, 15 đối tượng, 5 lớp.

Mô hình đối chứng là FBCSP + MI + LDA và Tangent Space + Logistic Regression. Biến thể EEGNet kết hợp căn chỉnh Euclid (EA) cho kết quả tốt nhất. Mô hình này được dùng trong một hệ thống minh họa chạy thời gian thực, gồm nguồn EEG → mô hình → máy chủ REST → ứng dụng Android → mô-đun IoT mô phỏng.

| Kết quả chính | |
|---|---|
| BCI IV-2a, EEGNet + EA (trung bình 9 đối tượng) | accuracy 68,3%, kappa 0,578 |
| BCI IV-2a, CSP + LDA / EEGNet cơ sở | kappa 0,497 / 0,500 |
| BCI 2020 – Track 3, TS + LR | accuracy 40,3% |
| Hệ thống minh họa (đối tượng 3, 50 lượt thử) | 97,8% nhu cầu hiển thị đúng, độ trễ đầu – cuối trung vị 0,57 s |

## Cấu trúc thư mục

```
├── 1_Huan_luyen/          Huấn luyện và đánh giá mô hình
│   ├── notebooks/         Notebook Jupyter (chạy trên Kaggle, GPU T4)
│   ├── ket_qua/           Kết quả: results.jsonl, bảng số liệu, hình, xác suất dự đoán
│   └── mo_hinh/           Trọng số mô hình đã huấn luyện (.joblib, .safetensors)
├── 2_Du_lieu/             Hướng dẫn tải bộ dữ liệu và một số tệp ví dụ
└── 3_He_thong_demo/       Hệ thống minh họa thời gian thực
    ├── *.py               Nguồn EEG, mô-đun suy luận, máy chủ REST, IoT mô phỏng
    ├── bang_dieu_khien.html   Bảng điều khiển web
    ├── cau_hinh/          Bảng ánh xạ lớp → nhu cầu
    ├── nhat_ky/           Nhật ký của lần chạy thử 50 lượt
    └── UngDungAndroid/    Ứng dụng Android (Kotlin, Jetpack Compose)
```

Mỗi thư mục có README riêng hướng dẫn chi tiết.

## Chạy nhanh hệ thống minh họa

```bash
cd 3_He_thong_demo
pip install -r requirements.txt
pip install torch --index-url https://download.pytorch.org/whl/cpu
chay_demo_thoi_gian_thuc.bat          # Windows; tự tải A03E.mat (~42 MB) ở lần chạy đầu
```

Sau đó mở `http://127.0.0.1:8002/` để xem bảng điều khiển, rồi mở `UngDungAndroid/` bằng Android Studio và chạy trên máy ảo. Xem chi tiết trong `3_He_thong_demo/README.md`.

## Ghi chú

- Dữ liệu EEG gốc là dữ liệu công khai nên không được đưa vào kho mã; cách tải có trong `2_Du_lieu/README.md`.
- Trọng số của các kiến trúc đối chứng cỡ lớn (ATCNet, Deep4Net, EEGConformer, ShallowFBCSPNet, MIRepNet; khoảng 480 MB) không được đưa lên để giữ kho mã gọn.
