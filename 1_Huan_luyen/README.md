# 1. Huấn luyện và đánh giá mô hình

Các notebook được chạy trên **Kaggle Notebook** (GPU NVIDIA Tesla T4). Môi trường: Python 3.13, PyTorch 2.11, MNE-Python 1.13, MOABB 1.7, pyRiemann 0.12, scikit-learn 1.6, Braindecode 2.1 và nemar-py.

## notebooks/

| Notebook | Nội dung |
|---|---|
| `train_BCI_IV_2a.ipynb` | Huấn luyện và so sánh các mô hình trên BCI Competition IV-2a: CSP + LDA (M1), FBCSP + MI + LDA (M2), TS + LR (M3), EEGNet (M4) và các biến thể; kiểm định thống kê |
| `notebook6c73eb114c_PhuongAnA.ipynb` | Phiên bản mở rộng của notebook trên (phương án A): thêm các thực nghiệm cải tiến, LOSO với Euclidean Alignment và phần tưởng tượng lời nói |
| `si.ipynb` | Thực nghiệm tưởng tượng lời nói (BCI Competition 2020 – Track 3, EEGIS) |
| `code_bo_sung.ipynb` | Notebook bổ sung, đối chiếu với báo cáo: EEGNet ở 250 Hz so với 128 Hz, CSP + LDA trên Track 3, kiểm định Mann–Whitney U; tạo các bảng số liệu của Chương 6 |
| `ve_hinh_2_6.ipynb` | Vẽ Hình 2.6 (bố trí 64 điện cực của Track 3) bằng MNE-Python |

## ket_qua/

- `results.jsonl`: kết quả của mọi lần chạy (mô hình, đối tượng, accuracy, kappa, thời gian…).
- `bang_va_hinh/`: số liệu của các bảng 6.2, 6.3, 6.4, 6.8, 6.9 và các hình kappa.
- `xac_suat_du_doan/`: vector xác suất dự đoán trên phiên kiểm thử E (`.npy`), dùng cho Bảng 6.9 và chế độ phát lại nhanh của demo.
- `ket_qua_ban_dau/`: kết quả và hình của lần huấn luyện đầu tiên.
- `mi_eegnet_fs_choice.json`, `si_eegnet_main.json`: cấu hình EEGNet được chọn.

## mo_hinh/

Trọng số đã huấn luyện, đặt tên theo dạng `<bộ dữ liệu>_s<đối tượng>_<mô hình>[_seed<k>]`:

- `M1`, `M2`, `M3` (`.joblib`): CSP + LDA, FBCSP + MI + LDA, TS + LR.
- `M4`, `M4a`, `M4b`, `M4c` (`.safetensors`): EEGNet cơ sở, + tăng cường dữ liệu, dải 4–38 Hz, + căn chỉnh Euclid (5 seed mỗi đối tượng). Các tệp `*_norm.npz` lưu giá trị chuẩn hóa.
- `bcic2020_3_*`: các mô hình trên BCI Competition 2020 – Track 3.

Hệ thống minh họa dùng `bci2a_s<k>_M4c_seed0..4.safetensors` và `bci2a_s<k>_M4c_norm.npz`.
