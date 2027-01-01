# Tổng hợp dấu vết nghiên cứu trong kho

Tài liệu này liệt kê minh chứng có thể mở từ bản công khai. Nhật ký gốc có ngày thực hiện, phân công và xác nhận cần được đối chiếu với hồ sơ của nhóm.

| Hạng mục | Minh chứng có trong kho |
| --- | --- |
| Nguyên mẫu phân tích X-quang ngực | [Mã xử lý](../xu_ly/) và [cấu hình](../config.yaml) |
| Ba mô hình phát hiện | [Danh mục mô hình](../mo_hinh/registry.yaml) và các trọng số trong `mo_hinh/` |
| Nguồn dữ liệu | [Bảng liên kết đến bộ dữ liệu và báo cáo tương ứng](../README.md#nguồn-dữ-liệu-và-minh-chứng-trong-kho) |
| Chuẩn bị dữ liệu và đánh giá | [Script chia tập](../cong_cu/prepare_splits.py), [script đánh giá](../cong_cu/evaluate.py) và [báo cáo tổng hợp](../du_lieu/danh_gia/) |
| Đo CTR và giải thích kết quả | [Báo cáo giải phẫu](../du_lieu/danh_gia/anatomy_report.json) và [báo cáo XAI](../du_lieu/danh_gia/xai_report.json) |
| Demo và kiểm thử | [Danh mục ca mẫu](../du_lieu/ca_mau/manifest.json) và [mã kiểm thử](../kiem_thu/) |

Kho chưa kèm cache dự đoán theo từng ảnh, tập dữ liệu đánh giá đầy đủ, hoặc bản ghi kiểm thử trình duyệt để đối chiếu độc lập.
