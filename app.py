# Lắp ứng dụng Flask, nạp cấu hình, giới hạn quyền truy cập và đăng ký các nhóm URL.
import os
import secrets
from datetime import timedelta
from dotenv import load_dotenv
from flask import Flask, abort, redirect, request, send_from_directory, url_for
from flask_admin import Admin, AdminIndexView
from flask_admin.contrib.sqla import ModelView
from flask_login import LoginManager, current_user, login_required
from flask_mail import Mail
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect
from sqlalchemy import or_
from werkzeug.security import generate_password_hash

from xu_ly.config_loader import BASE_DIR, load_config
from xu_ly.inference import ENGINE
from models import (
    DiagnosisResult,
    DoctorFeedback,
    Finding,
    Patient,
    User,
    UserSettings,
    Visit,
    db,
    ensure_schema_upgraded,
)
from dieu_huong.analytics import register_analytics_routes
from dieu_huong.auth import offline_demo_configured, register_auth_routes
from dieu_huong.diagnosis import register_diagnosis_routes
from dieu_huong.helpers import build_media_url, load_address_data
from dieu_huong.patients import register_patient_routes
from dieu_huong.settings import register_settings_routes

load_dotenv()

csrf = CSRFProtect()


# Lấy khóa ký phiên từ môi trường hoặc tệp riêng. Giữ cùng khóa sau khi khởi động lại.
def _load_or_create_secret_key() -> str:
    env_key = os.environ.get("SECRET_KEY", "").strip()
    if env_key:
        return env_key
    instance_dir = os.path.join(BASE_DIR, "noi_bo")
    os.makedirs(instance_dir, exist_ok=True)
    key_file = os.path.join(instance_dir, ".secret_key")
    if os.path.exists(key_file):
        try:
            with open(key_file, "r", encoding="utf-8") as f:
                stored = f.read().strip()
            if len(stored) >= 32:
                return stored
        except OSError:
            pass
    new_key = secrets.token_hex(32)
    try:
        with open(key_file, "w", encoding="utf-8") as f:
            f.write(new_key)
    except OSError:
        pass
    return new_key


# Chỉ cho tài khoản quản trị đã đăng nhập truy cập khu vực này.
class SecureAdminIndexView(AdminIndexView):
    def is_accessible(self):
        return current_user.is_authenticated and bool(getattr(current_user, "is_admin", False))

    # Chuyển người thiếu quyền về màn hình đăng nhập.
    def inaccessible_callback(self, name, **kwargs):
        return redirect(url_for("login", next=request.url))


# Chỉ cho tài khoản quản trị đã đăng nhập truy cập khu vực này.
class SecureAdminModelView(ModelView):
    def is_accessible(self):
        return current_user.is_authenticated and bool(getattr(current_user, "is_admin", False))

    # Chuyển người thiếu quyền về màn hình đăng nhập.
    def inaccessible_callback(self, name, **kwargs):
        return redirect(url_for("login", next=request.url))


# Xử lý trường tài khoản khi quản trị viên chỉnh sửa dữ liệu.
class UserAdminView(SecureAdminModelView):
    column_list = ("username", "email", "full_name", "workplace", "is_verified", "is_admin")
    form_columns = ("username", "email", "password", "full_name", "workplace", "is_verified", "is_admin")

    # Xử lý trường tài khoản khi quản trị viên chỉnh sửa dữ liệu.
    def on_model_change(self, form, model, is_created):
        if form.password.data and not form.password.data.startswith(("scrypt:", "pbkdf2:")):
            model.password = generate_password_hash(form.password.data)


# Tạo ứng dụng với tùy chọn hoãn nạp trọng số để kiểm tra giao diện riêng.
def create_app(load_models_on_start: bool = True) -> Flask:
    cfg = load_config()
    app_cfg = cfg.get("app", {})

    # Tên thư mục trên đĩa độc lập với đường dẫn /static mà trình duyệt gọi.
    app = Flask(
        __name__, template_folder="giao_dien", static_folder="tai_nguyen",
        static_url_path="/static", instance_path=os.path.join(BASE_DIR, "noi_bo"),
    )

    # Chuyển tiền tố logo cũ sang thư mục mới mà không sửa hồ sơ.
    @app.url_defaults
    def ten_bieu_trung(endpoint, values):
        # Tài khoản cũ lưu tiền tố logos/ trong cơ sở dữ liệu.
        if endpoint == "static" and str(values.get("filename", "")).startswith("logos/"):
            values["filename"] = "bieu_trung/" + values["filename"][6:]
    app.config["SECRET_KEY"] = _load_or_create_secret_key()
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///database.db")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["MAX_CONTENT_LENGTH"] = int(app_cfg.get("max_upload_mb", 100)) * 1024 * 1024
    app.config["STORAGE_FOLDER"] = os.path.join(BASE_DIR, "luu_tru")
    app.config["UPLOAD_FOLDER"] = os.path.join(app.config["STORAGE_FOLDER"], "tai_len")
    app.config["RESULT_FOLDER"] = os.path.join(app.config["STORAGE_FOLDER"], "ket_qua")
    app.config["XAI_FOLDER"] = os.path.join(app.config["STORAGE_FOLDER"], "giai_thich")
    app.config["LOGO_FOLDER"] = os.path.join(BASE_DIR, "tai_nguyen", "bieu_trung")
    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(minutes=60)
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["REMEMBER_COOKIE_HTTPONLY"] = True
    app.config["REMEMBER_COOKIE_SAMESITE"] = "Lax"

    app.config["MAIL_SERVER"] = os.environ.get("MAIL_SERVER", "smtp.gmail.com")
    app.config["MAIL_PORT"] = int(os.environ.get("MAIL_PORT", 587))
    app.config["MAIL_USE_TLS"] = True
    app.config["MAIL_USERNAME"] = os.environ.get("MAIL_USERNAME", "")
    app.config["MAIL_PASSWORD"] = os.environ.get("MAIL_PASSWORD", "")

    for folder in (
        app.config["STORAGE_FOLDER"],
        app.config["UPLOAD_FOLDER"],
        app.config["RESULT_FOLDER"],
        app.config["XAI_FOLDER"],
        app.config["LOGO_FOLDER"],
    ):
        os.makedirs(folder, exist_ok=True)

    db.init_app(app)
    Migrate(app, db)
    mail = Mail(app)
    csrf.init_app(app)

    app.jinja_env.globals["media_url"] = build_media_url

    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = "login"

    # Khôi phục tài khoản từ mã lưu trong phiên.
    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    admin = Admin(app, name="Hệ Thống Quản Lý AI Medical", index_view=SecureAdminIndexView())
    admin.add_view(UserAdminView(User, db, name="Người dùng"))
    admin.add_view(SecureAdminModelView(Patient, db, name="Bệnh nhân"))
    admin.add_view(SecureAdminModelView(Visit, db, name="Lượt khám"))
    admin.add_view(SecureAdminModelView(DiagnosisResult, db, name="Kết quả AI"))
    admin.add_view(SecureAdminModelView(Finding, db, name="Tổn thương"))
    admin.add_view(SecureAdminModelView(DoctorFeedback, db, name="Phản hồi BS"))
    admin.add_view(SecureAdminModelView(UserSettings, db, name="Cài đặt AI"))

    load_address_data()
    ensure_schema_upgraded(app)

    register_auth_routes(app, mail)
    register_diagnosis_routes(app)
    register_patient_routes(app)
    register_settings_routes(app)
    register_analytics_routes(app)

    # Kiểm tra người sở hữu qua lần khám trước khi trả nội dung ảnh.
    @app.route("/media/<kind>/<path:filename>")
    @login_required
    def serve_protected_media(kind, filename):
        """Phục vụ tệp ảnh y khoa trong luu_tru/ có xác thực và kiểm tra quyền sở hữu bác sĩ (chống lộ ảnh công khai & IDOR)."""
        folder_map = {
            "uploads": app.config["UPLOAD_FOLDER"],
            "results": app.config["RESULT_FOLDER"],
            "xai": app.config["XAI_FOLDER"],
        }
        if kind not in folder_map:
            abort(404)

        norm_fname = (filename or "").replace("\\", "/").lstrip("/")
        if not norm_fname or ".." in norm_fname.split("/") or norm_fname.startswith("/"):
            abort(404)

        rel_key = f"{kind}/{norm_fname}"

        # Kiểm tra quyền sở hữu trên toàn bộ cột tệp của DiagnosisResult thuộc bác sĩ hiện tại
        owned_res = (
            DiagnosisResult.query.join(Visit)
            .join(Patient)
            .filter(
                Patient.doctor_id == current_user.id,
                or_(
                    DiagnosisResult.original_path == rel_key,
                    DiagnosisResult.clahe_path == rel_key,
                    DiagnosisResult.result_path == rel_key,
                    DiagnosisResult.consensus_map_path == rel_key,
                    DiagnosisResult.xai_heatmap_path == rel_key,
                    DiagnosisResult.gradcam_path == rel_key,
                    DiagnosisResult.source_dicom_path == rel_key,
                    DiagnosisResult.per_model_xai_json.contains(rel_key),
                ),
            )
            .first()
        )
        # Xác minh chính xác giá trị trong JSON per_model_xai nếu chỉ khớp qua contains()
        is_owner = False
        if owned_res is not None:
            direct_paths = {
                owned_res.original_path,
                owned_res.clahe_path,
                owned_res.result_path,
                owned_res.consensus_map_path,
                owned_res.xai_heatmap_path,
                owned_res.gradcam_path,
                owned_res.source_dicom_path,
            }
            if rel_key in direct_paths or rel_key in set((owned_res.per_model_xai or {}).values()):
                is_owner = True

        if not is_owner:
            # Kiểm tra thêm bảng Finding (xai_path, gradcam_path)
            owned_finding = (
                Finding.query.join(DiagnosisResult)
                .join(Visit)
                .join(Patient)
                .filter(
                    Patient.doctor_id == current_user.id,
                    or_(Finding.xai_path == rel_key, Finding.gradcam_path == rel_key),
                )
                .first()
            )
            if owned_finding is not None:
                is_owner = True

        if not is_owner:
            abort(403)

        target_dir = folder_map[kind]
        abs_target = os.path.abspath(os.path.join(target_dir, norm_fname))
        if not abs_target.startswith(os.path.abspath(target_dir) + os.sep) or not os.path.isfile(abs_target):
            abort(404)

        resp = send_from_directory(target_dir, norm_fname)
        resp.headers["Cache-Control"] = "private, no-store"
        return resp

    if load_models_on_start:
        ENGINE.load_models()

    return app


app = create_app(load_models_on_start=(os.environ.get("SKIP_MODEL_LOAD", "0") != "1"))


if __name__ == "__main__":
    cfg = load_config().get("app", {})
    # QUAN TRỌNG: use_reloader=False để tránh Flask tạo 2 process nạp trùng model làm tràn RTX A1000 4GB VRAM!
    app.run(
        host="127.0.0.1" if offline_demo_configured() else os.environ.get("FLASK_HOST", cfg.get("host", "127.0.0.1")),
        port=int(os.environ.get("FLASK_PORT", cfg.get("port", 5001))),
        debug=bool(cfg.get("debug", False)),
        use_reloader=False,
    )
