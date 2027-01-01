# Kiểm tra số học trên các bảng đã xuất, không chạy lại mô hình.
"""Check arithmetic in the supplementary tables, without running inference."""
import csv
from pathlib import Path

def rows(name):
    with Path(__file__).with_name(name + ".csv").open(encoding="utf-8") as src:
        return list(csv.DictReader(src))

models = {r["model"]: r for r in rows("detection")}
assert len(models) == 5
for row in models.values():
    tp, fp, fn = (int(row[k]) for k in ("tp", "fp", "fn"))
    assert tp + fn == 412
    assert round(tp / (tp + fp), 4) == float(row["precision"])
    assert round(tp / (tp + fn), 4) == float(row["recall"])
    assert round(2 * tp / (2 * tp + fp + fn), 4) == float(row["f1"])
on, off = rows("clahe")
assert on["val97_f1"] == models["ensemble_3m_fixed_c2"]["f1"]
assert round(100 * (float(on["val97_f1"]) - float(off["val97_f1"])), 2) == 6.95
gpu = {r["key"]: float(r["bs1_mean_ms"]) for r in rows("gpu")}
assert round(100 * (1 - gpu["ensemble_3m_gpu_locked"] / gpu["ensemble_3m_swap"]), 1) == 46.7
print("OK: 5 detection rows, CLAHE and GPU deltas")
