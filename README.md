# Hệ thống AI đa mô hình tích hợp bản đồ giải thích hỗ trợ chẩn đoán X-quang ngực

AI Medical là nguyên mẫu hỗ trợ đọc ảnh X-quang ngực. Hệ thống hiển thị vùng nghi ngờ, mức đồng thuận của các mô hình và bản đồ giải thích. Người xem có thể đối chiếu với ảnh gốc, xem ước lượng tỉ số tim/ngực (CTR) và ghi nhận phản hồi.

> Dùng cho nghiên cứu và trình diễn. Điểm trên khung không phải xác suất mắc bệnh. Phân tầng ưu tiên dựa trên quy tắc định sẵn. Chưa có bằng chứng ở đây để dùng hệ thống thay cho kết luận của bác sĩ.

[Tra cứu chức năng theo tệp](tai_lieu/ban_do_ma.md) · [Hỏi đáp từ cơ bản đến chuyên môn](tai_lieu/hoi_dap.md)

## Đổi mô hình khi chạy thử

Ở **Phân tích phim** hoặc **Tải phim lên**, chọn **Mô hình phân tích** trước khi gửi ảnh. Có thể mở **Bảng mô hình và kết quả kiểm thử** rồi bấm **Chọn**. Lựa chọn được nhớ trong tab và áp dụng cho toàn bộ phim của lượt mới. Kết quả cũ giữ cấu hình đã lưu.

| Cấu hình | Trọng số | Mã gửi qua mode_select |
|---|---|---|
| Kết hợp 3 mô hình | Cả ba tệp bên dưới | deep_ensemble |
| RT-DETR-L | best1.pt | rtdetr_l |
| YOLOv8m | best2.pt | yolov8m |
| YOLO11m | best3.pt | yolo11m |

Chỉ cấu hình đã nạp đủ trọng số mới chọn được. PSPNet phục vụ đo giải phẫu riêng. Fixed C2 và H2-DETR-X chỉ xuất hiện trong bảng tham khảo. Để đối chiếu hai lượt, chọn cùng ca mẫu và xem tên mô hình trên từng kết quả. Một ca không đủ để kết luận mô hình nào tốt hơn.

## Kiểm thử bổ sung ngày 01/01/2027

Các số dưới đây đến từ **bản thử nghiệm riêng** phát triển từ `ccd4324`. Bản này dùng thuật toán ghép khung Fixed C2 và ngưỡng riêng. Kho chính giữ thuật toán ghép cũ. Không dùng bảng này để công bố hiệu năng mặc định của ứng dụng hoặc thay thế kết quả đã nộp.

### Phối hợp ba mô hình được gì và mất gì?

Trên 97 ảnh nội bộ có 412 khung tham chiếu, mỗi dự đoán chỉ được tính đúng khi cùng lớp, IoU ≥ 0,50 và khung tham chiếu chưa được ghép. Mỗi cấu hình dùng quy tắc lọc riêng.

| Cấu hình | Khung đúng | Báo sai | Bỏ sót | Precision | Recall | F1 | mAP@50 |
|---|---:|---:|---:|---:|---:|---:|---:|
| RT-DETR-L | 248 | 327 | 164 | 43,13% | 60,19% | 50,25% | 50,19% |
| YOLOv8m | 169 | 94 | 243 | 64,26% | 41,02% | 50,07% | 52,08% |
| YOLO11m | 149 | 78 | 263 | 65,64% | 36,17% | 46,64% | 49,92% |
| **Ensemble Fixed C2** | **232** | **114** | **180** | **67,05%** | **56,31%** | **61,21%** | **62,65%** |
| H2-DETR-X 1024, CLAHE + Letterbox | 232 | 160 | 180 | 59,18% | 56,31% | 57,71% | 66,36% |

![F1 của năm cấu hình trên cùng 97 ảnh](tai_lieu/kiem_chung_2027_01_01/detection.png)

So với RT-DETR-L, Ensemble có **ít hơn 213 khung báo sai nhưng bỏ sót thêm 16 khung**. Số ảnh bình thường có cảnh báo lại tăng từ 10/19 lên 11/19. Một ảnh có thể chứa nhiều khung sai. H2-DETR-X là đối chứng ngoài ứng dụng, có mAP@50 cao hơn nhưng nhiều hơn 46 khung sai ở cùng mức recall quan sát được. [Bảng số đếm và chỉ số](tai_lieu/kiem_chung_2027_01_01/detection.csv)

### Tác động của tăng tương phản cục bộ

![So sánh F1 khi tắt và bật CLAHE](tai_lieu/kiem_chung_2027_01_01/clahe.png)

Khi giữ cùng cách đổi kích thước và cùng Ensemble Fixed C2, bật CLAHE làm F1 trên tập nội bộ tăng **6,95 điểm phần trăm**. Trên Montgomery, AUROC cấp ảnh tăng từ 0,9159 lên 0,9485 nhưng số ảnh bình thường có cảnh báo tăng từ 10/80 lên 11/80. AUROC đo khả năng phân biệt hai nhóm ảnh qua nhiều ngưỡng, không đo độ chính xác của chín lớp. [Dữ liệu đối chứng](tai_lieu/kiem_chung_2027_01_01/clahe.csv)

### Thời gian suy luận trên RTX A1000 Laptop 4 GB

![Độ trễ suy luận khi thay đổi cách lưu mô hình](tai_lieu/kiem_chung_2027_01_01/gpu.png)

Giữ ba mô hình trên GPU giảm thời gian trung bình từ **228,5 xuống 121,8 ms/ảnh** (giảm 46,7%). VRAM đỉnh theo NVML tăng từ 1.366,6 lên 1.498,6 MB. Mỗi chế độ chạy hai lượt khởi động và tám lượt đo trên ảnh đã tiền xử lý. [Số liệu tổng hợp theo chế độ, batch size 1](tai_lieu/kiem_chung_2027_01_01/gpu.csv)

Trong `config.yaml`, đặt `hardware.vram_strategy` thành `gpu_resident_fp16` nếu máy có CUDA và đủ VRAM, bật `use_fp16` rồi khởi động lại. Mặc định `sequential_swap` chuyển từng mô hình về CPU sau khi chạy. Để tránh hiểu nhầm, thời gian trên chỉ tính bước suy luận của ba bộ phát hiện.

[Phương pháp, giới hạn và cách kiểm tra lại số liệu](tai_lieu/kiem_chung_2027_01_01/README.md)

## Phạm vi phát hiện và nguồn dữ liệu

[VinBigData Chest X-ray Abnormalities Detection trên Kaggle](https://www.kaggle.com/competitions/vinbigdata-chest-xray-abnormalities-detection/data) có 14 nhãn bất thường trên X-quang ngực. Ba trọng số phát hiện trong kho (`best1.pt`, `best2.pt`, `best3.pt`) đều khai báo **chín lớp đầu ra**. Bảng dưới đây dùng mã nhãn gốc của Kaggle.

| Mã Kaggle | Nhãn gốc | Nghĩa tiếng Việt | Có trong đầu ra hiện tại |
| --- | --- | --- | --- |
| 0 | Aortic enlargement | Giãn cung động mạch chủ | Có |
| 1 | Atelectasis | Xẹp phổi | — |
| 2 | Calcification | Vôi hóa | — |
| 3 | Cardiomegaly | Bóng tim to | Có |
| 4 | Consolidation | Đông đặc phổi | — |
| 5 | ILD | Bệnh phổi mô kẽ | Có |
| 6 | Infiltration | Thâm nhiễm phổi | — |
| 7 | Lung Opacity | Đám mờ phổi | Có |
| 8 | Nodule/Mass | Nốt hoặc khối ở phổi | Có |
| 9 | Other lesion | Tổn thương khác | — |
| 10 | Pleural effusion | Tràn dịch màng phổi | Có |
| 11 | Pleural thickening | Dày màng phổi | Có |
| 12 | Pneumothorax | Tràn khí màng phổi | Có |
| 13 | Pulmonary fibrosis | Xơ phổi | Có |

Dấu **—** nghĩa là phiên bản hiện tại không có lớp đầu ra tương ứng. Các nhãn trong bảng mô tả bất thường trên ảnh, trong đó một số nhãn là dấu hiệu hình ảnh có thể gặp ở nhiều bệnh.

> Chỉ đánh giá đầu ra của bộ phát hiện trong phạm vi chín lớp được hỗ trợ. Với bất thường ngoài phạm vi, mô hình có thể bỏ sót hoặc gán nhầm sang một lớp đã học. Độ chính xác ngoài phạm vi chưa được xác minh. Kết quả không có phát hiện không loại trừ bệnh. Nguyên mẫu xử lý ảnh X-quang ngực để hỗ trợ sàng lọc.

[Cấu hình chín lớp của ứng dụng](config.yaml)

### Nguồn dữ liệu và minh chứng trong kho

| Bộ dữ liệu | Vai trò trong dự án | Nguồn và minh chứng |
| --- | --- | --- |
| VinBigData Chest X-ray Abnormalities Detection | Nguồn gốc của danh mục 14 nhãn ở trên. Báo cáo nội bộ dùng 194 ảnh từ tập phát triển VinDr sau khi loại các ca demo theo báo cáo. | [Dữ liệu và nhãn trên Kaggle](https://www.kaggle.com/competitions/vinbigdata-chest-xray-abnormalities-detection/data) · [Báo cáo tập phát triển](du_lieu/danh_gia/evaluation_report.json) · [Danh mục ca mẫu](du_lieu/ca_mau/manifest.json) |
| VinDr-CXR v1.0.0 | Bản phát hành có 15.000 ảnh huấn luyện và 3.000 ảnh test. Kho có script chuẩn bị tập test, chưa kèm báo cáo đánh giá đầy đủ trên 3.000 ảnh. Tệp gốc cần quyền truy cập và thỏa thuận sử dụng dữ liệu của PhysioNet. | [Bộ dữ liệu trên PhysioNet](https://physionet.org/content/vindr-cxr/1.0.0/) · [Bài báo mô tả dữ liệu](https://www.nature.com/articles/s41597-022-01498-w) · [Script chuẩn bị](cong_cu/prepare_splits.py) |
| Montgomery County CXR Set | Báo cáo đánh giá ngoài dùng 138 ảnh PA cho sàng lọc cấp ảnh và đối chiếu phân vùng với mặt nạ phổi. | [Ảnh và mặt nạ phổi từ NLM](https://www.lhncbc.nlm.nih.gov/CHRB/CHRB-resources.html) · [Báo cáo đánh giá ngoài](du_lieu/danh_gia/external_validation_report.json) · [Báo cáo phân vùng](du_lieu/danh_gia/anatomy_report.json) |
| NIH ChestX-ray14 | Báo cáo ghi nhận metadata `BBox_List_2017.csv` và trạng thái thiếu ảnh. Chưa có kết quả đánh giá định vị trên bộ này. | [Kho dữ liệu NIH Clinical Center](https://nihcc.app.box.com/v/ChestXray-NIHCC) · [Báo cáo ghi trạng thái](du_lieu/danh_gia/external_validation_report.json) |

Liên kết nguồn xác nhận nguồn phát hành và mô tả bộ dữ liệu. Để kiểm tra lại mỗi phép đo cần danh sách ảnh, nhãn và đầu ra dự đoán tương ứng.

## 1. Cách hoạt động

1. **Đọc ảnh.** Hệ thống nhận PNG, JPEG hoặc DICOM, kiểm tra chất lượng đầu vào, tăng tương phản cục bộ và đổi kích thước giữ tỉ lệ.
2. **Định vị.** Chế độ nhanh dùng YOLOv8m. Chế độ kết hợp chạy RT-DETR-L, YOLOv8m và YOLO11m. Thuật toán Weighted Boxes Fusion (WBF) ghép các khung chồng lấp cùng lớp theo trọng số.
3. **Giải thích.** Người xem có thể so sánh các bản đồ nhiệt và khung dự đoán. PSPNet phân vùng cấu trúc giải phẫu để ước lượng CTR. Bản đồ nhiệt không chứng minh vị trí bệnh.
4. **Xử lý DICOM, kiểm soát truy cập và demo cục bộ**
   - [Mã xử lý DICOM](xu_ly/dicom_security.py) xóa các thẻ định danh trong danh sách cấu hình và thẻ riêng khi lưu tệp. Phần này không xác minh chữ định danh đã ghi trên điểm ảnh.
   - **DICOM Window Center / Window Width (WW/WL) 12/16-bit thực** qua `/api/result/<id>/dicom_window` trên Medical Viewer HTML5 Canvas (kèm preset Mặc định / Phổi / Trung thất và tách biệt rõ chế độ 8-bit Display Filter cho PNG/JPG).
   - Ảnh tải lên được lưu trong `luu_tru/`. Route đọc ảnh kiểm tra phiên đăng nhập và quyền truy cập. Ứng dụng có kiểm tra định dạng tệp và bảo vệ CSRF.

---

## 2. Kiến trúc hệ thống

```text
KHKT_2027-main/
├── app.py                        # Entry point Flask (CSRFProtect, DB migration, tắt reloader chống trùng VRAM)
├── config.yaml                   # Cấu hình trung tâm: offline_demo_auth=false, 4GB VRAM, ngưỡng CTR PA/AP, 9 lớp bệnh
├── models.py                     # SQLAlchemy ORM: User, UserSettings, Patient (UniqueConstraint doctor+id), Visit, DiagnosisResult, Finding, DoctorFeedback
├── xu_ly/
│   ├── dicom_security.py         # Xóa PHI/Private Tags DICOM, xác thực upload magic bytes, DICOM 12/16-bit WW/WL VOI LUT
│   ├── preprocess.py             # Đọc DICOM/PNG/JPG, VOI LUT + MONOCHROME1, CLAHE, un-letterbox, Input QC
│   ├── inference.py              # Engine RTX A1000 4GB (FP16, sequential_swap hoặc gpu_resident_fp16)
│   ├── ensemble.py               # Temperature Scaling liên tục + Per-Class WBF (tách ranking_score & calibrated_prob) + Uncertainty
│   ├── anatomy.py                # TorchXRayVision PSPNet (512 square letterbox + unpad) + Robust p95 CTR + Định vị Trái/Phải
│   ├── xai.py                    # Per-Instance Detection HiResCAM/Grad-CAM (RT-DETR-L, YOLOv8m, YOLO11m) + Faithfulness & Sanity Check
│   ├── clinical.py               # Multimodal Triage (heuristic), Giải thích tiếng Việt, Longitudinal Comparison chuẩn hóa
│   ├── pipeline.py               # Phân tích và tự tạo XAI + Active Learning ZIP (ảnh non-CLAHE)
│   └── demo_cases.py             # 6 ca Demo Hội trường 1-Click Offline (gồm sample_cardiomegaly_PA.dcm đã xử lý thẻ định danh)
├── dieu_huong/                       # auth.py, diagnosis.py, patients.py, settings.py, analytics.py, helpers.py
├── cong_cu/                      # prepare_splits.py, train_clean.py, evaluate.py, evaluate_xai.py, evaluate_anatomy.py, evaluate_external.py, benchmark_hardware.py, prefetch_assets.py
├── luu_tru/                      # Thư mục lưu trữ riêng tư ngoài tai_nguyen/ (tai_len/, ket_qua/, giai_thich/) — chỉ truy cập qua /media/
├── kiem_thu/                        # Bộ kiểm thử tự động pytest (bao phủ dữ liệu, ensemble, XAI, giải phẫu, bảo mật & migration)
├── tai_lieu/                         # Tài liệu dự án và các bảng kiểm thử
├── du_lieu/danh_gia/              # 5 báo cáo JSON tổng hợp
├── mo_hinh/                        # best1.pt (RT-DETR-L), best2.pt (YOLOv8m), best3.pt (YOLO11m), pspnet_chestxray_best_model_4.pth, registry.yaml
├── tai_nguyen/tuong_tac/medical_viewer.js   # Trình xem phim X-quang HTML5 Canvas Offline (DICOM 12/16-bit WW/WL + Per-Model XAI Switcher)
└── giao_dien/                    # Giao diện HTML
```

---

## 3. Hướng dẫn cài đặt, khởi chạy & chế độ Demo Hội trường

Khi chạy cục bộ, ứng dụng tạo khóa ký phiên riêng trong `noi_bo/` nếu chưa đặt biến môi trường `SECRET_KEY`. Dùng khóa riêng cho mỗi môi trường và giữ khóa ngoài Git. Chế độ vào nhanh hội trường chỉ nhận yêu cầu từ máy cục bộ.

**Nếu nâng cấp từ bản cũ trên máy khác**, dừng máy chủ và sao lưu tệp riêng trước. Git chỉ đổi tên các tệp được theo dõi. Đổi `instance` thành `noi_bo` để tiếp tục dùng đúng cơ sở dữ liệu và khóa phiên. Đổi `storage` thành `luu_tru` cùng các thư mục con `uploads` → `tai_len`, `results` → `ket_qua`, `xai` → `giai_thich`. Chuyển các biểu trưng cũ từ `static/logos` sang `tai_nguyen/bieu_trung`. Không ghi đè thư mục đã có dữ liệu. Các URL /static và /media vẫn giữ nguyên tiền tố.

### 3.1. Khởi chạy tiêu chuẩn (Mặc định: `offline_demo_auth: false`)
Trong `config.yaml`, tùy chọn `app.offline_demo_auth` mặc định là **`false`** nhằm tắt đăng nhập không mật khẩu (`/demo_login`) trong vận hành thường nhật:
```powershell
.\.venv\Scripts\python.exe app.py
```
Truy cập tại: `http://127.0.0.1:5001`

### 3.2. Khởi chạy chế độ Demo Hội trường Offline (Không cần sửa `config.yaml`)
Khi trình diễn trực tiếp trước Hội đồng Giám khảo tại hội trường không có Internet, bật tạm thời biến môi trường `OFFLINE_DEMO_AUTH=1` cho phiên chạy hiện tại:
```powershell
$env:OFFLINE_DEMO_AUTH='1'; .\.venv\Scripts\python.exe app.py
```

### 3.3. Cài đặt mới từ đầu & tải sẵn tài sản Offline
```powershell
git lfs pull
python -m venv .venv
.\.venv\Scripts\pip.exe install torch torchvision --index-url https://download.pytorch.org/whl/cu126
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\python.exe cong_cu/prefetch_assets.py
```

Lệnh kiểm tra tài nguyên phát hiện tệp thiếu, tệp quá nhỏ và tệp con trỏ Git LFS. Cần chạy thử trên máy demo để biết mô hình có nạp được hay không.

### 3.4. Kiểm tra phần mềm và các lệnh đánh giá của kho chính

Các lệnh đánh giá cần ảnh và nhãn tương ứng. Chúng không tái tạo bản thử nghiệm Fixed C2. Bản cập nhật bỏ đường dẫn đăng nhập bằng token, kiểm tra quyền ở trang quản trị, kiểm tra dữ liệu phản hồi và dùng tuổi trong kịch bản tạo ca mẫu.
```powershell
# 1. Kiểm tra nhanh các thay đổi cho demo
$env:SKIP_MODEL_LOAD='1'; .\.venv\Scripts\python.exe -m pytest -q kiem_thu/test_demo_checks.py kiem_thu/test_security_and_migration.py::test_auth_token_revoked_on_logout_and_idor_blocked

# 2. Chuẩn bị tập ảnh (gộp GT đa bác sĩ 0-overlap, cô lập ca Demo, hỗ trợ PhysioNet Test 3.000 ảnh)
.\.venv\Scripts\python.exe cong_cu/prepare_splits.py merge-yolo

# 3. Đánh giá Ablation 6 bước, OOS Calibration & Kiểm định thống kê (DeLong / Bootstrap / McNemar + Holm)
.\.venv\Scripts\python.exe cong_cu/evaluate.py

# 4. Đánh giá giải phẫu PSPNet (MontgomerySet 138 ảnh + VinDr CTR consistency)
.\.venv\Scripts\python.exe cong_cu/evaluate_anatomy.py

# 5. Đánh giá ngoài nguồn (MontgomerySet, 138 ảnh)
.\.venv\Scripts\python.exe cong_cu/evaluate_external.py

# 6. Đánh giá định lượng XAI (105 ảnh bất thường, Faithfulness & Weight-Randomization Sanity Check)
.\.venv\Scripts\python.exe cong_cu/evaluate_xai.py

# 7. Benchmark phần cứng thực tế trên RTX A1000 4GB (12 mẫu đa dạng, Allocated/Reserved/NVML & E2E)
.\.venv\Scripts\python.exe cong_cu/benchmark_hardware.py
```

---

## 4. Các báo cáo trước đợt cập nhật

Những tệp dưới đây lưu kết quả của các lần chạy trước. Mã đánh giá hiện chọn khung đúng lớp trước khi tối đa hóa IoU. Khi nhiều khung khác lớp chồng lấp, kết quả có thể thay đổi. Chưa chạy lại toàn bộ đánh giá sau khi sửa. Không so sánh trực tiếp các lần chạy khác ngưỡng, khác cách ghép hoặc khác phạm vi đo.

| Báo cáo | Cần đọc cùng kết quả |
|---|---|
| [Phát hiện và hiệu chỉnh](du_lieu/danh_gia/evaluation_report.json) | Phân biệt tập hiệu chỉnh và tập đánh giá, điểm xếp hạng và xác suất sau hiệu chỉnh. |
| [Đánh giá ngoài nguồn](du_lieu/danh_gia/external_validation_report.json) | Phân biệt ảnh có bất thường liên quan lao với ảnh bình thường trên Montgomery. |
| [Phân vùng](du_lieu/danh_gia/anatomy_report.json) | Mặt nạ phổi không phải nhãn xác nhận chẩn đoán tim to. |
| [Bản đồ giải thích](du_lieu/danh_gia/xai_report.json) | Phân biệt vùng tham chiếu cùng lớp với hợp tất cả vùng. Bản đồ hiển thị có thể dùng thêm thông tin từ khung. |
| [Phần cứng](du_lieu/danh_gia/hardware_benchmark.json) | Tách thời gian suy luận khỏi thời gian toàn quy trình. |

## 5. Bản trình bày cho giám khảo

Dùng ca mẫu và tài khoản hội trường trên máy cục bộ. Phiếu in ca mẫu hiển thị mã ca thay cho thông tin định danh và bỏ thông tin phòng khám, logo và tên người ký.

Poster và tài liệu trình bày chỉ dùng nội dung kỹ thuật, dữ liệu mẫu và kết quả thực nghiệm. Bỏ tên người thực hiện, trường, đơn vị, chữ ký, dấu hiệu nhận diện, ảnh có mặt người và liên kết hoặc mã QR dẫn ra ngoài. Khi cần cho giám khảo xem mã nguồn hoặc tài liệu Markdown, mở bản sao cục bộ để tránh hiện tên tài khoản, URL và lịch sử commit của GitHub.

- [Tóm tắt dự án](tai_lieu/SUMMARY_300W.md)
- [Nhật ký nghiên cứu](tai_lieu/RESEARCH_LOG.md)
- [Khai báo sử dụng AI](tai_lieu/AI_DECLARATION.md)

## 6. Kịch bản Demo KHKT tại hội trường (3–5 phút, trên máy cục bộ)

1. **Khởi chạy offline với cờ hội trường:** Cắm sạc laptop (`RTX A1000`), chạy `$env:OFFLINE_DEMO_AUTH='1'; .\.venv\Scripts\python.exe app.py` và mở `http://127.0.0.1:5001`.
2. Chọn **Vào bản demo** rồi chọn **Kết hợp 3 mô hình** và **Ca 02 · DICOM** trong thư viện. Đây là mẫu mô phỏng từ PNG. Sau khi lưu dự đoán, ứng dụng tự tạo HiResCAM cho từng phim. Trang kết quả đặt ảnh gốc, bản đồ nhiệt và ảnh chồng màu cạnh nhau. Kéo thanh **Độ phủ** để đối chiếu. Thời gian chờ gồm cả bước tạo bản đồ, có thể dài hơn thời gian suy luận riêng.
   - Chọn **Xem chi tiết** để điều chỉnh cửa sổ DICOM và xem đường đo CTR. Nếu chưa có bản đồ riêng, chọn **Tạo bản đồ nhiệt** trong trình xem để thử lại.
   - Chọn **Phân tích mới** để đổi ca hoặc **Tải phim lên** trong thư viện để phân tích tệp khác.
3. Bật bản đồ giải thích theo mô hình. Giải thích rằng đồng thuận giữa các mô hình vẫn có thể sai. Chọn một cảnh báo để minh họa thao tác phản hồi.
4. Đối chiếu với ca bình thường. Nếu có cảnh báo, chỉ rõ giới hạn của hệ thống. Sáu ca trình diễn không dùng để ước lượng hiệu năng.
5. Xem trước phiếu A4 và kiểm tra nội dung ẩn danh trước khi in.
