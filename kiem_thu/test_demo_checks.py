# Kiểm thử: Đăng ký, quyền quản trị, phản hồi, ghép khung và con trỏ trọng số.
import os
import re
import pytest
from PIL import Image
from werkzeug.security import generate_password_hash

os.environ["SKIP_MODEL_LOAD"] = "1"

from app import create_app
from models import DiagnosisResult, Finding, Patient, User, Visit, db
from cong_cu.evaluate import evaluate_predictions

from cong_cu.prefetch_assets import check_weight_file, is_git_lfs_pointer, prefetch_offline_assets


# Đọc mã bảo vệ từ HTML để mô phỏng thao tác gửi biểu mẫu.
def _extract_csrf(html: str) -> str:
    m = re.search(r'<meta\s+name="csrf-token"\s+content="([^"]+)"', html)
    if m:
        return m.group(1)
    m2 = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html)
    return m2.group(1) if m2 else ""


@pytest.fixture
def app_and_client(tmp_path, monkeypatch):
    monkeypatch.setenv("OFFLINE_DEMO_AUTH", "1")
    db_file = tmp_path / "reg_test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    app = create_app(load_models_on_start=False)
    app.config["TESTING"] = True
    app.config["STORAGE_FOLDER"] = str(tmp_path / "luu_tru")
    app.config["UPLOAD_FOLDER"] = str(tmp_path / "luu_tru" / "tai_len")
    app.config["RESULT_FOLDER"] = str(tmp_path / "luu_tru" / "ket_qua")
    app.config["XAI_FOLDER"] = str(tmp_path / "luu_tru" / "giai_thich")
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(app.config["RESULT_FOLDER"], exist_ok=True)
    os.makedirs(app.config["XAI_FOLDER"], exist_ok=True)

    img_path = os.path.join(app.config["UPLOAD_FOLDER"], "reg_cxr.png")
    Image.new("RGB", (512, 512), color=(100, 100, 100)).save(img_path)

    with app.app_context():
        u = User(
            username="dr_reg",
            email="dr_reg@example.com",
            password=generate_password_hash("secret123"),
            full_name="BS. Regression",
            is_verified=True,
        )
        db.session.add(u)
        db.session.commit()

        p = Patient(
            unique_id="REG001",
            name="BN Regression",
            dob="01/01/1980",
            age=46,
            gender="Nam",
            address="",
            doctor_id=u.id,
        )
        db.session.add(p)
        db.session.flush()

        v = Visit(patient_id=p.id, symptoms="Ho khan", triage_level=2, triage_score=65.0)
        db.session.add(v)
        db.session.flush()

        r = DiagnosisResult(
            image_name="reg_cxr.png",
            result_path="uploads/reg_cxr.png",
            original_path="uploads/reg_cxr.png",
            ai_result="Pneumothorax",
            confidence=0.77,
            is_warning=True,
            max_severity=3,
            visit_id=v.id,
        )
        db.session.add(r)
        db.session.flush()

        f_kwargs = dict(
            result_id=r.id,
            class_id=7,
            class_name="Pneumothorax",
            class_name_vi="Tràn khí màng phổi",
            confidence=0.52,
            x1=50, y1=60, x2=220, y2=260,
            consensus_count=2, total_models=3,
            contributing_models="RT-DETR-L, YOLOv8m",
            severity=3,
            anatomical_region="Đỉnh phổi phải",
        )
        if hasattr(Finding, "calibrated_prob"):
            f_kwargs["calibrated_prob"] = 0.81
        f = Finding(**f_kwargs)
        db.session.add(f)
        db.session.commit()

    return app


# Tình huống kiểm tra: /admin/ phải redirect hoặc trả 403 đối với người dùng chưa đăng nhập và bác sĩ thường.
def test_admin_blocks_unauthenticated_and_non_admin_users(app_and_client):
    """/admin/ phải redirect hoặc trả 403 đối với người dùng chưa đăng nhập và bác sĩ thường."""
    with app_and_client.test_client() as c:
        # 1. Chưa đăng nhập
        r_anon = c.get("/admin/", follow_redirects=False)
        assert r_anon.status_code in (301, 302, 401, 403), f"Unauthenticated /admin/ returned {r_anon.status_code}"

        # 2. Bác sĩ thường (không phải admin)
        csrf = _extract_csrf(c.get("/").get_data(as_text=True))
        c.post("/", data={"username": "dr_reg", "password": "secret123", "csrf_token": csrf})
        assert c.get("/dashboard").status_code == 200
        r_user = c.get("/admin/", follow_redirects=False)
        assert r_user.status_code in (301, 302, 403), f"Non-admin /admin/ returned {r_user.status_code}"


# Tình huống kiểm tra: /register phải từ chối mật khẩu rỗng hoặc < 6 ký tự (không tạo tài khoản).
def test_register_rejects_empty_and_short_passwords(app_and_client):
    """/register phải từ chối mật khẩu rỗng hoặc < 6 ký tự (không tạo tài khoản)."""
    with app_and_client.test_client() as c:
        for bad_pw, uname in (("", "empty_pw_user"), ("12345", "short_pw_user")):
            reg_html = c.get("/register").get_data(as_text=True)
            csrf = _extract_csrf(reg_html)
            resp = c.post(
                "/register",
                data={
                    "csrf_token": csrf,
                    "username": uname,
                    "email": f"{uname}@local.test",
                    "password": bad_pw,
                    "full_name": "BS. Bad PW",
                    "dob_d": "01", "dob_m": "01", "dob_y": "1990",
                    "skip_email_verify": "1",
                },
                follow_redirects=True,
            )
            assert resp.status_code in (200, 400)
            with app_and_client.app_context():
                assert User.query.filter_by(username=uname).first() is None


# Tình huống kiểm tra: /settings và /api/result/<id>/feedback trả về 400/redirect (KHÔNG 500) khi dữ liệu đầu vào sai kiểu.
def test_settings_and_feedback_handle_invalid_inputs_without_500(app_and_client):
    """/settings và /api/result/<id>/feedback trả về 400/redirect (KHÔNG 500) khi dữ liệu đầu vào sai kiểu."""
    with app_and_client.test_client() as c:
        csrf = _extract_csrf(c.get("/").get_data(as_text=True))
        c.post("/", data={"username": "dr_reg", "password": "secret123", "csrf_token": csrf})

        dash_csrf = _extract_csrf(c.get("/dashboard").get_data(as_text=True))

        # 1. /settings với ai_confidence không hợp lệ ("not_a_number" và "999")
        for bad_conf in ("not_a_number", "999", "-5"):
            r_set = c.post(
                "/settings",
                data={"csrf_token": dash_csrf, "action": "update_ai", "ai_confidence": bad_conf},
                follow_redirects=False,
            )
            assert r_set.status_code in (302, 400), f"/settings with ai_confidence={bad_conf} returned {r_set.status_code}"

        # 2. /api/result/1/feedback với corrected_class_id không hợp lệ
        r_fb_cid = c.post(
            "/api/result/1/feedback",
            json={"verdict": "wrong_class", "finding_id": 1, "corrected_class_id": "invalid_int"},
            headers={"X-CSRFToken": dash_csrf},
        )
        assert r_fb_cid.status_code == 400

        # 3. /api/result/1/feedback với bbox không phải số
        r_fb_bbox = c.post(
            "/api/result/1/feedback",
            json={"verdict": "missed_lesion", "corrected_class_id": 4, "bbox": ["x", "y", "z", "w"]},
            headers={"X-CSRFToken": dash_csrf},
        )
        assert r_fb_bbox.status_code == 400


# Tình huống kiểm tra: [C5.1] Trên cùng 1 vùng chồng lấn có 2 GT khác lớp:
def test_multilabel_evaluator_matches_overlapping_same_class_without_cross_class_theft():
    """
    [C5.1] Trên cùng 1 vùng chồng lấn có 2 GT khác lớp:
      - GT lớp 5 (Pleural effusion): [100, 100, 300, 300]
      - GT lớp 6 (Pleural thickening): [105, 105, 305, 305]
    Dự đoán lớp 5 ở [104, 104, 304, 304] có IoU với GT lớp 6 (~0.98) CAO HƠN GT lớp 5 (~0.92).
    Matcher cũ chọn best_g xuyên lớp -> gán nhầm vào GT lớp 6 -> báo FP & FN!
    Matcher đã sửa phải lọc `gc == pc` TRƯỚC khi chọn best_g -> đạt TP=1, FP=0, FN=0 cho cả 2 lớp!
    """
    gt_by_image = {
        "img_overlap": [
            (5, [100.0, 100.0, 300.0, 300.0]),  # Pleural effusion
            (6, [105.0, 105.0, 305.0, 305.0]),  # Pleural thickening
        ]
    }
    preds_by_image = {
        "img_overlap": [
            (5, 0.85, [104.0, 104.0, 304.0, 304.0]),  # IoU với GT 6 > IoU với GT 5
            (6, 0.80, [101.0, 101.0, 301.0, 301.0]),  # IoU với GT 5 > IoU với GT 6
        ]
    }
    res = evaluate_predictions(
        gt_by_image=gt_by_image,
        preds_rank_by_image=preds_by_image,
        preds_op_by_image=preds_by_image,
        preds_prob_by_image=preds_by_image,
        match_iou_thr=0.50,
    )
    # Đối chiếu đầu ra thực tế với điều kiện mong đợi của ca này.
    assert res["precision"] == pytest.approx(1.0, abs=1e-4)
    assert res["recall"] == pytest.approx(1.0, abs=1e-4)
    assert res["f1"] == pytest.approx(1.0, abs=1e-4)


# Tình huống kiểm tra: Tệp 133-byte Git LFS pointer phải bị đánh dấu ready=False và is_lfs_pointer=True.
def test_prefetch_assets_detects_git_lfs_pointer_as_not_ready(tmp_path):
    """Tệp 133-byte Git LFS pointer phải bị đánh dấu ready=False và is_lfs_pointer=True."""
    lfs_content = (
        "version https://git-lfs.github.com/spec/v1\n"
        "oid sha256:4d7a214614ab2935c943f9e0ff69d22eadbb8f32b1258daaa5e2ca24d17e2393\n"
        "size 66402304\n"
    )
    for fname in ("best1.pt", "best2.pt", "best3.pt", "pspnet_chestxray_best_model_4.pth"):
        p = tmp_path / fname
        p.write_text(lfs_content, encoding="utf-8")
        assert is_git_lfs_pointer(str(p)) is True
        chk = check_weight_file(str(p))
        assert chk["ready"] is False
        assert chk["is_lfs_pointer"] is True
        assert chk["error"] == "git_lfs_pointer_not_pulled"

    status = prefetch_offline_assets(download_if_missing=False, model_dir=str(tmp_path))
    # Đối chiếu đầu ra thực tế với điều kiện mong đợi của ca này.
    assert status["all_offline_assets_ready"] is False
    for fname in ("best1.pt", "best2.pt", "best3.pt"):
        assert status["detectors"][fname]["ready"] is False
        assert status["detectors"][fname]["is_lfs_pointer"] is True
