# Đọc cấu hình chung và danh mục trọng số từ hai tệp YAML.
import os
import yaml
from copy import deepcopy

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(BASE_DIR, "config.yaml")
REGISTRY_PATH = os.path.join(BASE_DIR, "mo_hinh", "registry.yaml")

_CONFIG_CACHE = None
_REGISTRY_CACHE = None


# Đọc YAML khi chưa có trong bộ nhớ hoặc khi được yêu cầu nạp lại.
def load_config(reload: bool = False) -> dict:
    global _CONFIG_CACHE
    if _CONFIG_CACHE is None or reload:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            _CONFIG_CACHE = yaml.safe_load(f) or {}
    return deepcopy(_CONFIG_CACHE)


# Đọc YAML khi chưa có trong bộ nhớ hoặc khi được yêu cầu nạp lại.
def load_registry(reload: bool = False) -> dict:
    global _REGISTRY_CACHE
    if _REGISTRY_CACHE is None or reload:
        with open(REGISTRY_PATH, "r", encoding="utf-8") as f:
            _REGISTRY_CACHE = yaml.safe_load(f) or {}
    return deepcopy(_REGISTRY_CACHE)


# Ghi cấu hình trọng số cho các lần chạy sau.
def save_registry(registry_data: dict) -> None:
    global _REGISTRY_CACHE
    os.makedirs(os.path.dirname(REGISTRY_PATH), exist_ok=True)
    with open(REGISTRY_PATH, "w", encoding="utf-8") as f:
        yaml.safe_dump(registry_data, f, allow_unicode=True, sort_keys=False)
    _REGISTRY_CACHE = deepcopy(registry_data)


# Tra tên và thuộc tính bằng mã lớp nội bộ, không dùng trực tiếp mã Kaggle.
def get_class_info(class_id: int) -> dict:
    cfg = load_config()
    classes = cfg.get("classes", {})
    info = classes.get(int(class_id)) or classes.get(str(class_id))
    if info:
        return info
    return {
        "name": f"Class_{class_id}",
        "name_vi": f"Bất thường #{class_id}",
        "severity": 1,
        "severity_label": "Lưu ý lâm sàng",
        "default_threshold": 0.25,
        "clinical_note": "",
    }


# Tra tên và thuộc tính bằng mã lớp nội bộ, không dùng trực tiếp mã Kaggle.
def get_all_classes() -> dict:
    cfg = load_config()
    raw = cfg.get("classes", {})
    return {int(k): v for k, v in raw.items()}



# Mã lựa chọn gắn với từng lượt khám, không thay đổi cấu hình GPU dùng chung.
# Dùng đúng khóa trong registry.yaml, không nhận đường dẫn trọng số từ trình duyệt.
MODEL_GROUPS = {
    "deep_ensemble": ("rtdetr_l", "yolov8m", "yolo11m"),
    "rtdetr_l": ("rtdetr_l",),
    "yolov8m": ("yolov8m",),
    "yolo11m": ("yolo11m",),
}


def model_label(mode):
    """Đọc cả mã fast của hồ sơ cũ để hiển thị đúng tên mô hình."""
    if mode == "deep_ensemble":
        return "Kết hợp 3 mô hình"
    key = "yolov8m" if mode == "fast" else mode
    return load_registry()["models"].get(key, {}).get("display_name", "Không rõ mô hình")


def available_modes(loaded_keys):
    """Chỉ cho phép cấu hình có đủ mô hình đã nạp thành công."""
    return {mode: model_label(mode) for mode, keys in MODEL_GROUPS.items()
            if set(keys).issubset(loaded_keys)}
