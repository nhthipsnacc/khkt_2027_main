# Tổng hợp dấu vết nghiên cứu trong kho

Tài liệu này liệt kê minh chứng có thể mở từ bản công khai. Nhật ký gốc có ngày thực hiện, phân công và xác nhận cần được đối chiếu với hồ sơ của nhóm.

| Hạng mục | Minh chứng có trong kho |
| --- | --- |
| Nguyên mẫu phân tích X-quang ngực | [Mã xử lý](../core/) và [cấu hình](../config.yaml) |
| Ba mô hình phát hiện | [Danh mục mô hình](../model/registry.yaml) và các trọng số trong `model/` |
| Nguồn dữ liệu | [Bảng liên kết đến bộ dữ liệu và báo cáo tương ứng](../README.md#nguồn-dữ-liệu-và-minh-chứng-trong-kho) |
| Chuẩn bị dữ liệu và đánh giá | [Script chia tập](../scripts/prepare_splits.py), [script đánh giá](../scripts/evaluate.py) và [báo cáo tổng hợp](../data/evaluation/) |
| Đo CTR và giải thích kết quả | [Báo cáo giải phẫu](../data/evaluation/anatomy_report.json) và [báo cáo XAI](../data/evaluation/xai_report.json) |
| Demo và kiểm thử | [Danh mục ca mẫu](../data/demo_cases/manifest.json) và [mã kiểm thử](../tests/) |

Kho chưa kèm cache dự đoán theo từng ảnh, tập dữ liệu đánh giá đầy đủ, hoặc bản ghi kiểm thử trình duyệt để đối chiếu độc lập.
