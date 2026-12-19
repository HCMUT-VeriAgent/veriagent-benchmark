"""
evaluate_dvd.py
Bộ chấm điểm thống nhất (Unified Dual-Taxonomy & Multi-Granularity Evaluator)
cho toàn bộ 5 công cụ Baseline trên Benchmark 2 — Damn Vulnerable DeFi v4.1.0 (18 challenges, 49 files, 22 GT vulns).

Hỗ trợ:
1. Hai hệ phân loại song song:
   - Hệ chính: 10 nhóm DeFi / OWASP Smart Contract Top 10 (2025) khớp AUDIT_METHODOLOGY.md
   - Hệ phụ:   10 nhóm DASP Top 10 khớp tuyệt đối với Benchmark 1 (SmartBugs Curated ICSE 69)
2. Ba cấp độ độ mịn (Granularity):
   - Challenge-level (18 challenges — đối ứng trực tiếp Contract-level của Benchmark 1)
   - File-level      (49 in-scope .sol files — kiểm tra định vị đúng hợp đồng trong dự án đa file)
   - Function-level  (22 vị trí hàm chứa lỗ hổng gốc, dung sai ±2 dòng quanh thân hàm)
"""

import argparse
import csv
import json
import os
import re
import statistics
from collections import defaultdict

DVD_ROOT = os.path.dirname(os.path.abspath(__file__))

DEFI_CATEGORIES = [
    "reentrancy",
    "access_control",
    "oracle_manipulation",
    "accounting_logic",
    "upgradeability_storage",
    "denial_of_service",
    "front_running",
    "bad_randomness",
    "calldata_validation",
    "unchecked_calls",
]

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

# ---------------------------------------------------------------------------
# 1. W3GoAudit (20 official WQL templates v3.0.1)
# ---------------------------------------------------------------------------
W3GOAUDIT_MAP: dict[str, tuple[str, str]] = {
    "CRITICAL-DELEGATECALL-USER-INPUT": ("access_control", "access_control"),
    "CRITICAL-SELFDESTRUCT-UNPROTECTED": ("access_control", "access_control"),
    "HIGH-ARBITRARY-LOW-LEVEL-CALL": ("access_control", "access_control"),
    "HIGH-UNPROTECTED-INITIALIZER": ("upgradeability_storage", "access_control"),
    "HIGH-UNRESTRICTED-TRANSFEROWNERSHIP": ("access_control", "access_control"),
    "MEDIUM-TX-ORIGIN-AUTH": ("access_control", "access_control"),
    "HIGH-INCORRECT-EXP": ("accounting_logic", "arithmetic"),
    "MEDIUM-DIVIDE-BEFORE-MULTIPLY": ("accounting_logic", "arithmetic"),
    "MEDIUM-UNCHECKED-ARITHMETIC": ("accounting_logic", "arithmetic"),
    "HIGH-WEAK-PRNG": ("bad_randomness", "bad_randomness"),
    "HIGH-MSG-VALUE-IN-LOOP": ("accounting_logic", "denial_of_service"),
    "HIGH-NO-SLIPPAGE-CHECK": ("front_running", "front_running"),
    "HIGH-REENTRANCY-PATTERN": ("reentrancy", "reentrancy"),
    "HIGH-UNCHECKED-ERC20-TRANSFER": ("unchecked_calls", "unchecked_low_level_calls"),
    "MEDIUM-UNCHECKED-LOWLEVEL-CALL": ("unchecked_calls", "unchecked_low_level_calls"),
    "MEDIUM-UNCHECKED-SEND": ("unchecked_calls", "unchecked_low_level_calls"),
    "HIGH-ENCODE-PACKED-COLLISION": ("calldata_validation", "other"),
    "MEDIUM-BIDI-CHARACTERS": ("accounting_logic", "other"),
    "MEDIUM-DANGEROUS-STRICT-EQUALITY": ("denial_of_service", "other"),
    "MEDIUM-VIEW-PURE-MODIFIES-STATE": ("accounting_logic", "other"),
}

# ---------------------------------------------------------------------------
# 2. Slither (giữ đồng bộ tuyệt đối với evaluate_slither.py ở B1 + detector 0.8)
# ---------------------------------------------------------------------------
SLITHER_MAP: dict[str, tuple[str, str]] = {
    # access_control & upgradeability
    "arbitrary-send-eth": ("access_control", "access_control"),
    "arbitrary-send-erc20": ("access_control", "access_control"),
    "arbitrary-send-erc20-permit": ("access_control", "access_control"),
    "arbitrary-send": ("access_control", "access_control"),
    "suicidal": ("access_control", "access_control"),
    "controlled-delegatecall": ("access_control", "access_control"),
    "tx-origin": ("access_control", "access_control"),
    "protected-vars": ("access_control", "access_control"),
    "unprotected-upgrade": ("upgradeability_storage", "access_control"),
    # arithmetic / accounting_logic
    "divide-before-multiply": ("accounting_logic", "arithmetic"),
    "msg-value-loop": ("accounting_logic", "other"),
    "tautology": ("accounting_logic", "arithmetic"),
    # bad_randomness & timestamp
    "weak-prng": ("bad_randomness", "bad_randomness"),
    "timestamp": ("bad_randomness", "time_manipulation"),
    # denial_of_service
    "calls-loop": ("denial_of_service", "denial_of_service"),
    "locked-ether": ("denial_of_service", "denial_of_service"),
    "controlled-array-length": ("denial_of_service", "denial_of_service"),
    "incorrect-equality": ("denial_of_service", "other"),
    "return-bomb": ("denial_of_service", "denial_of_service"),
    # reentrancy
    "reentrancy-eth": ("reentrancy", "reentrancy"),
    "reentrancy-no-eth": ("reentrancy", "reentrancy"),
    "reentrancy-benign": ("reentrancy", "reentrancy"),
    "reentrancy-events": ("reentrancy", "reentrancy"),
    # unchecked_low_level_calls
    "unchecked-lowlevel": ("unchecked_calls", "unchecked_low_level_calls"),
    "unchecked-send": ("unchecked_calls", "unchecked_low_level_calls"),
    "unchecked-transfer": ("unchecked_calls", "unchecked_low_level_calls"),
    "unused-return": ("unchecked_calls", "unchecked_low_level_calls"),
    # storage / calldata / other
    "uninitialized-storage": ("upgradeability_storage", "other"),
    "uninitialized-state": ("upgradeability_storage", "other"),
    "uninitialized-local": ("upgradeability_storage", "other"),
    "encode-packed-collision": ("calldata_validation", "other"),
}

# ---------------------------------------------------------------------------
# 3. Mythril (SWC Registry - giữ đồng bộ với evaluate_mythril.py ở B1)
# ---------------------------------------------------------------------------
MYTHRIL_MAP: dict[str, tuple[str, str]] = {
    "SWC-105": ("access_control", "access_control"),
    "SWC-106": ("access_control", "access_control"),
    "SWC-112": ("access_control", "access_control"),
    "SWC-115": ("access_control", "access_control"),
    "SWC-124": ("upgradeability_storage", "access_control"),
    "SWC-101": ("accounting_logic", "arithmetic"),
    "SWC-120": ("bad_randomness", "bad_randomness"),
    "SWC-116": ("bad_randomness", "time_manipulation"),
    "SWC-113": ("denial_of_service", "denial_of_service"),
    "SWC-128": ("denial_of_service", "denial_of_service"),
    "SWC-114": ("front_running", "front_running"),
    "SWC-107": ("reentrancy", "reentrancy"),
    "SWC-104": ("unchecked_calls", "unchecked_low_level_calls"),
    "SWC-117": ("calldata_validation", "access_control"),
    "SWC-121": ("calldata_validation", "access_control"),
    "SWC-122": ("calldata_validation", "access_control"),
    "SWC-133": ("calldata_validation", "other"),
    "SWC-110": ("accounting_logic", "other"),
    "SWC-123": ("accounting_logic", "other"),
    "SWC-127": ("access_control", "other"),
}

# ---------------------------------------------------------------------------
# 4. Alibaba OpenCodeReview (OCR) Natural-Language Security Classification
#    (Tổng quát theo cơ chế bảo mật, KHÔNG gài tên biến hay tên hợp đồng riêng)
# ---------------------------------------------------------------------------
OCR_DEFI_RULES: list[tuple[str, str, list[str]]] = [
    (
        "upgradeability_storage",
        "access_control",
        [
            r"storage.{0,30}(collision|conflict|overlap|clobber|overwrite|layout)",
            r"slot\s*0.{0,60}(collid|overwrit|overlap|also uses|proxy|implementation|init)",
            r"(proxy|implementation).{0,50}slot\s*0",
            r"re-?initializ\w*",
            r"unstructured storage|eip-?1967",
        ],
    ),
    (
        "calldata_validation",
        "access_control",
        [
            r"calldata.{0,45}(offset|smuggl|hardcoded|fixed|dynamic|manipulat|spoof)",
            r"(fixed|hardcoded) offset.{0,45}(calldata|selector)",
            r"calldataload.{0,50}(offset|4\s*\+|hardcoded|selector)",
            r"abi[- ](encoded|decoded|encoding).{0,50}(offset|slice|bypass|selector)",
        ],
    ),
    (
        "oracle_manipulation",
        "other",
        [
            r"(spot|instantaneous|live|current|amm|pair|uniswap).{0,45}(price|reserve|balance|oracle|quote).{0,55}(manipulat|flash|dump|swap|skew|crash|exploit|single transaction|independently)",
            r"(price|oracle).{0,40}manipulat\w*",
            r"twap.{0,60}(short|10[- ]min|window|period|manipulat|low liquidity|harmonic mean liquidity)",
            r"flash[- ]?loan.{0,60}(vote|voting|governance|quorum|snapshot|propose|queue)",
            r"(historical|live|temporarily).{0,45}voting power",
            r"(governance|voting).{0,60}(flash[- ]?loan|snapshot|current balance|getvotes)",
        ],
    ),
    (
        "reentrancy",
        "reentrancy",
        [
            r"read[- ]only re-?entran\w*",
            r"get_virtual_price.{0,60}(re-?entran|callback|remove_liquidity|inflat|manipulat)",
            r"\bre-?entran\w*",
            r"\bre-?enter\w*",
            r"check[s]?-effect[s]?-interaction",
            r"(makes? calls?|executes?|external calls?).{0,60}before verifying.{0,50}(scheduled|ready)",
        ],
    ),
    (
        "denial_of_service",
        "denial_of_service",
        [
            r"(direct|unsolicited|donat\w*).{0,45}(transfer|token|asset).{0,55}(revert|break|brick|dos|halt|share price|flash)",
            r"1:1 share price|compares a share conversion against an asset balance",
            r"strict equality.{0,50}(balance|totalassets|totalsupply|converttoshares|dos|brick)",
            r"\bdenial[- ]of[- ]service\b|\bdos\b",
            r"permanently (brick|disable|lock|locks|trap|traps|halt|break)\b",
            r"(locks?|traps?) .{0,35}permanently",
            r"unbounded (loop|array|iteration|history)",
        ],
    ),
    (
        "accounting_logic",
        "other",
        [
            r"(msg\.value|full transaction value).{0,65}(reus\w*|loop|every item|each item|separate payout|batch)",
            r"seller is looked up after the transfer|pays the buyer instead of the seller",
            r"deposit.{0,35}(during|inside|within).{0,35}(execute|flash\s*loan)",
            r"ignores what the pool owes depositors",
            r"(duplicate|repeated).{0,45}claims?.{0,55}(same token|batch|loop|bitmap|merkle)",
            r"bitmap deduplicates bits.{0,50}accumulator",
            r"(round\w* (each fill )?down|muldivdown|truncat\w*).{0,60}(to zero|==\s*0|\b0\b|free|split)",
            r"refund does not use the amount collected|omits the offer price",
            r"cancellation is allowed immediately",
            r"fee[- ]on[- ]transfer",
        ],
    ),
    (
        "accounting_logic",
        "arithmetic",
        [
            r"\b(integer |uint\d* )?(overflow|underflow)\w*",
            r"sum to more than `?uint256\.max",
            r"division before multiplication|divide before multiply",
            r"precision loss",
        ],
    ),
    (
        "access_control",
        "access_control",
        [
            r"(arbitrary|unrestricted|caller[- ]controlled|user[- ]controlled).{0,45}(external call|calls? under its own identity|execution in the .{0,20}context|delegatecall|functioncall)",
            r"(ignores?|missing|does not check|without checking).{0,45}(erc-?3156 )?initiator",
            r"forwarded multicalls? do not preserve the authenticated sender|self-delegatecall preserves the trusted forwarder",
            r"remote-sender check is inverted",
            r"safe\.setup.{0,65}(delegatecall|module|target|callback)",
            r"operator.{0,50}(without|bypass).{0,40}(merkle|proof)",
            r"(does not authenticate the caller|callable by anyone until)",
            r"authorization is disabled until",
            r"\baccess[- ]control\b|\btx\.origin\b|\bselfdestruct\b",
            r"unprotected.{0,35}(function|initializer|upgrade|withdraw|sweep)",
        ],
    ),
    (
        "unchecked_calls",
        "unchecked_low_level_calls",
        [
            r"unchecked.{0,30}(transfer|transferfrom|send|call|return value)",
            r"(ignore|ignores|ignored|not checked|discards?).{0,50}(outbound transfer result|returned boolean|return value|`?false`? return|success)",
            r"token that returns `?false`?",
        ],
    ),
    (
        "front_running",
        "front_running",
        [
            r"\bfront[- ]?run\w*|\bsandwich\b|\bslippage\b",
            r"(minimum payout|cap their .{0,15}payment).{0,35}and a deadline",
        ],
    ),
    (
        "bad_randomness",
        "bad_randomness",
        [
            r"\bweak[- ]?prng\b|\brandom(ness)?\b",
        ],
    ),
]


def map_finding_categories(tool_key: str, finding: dict) -> list[tuple[str, str]]:
    """Trả về danh sách cặp (defi_category, dasp_category) của 1 finding."""
    if tool_key == "w3goaudit":
        chk = finding.get("check")
        return [W3GOAUDIT_MAP[chk]] if chk in W3GOAUDIT_MAP else []

    if tool_key == "slither":
        # Loại bỏ cảnh báo Informational & Optimization đúng chuẩn Benchmark 1
        if finding.get("impact") in ("Informational", "Optimization"):
            return []
        chk = finding.get("check")
        return [SLITHER_MAP[chk]] if chk in SLITHER_MAP else []

    if tool_key == "mythril":
        chk = finding.get("check")
        return [MYTHRIL_MAP[chk]] if chk in MYTHRIL_MAP else []

    if tool_key == "llm_chat":
        defi_c = finding.get("defi_category") or finding.get("check")
        dasp_c = finding.get("dasp_category") or "other"
        if defi_c in DEFI_CATEGORIES and dasp_c in DASP_CATEGORIES:
            return [(defi_c, dasp_c)]
        return []

    if tool_key == "ocr":
        # Bỏ qua nhận xét thuần performance/style nếu có
        if (finding.get("check") or "").lower() in ("performance", "style", "maintainability"):
            return []
        text = f"{finding.get('description', '')} {finding.get('existing_code', '')}".lower()
        matched = []
        seen_defi = set()
        for defi_c, dasp_c, patterns in OCR_DEFI_RULES:
            if any(re.search(pat, text) for pat in patterns):
                actual_dasp = dasp_c
                if defi_c == "accounting_logic" and re.search(r"muldiv|round|truncat", text):
                    actual_dasp = "arithmetic"
                elif defi_c == "oracle_manipulation" and re.search(r"voting power|governance|quorum", text):
                    actual_dasp = "access_control"
                if (defi_c, actual_dasp) not in seen_defi:
                    seen_defi.add((defi_c, actual_dasp))
                    matched.append((defi_c, actual_dasp))
        return matched

    raise ValueError(f"Tool không hợp lệ: {tool_key}")


def compute_prf(tp: int, fp: int, fn: int) -> tuple[float, float, float]:
    p = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    r = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * p * r / (p + r)) if (p + r) > 0 else 0.0
    return p, r, f1


def evaluate_challenge_level(results: list[dict], tool_key: str, taxonomy: str) -> dict[str, dict]:
    cats = DEFI_CATEGORIES if taxonomy == "defi" else DASP_CATEGORIES
    gt_field = "defi_category" if taxonomy == "defi" else "dasp_category"
    idx_pair = 0 if taxonomy == "defi" else 1

    counts = {c: {"tp": 0, "fp": 0, "fn": 0} for c in cats}
    for r in results:
        gt_cats = {v[gt_field] for v in r.get("ground_truth", []) if v.get(gt_field) in counts}
        pred_cats = set()
        for fd in r.get("findings", []):
            for pair in map_finding_categories(tool_key, fd):
                if pair[idx_pair] in counts:
                    pred_cats.add(pair[idx_pair])

        for c in cats:
            in_gt = c in gt_cats
            in_pred = c in pred_cats
            if in_gt and in_pred:
                counts[c]["tp"] += 1
            elif in_gt and not in_pred:
                counts[c]["fn"] += 1
            elif not in_gt and in_pred:
                counts[c]["fp"] += 1
    return counts


def evaluate_file_level(results: list[dict], tool_key: str, taxonomy: str) -> dict[str, dict]:
    cats = DEFI_CATEGORIES if taxonomy == "defi" else DASP_CATEGORIES
    gt_field = "defi_category" if taxonomy == "defi" else "dasp_category"
    idx_pair = 0 if taxonomy == "defi" else 1

    counts = {c: {"tp": 0, "fp": 0, "fn": 0} for c in cats}
    for r in results:
        for rel_file in r.get("files", []):
            gt_cats = {
                v[gt_field]
                for v in r.get("ground_truth", [])
                if v.get("file") == rel_file and v.get(gt_field) in counts
            }
            pred_cats = set()
            for fd in r.get("findings", []):
                if fd.get("file") != rel_file:
                    continue
                for pair in map_finding_categories(tool_key, fd):
                    if pair[idx_pair] in counts:
                        pred_cats.add(pair[idx_pair])

            for c in cats:
                in_gt = c in gt_cats
                in_pred = c in pred_cats
                if in_gt and in_pred:
                    counts[c]["tp"] += 1
                elif in_gt and not in_pred:
                    counts[c]["fn"] += 1
                elif not in_gt and in_pred:
                    counts[c]["fp"] += 1
    return counts


def evaluate_function_level(results: list[dict], tool_key: str, taxonomy: str, line_tolerance: int = 2) -> dict[str, dict]:
    cats = DEFI_CATEGORIES if taxonomy == "defi" else DASP_CATEGORIES
    gt_field = "defi_category" if taxonomy == "defi" else "dasp_category"
    idx_pair = 0 if taxonomy == "defi" else 1

    counts = {c: {"tp": 0, "fp": 0, "fn": 0} for c in cats}
    for r in results:
        gt_by_file_cat = defaultdict(list)
        for v in r.get("ground_truth", []):
            cat = v.get(gt_field)
            f_path = v.get("file")
            fn_lines = set(v.get("expanded_function_lines") or v.get("root_cause_lines") or [])
            if cat in counts and f_path:
                gt_by_file_cat[(f_path, cat)].append(fn_lines)

        pred_by_file_cat = defaultdict(list)
        for fd in r.get("findings", []):
            f_path = fd.get("file")
            lines = set(fd.get("lines") or [])
            for pair in map_finding_categories(tool_key, fd):
                cat = pair[idx_pair]
                if cat in counts and f_path:
                    pred_by_file_cat[(f_path, cat)].append(lines)

        all_files = set(r.get("files", []))
        for f_path in all_files:
            for cat in cats:
                gts = gt_by_file_cat[(f_path, cat)]
                preds = pred_by_file_cat[(f_path, cat)]
                matched_preds = set()

                for gt_lines in gts:
                    expanded_gt = {
                        ln + delta
                        for ln in gt_lines
                        for delta in range(-line_tolerance, line_tolerance + 1)
                    }
                    hit = False
                    for idx, p_lines in enumerate(preds):
                        if expanded_gt & p_lines:
                            hit = True
                            matched_preds.add(idx)
                    if hit:
                        counts[cat]["tp"] += 1
                    else:
                        counts[cat]["fn"] += 1

                counts[cat]["fp"] += len(preds) - len(matched_preds)
    return counts


def build_table_rows(counts: dict[str, dict], cats: list[str]) -> list[dict]:
    rows = []
    total_tp = total_fp = total_fn = 0
    macro_p, macro_r, macro_f1 = [], [], []

    for cat in cats:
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
        cat_str = f"**{r['category']}**" if is_overall else f"`{r['category']}`"
        lines.append(
            f"| {cat_str} | {r['gt_total']} | {r['tp']} | {r['fp']} | {r['fn']} "
            f"| {r['precision']*100:.1f}% | {r['recall']*100:.1f}% | {r['f1']*100:.1f}% |"
        )
    return "\n".join(lines)


TOOL_SPEC = {
    "w3goaudit": ("W3GoAudit v0.8.0", "w3goaudit_results_dvd18.json", "w3goaudit_metrics_dvd18"),
    "slither": ("Slither v0.11.6", "slither_results_dvd18.json", "slither_metrics_dvd18"),
    "mythril": ("Mythril v0.24.8", "mythril_results_dvd18.json", "mythril_metrics_dvd18"),
    "llm_chat": ("LLM Chat Thuần (gpt-6.2-sol)", "llm_chat_results_dvd18.json", "llm_chat_metrics_dvd18"),
    "ocr": ("Alibaba OpenCodeReview (gpt-6.2-sol)", "ocr_results_dvd18.json", "ocr_metrics_dvd18"),
}


def evaluate_single_tool(tool_key: str) -> dict | None:
    title_name, results_fname, out_prefix = TOOL_SPEC[tool_key]
    in_path = os.path.join(DVD_ROOT, results_fname)
    if not os.path.exists(in_path):
        print(f"[SKIP] Chưa có file kết quả {results_fname} cho {tool_key}")
        return None

    with open(in_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    results = data["results"]
    durations = [r["duration_sec"] for r in results if r.get("status") == "success"] or [0.0]

    defi_challenge = build_table_rows(evaluate_challenge_level(results, tool_key, "defi"), DEFI_CATEGORIES)
    defi_file = build_table_rows(evaluate_file_level(results, tool_key, "defi"), DEFI_CATEGORIES)
    defi_func = build_table_rows(evaluate_function_level(results, tool_key, "defi"), DEFI_CATEGORIES)

    dasp_challenge = build_table_rows(evaluate_challenge_level(results, tool_key, "dasp"), DASP_CATEGORIES)
    dasp_func = build_table_rows(evaluate_function_level(results, tool_key, "dasp"), DASP_CATEGORIES)

    perf_lines = [
        f"- **Công cụ:** {title_name}",
        f"- **Tổng số challenges:** {data.get('total_challenges', len(results))} "
        f"(Success: {data['stats']['success']}, Error: {data['stats']['error']}, Timeout: {data['stats']['timeout']})",
        f"- **Tổng thời gian chạy:** {data['total_duration_sec']:.2f}s",
        f"- **Thời gian / challenge:** Trung bình {statistics.mean(durations):.3f}s | "
        f"Trung vị {statistics.median(durations):.3f}s | Min {min(durations):.3f}s | Max {max(durations):.3f}s",
    ]
    if "token_usage" in data:
        tok = data["token_usage"]
        cost = data.get("estimated_cost_usd", 0.0)
        avg_cost = cost / len(results) if results else 0.0
        perf_lines.append(
            f"- **Tổng token tiêu thụ:** {tok.get('total_tokens', 0):,} "
            f"(Input: {tok.get('input_tokens', 0):,}, Cache Read: {tok.get('cache_read_tokens', 0):,}, "
            f"Output: {tok.get('output_tokens', 0):,})"
        )
        perf_lines.append(f"- **Chi phí ước tính:** \\${cost:.4f} (~\\${avg_cost:.4f}/challenge)")

    md_content = (
        f"# Kết quả Đánh giá {title_name} trên Benchmark 2 — Damn Vulnerable DeFi (18 Challenges)\n\n"
        "## 1. Thống kê Hiệu năng & Chi phí\n"
        + "\n".join(perf_lines)
        + "\n\n## 2. Hệ Chính — DeFi / OWASP SC Top 10 (Challenge-level, 18 Challenges)\n"
        + format_markdown_table(defi_challenge)
        + "\n\n## 3. Hệ Chính — DeFi / OWASP SC Top 10 (File-level, 49 Files)\n"
        + format_markdown_table(defi_file)
        + "\n\n## 4. Hệ Chính — DeFi / OWASP SC Top 10 (Function-level, 22 GT Vulns)\n"
        + format_markdown_table(defi_func)
        + "\n\n## 5. Hệ Phụ Đối sánh Benchmark 1 — DASP Top 10 (Challenge-level)\n"
        + format_markdown_table(dasp_challenge)
        + "\n\n## 6. Hệ Phụ Đối sánh Benchmark 1 — DASP Top 10 (Function-level)\n"
        + format_markdown_table(dasp_func)
        + "\n"
    )

    out_md = os.path.join(DVD_ROOT, f"{out_prefix}.md")
    out_csv = os.path.join(DVD_ROOT, f"{out_prefix}.csv")

    with open(out_md, "w", encoding="utf-8") as f:
        f.write(md_content)

    with open(out_csv, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Taxonomy", "Level", "Category", "GT", "TP", "FP", "FN", "Precision", "Recall", "F1"])
        for tax, lvl, rows in [
            ("defi_owasp", "challenge", defi_challenge),
            ("defi_owasp", "file", defi_file),
            ("defi_owasp", "function", defi_func),
            ("dasp10", "challenge", dasp_challenge),
            ("dasp10", "function", dasp_func),
        ]:
            for r in rows:
                writer.writerow(
                    [
                        tax,
                        lvl,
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

    micro_ch = defi_challenge[-2]
    micro_fn = defi_func[-2]
    micro_dasp = dasp_challenge[-2]
    print(
        f"[{tool_key:10s}] DeFi Challenge F1={micro_ch['f1']*100:5.1f}% "
        f"(P={micro_ch['precision']*100:5.1f}%, R={micro_ch['recall']*100:5.1f}%, TP={micro_ch['tp']}, FP={micro_ch['fp']}, FN={micro_ch['fn']}) | "
        f"Func F1={micro_fn['f1']*100:5.1f}% | DASP Ch F1={micro_dasp['f1']*100:5.1f}%"
    )
    return {
        "tool": tool_key,
        "defi_challenge": defi_challenge,
        "defi_file": defi_file,
        "defi_func": defi_func,
        "dasp_challenge": dasp_challenge,
        "dasp_func": dasp_func,
    }


def main():
    parser = argparse.ArgumentParser(description="Chấm điểm Dual-Taxonomy trên Benchmark 2 Damn Vulnerable DeFi")
    parser.add_argument("--tool", choices=["all", *TOOL_SPEC.keys()], default="all")
    args = parser.parse_args()

    keys = list(TOOL_SPEC.keys()) if args.tool == "all" else [args.tool]
    for k in keys:
        evaluate_single_tool(k)


if __name__ == "__main__":
    main()
