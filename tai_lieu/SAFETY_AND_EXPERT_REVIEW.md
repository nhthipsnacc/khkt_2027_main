# HỒ SƠ ĐÁNH GIÁ AN TOÀN, ĐẠO ĐỨC NGHIÊN CỨU & PHẢN BIỆN CHUYÊN GIA

*(Tài liệu tham chiếu **Điều 4 khoản 4**, **Điều 5 khoản 3b**, **Điều 12 khoản 3**, **Điều 17 khoản 1đ**, **Điều 18 khoản 3g** Thông tư **84/2026/TT-BGDĐT** và **Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15**)*

---

## 1. Phân loại Mức độ An toàn & Phạm vi Không Thử nghiệm Trên Người

### 1.1. Xác định phân loại theo Điều 4.4 Thông tư 84/2026/TT-BGDĐT
- **Phạm vi của nguyên mẫu:** Dự án là phần mềm kỹ thuật tin học hỗ trợ sàng lọc ảnh X-quang ngực chạy trên bộ dữ liệu nghiên cứu công khai đã ẩn danh. Dự án **không** sử dụng tác nhân sinh học, hóa chất, bức xạ, **không** can thiệp lâm sàng và **không** đưa ra quyết định điều trị trên bệnh nhân thật.
- **Không thực hiện khảo sát người tham gia (Không chạy SUS có người tham gia):** Nhằm tuân thủ chặt chẽ nguyên tắc an toàn nghiên cứu ở cấp trung học và tránh phát sinh thu thập dữ liệu cá nhân người tham gia theo Điều 4.4b, nhóm dự thi **KHÔNG tổ chức khảo sát System Usability Scale (SUS)** hay nghiên cứu đọc phim (Clinical Reader Study) trên bác sĩ/bệnh nhân thật.
- **Cơ chế đối chuẩn thay thế chuẩn mực khoa học:**
  1. **Đối chuẩn vàng chẩn đoán tổn thương:** Sử dụng dữ liệu công khai đã được hội đồng chuyên môn thẩm định (**VinDr-CXR PhysioNet** — chuẩn 5 bác sĩ Chẩn đoán hình ảnh độc lập; cùng bộ metadata đối chiếu **NIH ChestX-ray14**).
  2. **Đối chuẩn vàng phân vùng giải phẫu phổi:** Sử dụng bộ **Montgomery County CXR Set** (`138` ảnh PA công khai của Thư viện Y khoa Quốc gia Hoa Kỳ — NLM/NIH kèm mặt nạ phổi trái/phải vẽ tay bởi chuyên gia).
  3. Kho chưa kèm phiếu phản biện chuyên gia đã ký.

### 1.2. Công bố Minh bạch Các Giới hạn An toàn Y khoa & Kỹ thuật
Mọi màn hình chẩn đoán, báo cáo kết quả và phiếu in A4 đều hiển thị rõ khuyến cáo: *"Hệ thống chỉ hỗ trợ sàng lọc và trực quan hóa; không thay thế quyết định chẩn đoán của bác sĩ chuyên khoa."* Ngoài ra, dự án công bố trung thực các giới hạn kỹ thuật sau:
1. **Quy tắc phân tầng đa phương thức (`compute_multimodal_triage`):** Bảng trọng số cộng dồn giữa tổn thương hình ảnh, chỉ số tim–ngực (CTR), triệu chứng lâm sàng và tuổi bệnh nhân trong `xu_ly/clinical.py` là **quy tắc heuristic định sẵn** nhằm minh họa khả năng kết hợp thông tin đa phương thức của nguyên mẫu phần mềm, **chưa qua kiểm chứng lâm sàng thực tế trên hồ sơ bệnh án**.
2. **Trọng số mô hình phiên bản đầu (`best1..3.pt`):** Các checkpoint `mo_hinh/best1..3.pt` ban đầu được huấn luyện với `fliplr=0.5`. Để tránh đảo ngược giải phẫu tim/vòm hoành khi vận hành, hệ thống đã **khóa cứng `tta_hflip=false`** trong cấu hình suy luận (`config.yaml`, `xu_ly/inference.py`, `models.py`) và cung cấp sẵn mã nguồn tái huấn luyện sạch `cong_cu/train_clean.py` (`fliplr=0.0`, `flipud=0.0`, `copy_paste=0.0`, chia tách theo `PatientID`) phục vụ tái huấn luyện.
3. **Không có Clinical Reader Study:** Các kết quả định lượng trong hồ sơ phản ánh năng lực thuật toán trên dữ liệu chuẩn mở, chưa đánh giá tác động thực tế lên thời gian/độ chính xác chẩn đoán của bác sĩ tại bệnh viện.

---

## 2. Biện pháp Bảo vệ Dữ liệu Cá nhân & An toàn Thông tin Y tế (Luật 91/2025/QH15)

| Nguy cơ an toàn thông tin y tế | Giải pháp kỹ thuật đã triển khai trong nguyên mẫu | Kiểm chứng tự động |
|---|---|---|
| Định danh DICOM | Mã xóa các thẻ trong `PHI_TAG_KEYWORDS` và thẻ riêng khi lưu tệp. | Kiểm thử kiểm tra các thẻ này trên các mẫu cụ thể. Chưa xác minh chữ định danh ghi trên điểm ảnh. |
| Truy cập ảnh | Ảnh phân tích nằm trong `luu_tru/`. Route `/media/` kiểm tra đăng nhập và quyền sở hữu. | Các trường hợp được bao phủ có trong `kiem_thu/test_security_and_migration.py`. |
| CSRF | Ứng dụng bật `CSRFProtect`. | Bộ kiểm thử bao gồm trường hợp thiếu token CSRF. |
| Truy cập chéo và tệp tải lên | API kiểm tra quyền sở hữu với các tác vụ và kiểm tra định dạng tệp trước khi xử lý. | Kiểm thử bao phủ một số trường hợp truy cập chéo tài khoản và tệp lỗi. |
| Demo cục bộ | Chế độ đăng nhập nhanh tắt mặc định. Luồng demo dùng trọng số và tài nguyên giao diện cục bộ sau khi đã chuẩn bị. | Phạm vi này áp dụng cho demo, còn các luồng gửi email cần cấu hình dịch vụ riêng. |
