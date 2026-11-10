# CardioSVD — Smart Healthcare Monitoring

Ứng dụng Streamlit phục vụ đồ án Đại số tuyến tính. Không dùng cho chẩn đoán.

## Chạy trên Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m streamlit run app.py
```

Mở http://localhost:8501. Không cần kích hoạt virtualenv.

## Kiểm tra

```powershell
.\.venv\Scripts\python test_ecg.py
```

## Dữ liệu

App đọc kênh 0 của 20 giây đầu bản ghi MIT-BIH 100/101/103, 360 Hz, mV.
Lần đầu cần Internet; dữ liệu được lưu trong data để dùng offline.
Nguồn: https://physionet.org/content/mitdb/1.0.0/
Tuân thủ giấy phép Open Data Commons Attribution License v1.0 trên trang nguồn.
Trích dẫn: Moody GB, Mark RG. The impact of the MIT-BIH Arrhythmia Database.
IEEE Eng in Med and Biol 20(3):45-50, 2001. DOI: 10.1109/51.932724.
PhysioNet: Goldberger et al., Circulation 101(23):e215-e220, 2000.
DOI: 10.1161/01.CIR.101.23.e215.

CSV: UTF-8, phân cách dấu phẩy, hàng đầu là tên cột, tối đa 7200 mẫu.
Chọn cột số ECG, nhập đúng tần số lấy mẫu. Biên độ giữ nguyên đơn vị CSV.
Không tải dữ liệu có thông tin nhận dạng bệnh nhân.

## Demo

1. Chọn bản ghi 100, đoạn 10 giây, SNR 10 dB, seed 42.
2. Chọn L=100 và hạng lọc; bấm Phân tích & xử lý.
3. So phổ kỳ dị, hình dạng QRS và các chỉ số.
4. Đổi hạng nén q; so dung lượng file thật. CR>1 mới giảm dung lượng.
5. Tải file SVD, mở vùng giải nén và đọc lại file.

## Phương pháp và giới hạn

Hankel H[i,j]=x[i+j]; SVD dạng gọn; cắt hạng r; trung bình đường chéo phụ.
Nén riêng trên ma trận khối không chồng lấp, hạng q, lưu nhân tử float64 và metadata.
File NPZ không nén ZIP. So byte file nhân tử với ECG sau lọc cùng float64.
RMSE, SNR, PRD không trừ trung bình. Có tham chiếu khi thêm nhiễu nhân tạo;
ECG gốc không được coi là hoàn toàn sạch. Không thêm nhiễu thì không báo chất lượng lọc.
Ngưỡng năng lượng chỉ gợi ý r, không bảo đảm chất lượng. Nhiễu có cấu trúc có thể
không bị loại; r quá nhỏ làm mất chi tiết sinh lý. Không phát hiện bệnh hoặc cảnh báo lâm sàng.
Giới hạn UI Hankel 256, tối đa 7200 mẫu để kiểm soát tài nguyên.
Thời gian hiển thị chỉ gồm khôi phục và nén; không gồm SVD Hankel có cache.

## Tệp

- app.py: giao diện, tải dữ liệu, biểu đồ và xuất kết quả.
- ecg.py: toán và định dạng lưu nhân tử.
- test_ecg.py: kiểm tra bằng assert.
- index.css: giao diện.
