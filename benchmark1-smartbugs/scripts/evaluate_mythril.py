import csv
import json
import os
import statistics
from collections import defaultdict

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_FILE = os.path.join(BASE_DIR, "mythril_results_69.json")
OUTPUT_MD = os.path.join(BASE_DIR, "mythril_metrics_69.md")
OUTPUT_CSV = os.path.join(BASE_DIR, "mythril_metrics_69.csv")

# 10 nhóm lỗ hổng chuẩn DASP Top 10 trong SmartBugs Curated
DASP_CATEGORIES = [
    "access_control",
    "arithmetic",
    "bad_randomness",
    "denial_of_service",
    "front_running",
    "reentrancy",
    "short_addresses",
    "time_manipulation",
    "unchecked_low_level_calls",
    "other",
]

# Ánh xạ mã SWC của Mythril -> 10 nhóm DASP Top 10 (tham chiếu SmartBugs ICSE 2020)
MYTHRIL_TO_DASP = {
    # access_control
    "SWC-105": "access_control",  # Unprotected Ether Withdrawal
    "SWC-106": "access_control",  # Unprotected SELFDESTRUCT Instruction
    "SWC-112": "access_control",  # Delegatecall to Untrusted Callee
    "SWC-115": "access_control",  # Authorization through tx.origin
    "SWC-124": "access_control",  # Write to Arbitrary Storage Location
    # arithmetic
    "SWC-101": "arithmetic",  # Integer Overflow and Underflow
    # bad_randomness
    "SWC-120": "bad_randomness",  # Weak Sources of Randomness from Chain Attributes
    # denial_of_service
    "SWC-113": "denial_of_service",  # DoS with Failed Call
    "SWC-128": "denial_of_service",  # DoS With Block Gas Limit
    # front_running
    "SWC-114": "front_running",  # Transaction Order Dependence
    # reentrancy
    "SWC-107": "reentrancy",  # Reentrancy
    # time_manipulation
    "SWC-116": "time_manipulation",  # Block values as a proxy for time
    # unchecked_low_level_calls
    "SWC-104": "unchecked_low_level_calls",  # Unchecked Call Return Value
    # other
    "SWC-110": "other",  # Assert Violation
    "SWC-123": "other",  # Requirement Violation
    "SWC-127": "other",  # Arbitrary Jump with Function Type Variable
}


def compute_prf(tp: int, fp: int, fn: int) -> tuple[float, float, float]:
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    return precision, recall, f1


def evaluate_contract_level(results: list[dict]) -> dict[str, dict]:
    """Đánh giá mức Contract/Category-level (chuẩn ICSE 2020):
    Mỗi cặp (contract, category) được tính 1 lần là TP, FP hoặc FN.
    """
    counts = {cat: {"tp": 0, "fp": 0, "fn": 0} for cat in DASP_CATEGORIES}

    for r in results:
        gt_cats = {v["category"] for v in r.get("ground_truth", []) if v.get("category") in counts}
        pred_cats = {
            MYTHRIL_TO_DASP[f["check"]]
            for f in r.get("findings", [])
            if f.get("check") in MYTHRIL_TO_DASP
        }

        for cat in DASP_CATEGORIES:
            in_gt = cat in gt_cats
            in_pred = cat in pred_cats
            if in_gt and in_pred:
                counts[cat]["tp"] += 1
            elif in_gt and not in_pred:
                counts[cat]["fn"] += 1
            elif not in_gt and in_pred:
                counts[cat]["fp"] += 1

    return counts


def evaluate_line_level(results: list[dict], line_tolerance: int = 0) -> dict[str, dict]:
    """Đánh giá mức Line-level:
    Một lỗ hổng trong ground_truth được tính là TP nếu có ít nhất 1 finding cùng category
    có dòng giao nhau (trong phạm vi sai số ±line_tolerance).
    """
    counts = {cat: {"tp": 0, "fp": 0, "fn": 0} for cat in DASP_CATEGORIES}

    for r in results:
        gt_by_cat = defaultdict(list)
        for v in r.get("ground_truth", []):
            cat = v.get("category")
            if cat in counts:
                gt_by_cat[cat].append(set(v.get("lines", [])))

        pred_by_cat = defaultdict(list)
        for f in r.get("findings", []):
            cat = MYTHRIL_TO_DASP.get(f.get("check"))
            if cat in counts:
                pred_by_cat[cat].append(set(f.get("lines", [])))

        for cat in DASP_CATEGORIES:
            gts = gt_by_cat[cat]
            preds = pred_by_cat[cat]

            matched_preds = set()
            for gt_lines in gts:
                expanded_gt = {
                    line + delta
                    for line in gt_lines
                    for delta in range(-line_tolerance, line_tolerance + 1)
                }
                hit = False
                for idx, pred_lines in enumerate(preds):
                    if expanded_gt & pred_lines:
                        hit = True
                        matched_preds.add(idx)
                if hit:
                    counts[cat]["tp"] += 1
                else:
                    counts[cat]["fn"] += 1

            counts[cat]["fp"] += len(preds) - len(matched_preds)

    return counts


def build_table_rows(counts: dict[str, dict]) -> list[dict]:
    rows = []
    total_tp = total_fp = total_fn = 0
    macro_p, macro_r, macro_f1 = [], [], []

    for cat in DASP_CATEGORIES:
        tp = counts[cat]["tp"]
        fp = counts[cat]["fp"]
        fn = counts[cat]["fn"]
        p, r, f1 = compute_prf(tp, fp, fn)
        rows.append(
            {
                "category": cat,
                "gt_total": tp + fn,
                "tp": tp,
                "fp": fp,
                "fn": fn,
                "precision": p,
                "recall": r,
                "f1": f1,
            }
        )
        total_tp += tp
        total_fp += fp
        total_fn += fn
        if (tp + fn) > 0:
            macro_p.append(p)
            macro_r.append(r)
            macro_f1.append(f1)

    micro_p, micro_r, micro_f1 = compute_prf(total_tp, total_fp, total_fn)
    rows.append(
        {
            "category": "OVERALL (Micro)",
            "gt_total": total_tp + total_fn,
            "tp": total_tp,
            "fp": total_fp,
            "fn": total_fn,
            "precision": micro_p,
            "recall": micro_r,
            "f1": micro_f1,
        }
    )
    rows.append(
        {
            "category": "OVERALL (Macro)",
            "gt_total": total_tp + total_fn,
            "tp": total_tp,
            "fp": total_fp,
            "fn": total_fn,
            "precision": statistics.mean(macro_p) if macro_p else 0.0,
            "recall": statistics.mean(macro_r) if macro_r else 0.0,
            "f1": statistics.mean(macro_f1) if macro_f1 else 0.0,
        }
    )
    return rows


def format_markdown_table(rows: list[dict]) -> str:
    lines = [
        "| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        is_overall = r["category"].startswith("OVERALL")
        cat_str = f"**{r['category']}**" if is_overall else r["category"]
        lines.append(
            f"| {cat_str} | {r['gt_total']} | {r['tp']} | {r['fp']} | {r['fn']} "
            f"| {r['precision']*100:.1f}% | {r['recall']*100:.1f}% | {r['f1']*100:.1f}% |"
        )
    return "\n".join(lines)


def main():
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    results = data["results"]
    durations = [r["duration_sec"] for r in results if r.get("status") == "success"]

    contract_rows = build_table_rows(evaluate_contract_level(results))
    line_rows = build_table_rows(evaluate_line_level(results, line_tolerance=0))

    perf_summary = (
        f"- **Tổng số contracts:** {data['total_contracts']} "
        f"(Success: {data['stats']['success']}, Error: {data['stats']['error']}, Timeout: {data['stats']['timeout']})\n"
        f"- **Tổng thời gian chạy:** {data['total_duration_sec']:.2f}s\n"
        f"- **Thời gian / contract:** Trung bình {statistics.mean(durations):.3f}s | "
        f"Trung vị {statistics.median(durations):.3f}s | "
        f"Min {min(durations):.3f}s | Max {max(durations):.3f}s"
    )

    md_content = (
        "# Kết quả đánh giá Mythril trên SmartBugs Curated (ICSE 69)\n\n"
        "## 1. Thống kê hiệu năng\n"
        f"{perf_summary}\n\n"
        "## 2. Metrics mức Contract / Category-level (chuẩn ICSE 2020)\n"
        f"{format_markdown_table(contract_rows)}\n\n"
        "## 3. Metrics mức Line-level (khớp chính xác dòng)\n"
        f"{format_markdown_table(line_rows)}\n"
    )

    with open(OUTPUT_MD, "w", encoding="utf-8") as f:
        f.write(md_content)

    with open(OUTPUT_CSV, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Level", "Category", "GT", "TP", "FP", "FN", "Precision", "Recall", "F1"])
        for level_name, rows in [("contract", contract_rows), ("line", line_rows)]:
            for r in rows:
                writer.writerow(
                    [
                        level_name,
                        r["category"],
                        r["gt_total"],
                        r["tp"],
                        r["fp"],
                        r["fn"],
                        f"{r['precision']:.4f}",
                        f"{r['recall']:.4f}",
                        f"{r['f1']:.4f}",
                    ]
                )

    print(md_content)
    print(f"Đã xuất báo cáo Markdown: {OUTPUT_MD}")
    print(f"Đã xuất bảng CSV:         {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
