# BÁO CÁO TÓM TẮT DỰ ÁN DỰ THI KHKT (≤ 300 CHỮ)

*(Lĩnh vực **#8 Công nghệ thông tin**, **Dự án Kỹ thuật**)*

---

<!-- BEGIN_SUMMARY_300W -->
Tại tuyến y tế cơ sở, sàng lọc X-quang ngực thường thiếu bác sĩ chuyên khoa và máy chủ GPU mạnh; các hệ thống AI đa mô hình thường đắt đỏ, phụ thuộc mạng và tiềm ẩn nguy cơ lộ dữ liệu bệnh nhân (PHI).

Dự án Kỹ thuật **AI Medical v2.0** thiết kế, chế tạo nguyên mẫu phần mềm hỗ trợ sàng lọc và giải thích X-quang ngực có chế độ demo cục bộ trên laptop GPU 4GB VRAM (`RTX A1000`). Hệ thống giải quyết bốn bài toán: (1) hợp nhất lai Transformer (`RT-DETR-L`) và CNN (`YOLOv8m`, `YOLO11m`) ở `1024×1024` bằng Temperature Scaling liên tục và Per-Class WBF tách `calibrated_prob` khỏi điểm xếp hạng; (2) nạp tuần tự FP16 giữ đỉnh `reserved VRAM` ở `0.89 GB` (end-to-end `2.06 giây/ảnh`) và `1.99 GB` khi sinh XAI ba mô hình; (3) phân vùng tim–phổi `PSPNet` bảo toàn tỉ lệ đo chỉ số tim–ngực (CTR) kèm XAI HiResCAM theo từng tổn thương; (4) xử lý thẻ định danh DICOM, cửa sổ ảnh và kiểm tra quyền truy cập.

Theo báo cáo JSON, đánh giá trên `138` ảnh **MontgomerySet** đạt **AUROC `0.9487`** (Sensitivity `94.83%`, Specificity `88.75%`, Normal FPR `11.25%`) và **Lung Dice `0.8663`**; trên tập phát triển VinDr đã gộp nhãn 0 chồng lấn, đề xuất đạt **mAP@50 `62.61%`**, **F1 `57.61%`** ($p_{\text{Holm}}=0.0025$), CTR AUROC `0.8404`; XAI thuần đạt Pointing Game **`86.67%`** (`RT-DETR-L` `77.14%`) trên 105 ảnh bất thường. Hệ thống chỉ hỗ trợ sàng lọc sơ bộ, không thay thế bác sĩ; quy tắc phân tầng triệu chứng ở mức heuristic và chưa thử nghiệm lâm sàng trên người.
<!-- END_SUMMARY_300W -->
