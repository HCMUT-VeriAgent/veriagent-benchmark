import argparse
import json
import os
import re
import subprocess
import time

DATASET_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(DATASET_DIR)
GROUND_TRUTH_FILE = os.path.join(DATASET_DIR, "ground_truth_69.json")
OUTPUT_FILE = os.path.join(REPO_ROOT, "mythril_results_69.json")
SOLCX_CACHE_DIR = os.path.join(REPO_ROOT, ".solcx_cache")

DOCKER_IMAGE = "mythril-fixed"
EXECUTION_TIMEOUT_SEC = 60  # Giới hạn thời gian symbolic execution trong Mythril (giây)
HARD_TIMEOUT_SEC = 300      # Giới hạn cứng cho docker run (đủ thời gian cho file chứa nhiều contract)
MIN_SOLC_VERSION = (0, 4, 11)  # Fallback cho các bản quá cũ không có binary Linux trên binaries.soliditylang.org


def parse_solc_version(pragma_str: str, allow_exact_old: bool = False) -> str:
    """Trích xuất phiên bản dạng X.Y.Z từ trường pragma."""
    if not pragma_str:
        return "0.4.25"
    match = re.search(r"(\d+)\.(\d+)\.(\d+)", str(pragma_str))
    if not match:
        return "0.4.25"
    ver_tuple = tuple(int(x) for x in match.groups())
    if not allow_exact_old and ver_tuple < MIN_SOLC_VERSION:
        return ".".join(str(x) for x in MIN_SOLC_VERSION)
    return match.group(0)


def extract_json_payload(stdout_text: str) -> dict | None:
    """Trích xuất JSON object từ stdout (tránh lẫn log nếu có)."""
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


def run_mythril(short_path: str, solc_ver: str) -> dict:
    """Chạy Mythril qua Docker trên 1 file .sol và trả về kết quả chuẩn hóa."""
    start_time = time.perf_counter()
    container_sol_path = f"/src/dataset_icse69/{short_path}"

    cmd = [
        "docker",
        "run",
        "--rm",
        "-v",
        f"{REPO_ROOT}:/src",
        "-v",
        f"{SOLCX_CACHE_DIR}:/solcx_cache",
        DOCKER_IMAGE,
        "analyze",
        container_sol_path,
        "--solv",
        solc_ver,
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
            swc_id = issue.get("swc-id")
            check = f"SWC-{swc_id}" if swc_id else (issue.get("title") or "unknown")
            lineno = issue.get("lineno")
            lines = [lineno] if isinstance(lineno, int) and lineno > 0 else []
            title = (issue.get("title") or "").strip()
            desc = (issue.get("description") or "").strip()
            full_desc = f"{title}: {desc}" if title and desc else (title or desc)

            findings.append(
                {
                    "check": check,
                    "impact": issue.get("severity"),
                    "confidence": None,
                    "lines": lines,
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
            "duration_sec": HARD_TIMEOUT_SEC,
            "error": f"Hard timeout after {HARD_TIMEOUT_SEC}s",
            "findings": [],
        }


def main():
    parser = argparse.ArgumentParser(description="Chạy Mythril benchmark trên SmartBugs Curated (69 contracts)")
    parser.add_argument(
        "--retry-failed",
        action="store_true",
        help="Chỉ chạy lại các contract có status error hoặc timeout từ mythril_results_69.json",
    )
    args = parser.parse_args()

    os.makedirs(SOLCX_CACHE_DIR, exist_ok=True)

    with open(GROUND_TRUTH_FILE, "r", encoding="utf-8") as f:
        contracts = json.load(f)

    if args.retry_failed and os.path.exists(OUTPUT_FILE):
        with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
            prev_data = json.load(f)
        results = prev_data.get("results", [])
        gt_by_path = {
            item["path"].replace("\\", "/").removeprefix("dataset/"): item
            for item in contracts
        }

        failed_indices = [i for i, r in enumerate(results) if r.get("status") != "success"]
        print(f"Đang chạy lại {len(failed_indices)} contract bị error/timeout...\n")

        for k, idx in enumerate(failed_indices, start=1):
            rec = results[idx]
            short_path = rec["path"]
            gt_item = gt_by_path.get(short_path, {})
            exact_ver = parse_solc_version(gt_item.get("pragma", rec.get("pragma", "")), allow_exact_old=True)
            fallback_ver = parse_solc_version(gt_item.get("pragma", rec.get("pragma", "")), allow_exact_old=False)

            print(f"[{k}/{len(failed_indices)}] {short_path} (solc {exact_ver})...", end=" ", flush=True)
            run_res = run_mythril(short_path, exact_ver)
            used_ver = exact_ver

            if run_res["status"] == "error" and exact_ver != fallback_ver:
                print(f"thử lại với solc {fallback_ver}...", end=" ", flush=True)
                run_res = run_mythril(short_path, fallback_ver)
                used_ver = fallback_ver

            print(f"{run_res['status'].upper()} ({len(run_res['findings'])} findings, {run_res['duration_sec']}s)")
            results[idx].update(
                {
                    "pragma": used_ver,
                    "status": run_res["status"],
                    "duration_sec": run_res["duration_sec"],
                    "error": run_res["error"],
                    "findings": run_res["findings"],
                }
            )

            stats = {
                "success": sum(1 for r in results if r.get("status") == "success"),
                "error": sum(1 for r in results if r.get("status") == "error"),
                "timeout": sum(1 for r in results if r.get("status") == "timeout"),
            }
            summary = {
                "total_contracts": len(results),
                "stats": stats,
                "total_duration_sec": round(sum(r.get("duration_sec", 0) for r in results), 2),
                "results": results,
            }
            with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
                json.dump(summary, f, indent=2, ensure_ascii=False)

        print(f"\nHoàn tất chạy lại! Đã cập nhật '{OUTPUT_FILE}'")
        print(f"Thống kê mới: {summary['stats']} | Tổng thời gian: {summary['total_duration_sec']}s")
        return

    results = []
    stats = {"success": 0, "error": 0, "timeout": 0}
    total_start = time.perf_counter()

    for idx, item in enumerate(contracts, start=1):
        short_path = item["path"].replace("\\", "/").removeprefix("dataset/")
        solc_ver = parse_solc_version(item.get("pragma", ""))

        print(f"[{idx}/{len(contracts)}] {short_path} (solc {solc_ver})...", end=" ", flush=True)

        run_res = run_mythril(short_path, solc_ver)
        stats[run_res["status"]] += 1
        print(f"{run_res['status'].upper()} ({len(run_res['findings'])} findings, {run_res['duration_sec']}s)")

        results.append(
            {
                "name": item.get("name"),
                "path": short_path,
                "pragma": solc_ver,
                "status": run_res["status"],
                "duration_sec": run_res["duration_sec"],
                "error": run_res["error"],
                "ground_truth": item.get("vulnerabilities", []),
                "findings": run_res["findings"],
            }
        )

        # Lưu tăng dần sau mỗi contract để tránh mất dữ liệu nếu dừng giữa chừng
        summary = {
            "total_contracts": len(contracts),
            "stats": stats,
            "total_duration_sec": round(time.perf_counter() - total_start, 2),
            "results": results,
        }
        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)

    print(f"\nHoàn tất! Đã lưu kết quả tại '{OUTPUT_FILE}'")
    print(f"Thống kê: {stats} | Tổng thời gian: {summary['total_duration_sec']}s")


if __name__ == "__main__":
    main()
