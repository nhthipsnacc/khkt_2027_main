# Cách đọc số liệu bổ sung ngày 01/01/2027

Nguồn là kết quả do Gemini tạo trên một bản sao có thay đổi cục bộ từ commit `ccd4324`. Các tệp CSV ở đây trích số liệu tổng hợp đã đối chiếu với `benchmark_results.json`. Giá trị tỉ lệ trong CSV nằm trên thang 0 đến 1. [Dấu kiểm SHA-256 của các tệp đầu vào](sources.sha256) dùng để đối chiếu bản lưu cục bộ. Chúng không chứng minh kết quả thực nghiệm đúng.

## Đơn vị và cách đếm

- [Phát hiện](detection.csv) lấy từ `val_subset.held_out_test_97.<model>.fixed_matcher` và `val_subset_test.csv`. Bản thử chia 194 ảnh thành 97 ảnh hiệu chỉnh và 97 ảnh đánh giá, dùng tên ảnh làm mã nhóm. Chưa xác minh việc tách riêng từng bệnh nhân hay mức trùng với dữ liệu huấn luyện.
- Trong một ảnh, xét dự đoán theo điểm giảm dần. Ghép với khung tham chiếu chưa dùng, cùng lớp, IoU lớn nhất và ít nhất 0,50. TP là số cặp khớp, FP là số dự đoán không khớp, FN là số khung tham chiếu còn lại. F1 = 2TP / (2TP + FP + FN). Xem [mã ghép khung của kho chính](../../cong_cu/evaluate.py).
- Các mô hình đơn dùng điểm sau hiệu chỉnh và ngưỡng theo lớp. Ensemble dùng WBF theo lớp, hiệu chỉnh và lọc đồng thuận trong bản Fixed C2. H2 dùng ngưỡng riêng của nhánh đối chứng. Không quy toàn bộ khác biệt cho riêng thuật toán WBF. Không dùng cột `f1_buggy` để mô tả hành vi phiên bản cũ.
- [Tăng tương phản](clahe.csv) lấy hai dòng Ensemble Fixed C2 trong `robustness_ablation.csv`. Cả hai dùng Letterbox. Chỉ số `normal_fpr` tính theo ảnh bình thường có ít nhất một dự đoán. Montgomery gồm 80 ảnh bình thường và 58 ảnh có bất thường liên quan lao. Điểm xếp hạng ảnh là điểm cao nhất của các vùng dự đoán. Dùng FPR khi vận hành, không chọn lại ngưỡng trên đường ROC.
- [Phần cứng](gpu.csv) lấy từ `hardware_gpu.csv`, phần 1C của `run_full_model_benchmark.py`. FP16, ngưỡng đầu vào 0,01, hai lượt khởi động và tám lần đo từng ảnh. Mã lặp lại ảnh mẫu cho đủ tám lượt nếu thiếu tệp. Đo riêng lời gọi suy luận có đồng bộ CUDA. Ứng dụng dùng ngưỡng đầu vào 0,10. Số đo NVML là mức sử dụng trên thiết bị. Bỏ cột batch 4 vì mã nguồn chép lại giá trị của batch 1 cho Ensemble.

## Có thể kiểm tra lại đến đâu?

Chạy `python tai_lieu/kiem_chung_2027_01_01/check.py` từ thư mục dự án để kiểm tra phép tính từ bảng tổng hợp. Các biểu đồ dùng số liệu trong ba CSV. Kho không chứa toàn bộ dự đoán từng ảnh, danh sách chia tập, trọng số H2 hay bản thử nghiệm Fixed C2. Chưa thể tái tạo toàn bộ lần chạy từ các bảng này. Các số đo không thay thế hồ sơ đã nộp và không chứng minh hiệu quả lâm sàng.
