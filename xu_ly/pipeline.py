# Điều phối một lượt đọc ảnh, phát hiện và kết xuất. Tự tạo bản đồ giải thích sau khi lưu dự đoán.
import json
import os
import uuid
from typing import Callable, Dict, List, Optional

import cv2
import numpy as np

from xu_ly.anatomy import ANATOMY_ANALYZER, localize_anatomical_region
from xu_ly.clinical import build_clinical_narrative, compute_multimodal_triage
from xu_ly.config_loader import BASE_DIR, MODEL_GROUPS, load_registry
from xu_ly.ensemble import FusedFinding, fuse_detections
from xu_ly.inference import ENGINE
from xu_ly.preprocess import estimate_box_size_mm, preprocess_medical_image
from xu_ly.xai import (
    generate_detection_gradcam,
    generate_dual_architecture_xai,
    overlay_heatmap_on_rgb,
    render_consensus_map, render_hirescam_rgb,
    render_ensemble_image,
)

STATIC_DIR = os.path.join(BASE_DIR, "tai_nguyen")
STORAGE_DIR = os.path.join(BASE_DIR, "luu_tru")
RESULTS_DIR = os.path.join(STORAGE_DIR, "ket_qua")
XAI_DIR = os.path.join(STORAGE_DIR, "giai_thich")


# CSDL và API dùng khóa ổn định để mở được cả những lượt khám đã lưu.
_THU_MUC = {"uploads": "tai_len", "results": "ket_qua", "xai": "giai_thich"}


# Ánh xạ khóa tệp lưu trong hồ sơ sang thư mục vật lý hiện tại.
def _tep_luu_tru(root, key):
    kind, _, filename = key.partition("/")
    return os.path.join(root, _THU_MUC.get(kind, kind), filename)


# Ánh xạ khóa tệp lưu trong hồ sơ sang thư mục vật lý hiện tại.
def _resolve_storage_file(rel_path: str, storage_dir: Optional[str] = None) -> str:
    """Tìm tệp tương đối ưu tiên trong luu_tru/, fallback sang static/ nếu là dữ liệu chưa di dời."""
    clean = str(rel_path or "").replace("\\", "/").lstrip("/")
    if clean.startswith("static/"):
        clean = clean[len("static/"):]
    root = storage_dir or STORAGE_DIR
    cand = _tep_luu_tru(root, clean)
    if os.path.exists(cand):
        return cand
    legacy = os.path.join(STATIC_DIR, clean)
    if os.path.exists(legacy):
        return legacy
    return cand


def _save_rgb_png(rgb_arr: np.ndarray, abs_path: str) -> None:
    os.makedirs(os.path.dirname(abs_path), exist_ok=True)
    bgr = cv2.cvtColor(rgb_arr, cv2.COLOR_RGB2BGR)
    # Dùng imencode để hỗ trợ tốt đường dẫn tiếng Việt/Unicode trên Windows
    ok, buf = cv2.imencode(".png", bgr)
    if ok:
        buf.tofile(abs_path)


# Từ một ảnh, kiểm tra chất lượng, chạy phát hiện, ghép khung và lưu ảnh minh họa.
def analyze_single_image(
    file_path: str,
    image_display_name: str,
    deep_mode: bool = True,
    auto_anatomy: bool = True,
    use_tta: bool = False,
    user_conf_override: Optional[float] = None,
    progress_cb: Optional[Callable[[int, str], None]] = None,
    storage_dir: Optional[str] = None,
    source_dicom_path: Optional[str] = None,
    selected_mode: Optional[str] = None,
) -> Dict:
    """
    Chạy trọn bộ pipeline cho 1 ảnh y khoa:
    1. Tiền xử lý thống nhất + Input QC (Phase 1)
    2. Suy luận an toàn 4GB VRAM FP16 (Phase 2 — khóa cứng tta_hflip=False)
    3. Calibrated Per-Class WBF + Uncertainty (Phase 2)
    4. Phân vùng giải phẫu PSPNet + Đo CTR + Định vị Trái/Phải chuẩn X-quang (Phase 3)
    5. Render ảnh gốc PNG, CLAHE PNG, ảnh Ensemble sắc nét & Bản đồ đồng thuận vào luu_tru/ bảo vệ
    """
    out_root = storage_dir or STORAGE_DIR
    os.makedirs(os.path.join(out_root, "ket_qua"), exist_ok=True)
    uid = uuid.uuid4().hex[:10]

    if progress_cb:
        progress_cb(10, f"Đang tiền xử lý & kiểm tra QC ảnh {image_display_name}...")
    # Chuẩn bị ảnh và thông tin để đổi tọa độ trở về ảnh gốc.
    prep = preprocess_medical_image(file_path)
    # Cố định lựa chọn cho cả phát hiện, ghép khung và bản đồ giải thích.
    mode_str = selected_mode or ("deep_ensemble" if deep_mode else "yolov8m")
    deep_mode = mode_str == "deep_ensemble"
    orig_h, orig_w = prep.original_rgb.shape[:2]

    orig_rel = f"results/orig_{uid}.png"
    clahe_rel = f"results/clahe_{uid}.png"
    _save_rgb_png(prep.original_rgb, _tep_luu_tru(out_root, orig_rel))
    _save_rgb_png(prep.clahe_rgb, _tep_luu_tru(out_root, clahe_rel))

    # Nếu ảnh bị QC loại bỏ (trống hoàn toàn)
    if prep.qc_status == "rejected":
        return {
            "image_name": image_display_name,
            "original_path": orig_rel,
            "clahe_path": clahe_rel,
            "result_path": orig_rel,
            "consensus_map_path": None,
            "xai_heatmap_path": None,
            "source_dicom_path": source_dicom_path,
            "ai_result": "Ảnh không đạt chất lượng đầu vào (QC Rejected)",
            "confidence": 0.0,
            "is_warning": False,
            "max_severity": 0,
            "mode_used": mode_str,
            "model_version": load_registry().get("active_version", "v2.0-hybrid-ensemble"),
            "uncertainty_level": "High",
            "uncertainty_score": 1.0,
            "qc_status": prep.qc_status,
            "qc_messages": prep.qc_messages,
            "dicom_meta": prep.dicom_meta,
            "ctr_ratio": None,
            "ctr_meta": {},
            "raw_model_outputs": {},
            "findings": [],
            "clinical_narrative": "Ảnh bị từ chối bởi cổng kiểm tra chất lượng (Input QC): " + " ".join(prep.qc_messages),
            "latency_ms": 0.0,
            "vram_peak_mb": 0.0,
        }

    # 2. Chạy suy luận trên RTX A1000 4GB (hoặc CPU fallback) — khóa cứng tta_hflip=False để bảo toàn giải phẫu
    def _eng_cb(step, total, msg):
        if progress_cb:
            pct = 15 + int(55 * (step / float(max(1, total))))
            progress_cb(pct, msg)

    # Thu các dự đoán riêng trước khi xét sự đồng thuận giữa các mô hình.
    raw_by_model, perf = ENGINE.run_inference(
        preprocessed=prep,
        deep_mode=deep_mode,
        model_keys=MODEL_GROUPS[mode_str],
        tta_hflip=False,
        raw_conf_thr=0.10,
        progress_cb=_eng_cb,
    )

    # 3. Hợp nhất Calibrated Per-Class WBF
    if progress_cb:
        progress_cb(75, "Đang ghép vùng dự đoán..." if deep_mode else "Đang lọc vùng dự đoán...")
    # Hợp nhất dự đoán, giữ lại thông tin mô hình đã đóng góp.
    ens = fuse_detections(
        detections_by_model=raw_by_model,
        orig_w=orig_w,
        orig_h=orig_h,
        mode="per_class_wbf",
        user_conf_override=user_conf_override,
        use_calibration=True,
        apply_consensus_filter=deep_mode,
    )

    # 4. Phân vùng giải phẫu Lung/Heart (PSPNet) + Đo CTR tự động
    anatomy_masks = {}
    ctr_ratio = None
    ctr_meta = {}
    if auto_anatomy and ANATOMY_ANALYZER.is_available():
        if progress_cb:
            progress_cb(85, "Đang phân vùng phổi/tim & đo chỉ số CTR...")
        anat = ANATOMY_ANALYZER.segment_and_measure(
            prep.original_rgb,
            view_position=prep.dicom_meta.get("view_position"),
            use_cuda=ENGINE.use_cuda,
        )
        anatomy_masks = anat.get("masks", {})
        ctr_ratio = anat.get("ctr_ratio")
        ctr_meta = anat.get("ctr_meta", {})

    # 5. Làm giàu từng tổn thương với vị trí giải phẫu & kích thước mm
    img_area = float(max(1, orig_w * orig_h))
    pixel_spacing = prep.dicom_meta.get("pixel_spacing")
    findings_dicts: List[Dict] = []

    for f in ens.findings:
        region = localize_anatomical_region(
            f.box, orig_w, orig_h, class_name=f.class_name, anatomy_masks=anatomy_masks
        )
        size_mm = estimate_box_size_mm(f.box, pixel_spacing)
        area_ratio = ((f.box[2] - f.box[0]) * (f.box[3] - f.box[1])) / img_area
        findings_dicts.append({
            "class_id": f.class_id,
            "class_name": f.class_name,
            "class_name_vi": f.class_name_vi,
            "confidence": round(float(f.confidence), 4),
            "x1": round(float(f.box[0]), 1),
            "y1": round(float(f.box[1]), 1),
            "x2": round(float(f.box[2]), 1),
            "y2": round(float(f.box[3]), 1),
            "consensus_count": f.consensus_count,
            "total_models": f.total_models,
            "contributing_models": ", ".join(f.contributing_models),
            "severity": f.severity,
            "anatomical_region": region,
            "size_mm": size_mm,
            "box_area_ratio": round(float(area_ratio), 4),
        })

    # Lưu các box thô của từng model để Medical Viewer cho phép bật/tắt layer RT-DETR / YOLOv8 / YOLO11
    raw_serializable = {}
    for m_key, dets in raw_by_model.items():
        raw_serializable[m_key] = [
            {
                "class_id": d.class_id,
                "model_name": d.model_name,
                "family": d.family,
                "confidence": round(float(d.confidence), 4),
                "bbox": [round(float(v), 1) for v in d.box],
            }
            for d in dets
            if d.confidence >= 0.15
        ]

    # 6. Render ảnh kết quả sắc nét trên ảnh gốc & Bản đồ đồng thuận vào luu_tru/
    if progress_cb:
        progress_cb(93, "Đang xuất ảnh chẩn đoán & báo cáo giải thích...")
    ens_img = render_ensemble_image(prep.original_rgb, ens.findings, ctr_meta=ctr_meta if ctr_meta else None)
    ens_rel = f"results/ens_{uid}.png"
    _save_rgb_png(ens_img, _tep_luu_tru(out_root, ens_rel))

    cons_img = render_consensus_map(prep.original_rgb, raw_by_model, ens.findings)
    cons_rel = f"results/cons_{uid}.png"
    _save_rgb_png(cons_img, _tep_luu_tru(out_root, cons_rel))

    # Dựng phần văn bản từ các phát hiện đã có và thông tin bất định.
    narrative = build_clinical_narrative(
        findings=findings_dicts,
        ctr_meta=ctr_meta,
        uncertainty_level=ens.uncertainty_level,
        transformer_cnn_disagree=ens.transformer_cnn_disagree,
        qc_messages=prep.qc_messages,
        mode_used=mode_str,
    )

    is_ctr_enlarged = bool(ctr_meta.get("is_cardiomegaly"))
    ai_result_summary = ens.summary_label
    if not ens.findings and is_ctr_enlarged:
        ctr_thr = ctr_meta.get("threshold", 0.50)
        if ctr_ratio is not None:
            ai_result_summary = f"Gợi ý bóng tim to (CTR = {ctr_ratio:.2f} > {float(ctr_thr):.2f})"
        else:
            ai_result_summary = "Gợi ý bóng tim to (CTR > ngưỡng)"

    # Trả khóa ảnh cùng số đo và dữ liệu từng khung cho tầng lưu trữ.
    return {
        "image_name": image_display_name,
        "original_path": orig_rel,
        "clahe_path": clahe_rel,
        "result_path": ens_rel,
        "consensus_map_path": cons_rel,
        "xai_heatmap_path": None,  # Tạo bản đồ sau khi lưu dự đoán của lượt khám
        "source_dicom_path": source_dicom_path,
        "ai_result": ai_result_summary,
        "confidence": ens.top_confidence,
        "is_warning": ens.is_warning or is_ctr_enlarged,
        "max_severity": max(ens.max_severity, 2 if is_ctr_enlarged else 0),
        "mode_used": mode_str,
        "model_version": load_registry().get("active_version", "v2.0-hybrid-ensemble"),
        "uncertainty_level": ens.uncertainty_level,
        "uncertainty_score": ens.uncertainty_score,
        "qc_status": prep.qc_status,
        "qc_messages": prep.qc_messages,
        "dicom_meta": prep.dicom_meta,
        "ctr_ratio": ctr_ratio,
        "ctr_meta": ctr_meta,
        "raw_model_outputs": raw_serializable,
        "findings": findings_dicts,
        "clinical_narrative": narrative,
        "latency_ms": perf.get("latency_ms", 0.0),
        "vram_peak_mb": perf.get("vram_peak_mb", 0.0),
    }


# Tạo các lớp giải thích cho kết quả đã có khi người dùng mở chức năng XAI.
def generate_on_demand_xai(
    result_obj,
    db_session,
    progress_cb: Optional[Callable[[int, str], None]] = None,
    storage_dir: Optional[str] = None,
) -> Dict:
    """
    Sinh XAI đa tầng (Dual-Architecture Heatmap + Detection Grad-CAM/HiResCAM cho cả RT-DETR-L, YOLOv8m, YOLO11m)
    sau phân tích hoặc khi người dùng thử lại trong trình xem.
    """
    out_root = storage_dir or STORAGE_DIR
    os.makedirs(os.path.join(out_root, "giai_thich"), exist_ok=True)
    orig_rel = result_obj.original_path or result_obj.result_path
    orig_abs = _resolve_storage_file(orig_rel, storage_dir=out_root)
    if not os.path.exists(orig_abs):
        raise FileNotFoundError(f"Không tìm thấy ảnh gốc: {orig_abs}")

    if progress_cb:
        progress_cb(15, "Đang nạp ảnh gốc để sinh XAI đa kiến trúc...")

    # Chuẩn bị ảnh và thông tin để đổi tọa độ trở về ảnh gốc.
    prep = preprocess_medical_image(orig_abs)
    fused_list = [
        FusedFinding(
            class_id=f.class_id,
            class_name=f.class_name,
            class_name_vi=f.class_name_vi or f.class_name,
            confidence=float(f.confidence),
            box=[float(f.x1), float(f.y1), float(f.x2), float(f.y2)],
            consensus_count=int(f.consensus_count or 1),
            total_models=int(f.total_models or 3),
            contributing_models=[s.strip() for s in (f.contributing_models or "").split(",") if s.strip()],
            contributing_families=[],
            severity=int(f.severity or 1),
        )
        for f in result_obj.findings
    ]

    # Đọc lựa chọn đã lưu, kể cả khi người dùng đã chuyển sang mô hình khác.
    mode = "yolov8m" if result_obj.mode_used == "fast" else result_obj.mode_used
    model_keys = list(MODEL_GROUPS[mode])
    if not set(model_keys).issubset(ENGINE.loaded_model_keys):
        raise ValueError("Thiếu mô hình dùng trong lần phân tích ban đầu.")
    if progress_cb:
        progress_cb(35, "Đang tạo bản đồ đặc trưng...")
    # Sinh bản đồ theo phương pháp được chọn trước khi xuất lớp màu.
    xai_out = generate_dual_architecture_xai(ENGINE, prep, fused_list, model_keys=model_keys)


    if progress_cb:
        progress_cb(65, "Đang tạo HiResCAM...")
    gradcam_out = generate_detection_gradcam(
        ENGINE, prep, fused_list, method="hirescam", model_keys=model_keys, include_per_class=True
    )

    if progress_cb:
        progress_cb(88, "Đang xuất bản đồ nhiệt XAI vào kho bảo vệ...")

    uid = f"r{result_obj.id}_{uuid.uuid4().hex[:6]}"
    hybrid_overlay = overlay_heatmap_on_rgb(prep.original_rgb, xai_out["hybrid_heatmap"], alpha=0.48)
    hybrid_rel = f"xai/hybrid_{uid}.png"
    _save_rgb_png(hybrid_overlay, _tep_luu_tru(out_root, hybrid_rel))
    result_obj.xai_heatmap_path = hybrid_rel

    # Tiền tố camjet phân biệt bản đồ riêng với ảnh cũ đã trộn sẵn.
    gradcam_rgb = render_hirescam_rgb(gradcam_out["overall_gradcam"])
    gradcam_rel = f"xai/camjet_{uid}.png"
    _save_rgb_png(gradcam_rgb, _tep_luu_tru(out_root, gradcam_rel))
    result_obj.gradcam_path = gradcam_rel

    # Lưu thêm heatmap riêng theo từng tổn thương (cả Hybrid XAI và Class-Specific Grad-CAM)
    per_finding_paths = {}
    per_finding_gradcam_paths = {}
    for f_db, hm, ghm in zip(result_obj.findings, xai_out["per_finding_heatmaps"], gradcam_out["per_finding_gradcam"]):
        ov = overlay_heatmap_on_rgb(prep.original_rgb, hm, alpha=0.50)
        rel = f"xai/finding_{f_db.id}_{uid}.png"
        _save_rgb_png(ov, _tep_luu_tru(out_root, rel))
        f_db.xai_path = rel
        per_finding_paths[f_db.id] = rel

        gov = render_hirescam_rgb(ghm)
        grel = f"xai/camjet_finding_{f_db.id}_{uid}.png"
        _save_rgb_png(gov, _tep_luu_tru(out_root, grel))
        f_db.gradcam_path = grel
        per_finding_gradcam_paths[f_db.id] = grel

    # Lưu riêng heatmap theo từng họ kiến trúc (RT-DETR-L vs YOLOv8m vs YOLO11m) và lưu bền vững vào DB
    per_model_paths = {}
    per_model_source = gradcam_out.get("per_model_gradcam") or {}
    for m_key, m_cam in xai_out.get("per_model_cams", {}).items():
        chosen_cam = per_model_source.get(m_key, m_cam)
        ov = overlay_heatmap_on_rgb(prep.original_rgb, chosen_cam, alpha=0.48)
        rel = f"xai/model_{m_key}_{uid}.png"
        _save_rgb_png(ov, _tep_luu_tru(out_root, rel))
        per_model_paths[m_key] = rel
    for m_key, m_cam in per_model_source.items():
        if m_key not in per_model_paths:
            ov = overlay_heatmap_on_rgb(prep.original_rgb, m_cam, alpha=0.48)
            rel = f"xai/model_{m_key}_{uid}.png"
            _save_rgb_png(ov, _tep_luu_tru(out_root, rel))
            per_model_paths[m_key] = rel

    result_obj.per_model_xai_json = json.dumps(per_model_paths, ensure_ascii=False)
    db_session.commit()
    return {
        "result_id": result_obj.id,
        "hybrid_xai_path": hybrid_rel,
        "gradcam_path": gradcam_rel,
        "per_finding_xai": per_finding_paths,
        "per_finding_gradcam": per_finding_gradcam_paths,
        "per_model_xai": per_model_paths,
    }

