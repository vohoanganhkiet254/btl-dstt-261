# Hướng dẫn sử dụng CardioSVD

Hệ thống lọc nhiễu và nén tín hiệu điện tâm đồ (ECG) bằng phân rã giá trị kỳ dị (SVD).

> **Cảnh báo:** Ứng dụng phục vụ học tập, không dùng để chẩn đoán hoặc quyết định điều trị. Không tải dữ liệu chứa thông tin nhận dạng bệnh nhân.

## 1. Cài đặt và khởi động

Chuẩn bị Python, pip và Internet để cài thư viện. Mở PowerShell tại **thư mục gốc dự án**, chạy:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m streamlit run app.py
```

Nếu `.venv` đã tồn tại, bỏ qua lệnh đầu. Không cần kích hoạt môi trường ảo.

Mở http://localhost:8501 nếu trình duyệt chưa tự mở. Giữ PowerShell hoạt động; nhấn `Ctrl+C` để dừng ứng dụng.

## 2. Thực hành nhanh

1. Trong thanh bên, chọn **Nguồn ECG → MIT-BIH · PhysioNet**, bản ghi `100`.
2. Đặt **Độ dài đoạn (s)** là `10`, **Bắt đầu tại (s)** là `0`.
3. Bật **Thêm nhiễu Gaussian**, đặt **SNR đầu vào (dB)** là `10`, **Seed** là `42`.
4. Đặt **Cửa sổ Hankel L** là `100`, **Năng lượng gợi ý** là `0.98`; lấy hạng gợi ý làm điểm bắt đầu cho **Hạng lọc r**.
5. Đặt **Kích thước khối nén B** là `128`, **Hạng nén q** là `4`.
6. Bấm **Phân tích & xử lý**.
7. Xem các tab **Tín hiệu**, **Phổ SVD**, **Chỉ số & xuất** và **Lý thuyết**.
8. Đổi hạng lọc hoặc hạng nén, bấm lại **Phân tích & xử lý** để so sánh.

Đây là cấu hình thử nghiệm, không bảo đảm tối ưu.

> **Quan trọng:** Giao diện giữ kết quả lần chạy gần nhất. Sau khi đổi dữ liệu hoặc tham số, phải bấm lại **Phân tích & xử lý** để cập nhật. Tải kết quả trước khi chạy cấu hình tiếp theo nếu cần lưu để so sánh.

## 3. Chọn dữ liệu đầu vào

### 3.1. Dữ liệu mẫu MIT-BIH

Chọn **MIT-BIH · PhysioNet**, sau đó chọn bản ghi `100`, `101` hoặc `103`.

| Thuộc tính | Giá trị |
|---|---|
| Kênh | Kênh 0 |
| Đoạn tải về | 20 giây đầu, 7200 mẫu |
| Tần số lấy mẫu | 360 Hz |
| Đơn vị biên độ | mV |
| Bộ nhớ đệm | Thư mục `data` trong dự án |

Lần đầu tải từng bản ghi cần Internet. Những lần sau có thể dùng bản ghi đã lưu trên đĩa.

Nguồn: https://physionet.org/content/mitdb/1.0.0/

### 3.2. CSV của người dùng

1. Chọn **CSV của bạn**.
2. Tải CSV tại **CSV có tiêu đề; chọn cột ECG**.
3. Nhập đúng **Tần số lấy mẫu (Hz)**.
4. Chọn **Cột tín hiệu** chứa biên độ ECG.

Yêu cầu:

- CSV có hàng tiêu đề, phân cách bằng dấu phẩy; nên lưu UTF-8.
- Dung lượng tối đa **5.000.000 byte**.
- Từ **4 đến 7200 mẫu**, mỗi dòng dữ liệu là một mẫu.
- Cột ECG chứa số hữu hạn; không có ô trống, văn bản, `NaN` hoặc vô cực.
- Tần số lấy mẫu nhập trong khoảng **1–10000 Hz**.

Ví dụ định dạng:

```csv
ecg
0.12
0.18
0.45
0.21
0.09
```

Ví dụ chỉ minh họa cấu trúc. Nên dùng đoạn ECG đủ dài để quan sát nhiều nhịp tim.

CSV có thể có nhiều cột. Ứng dụng không tự suy ra tần số lấy mẫu từ cột thời gian; phải nhập đúng tần số và chọn cột biên độ. Dữ liệu cần được lấy mẫu đều. Biên độ giữ nguyên đơn vị CSV, không tự chuyển sang mV.

### 3.3. Chọn đoạn xử lý

- **Độ dài đoạn (s):** tối thiểu tương ứng 4 mẫu, tối đa bằng thời lượng dữ liệu.
- **Bắt đầu tại (s):** vị trí bắt đầu trong dữ liệu đã tải; giới hạn tùy độ dài đoạn.

Thời gian được đổi sang chỉ số mẫu bằng cách lấy phần nguyên, nên số mẫu có thể chênh nhẹ so với tích thời lượng và tần số lấy mẫu.

## 4. Mô phỏng nhiễu

| Điều khiển | Ý nghĩa |
|---|---|
| **Thêm nhiễu Gaussian** | Thêm nhiễu nhân tạo vào ECG đã chọn |
| **SNR đầu vào (dB)** | Từ −5 đến 30 dB; càng thấp, nhiễu thêm càng mạnh |
| **Seed** | Từ 0 đến 100000, điều khiển chuỗi số ngẫu nhiên |

Giữ nguyên dữ liệu, đoạn chọn, SNR và seed để tái lập cùng đầu vào khi so sánh cấu hình.

- **Bật thêm nhiễu:** ECG trước khi thêm nhiễu được dùng làm tham chiếu tính sai số. Tham chiếu này không nhất thiết hoàn toàn sạch.
- **Tắt thêm nhiễu:** xử lý trực tiếp ECG đầu vào. Không có tham chiếu sạch để đánh giá khả năng lọc; bảng chỉ đánh giá mất mát nén so với tín hiệu sau lọc.

Không thể đặt SNR khi đoạn tín hiệu toàn số 0.

## 5. Thiết lập lọc và nén

### 5.1. Lọc nhiễu Hankel-SVD

Gọi `N` là số mẫu đoạn xử lý.

| Tham số | Phạm vi giao diện | Ý nghĩa |
|---|---|---|
| **Cửa sổ Hankel L** | 2 đến `min(256, N−1)` | Số hàng ma trận Hankel |
| **Năng lượng gợi ý** | 0.95, 0.98 hoặc 0.99 | Gợi ý hạng từ năng lượng tích lũy của bình phương giá trị kỳ dị |
| **Hạng lọc r** | 1 đến số giá trị kỳ dị | Số thành phần SVD giữ lại để khôi phục |

Quy trình: lập ma trận Hankel `L × (N−L+1)`, phân rã SVD, giữ `r` thành phần đầu, rồi trung bình các đường chéo phụ để khôi phục ECG.

Cách điều chỉnh:

- Bắt đầu với `L = 100` nếu số mẫu cho phép và tham khảo hạng gợi ý.
- Giảm `r` nếu còn nhiều nhiễu; kiểm tra đỉnh QRS có bị bẹt hoặc mất chi tiết không.
- Tăng `r` nếu tín hiệu bị làm trơn quá mạnh; đổi lại có thể giữ thêm nhiễu.
- Thử đổi `L` khi cần. Cửa sổ lớn có thể làm thời gian tính tăng.

Ngưỡng năng lượng cao thường gợi ý giữ nhiều thành phần hơn, **không bảo đảm lọc tốt nhất**. Giữ toàn bộ thành phần sẽ tái tạo gần như đầu vào, bao gồm nhiễu, trong giới hạn sai số số học.

### 5.2. Nén tín hiệu sau lọc

| Tham số | Phạm vi | Ý nghĩa |
|---|---|---|
| **Kích thước khối nén B** | 2 đến `min(512, N)` | Số mẫu mỗi khối không chồng lấp |
| **Hạng nén q** | 1 đến `min(B, ceil(N/B))` | Số thành phần SVD giữ lại trên ma trận khối |

Khối cuối thiếu mẫu được đệm số 0. Chiều dài gốc được lưu để bỏ phần đệm khi giải nén.

- `q` nhỏ thường giảm số phần tử lưu, nhưng có thể tăng sai số.
- `q` lớn thường giữ tín hiệu tốt hơn, nhưng tăng dung lượng.
- Đổi `B` và `q`, kiểm tra đồng thời biểu đồ, sai số và dung lượng thực tế.

**Phân biệt:** `r` dùng để lọc nhiễu; `q` dùng để nén tín hiệu đã lọc.

## 6. Đọc kết quả

### 6.1. Thông số tổng quan

| Thông số | Cách hiểu |
|---|---|
| **Số mẫu** | Số mẫu đoạn đã xử lý |
| **Hạng lọc / nén** | Cặp `r / q` của lần chạy gần nhất |
| **Tỉ lệ dung lượng CR** | Dung lượng tệp gốc đối chiếu chia dung lượng tệp nhân tử |
| **Khôi phục + nén** | Thời gian khôi phục và nén; không gồm SVD Hankel |

- **CR > 1:** tệp nhân tử nhỏ hơn tệp gốc đối chiếu.
- **CR = 1:** không giảm dung lượng.
- **CR < 1:** tệp nhân tử lớn hơn tệp gốc đối chiếu.

CR dùng kích thước NPZ thực tế, cùng `float64`, có tính metadata và không nén ZIP. Không phải tỉ lệ so với CSV đầu vào.

### 6.2. Tab Tín hiệu

Gồm:

1. **Lọc nhiễu Hankel-SVD:** so sánh **Tham chiếu**, **Đầu vào**, **Sau lọc**.
2. **Kiểm tra mất mát khi nén:** so sánh **Sau lọc** và **Sau giải nén**.
3. **Cửa sổ 1 giây:** dùng **Phóng to từ giây** để xem chi tiết tham chiếu và tín hiệu sau lọc. Gần cuối đoạn, cửa sổ có thể ngắn hơn 1 giây.

Thời gian kết quả bắt đầu từ 0 của đoạn đã chọn. Biểu đồ phóng to dùng thời gian tương đối trong cửa sổ, không phải vị trí tuyệt đối trong bản ghi gốc.

Chú ý nhiễu nền, độ cao và độ sắc đỉnh QRS, hình dạng sóng. Tín hiệu mượt hơn chưa chắc giữ thông tin sinh lý tốt hơn.

### 6.3. Tab Phổ SVD

- **Phổ giá trị kỳ dị:** độ lớn từng giá trị kỳ dị của ma trận Hankel đầu vào; đường dọc đánh dấu hạng lọc đã dùng.
- **Năng lượng tích lũy:** tỉ phần năng lượng giữ lại khi tăng số thành phần.

Có thể tham khảo vùng phổ giảm mạnh để chọn hạng. Không mặc định mọi thành phần nhỏ đều là nhiễu.

### 6.4. Tab Chỉ số & xuất

| Chỉ số | Ý nghĩa | Xu hướng mong muốn với cùng tham chiếu |
|---|---|---|
| **RMSE** | Căn sai số bình phương trung bình, cùng đơn vị biên độ | Nhỏ hơn |
| **SNR (dB)** | Tỉ số năng lượng tham chiếu trên năng lượng sai số | Lớn hơn |
| **PRD (%)** | Sai số tương đối theo phần trăm, không trừ trung bình | Nhỏ hơn |
| **ΔSNR lọc** | SNR sau lọc trừ SNR đầu vào | Dương nghĩa là cải thiện theo chỉ số này |

Khi bật thêm nhiễu, bảng có:

- **Đầu vào:** ECG đã thêm nhiễu so với tham chiếu.
- **Sau lọc:** ECG sau lọc so với tham chiếu.
- **Toàn pipeline:** ECG sau giải nén so với tham chiếu.
- **Nén so với sau lọc:** ECG sau giải nén so với ECG sau lọc; tách riêng mất mát do nén.

Khi tắt thêm nhiễu, chỉ có hàng đánh giá nén so với sau lọc. Không dùng hàng này để kết luận chất lượng loại nhiễu thật.

`inf` có thể xuất hiện khi sai số bằng 0 và tham chiếu có năng lượng khác 0. `NaN` có thể xuất hiện khi năng lượng tham chiếu bằng 0.

Phần JSON ghi cấu hình lần chạy: tần số lấy mẫu, cửa sổ, các hạng, kích thước khối, chế độ nhiễu, SNR, seed và thời gian xử lý.

### 6.5. Tab Lý thuyết

Trình bày công thức Hankel-SVD, xấp xỉ hạng thấp, sai số Frobenius và nguyên tắc nén. Dùng đối chiếu cơ sở toán học, không thay thế đánh giá tín hiệu thực tế.

## 7. Tải và giải nén kết quả

### 7.1. Các tệp xuất

Tại tab **Chỉ số & xuất**:

| Nút tải | Tên tệp | Nội dung |
|---|---|---|
| **Tải ECG kết quả CSV** | `ecg_result.csv` | Cột `time_s`, `input`, `filtered`, `restored` |
| **Tải file SVD** | `ecg_svd.npz` | Nhân tử `u`, `s`, `vt`, chiều dài gốc `n`, tần số lấy mẫu `fs` |
| **Tải file gốc đối chiếu** | `ecg_original.npz` | Tín hiệu **sau lọc trước nén** và tần số lấy mẫu |
| **Tải bảng chỉ số** | `metrics.csv` | Bảng chỉ số lần chạy gần nhất |

**Lưu ý:** “File gốc đối chiếu” không phải ECG đầu vào trước lọc. CSV kết quả không có cột tham chiếu riêng; khi bật nhiễu, `input` là tín hiệu đã thêm nhiễu. `time_s` bắt đầu từ 0 của đoạn xử lý.

### 7.2. Giải nén tệp SVD đã lưu

1. Mở vùng **Giải nén file SVD đã lưu** cuối giao diện.
2. Tải lên `ecg_svd.npz` do ứng dụng xuất.
3. Xem biểu đồ **ECG từ file nhân tử**.
4. Bấm **Tải CSV giải nén** để nhận `decoded.csv`.

CSV giải nén chỉ có cột `ecg`, không có cột thời gian. Tần số lấy mẫu trong NPZ được dùng để vẽ biểu đồ; nếu nhập CSV này lại vào hệ thống, phải nhập đúng tần số ban đầu.

Không dùng `ecg_original.npz` tại vùng giải nén vì không chứa bộ nhân tử yêu cầu. Tệp nhân tử tải lên bị giới hạn 10.000.000 byte và được kiểm tra cấu trúc trước khi đọc.

Giải nén khôi phục xấp xỉ đã lưu, không lấy lại chi tiết đã bị loại khi lọc hoặc nén hạng thấp.

## 8. Xử lý lỗi thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| Không nhận lệnh `python` | Cài Python, kiểm tra PATH và mở lại PowerShell |
| Thiếu thư viện hoặc Streamlit | Chạy lại lệnh cài thư viện bằng Python trong `.venv` |
| Không tìm thấy CSS hoặc mã ứng dụng | Khởi động từ thư mục gốc dự án |
| Không tải được MIT-BIH | Kiểm tra Internet; dùng bản ghi đã có trong cache hoặc CSV cục bộ |
| CSV vượt giới hạn | Cắt còn tối đa 7200 mẫu, dung lượng không quá 5.000.000 byte |
| Báo ECG phải có 4–7200 mẫu số hữu hạn | Kiểm tra số dòng, cột chọn, ô trống, văn bản, `NaN`, vô cực |
| Không thể đặt SNR cho tín hiệu toàn số 0 | Chọn đoạn khác hoặc tắt thêm nhiễu |
| Kết quả không đổi sau chỉnh tham số | Bấm lại **Phân tích & xử lý** |
| Tín hiệu quá mượt hoặc mất đỉnh | Tăng `r`; nếu sai lệch xuất hiện sau giải nén, tăng `q` |
| ΔSNR âm | Cấu hình làm tăng sai số so với tham chiếu; thử lại `r` và `L` |
| Tệp nhân tử lớn hơn tệp gốc | Giảm `q` hoặc đổi `B`, kiểm tra lại sai số và CR |
| Không giải nén được NPZ | Dùng đúng tệp SVD ứng dụng xuất, không dùng tệp gốc đối chiếu hoặc tệp bị sửa/hỏng |
| Xử lý chậm | Giảm độ dài đoạn hoặc cửa sổ `L` |

## 9. Giới hạn sử dụng

- SVD hạng thấp không bảo đảm loại mọi nhiễu, đặc biệt nhiễu có cấu trúc giống tín hiệu.
- Tối ưu sai số ma trận theo chuẩn Frobenius không đồng nghĩa tối ưu sai số ECG sau khôi phục.
- Hạng quá nhỏ có thể làm mất chi tiết QRS/ST.
- ECG tham chiếu có thể đã có nhiễu; kết quả thử nghiệm nhiễu nhân tạo không chứng minh hiệu quả lâm sàng.
- Khi so sánh cấu hình, giữ nguyên đoạn tham chiếu và đầu vào nhiễu.
- Hệ thống không phát hiện bệnh, phân loại loạn nhịp hoặc tạo cảnh báo lâm sàng.
- Khi dùng MIT-BIH trong báo cáo, tuân thủ giấy phép và trích dẫn nguồn PhysioNet theo tài liệu dự án.
