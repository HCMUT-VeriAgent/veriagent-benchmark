import csv
import json
import os
import re
import statistics
from collections import defaultdict

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_FILE = os.path.join(BASE_DIR, "ocr_results_69.json")
OUTPUT_MD = os.path.join(BASE_DIR, "ocr_metrics_69.md")
OUTPUT_CSV = os.path.join(BASE_DIR, "ocr_metrics_69.csv")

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

# Quy tắc ánh xạ mô tả review comment của OpenCodeReview -> 10 nhóm DASP Top 10.
# Bao phủ các cách diễn đạt tự nhiên phổ biến bằng tiếng Anh (không gài tên hàm/biến cụ thể).
DASP_KEYWORD_RULES: list[tuple[str, list[str]]] = [
    (
        "reentrancy",
        [
            r"\bre-?entran\w*",
            r"\bre-?enter\w*",
            r"check[s]?-effect[s]?-interaction",
            r"external call before (updating|modifying|state)",
            r"hands control to the recipient before (clearing|updating|debiting)",
            r"state (update|change|modification).{0,40}after.{0,40}(external call|transfer|send|call\.value)",
        ],
    ),
    (
        "unchecked_low_level_calls",
        [
            r"unchecked.{0,30}(send|call|delegatecall|return value|low[- ]level)",
            r"(ignore|ignores|ignored|not checked|unverified|discards?).{0,50}(return value|boolean|bool|result|success flag|results?)",
            r"`?send`? returns `?false`?",
            r"(failed|failing) `?send`?",
            r"if `?send`? fails",
            r"receive ether via `?send`?.{0,40}still succeeds",
            r"\.call(\.value)?\(.{0,40}(return|ignored|unchecked|fail silently)",
        ],
    ),
    (
        "bad_randomness",
        [
            r"\brandom(ness)?\b",
            r"\bprng\b",
            r"predictable.{0,40}(blockhash|block\.number|block\.timestamp|seed|outcome|winner|lottery|entropy)",
            r"\bblockhash\b.{0,50}(predict|manipulat|miner|bias|entropy|zero|256)",
            r"\bblock\.blockhash\b",
        ],
    ),
    (
        "time_manipulation",
        [
            r"block[\.\s]timestamp.{0,60}(manipulat|miner|validator|builder|drift|depend|predict|determin)",
            r"timestamp.{0,50}(manipulation|dependence|dependency|spoof|predictable|same block)",
            r"\bnow\b.{0,40}(block[\.\s]timestamp|miner|manipulat)",
        ],
    ),
    (
        "arithmetic",
        [
            r"\b(integer |uint\d* |int\d* )?(overflow|underflow)\w*",
            r"\bwrap[- ]?around\b",
            r"\bsafemath\b",
            r"does not check unsigned (subtraction|addition|multiplication|arithmetic)",
            r"division before multiplication",
            r"divide before multiply",
        ],
    ),
    (
        "front_running",
        [
            r"\bfront[- ]?run\w*",
            r"transaction[- ]order(ing)? (dependen\w*|race)",
            r"\bmempool\b.{0,40}(observe|visible|steal|copy|replay|race)",
            r"pending transaction calldata",
            r"public before the second player chooses",
            r"(approve|allowance).{0,60}(race condition|front[- ]?run|double[- ]spend|both the old and new allowances)",
        ],
    ),
    (
        "short_addresses",
        [
            r"short[- ]address(es)?",
            r"msg\.data\.length",
        ],
    ),
    (
        "denial_of_service",
        [
            r"\bdenial[- ]of[- ]service\b",
            r"\bdos\b",
            r"unbounded (loop|array|iteration|recursion)",
            r"block gas limit",
            r"out[- ]of[- ]gas",
            r"reverts? if the current .{0,30}cannot receive",
            r"(revert|failing|malicious).{0,40}(blocks?|prevents?|locks?|halts?).{0,40}(refund|payout|withdraw|bid|other)",
            r"exponential (work|recursion|gas)",
            r"clear \d[\d,]* entries in one call",
        ],
    ),
    (
        "access_control",
        [
            r"\baccess[- ]control\b",
            r"\btx\.origin\b",
            r"\bselfdestruct\b|\bsuicide\b",
            r"\bdelegatecall\b",
            r"unprotected.{0,40}(function|withdraw|owner|constructor|initializer|setter|kill|destroy)",
            r"missing.{0,30}(owner|auth|authorization|access|permission|onlyowner|modifier)",
            r"(anyone|any caller|arbitrary user|unprivileged|first caller).{0,50}(call|withdraw|drain|overwrite|take over|become owner|modify|destroy|expand|pop|init)",
            r"(wrong|misspelled) constructor|constructor name|constructor must match the contract name",
            r"arbitrary.{0,30}(storage|slot|write|length)",
            r"without clearing (it|the balance)",
            r"withdraw more than their",
        ],
    ),
    (
        "other",
        [
            r"uninitialized.{0,20}storage",
            r"storage pointer",
            r"honeypot",
        ],
    ),
]


def classify_comment_to_dasp(finding: dict) -> list[str]:
    """Ánh xạ 1 review comment của ocr sang 0 hoặc nhiều nhóm DASP Top 10."""
    text = f"{finding.get('description', '')} {finding.get('existing_code', '')}".lower()
    matched = []
    for cat, patterns in DASP_KEYWORD_RULES:
        if any(re.search(pat, text) for pat in patterns):
            matched.append(cat)
    return matched


def compute_prf(tp: int, fp: int, fn: int) -> tuple[float, float, float]:
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    return precision, recall, f1


def evaluate_contract_level(results: list[dict]) -> dict[str, dict]:
    counts = {cat: {"tp": 0, "fp": 0, "fn": 0} for cat in DASP_CATEGORIES}

    for r in results:
        gt_cats = {v["category"] for v in r.get("ground_truth", []) if v.get("category") in counts}
        pred_cats = set()
        for f in r.get("findings", []):
            for cat in classify_comment_to_dasp(f):
                pred_cats.add(cat)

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
    counts = {cat: {"tp": 0, "fp": 0, "fn": 0} for cat in DASP_CATEGORIES}

    for r in results:
        gt_by_cat = defaultdict(list)
        for v in r.get("ground_truth", []):
            cat = v.get("category")
            if cat in counts:
                gt_by_cat[cat].append(set(v.get("lines", [])))

        pred_by_cat = defaultdict(list)
        for f in r.get("findings", []):
            lines = set(f.get("lines", []))
            for cat in classify_comment_to_dasp(f):
                if cat in counts:
                    pred_by_cat[cat].append(lines)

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
    tok = data.get("token_usage") or {}

    contract_rows = build_table_rows(evaluate_contract_level(results))
    line_rows = build_table_rows(evaluate_line_level(results, line_tolerance=0))

    perf_summary = (
        f"- **Model LLM:** `{data.get('model', 'unknown')}` (chạy trên tập blind `dataset_icse69_blind/`)\n"
        f"- **Tổng số contracts:** {data['total_contracts']} "
        f"(Success: {data['stats']['success']}, Error: {data['stats']['error']}, Timeout: {data['stats']['timeout']})\n"
        f"- **Tổng thời gian chạy:** {data['total_duration_sec']:.2f}s\n"
        f"- **Thời gian / contract:** Trung bình {statistics.mean(durations):.3f}s | "
        f"Trung vị {statistics.median(durations):.3f}s | "
        f"Min {min(durations):.3f}s | Max {max(durations):.3f}s\n"
        f"- **Tổng token tiêu thụ:** {tok.get('total_tokens', 0):,} "
        f"(Input: {tok.get('input_tokens', 0):,}, Cache Read: {tok.get('cache_read_tokens', 0):,}, "
        f"Output: {tok.get('output_tokens', 0):,})"
    )

    md_content = (
        "# Kết quả đánh giá Alibaba OpenCodeReview (OCR) trên SmartBugs Curated (ICSE 69 Blind)\n\n"
        "## 1. Thống kê hiệu năng & Token\n"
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
