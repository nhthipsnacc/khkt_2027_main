# Kiểm tra sự hiện diện và kích thước trọng số. Chỉ chạy suy luận mới kiểm tra được khả năng nạp.
"""
Phase 4 (P4-03): Đóng gói & kiểm chứng tài sản trọng số offline cho trình diễn khi không có Internet.
Sao chép/xác minh trọng số TorchXRayVision ChestX-Det PSPNet (`pspnet_chestxray_best_model_4.pth`)
từ cache người dùng vào `mo_hinh/pspnet_chestxray_best_model_4.pth` và kiểm tra đủ 3 checkpoint `best1..3.pt`.
"""
import argparse
import hashlib
import os
import shutil
import sys
from typing import Dict

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from xu_ly.anatomy import PSPNET_WEIGHTS_FILENAME

GIT_LFS_POINTER_HEADER = b"version https://git-lfs.github.com/spec/v1"
MIN_WEIGHT_SIZE_BYTES = 10_000_000  # 10 MB


# Phân biệt con trỏ Git LFS với tệp trọng số có nội dung thực.
def is_git_lfs_pointer(path: str) -> bool:
    """Phát hiện tệp chỉ là Git LFS pointer (~133 byte) chưa được `git lfs pull`."""
    if not os.path.isfile(path):
        return False
    try:
        with open(path, "rb") as f:
            head = f.read(200)
        return GIT_LFS_POINTER_HEADER in head
    except OSError:
        return False


# Phân biệt con trỏ Git LFS với tệp trọng số có nội dung thực.
def check_weight_file(path: str, min_bytes: int = MIN_WEIGHT_SIZE_BYTES) -> Dict:
    """Kiểm tra tệp trọng số thật: tồn tại, KHÔNG phải Git LFS pointer và kích thước > min_bytes (10 MB)."""
    exists = os.path.isfile(path)
    if not exists:
        return {
            "ready": False,
            "path": path,
            "size_mb": 0.0,
            "is_lfs_pointer": False,
            "error": "missing",
        }
    size_bytes = os.path.getsize(path)
    lfs_ptr = is_git_lfs_pointer(path)
    ready = bool((not lfs_ptr) and size_bytes > min_bytes)
    info: Dict = {
        "ready": ready,
        "path": path,
        "size_mb": round(size_bytes / (1024 * 1024), 2),
        "is_lfs_pointer": lfs_ptr,
    }
    if lfs_ptr:
        info["error"] = "git_lfs_pointer_not_pulled"
        info["hint"] = "Chạy 'git lfs install && git lfs pull' để tải tệp trọng số nhị phân thật."
    elif size_bytes <= min_bytes:
        info["error"] = "file_too_small"
        info["hint"] = f"Tệp trọng số nhỏ hơn ngưỡng tối thiểu {min_bytes // 1_000_000} MB (có thể hỏng hoặc chưa tải đủ)."
    return info


# Ghi đoạn đầu mã kiểm tra để nhận biết phiên bản trọng số.
def _sha256_prefix(path: str, chunk_size: int = 1024 * 1024) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()[:16]


# Kiểm kê ba bộ phát hiện và bộ phân vùng trước khi chạy ngoại tuyến.
def prefetch_offline_assets(download_if_missing: bool = False, model_dir: str = None) -> Dict:
    if model_dir is None:
        model_dir = os.path.join(BASE_DIR, "mo_hinh")
    os.makedirs(model_dir, exist_ok=True)
    dst_pspnet = os.path.join(model_dir, PSPNET_WEIGHTS_FILENAME)

    candidate_sources = [
        os.path.join(os.path.expanduser("~"), ".torchxrayvision", "models_data", PSPNET_WEIGHTS_FILENAME),
        os.path.join(os.environ.get("TORCHXRAYVISION_CACHE", ""), PSPNET_WEIGHTS_FILENAME),
        os.path.join(os.environ.get("TORCHXRAYVISION_CACHE", ""), "models_data", PSPNET_WEIGHTS_FILENAME),
    ]

    status = {"pspnet": {}, "detectors": {}}

    psp_check = check_weight_file(dst_pspnet, min_bytes=MIN_WEIGHT_SIZE_BYTES)
    if psp_check["ready"]:
        status["pspnet"] = {
            **psp_check,
            "action": "already_present",
            "sha256_prefix": _sha256_prefix(dst_pspnet),
        }
    else:
        # Nếu thiếu trọng số phân vùng, thử nguồn cục bộ trước khi tải qua mạng.
        copied = False
        for src in candidate_sources:
            if src and check_weight_file(src, min_bytes=MIN_WEIGHT_SIZE_BYTES)["ready"]:
                shutil.copy2(src, dst_pspnet)
                status["pspnet"] = {
                    **check_weight_file(dst_pspnet, min_bytes=MIN_WEIGHT_SIZE_BYTES),
                    "action": "copied_from_local_cache",
                    "source": src,
                    "sha256_prefix": _sha256_prefix(dst_pspnet),
                }
                copied = True
                break

        if not copied and download_if_missing:
            try:
                import torchxrayvision as xrv
                xrv.baseline_models.chestx_det.PSPNet(cache_dir=model_dir)
                post_check = check_weight_file(dst_pspnet, min_bytes=MIN_WEIGHT_SIZE_BYTES)
                status["pspnet"] = {
                    **post_check,
                    "action": "downloaded_to_model_dir",
                    "sha256_prefix": _sha256_prefix(dst_pspnet) if post_check["ready"] else "",
                }
            except Exception as e:
                status["pspnet"] = {"ready": False, "action": "download_failed", "error": str(e)}
        elif not copied:
            status["pspnet"] = {
                **psp_check,
                "action": "lfs_pointer_not_pulled" if psp_check.get("is_lfs_pointer") else "missing_locally",
                "expected_path": dst_pspnet,
                "hint": psp_check.get("hint") or "Chạy 'git lfs pull' hoặc chạy với --download khi có mạng.",
            }

    for fname in ("best1.pt", "best2.pt", "best3.pt"):
        p = os.path.join(model_dir, fname)
        status["detectors"][fname] = check_weight_file(p, min_bytes=MIN_WEIGHT_SIZE_BYTES)

    # Tổng hợp tình trạng trọng số của cả bộ phát hiện và bộ phân vùng.
    status["all_offline_assets_ready"] = bool(
        status["pspnet"].get("ready") and all(v["ready"] for v in status["detectors"].values())
    )
    return status


# Kiểm tra sự hiện diện và kích thước trọng số. Chỉ chạy suy luận mới kiểm tra được khả năng nạp.
def main():
    parser = argparse.ArgumentParser(description="Đóng gói và kiểm chứng trọng số Offline (P4-03)")
    parser.add_argument("--download", action="store_true", help="Tải PSPNet trực tiếp vào mo_hinh/ nếu chưa có trong cache")
    args = parser.parse_args()

    res = prefetch_offline_assets(download_if_missing=args.download)
    import json
    print(json.dumps(res, ensure_ascii=False, indent=2))
    if not res["all_offline_assets_ready"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
