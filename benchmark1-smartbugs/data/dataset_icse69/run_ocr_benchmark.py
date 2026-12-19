import argparse
import json
import os
import subprocess
import tempfile
import time
import uuid

DATASET_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(DATASET_DIR)
MAPPING_FILE = os.path.join(REPO_ROOT, "blind_mapping_69.json")
OUTPUT_FILE = os.path.join(REPO_ROOT, "ocr_results_69.json")

MODEL_NAME = "gpt-6.2-sol"
TIMEOUT_SEC = 180  # Giới hạn thời gian chạy mỗi contract (giây)


def extract_lines(comment: dict) -> list[int]:
    start_line = comment.get("start_line")
    end_line = comment.get("end_line") or start_line
    if isinstance(start_line, int) and start_line > 0:
        end = end_line if (isinstance(end_line, int) and end_line >= start_line) else start_line
        return list(range(start_line, end + 1))
    return []


def run_ocr(blind_path: str, model: str) -> dict:
    """Chạy ocr scan trên 1 file blind .sol và trả về kết quả chuẩn hóa."""
    start_time = time.perf_counter()
    tmp_json = os.path.join(tempfile.gettempdir(), f"ocr_{uuid.uuid4().hex}.json")

    cmd = [
        "ocr",
        "scan",
        "--path",
        blind_path,
        "--model",
        model,
        "--no-plan",
        "--no-dedup",
        "--no-summary",
        "--format",
        "json",
        "-o",
        tmp_json,
        "--color",
        "never",
    ]

    try:
        proc = subprocess.run(
            cmd,
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=TIMEOUT_SEC,
            shell=True,  # Cần trên Windows vì ocr được cài qua npm (.cmd)
        )
        duration = round(time.perf_counter() - start_time, 3)

        if not os.path.exists(tmp_json) or os.path.getsize(tmp_json) == 0:
            err_msg = (proc.stderr or proc.stdout or "").strip()[-500:]
            return {
                "status": "error",
                "duration_sec": duration,
                "error": err_msg or f"Exit code {proc.returncode}",
                "tokens": {},
                "findings": [],
            }

        with open(tmp_json, "r", encoding="utf-8") as f:
            raw_data = json.load(f)

        if raw_data.get("status") != "success":
            err_msg = str(raw_data.get("error") or proc.stderr or "").strip()[-500:]
            return {
                "status": "error",
                "duration_sec": duration,
                "error": err_msg or "ocr status != success",
                "tokens": {},
                "findings": [],
            }

        summary = raw_data.get("summary") or {}
        tokens = {
            "input_tokens": summary.get("input_tokens", 0),
            "output_tokens": summary.get("output_tokens", 0),
            "cache_read_tokens": summary.get("cache_read_tokens", 0),
            "total_tokens": summary.get("total_tokens", 0),
        }

        findings = []
        for c in raw_data.get("comments") or []:
            findings.append(
                {
                    "check": c.get("category") or "unknown",
                    "impact": c.get("severity") or "unknown",
                    "confidence": None,
                    "lines": extract_lines(c),
                    "description": (c.get("content") or "").strip(),
                    "existing_code": (c.get("existing_code") or "").strip(),
                }
            )

        return {
            "status": "success",
            "duration_sec": duration,
            "error": None,
            "tokens": tokens,
            "findings": findings,
        }

    except subprocess.TimeoutExpired:
        return {
            "status": "timeout",
            "duration_sec": TIMEOUT_SEC,
            "error": f"Timeout after {TIMEOUT_SEC}s",
            "tokens": {},
            "findings": [],
        }
    finally:
        if os.path.exists(tmp_json):
            os.remove(tmp_json)


def save_summary(results: list[dict], total_contracts: int, model: str):
    stats = {
        "success": sum(1 for r in results if r.get("status") == "success"),
        "error": sum(1 for r in results if r.get("status") == "error"),
        "timeout": sum(1 for r in results if r.get("status") == "timeout"),
    }
    token_totals = {
        "input_tokens": sum((r.get("tokens") or {}).get("input_tokens", 0) for r in results),
        "output_tokens": sum((r.get("tokens") or {}).get("output_tokens", 0) for r in results),
        "cache_read_tokens": sum((r.get("tokens") or {}).get("cache_read_tokens", 0) for r in results),
        "total_tokens": sum((r.get("tokens") or {}).get("total_tokens", 0) for r in results),
    }
    summary = {
        "tool": "open-code-review",
        "model": model,
        "total_contracts": total_contracts,
        "stats": stats,
        "total_duration_sec": round(sum(r.get("duration_sec", 0) for r in results), 2),
        "token_usage": token_totals,
        "results": results,
    }
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    return summary


def main():
    parser = argparse.ArgumentParser(description="Chạy Alibaba OpenCodeReview (ocr) trên 69 blind contracts")
    parser.add_argument("--model", default=MODEL_NAME, help=f"Tên model LLM (mặc định: {MODEL_NAME})")
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Tiếp tục từ ocr_results_69.json (bỏ qua các contract đã success, chỉ chạy phần chưa có hoặc bị lỗi)",
    )
    args = parser.parse_args()

    with open(MAPPING_FILE, "r", encoding="utf-8") as f:
        mapping = json.load(f)

    existing_by_path = {}
    if args.resume and os.path.exists(OUTPUT_FILE):
        with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
            prev = json.load(f)
        for r in prev.get("results", []):
            if r.get("status") == "success":
                existing_by_path[r["path"]] = r
        print(f"Chế độ --resume: giữ lại {len(existing_by_path)} contract đã success.\n")

    results = []
    for idx, item in enumerate(mapping, start=1):
        orig_path = item["original_path"]
        blind_path = item["blind_path"]

        if orig_path in existing_by_path:
            results.append(existing_by_path[orig_path])
            print(f"[{idx}/{len(mapping)}] {item['blind_name']} ({orig_path})... SKIP (đã success)")
            continue

        print(f"[{idx}/{len(mapping)}] {item['blind_name']} ({orig_path})...", end=" ", flush=True)
        run_res = run_ocr(blind_path, args.model)
        tok = (run_res.get("tokens") or {}).get("total_tokens", 0)
        print(
            f"{run_res['status'].upper()} ({len(run_res['findings'])} comments, {tok} tok, {run_res['duration_sec']}s)"
        )

        results.append(
            {
                "name": item["original_name"],
                "path": orig_path,
                "blind_path": blind_path,
                "pragma": item.get("pragma", ""),
                "status": run_res["status"],
                "duration_sec": run_res["duration_sec"],
                "error": run_res["error"],
                "tokens": run_res["tokens"],
                "ground_truth": item.get("vulnerabilities", []),
                "findings": run_res["findings"],
            }
        )
        summary = save_summary(results, len(mapping), args.model)

    summary = save_summary(results, len(mapping), args.model)
    print(f"\nHoàn tất! Đã lưu kết quả tại '{OUTPUT_FILE}'")
    print(f"Thống kê: {summary['stats']} | Tổng thời gian: {summary['total_duration_sec']}s")
    print(f"Tổng token: {summary['token_usage']}")


if __name__ == "__main__":
    main()
