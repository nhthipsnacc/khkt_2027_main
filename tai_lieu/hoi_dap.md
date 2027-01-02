# Hỏi đáp nhanh về dự án X-quang ngực

Khi trả lời, nói kết luận trước, chỉ một bằng chứng rồi nêu giới hạn. Các kết quả ngày 01/01/2027 thuộc bản thử bổ sung. Không thay thế số liệu trong hồ sơ đã nộp.

## 1. Nói cho người mới nghe

**01. Dự án làm gì?**<br>
Hệ thống đánh dấu vùng nghi ngờ trên ảnh X-quang ngực, cho xem lại ảnh gốc và bản đồ giải thích để người đọc tự đối chiếu.<br>
[Đối chiếu tại xu_ly/pipeline.py · dòng 66](../xu_ly/pipeline.py#L66)

**02. Vì sao cần bản đồ giải thích?**<br>
Một nhãn chưa cho biết mô hình dựa vào đâu. Bản đồ giúp quan sát vùng ảnh ảnh hưởng tới dự đoán, nhưng vùng màu chưa chứng minh có bệnh.<br>
[Đối chiếu tại xu_ly/xai.py · dòng 629](../xu_ly/xai.py#L629)

**03. Có thể thay bác sĩ không?**<br>
Chưa. Đây là nguyên mẫu nghiên cứu có thể báo sai hoặc bỏ sót. Chưa có bằng chứng đánh giá lâm sàng để dùng thay bác sĩ.<br>
[Đối chiếu tại xu_ly/clinical.py · dòng 90](../xu_ly/clinical.py#L90)

**04. Vì sao có 14 nhãn mà chỉ nhận diện chín?**<br>
Mười bốn là danh mục bất thường của cuộc thi trên Kaggle. Ba tệp trọng số trong ứng dụng chỉ khai báo chín lớp đầu ra.<br>
[Đối chiếu tại config.yaml · dòng 37](../config.yaml#L37)

**05. Chín lớp cụ thể là gì?**<br>
Giãn cung động mạch chủ, bóng tim to, bệnh phổi mô kẽ, đám mờ phổi, nốt hoặc khối ở phổi, tràn dịch, dày và tràn khí màng phổi, cùng xơ phổi.<br>
[Đối chiếu tại config.yaml · dòng 37](../config.yaml#L37)

**06. Còn những dấu hiệu khác thì sao?**<br>
Xẹp phổi, vôi hóa, đông đặc, thâm nhiễm và tổn thương khác không có lớp riêng. Mô hình có thể bỏ sót hoặc gán nhầm. Không hiện khung không có nghĩa là khỏe mạnh.<br>
[Đối chiếu tại config.yaml · dòng 37](../config.yaml#L37)

**07. Vì sao chọn ba mô hình?**<br>
Các mô hình có kiểu sai khác nhau. Ghép dự đoán là một cách thử cân bằng giữa báo sai và bỏ sót. Hiệu quả cần đo trên cùng tập ảnh.<br>
[Đối chiếu tại xu_ly/ensemble.py · dòng 187](../xu_ly/ensemble.py#L187)

**08. Điểm đóng góp của dự án là gì?**<br>
Phần có thể chỉ ra trong mã là ghép khung theo lớp, liên kết ảnh với bản đồ giải thích và thao tác phản hồi. Các kiến trúc nền đã có sẵn.<br>
[Đối chiếu tại xu_ly/pipeline.py · dòng 66](../xu_ly/pipeline.py#L66)

**09. Có chạy khi mất mạng không?**<br>
Có thể chạy ca mẫu cục bộ sau khi cài thư viện và tải đủ trọng số. Việc gửi email hoặc tải dữ liệu mới vẫn cần kết nối tương ứng.<br>
[Đối chiếu tại cong_cu/prefetch_assets.py · dòng 80](../cong_cu/prefetch_assets.py#L80)

**10. Tại sao ca bình thường vẫn có khung?**<br>
Đó là một cảnh báo cần xem lại. Trong lần kiểm tra sau khi đổi thư mục, ca 06 có một khung dù nhãn mẫu là bình thường. Một ca không đủ để tính tỉ lệ báo giả.<br>
[Đối chiếu tại du_lieu/ca_mau/manifest.json · dòng 1](../du_lieu/ca_mau/manifest.json#L1)

## 2. Chỉ vào mã khi demo

**11. Bấm nút chạy ca thì điều gì xảy ra?**<br>
Giao diện gửi mã ca đến Flask. Máy chủ tìm ảnh trong danh mục, tạo lượt khám, đưa việc vào hàng đợi và trả mã để trình duyệt theo dõi. Sau khi lưu dự đoán, tác vụ tự tạo HiResCAM cho từng phim.<br>
[Đối chiếu tại dieu_huong/diagnosis.py · dòng 550](../dieu_huong/diagnosis.py#L550)

**12. Tệp nào quan trọng nhất để trình bày?**<br>
Mở xu_ly/pipeline.py, tìm analyze_single_image. Hàm này nối các bước chuẩn bị ảnh, phát hiện, ghép khung, đo giải phẫu và lưu kết quả.<br>
[Đối chiếu tại xu_ly/pipeline.py · dòng 66](../xu_ly/pipeline.py#L66)

**13. Chế độ nhanh khác chế độ kết hợp ở đâu?**<br>
Chế độ nhanh cũ dùng YOLOv8m. Cả ca mẫu và phim tải lên đều cho chọn từng mô hình hoặc kết hợp cả ba. Xem run_inference trong xu_ly/inference.py.<br>
[Đối chiếu tại xu_ly/inference.py · dòng 242](../xu_ly/inference.py#L242)

**14. DICOM khác PNG thế nào?**<br>
DICOM có thể lưu điểm ảnh kèm thông tin cách hiển thị và khoảng cách điểm ảnh. Ca 02 là DICOM mô phỏng từ PNG, không khôi phục được chi tiết gốc đã mất.<br>
[Đối chiếu tại cong_cu/create_demo_dicom.py · dòng 1](../cong_cu/create_demo_dicom.py#L1)

**15. Hai thanh chỉnh cửa sổ có tác dụng gì?**<br>
Tâm cửa sổ chọn vùng cường độ muốn xem. Độ rộng chọn khoảng giá trị hiển thị. Chỉnh cửa sổ không đồng nghĩa mô hình vừa phân tích lại.<br>
[Đối chiếu tại xu_ly/dicom_security.py · dòng 297](../xu_ly/dicom_security.py#L297)

**16. CTR là gì?**<br>
CTR là tỉ số bề ngang tim trên bề ngang lồng ngực ước lượng từ mặt nạ. Ca mẫu 02 cho 0,553, giao diện làm tròn thành 0,55. Kết quả phụ thuộc tư thế và phân vùng.<br>
[Đối chiếu tại xu_ly/anatomy.py · dòng 174](../xu_ly/anatomy.py#L174)

**17. Nếu không tính được CTR thì sao?**<br>
Nói rõ chưa có phép đo dùng được. Không đổi giá trị thiếu thành 0. Trong lần kiểm tra này ca 04 không trả CTR.<br>
[Đối chiếu tại xu_ly/anatomy.py · dòng 305](../xu_ly/anatomy.py#L305)

**18. Các số 3/3 và 79% nghĩa là gì?**<br>
3/3 là mức đồng thuận theo quy tắc đối chiếu khung. 79% là điểm hiển thị của khung, không phải xác suất người bệnh mắc bệnh.<br>
[Đối chiếu tại xu_ly/ensemble.py · dòng 187](../xu_ly/ensemble.py#L187)

**19. Cả ba cùng đồng ý có thể cùng sai không?**<br>
Có. Ca 02 có gợi ý giãn cung động mạch chủ ngoài nhãn bóng tim to của ca mẫu. Thiếu nhãn xác nhận chưa đủ kết luận gợi ý đó đúng hoặc sai.<br>
[Đối chiếu tại du_lieu/ca_mau/manifest.json · dòng 1](../du_lieu/ca_mau/manifest.json#L1)

**20. Bác sĩ sửa khung thì AI học ngay à?**<br>
Không. Phản hồi được lưu và có thể xuất để rà soát. Muốn thay đổi trọng số cần một bước huấn luyện và đánh giá riêng.<br>
[Đối chiếu tại dieu_huong/analytics.py · dòng 127](../dieu_huong/analytics.py#L127)

## 3. Thuật toán và hình ảnh

**21. CNN và Transformer khác nhau ở đâu?**<br>
CNN dùng bộ lọc tích chập để trích đặc trưng. Transformer dùng cơ chế chú ý để kết hợp thông tin giữa các vị trí. Không thể suy ra mô hình nào tốt hơn chỉ từ tên kiến trúc.<br>
[Đối chiếu tại mo_hinh/registry.yaml · dòng 1](../mo_hinh/registry.yaml#L1)

**22. CLAHE là gì?**<br>
CLAHE tăng tương phản theo từng vùng và giới hạn mức khuếch đại. Muốn biết có ích hay không, giữ nguyên mô hình và so trên cùng ảnh khi bật và tắt.<br>
[Đối chiếu tại xu_ly/preprocess.py · dòng 148](../xu_ly/preprocess.py#L148)

**23. Vì sao thêm viền khi đưa ảnh về 1024 × 1024?**<br>
Co đồng tỉ lệ rồi bù viền giúp tránh kéo méo hình. Khi vẽ lại, trừ phần đệm và chia cho hệ số co.<br>
[Đối chiếu tại xu_ly/preprocess.py · dòng 157](../xu_ly/preprocess.py#L157)

**24. IoU là gì?**<br>
Diện tích giao chia diện tích hợp của hai khung. Ví dụ giao 40 và hợp 80 thì IoU bằng 0,5.<br>
[Đối chiếu tại xu_ly/ensemble.py · dòng 87](../xu_ly/ensemble.py#L87)

**25. WBF là gì?**<br>
Weighted Boxes Fusion gộp các khung cùng lớp đủ chồng lấp bằng cách lấy trung bình tọa độ có trọng số. Một khung có trọng số lớn sẽ kéo kết quả về phía nó nhiều hơn.<br>
[Đối chiếu tại xu_ly/ensemble.py · dòng 102](../xu_ly/ensemble.py#L102)

**26. WBF khác NMS ở đâu?**<br>
NMS thường giữ khung điểm cao và loại khung trùng. WBF dùng thông tin của nhiều khung để tính khung mới. Muốn nói cách nào tốt hơn cần đối chứng.<br>
[Đối chiếu tại xu_ly/ensemble.py · dòng 187](../xu_ly/ensemble.py#L187)

**27. Vì sao có nhiều ngưỡng IoU?**<br>
0,45 là ngưỡng ghép trong cấu hình. Mã hiện dùng 0,28 để truy vết đồng thuận. 0,50 trong bảng đối chứng dùng để chấm khung với nhãn tham chiếu. Ba bước có mục đích khác nhau.<br>
[Đối chiếu tại xu_ly/ensemble.py · dòng 187](../xu_ly/ensemble.py#L187)

**28. Temperature Scaling làm gì?**<br>
Nó điều chỉnh độ lớn của điểm bằng một tham số nhiệt độ, không dời tọa độ khung. Hiệu chỉnh tốt hay chưa phải đo trên dữ liệu khác tập chọn nhiệt độ.<br>
[Đối chiếu tại xu_ly/ensemble.py · dòng 67](../xu_ly/ensemble.py#L67)

**29. HiResCAM hoạt động thế nào?**<br>
Chọn điểm mục tiêu, tính gradient theo đặc trưng, nhân gradient với đặc trưng theo vị trí rồi tổng hợp thành bản đồ. Không có bước cập nhật trọng số để học ở đây.<br>
[Đối chiếu tại xu_ly/xai.py · dòng 486](../xu_ly/xai.py#L486)

**30. Có phải bản đồ càng đỏ thì bệnh càng nặng?**<br>
Không. Màu thể hiện giá trị tương đối của bản đồ. Bản hiển thị có thể dùng thêm thông tin khung, nên cần tách khỏi phép đo chỉ dựa trên tín hiệu mô hình.<br>
[Đối chiếu tại xu_ly/xai.py · dòng 296](../xu_ly/xai.py#L296)

**31. PSPNet có phải mô hình phát hiện thứ tư?**<br>
PSPNet làm phân vùng giải phẫu. Ba mô hình còn lại tạo khung bất thường. Đây là hai nhiệm vụ khác nhau.<br>
[Đối chiếu tại xu_ly/anatomy.py · dòng 305](../xu_ly/anatomy.py#L305)

**32. Tại sao cần hàng đợi GPU?**<br>
Nó xếp lượt xử lý để tránh nhiều tác vụ lớn tranh bộ nhớ cùng lúc. Giao diện có thể hỏi tiến độ bằng mã tác vụ trong khi chờ.<br>
[Đối chiếu tại xu_ly/inference.py · dòng 408](../xu_ly/inference.py#L408)

## 4. Kiểm thử và đọc số

**33. Precision và recall khác nhau thế nào?**<br>
Precision hỏi trong các khung AI báo, bao nhiêu khung đúng. Recall hỏi trong các vùng tham chiếu, AI tìm được bao nhiêu.<br>
[Đối chiếu tại cong_cu/evaluate.py · dòng 317](../cong_cu/evaluate.py#L317)

**34. F1 tính như thế nào?**<br>
F1 = 2TP / (2TP + FP + FN). TP là khung đúng, FP là khung báo sai, FN là khung bỏ sót. F1 cân bằng precision và recall.<br>
[Đối chiếu tại tai_lieu/kiem_chung_2027_01_01/check.py · dòng 1](../tai_lieu/kiem_chung_2027_01_01/check.py#L1)

**35. Cho một ví dụ tính được tại chỗ?**<br>
Bản thử Fixed C2 có 232 khung đúng, 114 sai, 180 bỏ sót. Precision = 232/346, recall = 232/412 và F1 = 464/758, xấp xỉ 61,21%.<br>
[Đối chiếu tại tai_lieu/kiem_chung_2027_01_01/detection.csv · dòng 1](../tai_lieu/kiem_chung_2027_01_01/detection.csv#L1)

**36. Giảm 213 khung sai thì số ảnh bị báo nhầm có giảm không?**<br>
Chưa chắc. So với RT-DETR-L, Fixed C2 giảm từ 327 còn 114 khung sai nhưng bỏ sót thêm 16 khung. Số ảnh bình thường có cảnh báo tăng từ 10 lên 11 trong 19 ảnh.<br>
[Đối chiếu tại tai_lieu/kiem_chung_2027_01_01/detection.csv · dòng 1](../tai_lieu/kiem_chung_2027_01_01/detection.csv#L1)

**37. Vì sao mAP cao mà F1 thấp hơn?**<br>
mAP tổng hợp chất lượng xếp hạng qua nhiều ngưỡng theo lớp. F1 ở đây tính tại cấu hình vận hành cụ thể. Thay ngưỡng có thể làm thay đổi F1.<br>
[Đối chiếu tại cong_cu/evaluate.py · dòng 80](../cong_cu/evaluate.py#L80)

**38. CLAHE cải thiện bao nhiêu?**<br>
Trên 97 ảnh nội bộ của bản thử, F1 tăng từ 54,26% lên 61,21%, tức 6,95 điểm phần trăm. Chưa thể suy rộng mức tăng sang nguồn ảnh khác.<br>
[Đối chiếu tại tai_lieu/kiem_chung_2027_01_01/clahe.csv · dòng 1](../tai_lieu/kiem_chung_2027_01_01/clahe.csv#L1)

**39. AUROC 0,9485 có phải chẩn đoán đúng 94,85%?**<br>
Không. Đây là chỉ số xếp hạng hai nhóm ảnh trên Montgomery, gồm 80 ảnh bình thường và 58 ảnh có bất thường liên quan lao. Nó không đo độ chính xác của chín lớp.<br>
[Đối chiếu tại tai_lieu/kiem_chung_2027_01_01/clahe.csv · dòng 1](../tai_lieu/kiem_chung_2027_01_01/clahe.csv#L1)

**40. Có chắc dữ liệu không trùng huấn luyện?**<br>
Chưa đủ bằng chứng. Bản thử chia nhóm theo tên ảnh. Để kiểm tra theo bệnh nhân cần mã nhóm đáng tin cậy và danh sách dữ liệu huấn luyện.<br>
[Đối chiếu tại cong_cu/prepare_splits.py · dòng 270](../cong_cu/prepare_splits.py#L270)

**41. Vì sao chưa đổi sang H2-DETR-X?**<br>
H2 best.pth với CLAHE có mAP@50 cao hơn trong phép thử. Cùng 232 khung đúng, H2 có 160 khung sai, Fixed C2 có 114. Chưa đủ để thay bộ phát hiện mặc định.<br>
[Đối chiếu tại tai_lieu/kiem_chung_2027_01_01/detection.csv · dòng 1](../tai_lieu/kiem_chung_2027_01_01/detection.csv#L1)

**42. Vì sao giữ ba mô hình trên GPU?**<br>
Để giảm chuyển trọng số qua lại. Bản đo FP16 trên RTX A1000 giảm từ 228,5 còn 121,8 ms mỗi ảnh, đổi lại VRAM đỉnh tăng 132 MB. Đây chỉ là bước suy luận.<br>
[Đối chiếu tại tai_lieu/kiem_chung_2027_01_01/gpu.csv · dòng 1](../tai_lieu/kiem_chung_2027_01_01/gpu.csv#L1)

**43. Đổi cách chấm khung có làm AI giỏi hơn?**<br>
Không. Bản sửa tìm khung đúng lớp trước khi chọn IoU lớn nhất. Nó sửa phép đo trong trường hợp chồng lấp, không làm mô hình học thêm.<br>
[Đối chiếu tại cong_cu/evaluate.py · dòng 317](../cong_cu/evaluate.py#L317)

**44. Sáu ca demo có đủ chứng minh độ chính xác không?**<br>
Không. Chúng kiểm tra luồng hoạt động. Cần tập đánh giá có nhãn và tiêu chí định trước. Sáu ca mẫu cũng khác với số bài kiểm thử phần mềm.<br>
[Đối chiếu tại kiem_thu/test_routes.py · dòng 112](../kiem_thu/test_routes.py#L112)

## 5. Dữ liệu, đóng góp và giới hạn

**45. Ảnh được bảo vệ thế nào?**<br>
Ảnh kết quả nằm ngoài thư mục tài nguyên công khai. Máy chủ kiểm tra tài khoản và quyền sở hữu trước khi trả tệp. Đây chưa phải đánh giá an toàn toàn hệ thống.<br>
[Đối chiếu tại app.py · dòng 181](../app.py#L181)

**46. Xóa thẻ DICOM đã đủ ẩn danh chưa?**<br>
Chưa. Chữ có thể nằm ngay trên điểm ảnh. Phải kiểm tra hình hiển thị, thông tin kèm theo và bản in trước khi trình bày.<br>
[Đối chiếu tại xu_ly/dicom_security.py · dòng 243](../xu_ly/dicom_security.py#L243)

**47. Nếu dự án có dùng AI hỗ trợ lập trình thì trả lời thế nào?**<br>
Nêu đúng phần việc. Gemini tạo bản thử và báo cáo bổ sung. Codex hỗ trợ rà soát, sửa mã, kiểm tra, chú thích và soạn tài liệu. Phần nhóm tự làm cần đối chiếu nhật ký thực tế.<br>
[Đối chiếu tại tai_lieu/AI_DECLARATION.md · dòng 1](../tai_lieu/AI_DECLARATION.md#L1)

**48. Nếu dữ liệu chưa đủ để trả lời thì sao?**<br>
“Hiện chúng em chưa có phép đo cho nhận định đó. Để kiểm tra, cần giữ nguyên các yếu tố khác, thay đúng yếu tố đang hỏi và đánh giá trên cùng dữ liệu.”<br>
[Đối chiếu tại tai_lieu/kiem_chung_2027_01_01/README.md · dòng 1](../tai_lieu/kiem_chung_2027_01_01/README.md#L1)

**49. Hướng thử tiếp theo là gì?**<br>
So hai phiên bản chỉ khác cách ghép khung. Giữ nguyên ảnh, trọng số, ngưỡng và cách chấm. Báo cả số khung sai lẫn số bỏ sót.<br>
[Đối chiếu tại xu_ly/ensemble.py · dòng 187](../xu_ly/ensemble.py#L187)

**50. Kết quả nào thuộc phiên bản đang chạy?**<br>
Ứng dụng dùng cách ghép hiện tại trong xu_ly/ensemble.py. Các số gắn Fixed C2 chỉ thuộc bản thử riêng. Không dùng chúng làm điểm mặc định của bản demo.<br>
[Đối chiếu tại tai_lieu/kiem_chung_2027_01_01/README.md · dòng 1](../tai_lieu/kiem_chung_2027_01_01/README.md#L1)
