"""
run_mythril_dvd.py
Chạy Mythril v0.24.8 (Symbolic Execution + Z3 SMT Solver qua Docker image mythril-fixed)
trên 18 challenges của Damn Vulnerable DeFi v4.1.0 (Solidity 0.8.25).
- Tự động sinh cấu hình --solc-json từ remappings.txt và optimizer (runs=200).
- Chỉ định rõ từng concrete contract (<file>:<ContractName>) trong mỗi challenge để tránh
  Mythril thực thi biểu tượng tràn sang các contract thư viện import từ lib/ (Safe, ERC20...).
- Lưu kết quả tăng dần sau mỗi challenge và hỗ trợ --retry-failed giống Benchmark 1.
"""

import argparse
import json
import os
import re
import subprocess
import time

DVD_ROOT = os.path.dirname(os.path.abspath(__file__))
WORKSPACE_ROOT = os.path.dirname(DVD_ROOT)
GROUND_TRUTH_FILE = os.path.join(DVD_ROOT, "ground_truth_dvd18.json")
REMAPPINGS_FILE = os.path.join(DVD_ROOT, "remappings.txt")
OUTPUT_FILE = os.path.join(DVD_ROOT, "mythril_results_dvd18.json")
SOLC_SETTINGS_FILE = os.path.join(DVD_ROOT, ".mythril_solc_settings.json")

# Tái sử dụng cache solcx từ Benchmark 1 để không phải tải lại compiler nhiều lần
B1_SOLCX_CACHE = os.path.join(WORKSPACE_ROOT, "smartbugs", "smartbugs-curated", ".solcx_cache")
SOLCX_CACHE_DIR = B1_SOLCX_CACHE if os.path.exists(B1_SOLCX_CACHE) else os.path.join(DVD_ROOT, ".solcx_cache")

DOCKER_IMAGE = "mythril-fixed"
SOLC_VERSION = "0.8.25"
EXECUTION_TIMEOUT_SEC = 60
HARD_TIMEOUT_SEC = 300


def write_mythril_solc_settings() -> None:
    remaps = []
    with open(REMAPPINGS_FILE, "r", encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s or "=" not in s:
                continue
            prefix, target = s.split("=", 1)
            target = target.lstrip("./")
            # Bên trong container, DVD_ROOT được mount tại /src
            remaps.append(f"{prefix}=/src/{target}")

    settings = {
        "remappings": remaps,
        "optimizer": {
            "enabled": True,
            "runs": 200,
        },
    }
    with open(SOLC_SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=2)


def find_concrete_contracts(rel_file: str) -> list[str]:
    """Trích xuất danh sách concrete contract (không phải abstract contract, interface, library) trong 1 file."""
    abs_p = os.path.join(DVD_ROOT, rel_file.replace("/", os.sep))
    with open(abs_p, "r", encoding="utf-8") as f:
        code = f.read()

    # Xóa comment để không bắt nhầm chữ 'contract' trong chú thích
    code_clean = re.sub(r"//[^\r\n]*|/\*[\s\S]*?\*/", "", code)
    contracts = []
    for m in re.finditer(r"(?m)^[ \t]*(abstract[ \t]+)?contract[ \t]+([A-Za-z_][A-Za-z0-9_]*)\b", code_clean):
        is_abstract = bool(m.group(1))
        name = m.group(2)
        if not is_abstract:
            contracts.append(name)
    return contracts


def extract_json_payload(stdout_text: str) -> dict | None:
    text = (stdout_text or "").strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except json.JSONDecodeError:
                return None
        return None


def map_issue_file(raw_filename: str | None, default_file: str, ch_files: list[str]) -> str | None:
    if not raw_filename:
        return default_file
    norm = raw_filename.replace("\\", "/")
    if norm.startswith("/src/"):
        norm = norm[len("/src/") :]
    norm = norm.lstrip("./")
    if norm in ch_files:
        return norm
    if norm.startswith("lib/") or "/lib/" in norm:
        return None
    base = os.path.basename(norm)
    for cf in ch_files:
        if norm.endswith(cf) or os.path.basename(cf) == base:
            return cf
    return default_file


def run_mythril_target(rel_file: str, contract_name: str, ch_files: list[str]) -> dict:
    start_time = time.perf_counter()
    container_target = f"/src/{rel_file}:{contract_name}"

    cmd = [
        "docker",
        "run",
        "--rm",
        "-v",
        f"{DVD_ROOT}:/src",
        "-v",
        f"{SOLCX_CACHE_DIR}:/solcx_cache",
        DOCKER_IMAGE,
        "analyze",
        container_target,
        "--solv",
        SOLC_VERSION,
        "--solc-json",
        "/src/.mythril_solc_settings.json",
        "--execution-timeout",
        str(EXECUTION_TIMEOUT_SEC),
        "-o",
        "json",
    ]

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=HARD_TIMEOUT_SEC,
        )
        duration = round(time.perf_counter() - start_time, 3)

        raw_data = extract_json_payload(proc.stdout)
        if raw_data is None:
            err_msg = (proc.stderr or proc.stdout or "").strip()[-500:]
            return {
                "status": "error",
                "duration_sec": duration,
                "error": err_msg or f"Exit code {proc.returncode}",
                "findings": [],
            }

        if not raw_data.get("success", False):
            err_msg = str(raw_data.get("error") or proc.stderr or "").strip()[-500:]
            return {
                "status": "error",
                "duration_sec": duration,
                "error": err_msg,
                "findings": [],
            }

        findings = []
        for issue in raw_data.get("issues") or []:
            mapped_file = map_issue_file(issue.get("filename"), rel_file, ch_files)
            if mapped_file is None:
                continue
            swc_id = issue.get("swc-id")
            check = f"SWC-{swc_id}" if swc_id else (issue.get("title") or "unknown")
            lineno = issue.get("lineno")
            lines = [lineno] if isinstance(lineno, int) and lineno > 0 else []
            title = (issue.get("title") or "").strip()
            desc = (issue.get("description") or "").strip()
            full_desc = f"{title}: {desc}" if title and desc else (title or desc)

            findings.append(
                {
                    "file": mapped_file,
                    "contract": issue.get("contract") or contract_name,
                    "function": issue.get("function"),
                    "check": check,
                    "impact": issue.get("severity"),
                    "confidence": None,
                    "lines": lines,
                    "has_tx_sequence": bool(issue.get("tx_sequence")),
                    "description": full_desc,
                }
            )

        return {
            "status": "success",
            "duration_sec": duration,
            "error": None,
            "findings": findings,
        }

    except subprocess.TimeoutExpired:
        return {
            "status": "timeout",
            "duration_sec": float(HARD_TIMEOUT_SEC),
            "error": f"Hard timeout after {HARD_TIMEOUT_SEC}s",
            "findings": [],
        }


def analyze_challenge(ch: dict) -> dict:
    targets = []
    for rel_file in ch["files"]:
        for cname in find_concrete_contracts(rel_file):
            targets.append((rel_file, cname))

    ch_duration = 0.0
    statuses = []
    errors = []
    dedup = {}

    for rel_file, cname in targets:
        res = run_mythril_target(rel_file, cname, ch["files"])
        ch_duration += res["duration_sec"]
        statuses.append(res["status"])
        if res["error"]:
            errors.append(f"{cname}: {res['error']}")
        for fd in res["findings"]:
            key = (fd["file"], fd["check"], tuple(fd["lines"]))
            if key not in dedup:
                dedup[key] = fd

    if "success" in statuses:
        final_status = "success"
    elif "timeout" in statuses:
        final_status = "timeout"
    else:
        final_status = "error"

    return {
        "targets_analyzed": [f"{f}:{c}" for f, c in targets],
        "target_statuses": statuses,
        "status": final_status,
        "duration_sec": round(ch_duration, 3),
        "error": " | ".join(errors) if errors else None,
        "findings": list(dedup.values()),
    }


def save_summary(results: list[dict], gt_data: dict) -> dict:
    stats = {
        "success": sum(1 for r in results if r.get("status") == "success"),
        "error": sum(1 for r in results if r.get("status") == "error"),
        "timeout": sum(1 for r in results if r.get("status") == "timeout"),
    }
    summary = {
        "tool": "mythril",
        "version": "v0.24.8 (mythril-fixed Docker)",
        "solc_version": SOLC_VERSION,
        "execution_timeout_sec": EXECUTION_TIMEOUT_SEC,
        "dataset": gt_data["dataset"],
        "total_challenges": gt_data["total_challenges"],
        "total_in_scope_files": gt_data["total_in_scope_files"],
        "stats": stats,
        "total_duration_sec": round(sum(r.get("duration_sec", 0) for r in results), 2),
        "results": results,
    }
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    return summary


def main():
    parser = argparse.ArgumentParser(description="Chạy Mythril benchmark trên 18 challenges Damn Vulnerable DeFi")
    parser.add_argument("--retry-failed", action="store_true", help="Chạy lại các challenge chưa success")
    parser.add_argument("--limit", type=int, default=0, help="Giới hạn số challenge chạy thử (0 = tất cả 18)")
    args = parser.parse_args()

    os.makedirs(SOLCX_CACHE_DIR, exist_ok=True)
    write_mythril_solc_settings()

    try:
        with open(GROUND_TRUTH_FILE, "r", encoding="utf-8") as f:
            gt_data = json.load(f)

        challenges = gt_data["challenges"]
        if args.limit > 0:
            challenges = challenges[: args.limit]

        existing = {}
        if args.retry_failed and os.path.exists(OUTPUT_FILE):
            with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
                prev = json.load(f)
            for r in prev.get("results", []):
                if r.get("status") == "success":
                    existing[r["challenge"]] = r

        results = []
        for idx, ch in enumerate(challenges, start=1):
            if ch["challenge"] in existing:
                results.append(existing[ch["challenge"]])
                print(f"[{idx:02d}/{len(challenges)}] {ch['challenge']}... SKIP (đã success)")
                continue

            print(f"[{idx:02d}/{len(challenges)}] {ch['challenge']}...", end=" ", flush=True)
            res = analyze_challenge(ch)
            print(
                f"{res['status'].upper()} ({len(res['targets_analyzed'])} targets, "
                f"{len(res['findings'])} findings, {res['duration_sec']}s)"
            )
            if res["error"]:
                print(f"   -> Ghi chú/Lỗi: {res['error'][:250]}")

            results.append(
                {
                    "id": ch["id"],
                    "challenge": ch["challenge"],
                    "title": ch["title"],
                    "pragma": ch["pragma"],
                    "files": ch["files"],
                    "targets_analyzed": res["targets_analyzed"],
                    "target_statuses": res["target_statuses"],
                    "status": res["status"],
                    "duration_sec": res["duration_sec"],
                    "error": res["error"],
                    "ground_truth": ch["vulnerabilities"],
                    "findings": res["findings"],
                }
            )
            summary = save_summary(results, gt_data)

        summary = save_summary(results, gt_data)
        print(f"\nHoàn tất Mythril! Đã lưu kết quả tại '{OUTPUT_FILE}'")
        print(f"Thống kê: {summary['stats']} | Tổng thời gian: {summary['total_duration_sec']}s")
    finally:
        if os.path.exists(SOLC_SETTINGS_FILE):
            os.remove(SOLC_SETTINGS_FILE)


if __name__ == "__main__":
    main()
