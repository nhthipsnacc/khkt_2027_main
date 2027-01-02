# Nhận ảnh hoặc mã ca, giao việc cho hàng đợi và trả kết quả theo quyền của tài khoản.
import math
import csv
from pathlib import Path
import json
import os
import shutil
import uuid
from datetime import datetime
from flask import Response, flash, jsonify, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required
from PIL import Image

from xu_ly.clinical import TRIAGE_LABELS, compute_multimodal_triage
from xu_ly.config_loader import BASE_DIR, available_modes, model_label, get_all_classes, get_class_info, load_config
from xu_ly.demo_cases import get_demo_case, list_demo_cases
from xu_ly.dicom_security import (
    deidentify_dicom_file,
    render_dicom_window_png,
    validate_uploaded_medical_file,
)
from xu_ly.inference import ENGINE, JOB_MANAGER
from xu_ly.pipeline import _resolve_storage_file, analyze_single_image, generate_on_demand_xai
from models import DiagnosisResult, DoctorFeedback, Finding, Patient, Visit, db
from dieu_huong.helpers import build_media_url, generate_patient_id, get_user_settings, validate_dob


# Kiểm tra tệp đầu vào trước khi phân tích ảnh trong tác vụ nền.
def _validate_and_save_uploads(app, files):
    """
    Xác thực TOÀN BỘ file X-quang tải lên TRƯỚC KHI lưu xuống đĩa hoặc ghi DB.
    Nếu là DICOM, lọc các thẻ định danh được cấu hình trước khi lưu vào luu_tru/tai_len/.
    Trả về (saved_entries, error_message) với saved_entries = [(abs_path, display_name, source_dicom_rel), ...].
    """
    max_files = int(load_config().get("app", {}).get("max_files_per_visit", 5))
    selected = files[:max_files]
    validated = []
    for f in selected:
        ok, err, info = validate_uploaded_medical_file(f)
        if not ok:
            return [], f"Tệp '{getattr(f, 'filename', '')}': {err}"
        validated.append((f, info))

    upload_dir = app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_dir, exist_ok=True)
    saved_entries = []
    try:
        for f, info in validated:
            safe_name = f"{uuid.uuid4().hex[:8]}_{info['safe_name']}"
            f_path = os.path.join(upload_dir, safe_name)
            f.save(f_path)
            source_dicom_rel = None
            if info.get("is_dicom"):
                # Xóa toàn bộ thẻ PHI ngay tại chỗ, bảo toàn PixelData 12/16-bit + WW/WL + Rescale + PixelSpacing
                deidentify_dicom_file(f_path, f_path)
                source_dicom_rel = f"uploads/{safe_name}"
            saved_entries.append((f_path, f.filename, source_dicom_rel))
    except Exception as e:
        # Dọn dẹp các tệp vừa ghi nếu có lỗi giữa chừng
        for p, _, _ in saved_entries:
            if os.path.exists(p):
                try:
                    os.remove(p)
                except OSError:
                    pass
        return [], f"Lỗi xử lý tệp tải lên: {e}"

    return saved_entries, None


# Chạy công việc nền trong ngữ cảnh ứng dụng để đọc và ghi đúng dữ liệu.
def _execute_visit_analysis(
    app,
    visit_id: int,
    saved_files: list,
    settings_dict: dict,
    patient_age,
    symptom_chips: list,
    symptoms_text: str,
    progress_cb=None,
) -> dict:
    """Chạy phân tích đầy đủ các phim trong 1 lượt khám và lưu kết quả vào CSDL."""
    with app.app_context():
        visit = db.session.get(Visit, visit_id)
        if not visit:
            raise ValueError(f"Không tìm thấy lượt khám #{visit_id}")

        all_findings_for_triage = []
        result_ids = []
        best_ctr = None
        best_ctr_meta = None
        any_ctr_enlarged = False
        worst_uncertainty = "Low"
        uncertainty_rank = {"Low": 0, "Medium": 1, "High": 2}
        n_files = max(1, len(saved_files))
        # Xử lý từng phim của lượt khám và quy tiến độ về cùng thang đo.
        storage_dir = app.config.get("STORAGE_FOLDER")

        for idx, entry in enumerate(saved_files):
            if len(entry) == 3:
                abs_path, display_name, source_dicom_rel = entry
            else:
                abs_path, display_name = entry
                source_dicom_rel = None

            def _sub_cb(pct, msg):
                if progress_cb:
                    overall = int(((idx + pct / 100.0) / n_files) * 55)
                    progress_cb(overall, f"[Ảnh {idx+1}/{n_files}] {msg}")

            out = analyze_single_image(
                file_path=abs_path,
                image_display_name=display_name,
                selected_mode=settings_dict["selected_mode"],
                auto_anatomy=bool(settings_dict.get("auto_analysis", True)),
                use_tta=False,
                user_conf_override=float(settings_dict.get("ai_confidence", 0.25)),
                progress_cb=_sub_cb,
                storage_dir=storage_dir,
                source_dicom_path=source_dicom_rel,
            )

            # Ghi một bản kết quả cho mỗi ảnh. Các tệp lớn nằm ngoài cơ sở dữ liệu.
            res_db = DiagnosisResult(
                image_name=out["image_name"],
                result_path=out["result_path"],
                original_path=out["original_path"],
                clahe_path=out["clahe_path"],
                consensus_map_path=out["consensus_map_path"],
                xai_heatmap_path=out["xai_heatmap_path"],
                source_dicom_path=out.get("source_dicom_path"),
                per_model_xai_json="{}",
                ai_result=out["ai_result"],
                confidence=out["confidence"],
                is_warning=out["is_warning"],
                max_severity=out["max_severity"],
                mode_used=out["mode_used"],
                model_version=out["model_version"],
                uncertainty_level=out["uncertainty_level"],
                uncertainty_score=out["uncertainty_score"],
                qc_status=out["qc_status"],
                qc_messages_json=json.dumps(out["qc_messages"], ensure_ascii=False),
                dicom_meta_json=json.dumps(out["dicom_meta"], ensure_ascii=False),
                ctr_ratio=out["ctr_ratio"],
                ctr_meta_json=json.dumps(out["ctr_meta"], ensure_ascii=False),
                raw_model_outputs_json=json.dumps(out["raw_model_outputs"], ensure_ascii=False),
                clinical_narrative=out["clinical_narrative"],
                latency_ms=out["latency_ms"],
                vram_peak_mb=out["vram_peak_mb"],
                visit_id=visit.id,
            )
            db.session.add(res_db)
            db.session.flush()
            result_ids.append(res_db.id)

            # Gắn từng vùng với mã kết quả vừa tạo để có thể truy vấn lại.
            for fd in out["findings"]:
                f_db = Finding(
                    result_id=res_db.id,
                    class_id=fd["class_id"],
                    class_name=fd["class_name"],
                    class_name_vi=fd["class_name_vi"],
                    confidence=fd["confidence"],
                    x1=fd["x1"],
                    y1=fd["y1"],
                    x2=fd["x2"],
                    y2=fd["y2"],
                    consensus_count=fd["consensus_count"],
                    total_models=fd["total_models"],
                    contributing_models=fd["contributing_models"],
                    severity=fd["severity"],
                    anatomical_region=fd["anatomical_region"],
                    size_mm=fd["size_mm"],
                    box_area_ratio=fd["box_area_ratio"],
                )
                db.session.add(f_db)
                all_findings_for_triage.append(fd)

            if out["ctr_ratio"] is not None:
                c_val = float(out["ctr_ratio"])
                # Tập hợp chỉ số của các phim trước khi tính mức ưu tiên cho cả lượt.
                if best_ctr is None or c_val > best_ctr:
                    best_ctr = c_val
                    best_ctr_meta = out.get("ctr_meta") or {}
            if (out.get("ctr_meta") or {}).get("is_cardiomegaly"):
                any_ctr_enlarged = True
                if not best_ctr_meta or not best_ctr_meta.get("is_cardiomegaly"):
                    best_ctr_meta = out.get("ctr_meta") or {}
            if uncertainty_rank.get(out["uncertainty_level"], 0) > uncertainty_rank.get(worst_uncertainty, 0):
                worst_uncertainty = out["uncertainty_level"]

        # Tính Triage đa phương thức cho toàn bộ lượt khám với ngưỡng CTR thống nhất
        triage = compute_multimodal_triage(
            all_findings=all_findings_for_triage,
            patient_age=patient_age,
            symptom_chips=symptom_chips,
            symptoms_text=symptoms_text,
            ctr_ratio=best_ctr,
            uncertainty_level=worst_uncertainty,
            ctr_meta=best_ctr_meta,
            is_cardiomegaly=any_ctr_enlarged if best_ctr is not None else None,
        )
        visit.triage_level = triage["triage_level"]
        visit.triage_score = triage["triage_score"]
        visit.clinical_summary = " | ".join(triage["reasons"])
        # Lưu dự đoán trước để vẫn đọc được phim nếu bước giải thích bị lỗi.
        db.session.commit()

        # Dùng chính tác vụ hiện tại, tránh xếp thêm việc rồi chờ cùng một GPU.
        for index, rid in enumerate(result_ids):
            def show_cam_progress(percent, _message):
                if progress_cb:
                    progress_cb(55 + int(44 * (index + percent / 100) / n_files),
                                f"Đang tạo bản đồ nhiệt · Phim {index + 1}/{n_files}")

            try:
                record = db.session.get(DiagnosisResult, rid)
                if record and not record.gradcam_path:
                    generate_on_demand_xai(record, db.session, progress_cb=show_cam_progress,
                                           storage_dir=storage_dir)
            except Exception:
                db.session.rollback()
                app.logger.exception("Không tạo được XAI cho kết quả %s", rid)

        return {
            "visit_id": visit.id,
            "patient_id": visit.patient_id,
            "num_images": len(saved_files),
            "triage_level": triage["triage_level"],
            "triage_score": triage["triage_score"],
        }


# Tách thông tin hồ sơ khỏi triệu chứng chỉ có ở lượt khám này.
def _create_patient_and_visit_from_form(form, doctor_id):
    d, m, y = form.get("dob_d"), form.get("dob_m"), form.get("dob_y")
    is_valid, calc_age, dob_str = validate_dob(d, m, y)
    if not is_valid:
        return None, None, "Ngày sinh không hợp lệ!"

    req_id = (form.get("patient_id") or "").strip()
    # Gắn dữ liệu vào đúng hồ sơ hoặc lần khám.
    patient = None
    if req_id:
        patient = Patient.query.filter_by(unique_id=req_id, doctor_id=doctor_id).first()

    if not patient:
        if not req_id:
            req_id = generate_patient_id(doctor_id=doctor_id)
        patient = Patient(unique_id=req_id, doctor_id=doctor_id)
        db.session.add(patient)

    patient.name = (form.get("name") or "Bệnh nhân").strip()
    patient.dob = dob_str
    patient.age = calc_age
    patient.gender = form.get("gender") or "Nam"
    patient.address = (form.get("address") or "").strip()
    db.session.flush()

    chips = form.getlist("symptom_chips")
    symptoms_text = (form.get("symptoms") or "").strip()
    # Gắn dữ liệu vào đúng hồ sơ hoặc lần khám.
    new_visit = Visit(
        patient_id=patient.id,
        symptoms=symptoms_text,
        symptom_chips_json=json.dumps(chips, ensure_ascii=False),
        visit_date=datetime.now(),
    )
    db.session.add(new_visit)
    db.session.commit()
    return patient, new_visit, None


# Đọc kích thước ảnh để giới hạn vùng người xem khoanh lại.
def _get_result_image_dims(res: DiagnosisResult, storage_dir: str):
    meta = res.dicom_meta or {}
    w = float(meta.get("orig_w") or 0)
    h = float(meta.get("orig_h") or 0)
    if w > 0 and h > 0:
        return w, h
    rel = res.original_path or res.result_path
    if rel:
        abs_p = _resolve_storage_file(rel, storage_dir=storage_dir)
        if os.path.exists(abs_p):
            try:
                with Image.open(abs_p) as im:
                    iw, ih = im.size
                    if iw > 0 and ih > 0:
                        return float(iw), float(ih)
            except Exception:
                pass
    return None, None


# Nhận ảnh hoặc mã ca, giao việc cho hàng đợi và trả kết quả theo quyền của tài khoản.
def _selected_mode(default):
    # Hỗ trợ nút deep/fast của phiên bản trước. Từ chối khóa lạ trước khi lưu tệp.
    requested = request.form.get("mode_select", default)
    key = {"fast": "yolov8m", "deep": "deep_ensemble"}.get(requested, requested)
    return key if key in available_modes(ENGINE.loaded_model_keys) else None


def _reference_scores():
    # Đọc kết quả thử nghiệm riêng, không gán điểm Fixed C2 cho cấu hình đang chạy.
    path = Path(BASE_DIR) / "tai_lieu/kiem_chung_2027_01_01/detection.csv"
    try:
        with path.open(encoding="utf-8-sig") as data:
            return {row["model"]: [f"{float(row[k])*100:.2f}%".replace(".", ",")
                                  for k in ("precision", "recall", "f1", "mAP50")]
                    for row in csv.DictReader(data)}
    except (OSError, KeyError, ValueError, TypeError, csv.Error):
        return {}


def register_diagnosis_routes(app):
    app.jinja_env.globals["model_label"] = model_label
    # Tách thông tin hồ sơ khỏi triệu chứng chỉ có ở lượt khám này.
    @app.route("/dashboard", methods=["GET", "POST"])
    @login_required
    def dashboard():
        user_settings = get_user_settings(current_user)
        cfg = load_config()
        symptom_chips_cfg = cfg.get("symptom_chips", [])
        classes_meta = get_all_classes()

        # Thống kê chính xác theo LẦN KHÁM GẦN NHẤT của từng bệnh nhân
        my_patients = Patient.query.filter_by(doctor_id=current_user.id).all()
        total_cases = len(my_patients)
        warning_count = sum(1 for p in my_patients if p.has_latest_warning)
        urgent_count = sum(1 for p in my_patients if p.latest_triage_level >= 3)

        if request.method == "POST":
            files = [f for f in request.files.getlist("file") if f and f.filename != ""]
            mode = _selected_mode("deep" if user_settings.ai_deep_analysis else "fast")
            if not mode:
                flash("Mô hình chưa sẵn sàng.", "error")
                return redirect(url_for("dashboard"))
            if not files:
                flash("Vui lòng chọn ít nhất 1 file X-quang!", "error")
                return redirect(url_for("dashboard"))

            # Xác thực toàn bộ tệp TRƯỚC KHI tạo bản ghi Patient/Visit trong DB (chống bản ghi mồ côi)
            saved_files, file_err = _validate_and_save_uploads(app, files)
            if file_err:
                flash(file_err, "error")
                return redirect(url_for("dashboard"))

            patient, new_visit, err = _create_patient_and_visit_from_form(request.form, current_user.id)
            if err:
                for p, _, _ in saved_files:
                    if os.path.exists(p):
                        try:
                            os.remove(p)
                        except OSError:
                            pass
                flash(err, "error")
                return redirect(url_for("dashboard"))

            settings_dict = {
                "ai_confidence": user_settings.ai_confidence,
                "selected_mode": mode,
                "auto_analysis": user_settings.auto_analysis,
                "use_tta": False,
            }
            _execute_visit_analysis(
                app=app,
                visit_id=new_visit.id,
                saved_files=saved_files,
                settings_dict=settings_dict,
                patient_age=patient.age,
                symptom_chips=new_visit.symptom_chips,
                symptoms_text=new_visit.symptoms or "",
            )
            session["latest_visit_id"] = new_visit.id
            return redirect(url_for("dashboard", visit_id=new_visit.id))

        # Hiển thị kết quả lượt khám vừa phân tích (từ query param ?visit_id= hoặc session)
        new_patient = None
        latest_visit = None
        current_results = []
        visit_id_param = request.args.get("visit_id", type=int) or session.pop("latest_visit_id", None)
        if visit_id_param:
            v = db.session.get(Visit, int(visit_id_param))
            if v and v.patient and v.patient.doctor_id == current_user.id:
                latest_visit = v
                new_patient = v.patient
                current_results = v.results

        hw_status = ENGINE.get_hardware_status()
        demo_cases = list_demo_cases()
        today_str = datetime.now().strftime("%d/%m/%Y")

        return render_template(
            "dashboard.html",
            settings=user_settings,
            name=current_user.full_name,
            patient=new_patient,
            latest_visit=latest_visit,
            results=current_results,
            total_cases=total_cases,
            warning_count=warning_count,
            urgent_count=urgent_count,
            model_status=bool(available_modes(ENGINE.loaded_model_keys)),
            modes=available_modes(ENGINE.loaded_model_keys),
            scores=_reference_scores(),
            hw_status=hw_status,
            symptom_chips=symptom_chips_cfg,
            demo_cases=demo_cases,
            classes_meta=classes_meta,
            triage_labels=TRIAGE_LABELS,
            today_date=today_str,
        )

    # Kiểm tra tệp đầu vào trước khi phân tích ảnh trong tác vụ nền.
    @app.route("/api/analyze_async", methods=["POST"])
    @login_required
    def api_analyze_async():
        """API phân tích bất đồng bộ qua hàng đợi GPU đơn luồng (an toàn 4GB VRAM)."""
        files = [f for f in request.files.getlist("file") if f and f.filename != ""]
        if not files:
            return jsonify({"success": False, "message": "Vui lòng chọn ít nhất 1 file X-quang!"}), 400

        user_settings = get_user_settings(current_user)
        mode = _selected_mode("deep" if user_settings.ai_deep_analysis else "fast")
        if not mode:
            return jsonify(success=False, message="Mô hình không hợp lệ hoặc chưa nạp."), 400
        # Xác thực toàn bộ tệp TRƯỚC KHI commit Patient/Visit (chống bản ghi mồ côi khi file hỏng/giả mạo)
        saved_files, file_err = _validate_and_save_uploads(app, files)
        if file_err:
            return jsonify({"success": False, "message": file_err}), 400

        # Gắn dữ liệu vào đúng hồ sơ hoặc lần khám.
        patient, new_visit, err = _create_patient_and_visit_from_form(request.form, current_user.id)
        if err:
            for p, _, _ in saved_files:
                if os.path.exists(p):
                    try:
                        os.remove(p)
                    except OSError:
                        pass
            return jsonify({"success": False, "message": err}), 400

        settings_dict = {
            "ai_confidence": user_settings.ai_confidence,
            "selected_mode": mode,
            "auto_analysis": user_settings.auto_analysis,
            "use_tta": False,
        }
        visit_id = new_visit.id
        p_age = patient.age
        chips = new_visit.symptom_chips
        symp = new_visit.symptoms or ""

        # Chạy công việc nền trong ngữ cảnh ứng dụng để đọc và ghi đúng dữ liệu.
        def _job(report_cb):
            return _execute_visit_analysis(
                app=app,
                visit_id=visit_id,
                saved_files=saved_files,
                settings_dict=settings_dict,
                patient_age=p_age,
                symptom_chips=chips,
                symptoms_text=symp,
                progress_cb=report_cb,
            )

        # Giữ mã tác vụ để tra tiến độ mà không phải chạy lại mô hình.
        job_id = JOB_MANAGER.submit(_job, doctor_id=current_user.id)
        return jsonify({"success": True, "job_id": job_id, "visit_id": visit_id})

    # Kiểm tra chủ tác vụ trước khi trả tiến độ và đường dẫn kết quả.
    @app.route("/api/job_status/<job_id>")
    @login_required
    def api_job_status(job_id):
        job = JOB_MANAGER.get_status(job_id)
        if not job:
            return jsonify({"status": "not_found"}), 404
        # Chống IDOR: chỉ bác sĩ sở hữu job mới được xem tiến độ & kết quả
        if job.get("doctor_id") != current_user.id:
            return jsonify({"status": "forbidden", "message": "Không có quyền truy cập tác vụ này"}), 403

        resp = {
            "job_id": job["job_id"],
            "status": job["status"],
            "progress": job["progress"],
            "message": job["message"],
            "error": job["error"],
        }
        if job["status"] == "done" and isinstance(job.get("result"), dict):
            res_data = job["result"]
            if "visit_id" in res_data:
                vid = res_data.get("visit_id")
                resp["visit_id"] = vid
                resp["redirect_url"] = url_for("dashboard", visit_id=vid)
            if "hybrid_xai_path" in res_data:
                resp["xai"] = {
                    "result_id": res_data.get("result_id"),
                    "xai_url": build_media_url(res_data.get("hybrid_xai_path")),
                    "gradcam_url": build_media_url(res_data.get("gradcam_path")),
                    "per_finding_xai": {
                        str(fid): build_media_url(rel)
                        for fid, rel in (res_data.get("per_finding_xai") or {}).items()
                    },
                    "per_finding_gradcam": {
                        str(fid): build_media_url(rel)
                        for fid, rel in (res_data.get("per_finding_gradcam") or {}).items()
                    },
                    "per_model_xai": {
                        mk: build_media_url(rel)
                        for mk, rel in (res_data.get("per_model_xai") or {}).items()
                    },
                }
        return jsonify(resp)

    # Chỉ gửi thông tin ca mẫu cho giao diện, giữ đường dẫn tuyệt đối ở máy chủ.
    # Ảnh thu nhỏ chỉ lấy từ danh mục nội bộ. Không gửi DICOM hoặc metadata.
    @app.route("/api/demo/preview/<case_id>")
    @login_required
    def demo_preview(case_id):
        from io import BytesIO
        from pathlib import Path
        from flask import abort, send_file
        from xu_ly.demo_cases import DEMO_DIR

        case = get_demo_case(case_id)
        if not case:
            abort(404)
        path = Path(case["image_abs_path"])
        if path.suffix.lower() in (".dcm", ".dicom"):
            path = Path(DEMO_DIR) / (case_id + ".png")
        if path.suffix.lower() != ".png" or not path.is_file() or path.resolve().parent != Path(DEMO_DIR).resolve():
            abort(404)
        buf = BytesIO()
        with Image.open(path) as film:
            film.thumbnail((440, 440))
            film.convert("L").save(buf, "JPEG", quality=88)
        buf.seek(0)
        return send_file(buf, mimetype="image/jpeg")

    @app.route("/api/demo/cases")
    @login_required
    def api_demo_cases():
        # Chỉ trả thông tin hiển thị, tránh gửi đường dẫn máy chủ ra trình duyệt.
        return jsonify([{k: v for k, v in case.items() if k != "image_abs_path"}
                        for case in list_demo_cases()])

    # Tạo lượt khám mẫu, chuẩn bị ảnh rồi trả mã tác vụ để giao diện theo dõi.
    @app.route("/api/demo/run/<case_id>", methods=["POST"])
    @login_required
    def api_demo_run(case_id):
        """Chế độ Demo Hội trường 1-Click Offline: nạp ca mẫu VinDr-CXR và chạy pipeline GPU thật."""
        case = get_demo_case(case_id)
        if not case:
            return jsonify({"success": False, "message": "Không tìm thấy ca mẫu Demo!"}), 404

        mode = _selected_mode("deep")
        if not mode:
            return jsonify(success=False, message="Mô hình không hợp lệ hoặc chưa nạp."), 400
        p_info = case["patient"]
        case_number = case_id.split("_")[1]
        demo_uid = f"DEMO-{case_number}"
        # Gắn dữ liệu vào đúng hồ sơ hoặc lần khám.
        patient = Patient.query.filter_by(unique_id=demo_uid, doctor_id=current_user.id).first()
        if patient is None:
            patient = Patient(unique_id=demo_uid, doctor_id=current_user.id)
            db.session.add(patient)
        patient.name = f"Ca mẫu {case_number}"
        patient.dob = None
        patient.age = p_info["age"]
        patient.gender = p_info["gender"]
        patient.address = None
        db.session.flush()

        chips = p_info.get("symptom_chips", [])
        symp = p_info.get("symptoms", "")
        # Gắn dữ liệu vào đúng hồ sơ hoặc lần khám.
        new_visit = Visit(
            patient_id=patient.id,
            symptoms=symp,
            symptom_chips_json=json.dumps(chips, ensure_ascii=False),
            visit_date=datetime.now(),
        )
        db.session.add(new_visit)
        db.session.commit()

        # Copy hoặc ẩn danh PHI ảnh mẫu sang luu_tru/tai_len để giữ nguyên vẹn file demo gốc
        os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
        safe_name = f"demo_{uuid.uuid4().hex[:6]}_{case['image_file']}"
        dst_path = os.path.join(app.config["UPLOAD_FOLDER"], safe_name)
        demo_ext = os.path.splitext(case["image_file"])[1].lower() or ".png"
        # Phân biệt nguồn DICOM có thể đổi cửa sổ với ảnh thông thường.
        source_dicom_rel = None
        if demo_ext in (".dcm", ".dicom"):
            deidentify_dicom_file(case["image_abs_path"], dst_path)
            source_dicom_rel = f"uploads/{safe_name}"
        else:
            shutil.copy2(case["image_abs_path"], dst_path)

        user_settings = get_user_settings(current_user)
        settings_dict = {
            "ai_confidence": user_settings.ai_confidence,
            "selected_mode": mode,
            "auto_analysis": True,
            "use_tta": False,
        }
        visit_id = new_visit.id
        p_age = patient.age

        # Chạy công việc nền trong ngữ cảnh ứng dụng để đọc và ghi đúng dữ liệu.
        def _job(report_cb):
            return _execute_visit_analysis(
                app=app,
                visit_id=visit_id,
                saved_files=[(dst_path, f"{case['title']}{demo_ext}", source_dicom_rel)],
                settings_dict=settings_dict,
                patient_age=p_age,
                symptom_chips=chips,
                symptoms_text=symp,
                progress_cb=report_cb,
            )

        # Giữ mã tác vụ để tra tiến độ mà không phải chạy lại mô hình.
        job_id = JOB_MANAGER.submit(_job, doctor_id=current_user.id)
        return jsonify({"success": True, "job_id": job_id, "visit_id": visit_id, "case_title": case["title"]})

    # Xác minh quyền xem kết quả qua lần khám trước khi xử lý yêu cầu.
    @app.route("/api/result/<int:result_id>/details")
    @login_required
    def api_result_details(result_id):
        """Trả về toàn bộ dữ liệu cho Interactive Medical Viewer & XAI (dùng URL /media/ có bảo vệ)."""
        res = db.session.get(DiagnosisResult, result_id)
        if not res or res.visit.patient.doctor_id != current_user.id:
            return jsonify({"success": False, "message": "Không tìm thấy kết quả"}), 404

        # Lấy phản hồi đã lưu để người xem đối chiếu.
        feedbacks = [
            {
                "id": fb.id,
                "finding_id": fb.finding_id,
                "verdict": fb.verdict,
                "corrected_class_id": fb.corrected_class_id,
                "corrected_class_name": fb.corrected_class_name,
                "bbox": [fb.box_x1, fb.box_y1, fb.box_x2, fb.box_y2] if fb.box_x1 is not None else None,
                "note": fb.note,
                "created_at": fb.created_at.strftime("%H:%M %d/%m/%Y") if fb.created_at else "",
            }
            for fb in res.feedbacks
        ]

        # Chuyển khóa ảnh thành URL cần đăng nhập trước khi trả về trình xem.
        per_model_xai_urls = {
            mk: build_media_url(rel)
            for mk, rel in (res.per_model_xai or {}).items()
            if rel
        }

        has_dicom = bool(res.source_dicom_path)
        return jsonify({
            "success": True,
            "id": res.id,
            "image_name": res.image_name,
            "original_url": build_media_url(res.original_path or res.result_path),
            "clahe_url": build_media_url(res.clahe_path),
            "result_url": build_media_url(res.result_path),
            "consensus_url": build_media_url(res.consensus_map_path),
            "xai_url": build_media_url(res.xai_heatmap_path),
            "gradcam_url": build_media_url(res.gradcam_path),
            "per_model_xai": per_model_xai_urls,
            "has_dicom": has_dicom,
            "dicom_window_url": url_for("api_result_dicom_window", result_id=res.id) if has_dicom else None,
            "ai_result": res.ai_result,
            "confidence": res.confidence,
            "is_warning": res.is_warning,
            "max_severity": res.max_severity,
            "mode_used": res.mode_used,
            "model_label": model_label(res.mode_used),
            "model_version": res.model_version,
            "uncertainty_level": res.uncertainty_level,
            "uncertainty_score": res.uncertainty_score,
            "qc_status": res.qc_status,
            "qc_messages": res.qc_messages,
            "dicom_meta": res.dicom_meta,
            "ctr_ratio": res.ctr_ratio,
            "ctr_meta": res.ctr_meta,
            "raw_model_outputs": res.raw_model_outputs,
            "clinical_narrative": res.clinical_narrative,
            "latency_ms": res.latency_ms,
            "vram_peak_mb": res.vram_peak_mb,
            "findings": [
                {
                    **f.to_dict(),
                    "xai_url": build_media_url(f.xai_path),
                    "gradcam_url": build_media_url(f.gradcam_path),
                }
                for f in res.findings
            ],
            "feedbacks": feedbacks,
        })

    # Xác minh quyền xem kết quả qua lần khám trước khi xử lý yêu cầu.
    @app.route("/api/result/<int:result_id>/dicom_window")
    @login_required
    def api_result_dicom_window(result_id):
        """Biến đổi WW/WL 12/16-bit thực sự từ tệp DICOM đã ẩn danh PHI lưu trong luu_tru/."""
        res = db.session.get(DiagnosisResult, result_id)
        if not res or res.visit.patient.doctor_id != current_user.id:
            return jsonify({"success": False, "message": "Không tìm thấy kết quả"}), 404
        if not res.source_dicom_path:
            return jsonify({"success": False, "message": "Kết quả này không có tệp DICOM 12/16-bit gốc"}), 404

        abs_dcm = _resolve_storage_file(res.source_dicom_path, storage_dir=app.config.get("STORAGE_FOLDER"))
        if not os.path.isfile(abs_dcm):
            return jsonify({"success": False, "message": "Không tìm thấy tệp DICOM trên kho lưu trữ"}), 404

        wc = request.args.get("wc", type=float)
        ww = request.args.get("ww", type=float)
        invert = (request.args.get("invert", "0").strip().lower() in ("1", "true", "yes"))
        try:
            png_bytes = render_dicom_window_png(abs_dcm, wc=wc, ww=ww, invert=invert)
        except Exception as e:
            return jsonify({"success": False, "message": f"Lỗi xử lý DICOM WW/WL: {e}"}), 500

        return Response(
            png_bytes,
            mimetype="image/png",
            headers={"Cache-Control": "private, no-store"},
        )

    # Xác minh quyền xem kết quả qua lần khám trước khi xử lý yêu cầu.
    @app.route("/api/result/<int:result_id>/xai", methods=["POST"])
    @login_required
    def api_result_generate_xai(result_id):
        """Sinh bản đồ XAI đa tầng bất đồng bộ qua JOB_MANAGER (tránh HTTP timeout & bảo vệ 4GB VRAM)."""
        res = db.session.get(DiagnosisResult, result_id)
        if not res or res.visit.patient.doctor_id != current_user.id:
            return jsonify({"success": False, "message": "Không tìm thấy kết quả"}), 404

        storage_dir = app.config.get("STORAGE_FOLDER")

        # Chạy công việc nền trong ngữ cảnh ứng dụng để đọc và ghi đúng dữ liệu.
        def _xai_job(report_cb):
            with app.app_context():
                res_obj = db.session.get(DiagnosisResult, result_id)
                if not res_obj:
                    raise ValueError(f"Không tìm thấy kết quả #{result_id}")
                return generate_on_demand_xai(
                    res_obj,
                    db.session,
                    progress_cb=report_cb,
                    storage_dir=storage_dir,
                )

        # Giữ mã tác vụ để tra tiến độ mà không phải chạy lại mô hình.
        job_id = JOB_MANAGER.submit(_xai_job, doctor_id=current_user.id)
        return jsonify({
            "success": True,
            "async": True,
            "job_id": job_id,
            "result_id": result_id,
        }), 202

    # Xác minh quyền xem kết quả qua lần khám trước khi xử lý yêu cầu.
    @app.route("/api/result/<int:result_id>/feedback", methods=["POST"])
    @login_required
    def api_result_feedback(result_id):
        """Human-in-the-Loop: lưu phản hồi của bác sĩ (Đúng / Dương tính giả / Bỏ sót / Sửa lớp)."""
        res = db.session.get(DiagnosisResult, result_id)
        if not res or res.visit.patient.doctor_id != current_user.id:
            return jsonify({"success": False, "message": "Không tìm thấy kết quả"}), 404

        data = request.get_json(silent=True) or {}
        verdict = data.get("verdict")
        if verdict not in ("correct", "false_positive", "missed_lesion", "wrong_class"):
            return jsonify({"success": False, "message": "Loại phản hồi không hợp lệ"}), 400

        finding_id = data.get("finding_id")
        f_obj = None
        if finding_id is not None and str(finding_id).strip() != "":
            try:
                fid_int = int(finding_id)
            except (TypeError, ValueError, OverflowError):
                return jsonify({"success": False, "message": "finding_id không hợp lệ"}), 400
            f_obj = db.session.get(Finding, fid_int)
            # Chống IDOR: finding_id bắt buộc phải tồn tại và thuộc đúng DiagnosisResult này
            if f_obj is None or f_obj.result_id != res.id:
                return jsonify({"success": False, "message": "Tổn thương không thuộc kết quả này"}), 404
            finding_id = f_obj.id
        else:
            finding_id = None

        # Kiểm tra mã lớp sửa theo chín lớp nội bộ, từ 0 đến 8.
        corr_cid = data.get("corrected_class_id")
        corr_cname = None
        if corr_cid is not None and str(corr_cid).strip() != "":
            try:
                corr_cid = int(str(corr_cid))
            except (TypeError, ValueError, OverflowError):
                return jsonify({"success": False, "message": "corrected_class_id không hợp lệ (cần số nguyên 0..8)"}), 400
            if corr_cid < 0 or corr_cid > 8:
                return jsonify({"success": False, "message": "corrected_class_id phải nằm trong khoảng 0..8"}), 400
            corr_cname = get_class_info(corr_cid)["name"]
        else:
            corr_cid = None

        # Kiểm tra khung do người xem vẽ trước khi ghi nhận phản hồi.
        bbox = data.get("bbox")
        bx1 = bx2 = by1 = by2 = None
        if bbox is not None:
            if not isinstance(bbox, list) or len(bbox) != 4:
                return jsonify({"success": False, "message": "bbox phải là mảng gồm đúng 4 số [x1, y1, x2, y2]"}), 400
            try:
                bx1, by1, bx2, by2 = [float(v) for v in bbox]
            except (TypeError, ValueError, OverflowError):
                return jsonify({"success": False, "message": "bbox chứa giá trị không phải số hợp lệ"}), 400
            if not all(math.isfinite(v) for v in (bx1, by1, bx2, by2)):
                return jsonify({"success": False, "message": "bbox chứa giá trị NaN/Infinity không hợp lệ"}), 400
            if bx2 < bx1:
                bx1, bx2 = bx2, bx1
            if by2 < by1:
                by1, by2 = by2, by1
            img_w, img_h = _get_result_image_dims(res, app.config.get("STORAGE_FOLDER"))
            if img_w and img_h:
                bx1 = max(0.0, min(img_w, bx1))
                bx2 = max(0.0, min(img_w, bx2))
                by1 = max(0.0, min(img_h, by1))
                by2 = max(0.0, min(img_h, by2))
            if bx2 <= bx1 or by2 <= by1:
                return jsonify({"success": False, "message": "bbox suy biến (x1 >= x2 hoặc y1 >= y2 sau chuẩn hóa)"}), 400
        elif f_obj is not None:
            bx1, by1, bx2, by2 = f_obj.x1, f_obj.y1, f_obj.x2, f_obj.y2

        fb = DoctorFeedback(
            result_id=res.id,
            finding_id=finding_id,
            doctor_id=current_user.id,
            verdict=verdict,
            corrected_class_id=corr_cid,
            corrected_class_name=corr_cname,
            box_x1=bx1,
            box_y1=by1,
            box_x2=bx2,
            box_y2=by2,
            note=(data.get("note") or "").strip(),
        )
        db.session.add(fb)
        db.session.commit()
        return jsonify({"success": True, "feedback_id": fb.id, "message": "Đã ghi nhận phản hồi bác sĩ cho Active Learning!"})
