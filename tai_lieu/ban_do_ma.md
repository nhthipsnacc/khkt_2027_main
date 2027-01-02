# Bản đồ mã nguồn

[50 câu hỏi và trả lời ngắn](hoi_dap.md)

Khi xem một hàm, xác định đầu vào, thao tác làm thay đổi dữ liệu và đầu ra. Bắt đầu từ một ca mẫu rồi tìm các tên sau.

| Bước | Điểm mở trong mã |
|---|---|
| 1 | [`create_app`](../app.py#L98) · app.py |
| 2 | [`api_demo_run`](../dieu_huong/diagnosis.py#L550) · dieu_huong/diagnosis.py |
| 3 | [`_execute_visit_analysis`](../dieu_huong/diagnosis.py#L72) · dieu_huong/diagnosis.py |
| 4 | [`analyze_single_image`](../xu_ly/pipeline.py#L66) · xu_ly/pipeline.py |
| 5 | [`preprocess_medical_image`](../xu_ly/preprocess.py#L319) · xu_ly/preprocess.py |
| 6 | [`run_inference`](../xu_ly/inference.py#L242) · xu_ly/inference.py |
| 7 | [`fuse_detections`](../xu_ly/ensemble.py#L187) · xu_ly/ensemble.py |
| 8 | [`segment_and_measure`](../xu_ly/anatomy.py#L305) · xu_ly/anatomy.py |
| 9 | [`api_job_status`](../dieu_huong/diagnosis.py#L474) · dieu_huong/diagnosis.py |
| 10 | [`api_result_details`](../dieu_huong/diagnosis.py#L629) · dieu_huong/diagnosis.py |
| 11 | [`generate_on_demand_xai`](../xu_ly/pipeline.py#L285) · xu_ly/pipeline.py |
| 12 | [`api_result_feedback`](../dieu_huong/diagnosis.py#L765) · dieu_huong/diagnosis.py |

## Quy ước khi đổi thư mục

- `noi_bo` giữ khóa và cơ sở dữ liệu cục bộ. `luu_tru` chứa tệp theo lượt khám. Cả hai không đưa lên Git.
- Trong cơ sở dữ liệu, tiền tố uploads, results và xai vẫn trỏ tới các thư mục vật lý tai_len, ket_qua và giai_thich. Khóa lưu trước khi đổi tên vẫn dùng được khi tệp còn tồn tại.
- Flask giữ endpoint static cho URL tài nguyên. Mã JavaScript ở tai_nguyen/tuong_tac, kiểu trang ở tai_nguyen/kieu_dang. Bootstrap, jQuery, Select2, Cropper và Font Awesome là thư viện bên ngoài. Chỉ sửa đường dẫn phông chữ cần thiết trong bản nén.
- Ảnh tập xác thực nằm ở du_lieu/tap_xac_thuc/hinh_anh, nhãn ở nhan và nhan_gop_iou50. Bộ nhớ đệm ở du_lieu/danh_gia/bo_nho_dem. Tệp nguồn tải từ xa vẫn dùng tên do bên phát hành đặt.
- Các đoạn chú thích giải thích từng khối xử lý. Chúng không xác nhận độ chính xác y khoa. Các tệp báo cáo cũ là dữ liệu lịch sử, có thể chứa tên đường dẫn tại thời điểm chạy.

## Khởi động và cấu hình

| Tệp | Điểm cần giải thích |
|---|---|
| [app.py](../app.py) | Lắp ứng dụng Flask, nạp cấu hình, giới hạn quyền truy cập và đăng ký các nhóm URL. |
| [config.yaml](../config.yaml) | Kích thước ảnh, mã lớp, ngưỡng và tùy chọn chạy. |
| [convert.py](../convert.py) | Tách hai cột địa danh từ bảng Excel để giao diện có thể tra cứu bằng CSV. |
| [models.py](../models.py) | Ánh xạ bản ghi sang đối tượng Python và nâng cấp cấu trúc cơ sở dữ liệu đã có. |
| [pytest.ini](../pytest.ini) | Chọn nơi tìm hàm kiểm thử. |
| [requirements.txt](../requirements.txt) | Danh sách thư viện phụ thuộc. |
| [run_app.bat](../run_app.bat) | Mở ứng dụng thông thường bằng Python trong môi trường dự án. |
| [run_demo_hoi_truong.bat](../run_demo_hoi_truong.bat) | Bật cờ hội trường trong phiên hiện tại rồi chạy ứng dụng. |

## Xử lý ảnh và suy luận

| Tệp | Điểm cần giải thích |
|---|---|
| [xu_ly/__init__.py](../xu_ly/__init__.py) | Đánh dấu thư mục là một gói Python để các thành phần khác có thể nhập mã. |
| [xu_ly/anatomy.py](../xu_ly/anatomy.py) | Từ mặt nạ phổi và tim của PSPNet, ước lượng tỉ số tim/ngực và mô tả vị trí khung. |
| [xu_ly/clinical.py](../xu_ly/clinical.py) | Kết hợp gợi ý từ ảnh với triệu chứng qua quy tắc định sẵn, không huấn luyện mô hình ở đây. |
| [xu_ly/config_loader.py](../xu_ly/config_loader.py) | Đọc cấu hình chung và danh mục trọng số từ hai tệp YAML. |
| [xu_ly/demo_cases.py](../xu_ly/demo_cases.py) | Đọc danh mục mẫu cục bộ, loại mục thiếu ảnh rồi tra cứu theo mã ca. |
| [xu_ly/dicom_security.py](../xu_ly/dicom_security.py) | Kiểm tra dữ liệu tải lên, xử lý thẻ DICOM và dựng lại ảnh theo cửa sổ hiển thị. |
| [xu_ly/ensemble.py](../xu_ly/ensemble.py) | Hợp nhất các khung cùng lớp sau khi đưa chúng về cùng hệ tọa độ. |
| [xu_ly/inference.py](../xu_ly/inference.py) | Quản lý bộ nhớ mô hình và hàng đợi xử lý ảnh. Phần ghép khung nằm ở ensemble.py. |
| [xu_ly/pipeline.py](../xu_ly/pipeline.py) | Điều phối một lượt đọc ảnh, phát hiện và kết xuất. Tự tạo bản đồ giải thích sau khi lưu dự đoán. |
| [xu_ly/preprocess.py](../xu_ly/preprocess.py) | Chuẩn hóa ảnh và lưu phép biến đổi để vẽ kết quả đúng vị trí trên ảnh gốc. |
| [xu_ly/xai.py](../xu_ly/xai.py) | Tạo và đánh giá bản đồ giải thích. Phân biệt bản đồ có dùng khung với bản đồ từ gradient. |

## Yêu cầu từ giao diện

| Tệp | Điểm cần giải thích |
|---|---|
| [dieu_huong/__init__.py](../dieu_huong/__init__.py) | Đánh dấu thư mục là một gói Python để các thành phần khác có thể nhập mã. |
| [dieu_huong/analytics.py](../dieu_huong/analytics.py) | Đọc báo cáo đã lưu và xuất dữ liệu phản hồi cho bước rà soát nhãn. |
| [dieu_huong/auth.py](../dieu_huong/auth.py) | Điều khiển đăng nhập, phiên demo, đăng ký và đặt lại mật khẩu. |
| [dieu_huong/diagnosis.py](../dieu_huong/diagnosis.py) | Nhận ảnh hoặc mã ca, giao việc cho hàng đợi và trả kết quả theo quyền của tài khoản. |
| [dieu_huong/helpers.py](../dieu_huong/helpers.py) | Các hàm dùng chung cho biểu mẫu, địa chỉ, email và đường dẫn ảnh. |
| [dieu_huong/patients.py](../dieu_huong/patients.py) | Tra cứu theo tài khoản, mở lịch sử và dựng phiếu in cho lần khám được chọn. |
| [dieu_huong/settings.py](../dieu_huong/settings.py) | Kiểm tra thay đổi hồ sơ, ngưỡng hiển thị và mật khẩu trước khi lưu. |

## Mẫu trang HTML

| Tệp | Điểm cần giải thích |
|---|---|
| [giao_dien/_medical_viewer_modal.html](../giao_dien/_medical_viewer_modal.html) | Bố trí vùng vẽ, điều khiển lớp ảnh và ô phản hồi cho trình xem. |
| [giao_dien/analytics.html](../giao_dien/analytics.html) | Đọc báo cáo đã lưu và xuất dữ liệu phản hồi cho bước rà soát nhãn. |
| [giao_dien/base.html](../giao_dien/base.html) | Khung trang dùng chung, gồm tài nguyên cục bộ, điều hướng và nơi chèn nội dung. |
| [giao_dien/dashboard.html](../giao_dien/dashboard.html) | Chọn ca hoặc ảnh, theo dõi tác vụ nền và mở kết quả. |
| [giao_dien/forgot_password.html](../giao_dien/forgot_password.html) | Nhận thông tin yêu cầu khôi phục tài khoản. |
| [giao_dien/login.html](../giao_dien/login.html) | Đăng nhập hoặc mở phiên hội trường, tùy cấu hình máy chủ. |
| [giao_dien/patient_detail.html](../giao_dien/patient_detail.html) | Điều hướng từ hồ sơ đến các lần khám, dựa trên dữ liệu máy chủ cho phép xem. |
| [giao_dien/patients_list.html](../giao_dien/patients_list.html) | Điều hướng từ hồ sơ đến các lần khám, dựa trên dữ liệu máy chủ cho phép xem. |
| [giao_dien/print_record.html](../giao_dien/print_record.html) | Bố trí phiếu A4 và ẩn các trường nhận diện ở nhánh ca mẫu. |
| [giao_dien/register.html](../giao_dien/register.html) | Thu thập thông tin đăng ký và kiểm tra biểu mẫu trước khi gửi. |
| [giao_dien/reset_new_password.html](../giao_dien/reset_new_password.html) | Đặt mật khẩu mới sau bước xác minh mã. |
| [giao_dien/settings.html](../giao_dien/settings.html) | Kiểm tra thay đổi hồ sơ, ngưỡng hiển thị và mật khẩu trước khi lưu. |
| [giao_dien/verify_email.html](../giao_dien/verify_email.html) | Nhập mã xác minh. Máy chủ quyết định mã có còn hiệu lực hay không. |
| [giao_dien/verify_reset_otp.html](../giao_dien/verify_reset_otp.html) | Nhập mã xác minh. Máy chủ quyết định mã có còn hiệu lực hay không. |

## Mã chạy trên trình duyệt

| Tệp | Điểm cần giải thích |
|---|---|
| [tai_nguyen/kieu_dang/nunito.css](../tai_nguyen/kieu_dang/nunito.css) | Nạp phông chữ tiếng Việt cục bộ để trình duyệt không cần tải từ Internet. |
| [tai_nguyen/tuong_tac/medical_viewer.js](../tai_nguyen/tuong_tac/medical_viewer.js) | Đồng bộ ảnh nền, khung, bản đồ nhiệt và thao tác chuột trong trình xem. |

## Danh mục trọng số

| Tệp | Điểm cần giải thích |
|---|---|
| [mo_hinh/registry.yaml](../mo_hinh/registry.yaml) | Đường dẫn trọng số và hệ số dùng khi hợp nhất. |

## Huấn luyện và đánh giá

| Tệp | Điểm cần giải thích |
|---|---|
| [cong_cu/benchmark_hardware.py](../cong_cu/benchmark_hardware.py) | Đo riêng từng cấu hình phần cứng. Chỉ so các lần có cùng phạm vi đo. |
| [cong_cu/create_demo_dicom.py](../cong_cu/create_demo_dicom.py) | Đóng gói ảnh PNG thành DICOM mô phỏng để thử thao tác đổi cửa sổ hiển thị. |
| [cong_cu/download_val_subset.py](../cong_cu/download_val_subset.py) | Tải một tập con và chuẩn bị ví dụ minh họa, không đại diện cho toàn bộ tập kiểm tra. |
| [cong_cu/evaluate.py](../cong_cu/evaluate.py) | Tính chỉ số theo khung và theo ảnh, hiệu chỉnh và xuất báo cáo. |
| [cong_cu/evaluate_anatomy.py](../cong_cu/evaluate_anatomy.py) | So mặt nạ với nhãn giải phẫu và khảo sát liên hệ của CTR với nhãn bóng tim to. |
| [cong_cu/evaluate_external.py](../cong_cu/evaluate_external.py) | Đánh giá theo nguồn dữ liệu ngoài, kiểm tra dữ liệu có sẵn trước khi tính chỉ số. |
| [cong_cu/evaluate_xai.py](../cong_cu/evaluate_xai.py) | Tổng hợp các phép đo vị trí, đáp ứng khi che ảnh và độ nhạy với trọng số. |
| [cong_cu/prefetch_assets.py](../cong_cu/prefetch_assets.py) | Kiểm tra sự hiện diện và kích thước trọng số. Chỉ chạy suy luận mới kiểm tra được khả năng nạp. |
| [cong_cu/prepare_splits.py](../cong_cu/prepare_splits.py) | Gộp các nhãn cùng lớp và phân nhóm dữ liệu trước khi chia tập. |
| [cong_cu/train_clean.py](../cong_cu/train_clean.py) | Chuẩn bị tham số huấn luyện mới. Không dùng tệp này để suy ra lịch sử huấn luyện của trọng số cũ. |

## Kiểm thử phần mềm

| Tệp | Điểm cần giải thích |
|---|---|
| [kiem_thu/test_anatomy_and_xai.py](../kiem_thu/test_anatomy_and_xai.py) | Kiểm thử: Hình học mặt nạ, định dạng DICOM và bản đồ nhiệt. |
| [kiem_thu/test_clinical.py](../kiem_thu/test_clinical.py) | Kiểm thử: Quy ước giải phẫu, quy tắc ưu tiên và so sánh lần khám. |
| [kiem_thu/test_demo_checks.py](../kiem_thu/test_demo_checks.py) | Kiểm thử: Đăng ký, quyền quản trị, phản hồi, ghép khung và con trỏ trọng số. |
| [kiem_thu/test_ensemble.py](../kiem_thu/test_ensemble.py) | Kiểm thử: Hiệu chỉnh điểm, đồng thuận và ghép dự đoán cùng lớp. |
| [kiem_thu/test_preprocess.py](../kiem_thu/test_preprocess.py) | Kiểm thử: Cường độ ảnh, phép đổi tọa độ và kiểm tra chất lượng. |
| [kiem_thu/test_routes.py](../kiem_thu/test_routes.py) | Kiểm thử: Các trang Flask, truy vấn kết quả và phiên demo. |
| [kiem_thu/test_security_and_migration.py](../kiem_thu/test_security_and_migration.py) | Kiểm thử: Cách ly dữ liệu giữa tài khoản và bảo toàn bản ghi khi nâng cấp. |
| [kiem_thu/test_splits_and_eval.py](../kiem_thu/test_splits_and_eval.py) | Kiểm thử: Chia dữ liệu theo nhóm và kiểm tra phép tính chỉ số. |
| [kiem_thu/test_xai.py](../kiem_thu/test_xai.py) | Kiểm thử: Khả năng sinh và đo bản đồ nhiệt trên mạng nhỏ dùng để kiểm tra. |

## Đối chiếu số liệu

| Tệp | Điểm cần giải thích |
|---|---|
| [tai_lieu/kiem_chung_2027_01_01/check.py](../tai_lieu/kiem_chung_2027_01_01/check.py) | Kiểm tra số học trên các bảng đã xuất, không chạy lại mô hình. |
