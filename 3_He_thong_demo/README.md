# Hệ thống demo – hỗ trợ giao tiếp dựa trên EEG (Chương 5)

Bản cài đặt thử nghiệm của kiến trúc ở **Hình 5.1**. Hệ thống chạy hoàn toàn trên một máy tính, kết hợp với máy ảo Android (không cần điện thoại thật hay thiết bị EEG).

Có hai chế độ cho mô-đun 1–3:
- **Thời gian thực** (`nguon_eeg.py`, dùng khi bảo vệ): phát tín hiệu EEG thô đúng 250 mẫu/giây, rồi chạy EEGNet ngay trên CPU.
- **Phát lại nhanh** (`phat_lai.py`): đọc lại xác suất đã lưu, dùng khi chỉ cần thử nhanh ứng dụng.

| Mô-đun (Hình 5.1) | Tệp | Vai trò |
|---|---|---|
| (1) Nguồn tín hiệu, (2) Suy luận, (3) Ánh xạ, **chế độ thời gian thực** | `nguon_eeg.py`, `mo_hinh.py`, `bang_dieu_khien.html` (cổng 8002) | Phát tín hiệu thô phiên E theo đúng tiến trình một lượt thử (chuẩn bị → gợi ý → 4 s tưởng tượng). Sau đó lọc 8–30 Hz, áp dụng EA và chuẩn hóa, chạy EEGNet 5 seed với trọng số M4c đã huấn luyện, áp dụng Thuật toán 5.1 rồi gửi lên máy chủ. Có trang điều khiển hiển thị sóng EEG và xác suất |
| (1)–(3), chế độ phát lại nhanh | `phat_lai.py` | Phát lại lần lượt các lượt thử của phiên E (BCI IV-2a). Lấy vector xác suất p̂ từ `../1_Huan_luyen/ket_qua/xac_suat_du_doan` (trung bình 5 seed), áp dụng Thuật toán 5.1 với ngưỡng ρ rồi gửi kết quả lên máy chủ |
| — | `cau_hinh/bang_anh_xa.json` | Bảng ánh xạ 𝒜 (Bảng 5.1) và ngưỡng ρ. Có thể sửa mà không cần huấn luyện lại |
| (4) Máy chủ REST | `may_chu.py` (cổng 8000) | Lưu kết quả mới nhất và lịch sử, đo độ trễ hiển thị |
| (5) Ứng dụng Android | `UngDungAndroid/` | Kotlin + Jetpack Compose, gồm 3 màn hình: Nhu cầu, Lịch sử, Kết nối |
| IoT mô phỏng | `iot_mo_phong.py` (cổng 8001) | Nhận lệnh bật/tắt đèn và quạt, kiểm tra tính hợp lệ, lưu trạng thái |
| — | `trang_thu.html` | Trang web thay cho ứng dụng, dùng để thử nhanh trên trình duyệt |

## 1. Cài thư viện Python (một lần)

```
pip install -r requirements.txt
```

Ngoài ra cần cài PyTorch bản CPU cho chế độ thời gian thực:

```
pip install torch --index-url https://download.pytorch.org/whl/cpu
```

## 2a. Demo thời gian thực (dùng khi bảo vệ)

Nhấp đúp `chay_demo_thoi_gian_thuc.bat`. Tệp này mở 3 cửa sổ máy chủ và mở **bảng điều khiển** <http://127.0.0.1:8002/> trên trình duyệt. Sau đó mở ứng dụng Android trên máy ảo và bấm **▶ Lượt tiếp theo**.

Lần chạy đầu, dữ liệu `du_lieu/A0sE.mat` (khoảng 42 MB) sẽ được tự tải về nếu chưa có.

Diễn biến một lượt thử, khoảng 6,5 s, đúng như khi thu thật:

| Thời điểm | Giai đoạn trên bảng điều khiển |
|---|---|
| 0–2 s | Chuẩn bị: người dùng nhìn dấu + |
| 2 s | Gợi ý: hiện lớp cần tưởng tượng (vạch vàng trên đồ thị) |
| 2–6 s | Tưởng tượng vận động. Vùng xanh là cửa sổ 1001 mẫu đưa vào mô hình |
| 6–6,5 s | Thu thêm 0,5 s để bộ lọc pha 0 không bị méo ở mép cửa sổ |
| ≈ 6,5 s | Lọc → EA → chuẩn hóa → EEGNet (khoảng 16 ms trên CPU) → ánh xạ → gửi máy chủ (khoảng 0,1 s) → điện thoại hiển thị (trung vị khoảng 0,4 s) |

Sau mỗi lượt:
- **Chế độ thủ công** (mặc định): hệ thống dừng chờ bấm "Lượt tiếp theo", nên có thời gian giải thích cho hội đồng.
- **Chế độ tự động**: hệ thống nghỉ 4 s rồi chạy tiếp.
- **Khi kết quả là "Điều khiển thiết bị"** (lớp Lưỡi): hệ thống luôn dừng chờ người chăm sóc bấm lệnh IoT trên điện thoại, tối đa 60 s.

Tùy chọn của `nguon_eeg.py`:
- `--doi-tuong 1..9`
- `--ea hieu_chinh` (mặc định) hoặc `ca_phien`
- `--bat-dau` (chỉ số lượt thử bắt đầu)
- `--rho`
- `--nghi` (số giây nghỉ ở chế độ tự động)
- `--cho-iot` (số giây tối đa chờ lệnh IoT)
- `--toc-do` (1 = đúng thời gian thực)

**Về căn chỉnh Euclid (EA):** lúc huấn luyện, ma trận EA được tính từ cả 288 lượt thử của phiên E. Khi chạy thời gian thực không có dữ liệu tương lai, nên mặc định hệ thống *hiệu chỉnh* EA bằng 48 lượt thử đầu phiên (run 1, không dùng nhãn) rồi phát từ lượt 48 trở đi.

Kết quả kiểm tra trên đối tượng 3, run 2–6:

| Cách tính EA | Độ chính xác |
|---|---|
| Ma trận EA của cả phiên | 93,3% |
| Hiệu chỉnh bằng run 1 | 87,5% |

Lọc từng đoạn (từ 2 s trước gợi ý đến 0,5 s sau cửa sổ) cho kết quả trùng 100% với lọc cả run. Với `--ea ca_phien`, xác suất tái lập đúng tệp `probs` đã lưu (sai khác dưới 10⁻⁴).

Mỗi lượt được ghi vào `nhat_ky/suy_luan.csv` với các cột: nhãn thật, dự đoán, đúng/sai, độ tin cậy, thời gian suy luận, thời gian xử lý và thời gian đến khi máy chủ nhận.

## 2b. Chạy phía máy tính (chế độ phát lại nhanh)

Cách nhanh: nhấp đúp `chay_demo.bat`. Tệp này mở máy chủ REST và mô-đun IoT trong hai cửa sổ riêng, chờ bạn nhấn phím rồi phát lại 40 lượt thử của đối tượng 3, mỗi lượt cách nhau 3 giây.

Chạy từng lệnh (mỗi lệnh một cửa sổ PowerShell, đứng trong thư mục `3_He_thong_demo`):

```
python -m uvicorn may_chu:app --host 0.0.0.0 --port 8000
python -m uvicorn iot_mo_phong:app --host 0.0.0.0 --port 8001
python phat_lai.py --doi-tuong 3 --chu-ky 3 --so-luot 40
```

Các tùy chọn của `phat_lai.py`:
- `--doi-tuong 1..9`
- `--mo-hinh M4c_EEGNet_EA`, hoặc tên tệp khác trong `probs/`
- `--rho 0.6`
- `--chu-ky` (số giây giữa hai lượt)
- `--so-luot` (tối đa 288)
- `--kiem-tra`: chỉ in tỷ lệ lượt thử được hiển thị theo ρ, dùng để đối chiếu Bảng 6.9

Lần đầu chạy với `--host 0.0.0.0`, Windows Firewall có thể hỏi quyền. Hãy chọn **Allow** (mạng Private).

**Thử nhanh không cần Android:** mở trình duyệt tại <http://127.0.0.1:8000/>.

## 3. Chạy ứng dụng Android trên máy ảo

1. Cài **Android Studio** (bản ổn định mới nhất) từ developer.android.com/studio, chọn kiểu cài *Standard*. Bộ cài kèm sẵn SDK và JDK nên không cần cài Java riêng.
2. Mở **File → Open**, chọn thư mục `3_He_thong_demo/UngDungAndroid`. Lần đầu, Gradle sẽ tải thư viện trong khoảng 5–15 phút, cần có mạng.
   - Nếu Android Studio đề nghị nâng cấp Android Gradle Plugin (*AGP Upgrade Assistant*), có thể đồng ý.
3. Tạo máy ảo: **Tools → Device Manager → Create Virtual Device** → chọn *Pixel 7* → chọn ảnh hệ thống *API 34* (x86_64) → *Finish*.
   - Máy cần bật ảo hóa (VT-x/AMD-V) trong BIOS. Nếu máy ảo không khởi động được, hãy bật *Windows Hypervisor Platform* trong *Turn Windows features on or off*.
4. Chạy hai máy chủ ở bước 2, rồi nhấn **Run ▶** trong Android Studio.
5. Ứng dụng tự kết nối tới `10.0.2.2`, là địa chỉ của máy tính khi nhìn từ máy ảo. Sau đó chạy `phat_lai.py` để kết quả lần lượt hiện trên màn hình.

**Dùng điện thoại thật:** máy tính và điện thoại phải cùng mạng Wi-Fi. Vào tab *Kết nối* trên ứng dụng, nhập địa chỉ IPv4 của máy tính (xem bằng `ipconfig`, ví dụ `192.168.1.2`) rồi nhấn *Áp dụng*.

### Các màn hình
- **Nhu cầu:** biểu tượng lớn và tên nhu cầu, kèm độ tin cậy.
  - "Cần hỗ trợ" hiện màu đỏ (khẩn cấp).
  - "Chưa xác định" (s < ρ) hiện màu vàng, kèm gợi ý thực hiện lại.
  - Với lớp *Lưỡi → Điều khiển thiết bị*, nhóm nút bật/tắt đèn và quạt sẽ hiện ra.
- **Lịch sử:** các kết quả gần nhất, kèm độ tin cậy và độ trễ hiển thị.
- **Kết nối:** địa chỉ máy chủ, thống kê độ trễ, trạng thái mô-đun IoT. Có thêm nút gửi lệnh không hợp lệ để kiểm thử khả năng từ chối lệnh.

## 4. Số liệu dùng cho báo cáo

Toàn bộ tệp ghi nằm trong `nhat_ky/`. Xóa thư mục này trước mỗi lần đo để có số liệu sạch.

| Tệp | Nội dung | Dùng để tính |
|---|---|---|
| `ket_qua.csv` | Mỗi kết quả máy chủ nhận: id, thời điểm, đối tượng, lượt thử, k\*, s, có hiển thị hay không, nhu cầu | Tỷ lệ hiển thị / chưa xác định |
| `hien_thi.csv` | id, thiết bị (android / web), độ trễ hiển thị (ms) | Độ trễ TB, trung vị, lớn nhất |
| `iot.csv` | Lệnh, hợp lệ hay không, trạng thái sau lệnh, thời gian xử lý (ms) | Tỷ lệ lệnh thực thi đúng |

Cũng có thể xem nhanh tại <http://127.0.0.1:8000/api/thong-ke> và <http://127.0.0.1:8001/api/trang-thai>.

**Độ trễ hiển thị** được đo hoàn toàn bằng đồng hồ của máy chủ, nên không phụ thuộc vào việc đồng bộ đồng hồ giữa máy tính và điện thoại. Mốc bắt đầu là lúc máy chủ lưu kết quả, mốc kết thúc là lúc ứng dụng báo đã vẽ xong khung hình chứa kết quả. Vì ứng dụng hỏi máy chủ mỗi 1 giây (polling), giá trị này gồm cả thời gian chờ đến lượt hỏi kế tiếp, nên dao động trong khoảng 0–1 s cộng với thời gian mạng và vẽ.

Lần thử ngày 05/12/2026 (8 lượt, client giả lập trên cùng máy, chu kỳ phát 2 s) cho kết quả:
- độ trễ trung bình 925 ms, trung vị 924 ms, lớn nhất 954 ms;
- lệnh IoT không hợp lệ (`tivi`) bị từ chối đúng.

Độ trễ gần 1 s là do lệch pha giữa chu kỳ phát và chu kỳ hỏi. Cần đo lại trên máy ảo Android để có số liệu chính thức.

## 5. Xử lý sự cố

| Hiện tượng | Cách xử lý |
|---|---|
| Ứng dụng báo "Mất kết nối máy chủ" | Kiểm tra hai cửa sổ uvicorn còn chạy không. Trên máy ảo, địa chỉ phải là `10.0.2.2`, không phải `127.0.0.1` |
| Điện thoại thật không kết nối được | Máy chủ phải chạy với `--host 0.0.0.0`, tường lửa cho phép cổng 8000/8001, và hai thiết bị cùng Wi-Fi |
| `UnicodeEncodeError` khi in tiếng Việt | Chạy `chcp 65001` trước, hoặc đặt biến `PYTHONIOENCODING=utf-8` |
| Lỗi 500 với `get_logger()` (telemetry) | Đã tắt telemetry của FastAPI trong mã (`telemetry={...: False}`). Nếu vẫn gặp, nâng cấp `opentelemetry-api` |
