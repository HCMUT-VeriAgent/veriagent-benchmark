"""
run_ocr_dvd.py
Chạy Alibaba OpenCodeReview (ocr CLI) với model gpt-6.2-sol trên 18 thư mục blind challenge
(dataset_dvd18_blind/challenge_01 .. challenge_18).
Giữ nguyên cờ quét của Benchmark 1:
  ocr scan --path <blind_dir> --model gpt-6.2-sol --no-plan --no-dedup --no-summary --format json --color never
Ánh xạ ngược comment.path (contract_XX.sol) về file gốc (src/<challenge>/...) qua blind_mapping_dvd18.json.
"""

import argparse
import json
import os
import shutil
import subprocess
import tempfile
import time
import uuid

DVD_ROOT = os.path.dirname(os.path.abspath(__file__))
BLIND_ROOT = os.path.join(DVD_ROOT, "dataset_dvd18_blind")
ENV_FILE = os.path.join(DVD_ROOT, ".env")
MAPPING_FILE = os.path.join(DVD_ROOT, "blind_mapping_dvd18.json")
OUTPUT_FILE = os.path.join(DVD_ROOT, "ocr_results_dvd18.json")


def load_dotenv_file(env_path: str) -> None:
    """Tự động nạp biến môi trường từ file .env."""
    if not os.path.exists(env_path):
        return
    with open(env_path, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            if line.startswith("export "):
                line = line[len("export ") :].strip()
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if k and v and not os.environ.get(k):
                os.environ[k] = v


def sync_ocr_config_from_env(model: str) -> None:
    """Đồng bộ cấu hình gateway từ .env sang Alibaba OCR CLI (không in API key ra log)."""
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    base_url = os.environ.get("OPENAI_BASE_URL", "").strip()
    if not api_key:
        return
    ocr_bin = shutil.which("ocr") or "ocr"
    cmds = [
        [ocr_bin, "config", "set", "provider", "my-gateway"],
        [ocr_bin, "config", "set", "custom_providers.my-gateway.protocol", "openai"],
        [ocr_bin, "config", "set", "custom_providers.my-gateway.api_key", api_key],
        [ocr_bin, "config", "set", "model", model],
    ]
    if base_url:
        cmds.insert(1, [ocr_bin, "config", "set", "custom_providers.my-gateway.url", base_url])
    for c in cmds:
        subprocess.run(c, cwd=DVD_ROOT, capture_output=True, text=True)


load_dotenv_file(ENV_FILE)

MODEL_NAME = "gpt-6.2-sol"
TIMEOUT_SEC = 300

PRICE_INPUT_PER_1M = 2.00
PRICE_CACHE_READ_PER_1M = 0.10
PRICE_OUTPUT_PER_1M = 10.00


def extract_lines(comment: dict) -> list[int]:
    start_line = comment.get("start_line")
    end_line = comment.get("end_line") or start_line
    if isinstance(start_line, int) and start_line > 0:
        end = end_line if (isinstance(end_line, int) and end_line >= start_line) else start_line
        return list(range(start_line, end + 1))
    return []


def compute_cost_usd(token_totals: dict) -> float:
    inp = token_totals.get("input_tokens", 0)
    cached = token_totals.get("cache_read_tokens", 0)
    out = token_totals.get("output_tokens", 0)
    uncached_inp = max(0, inp - cached)
    cost = (
        (uncached_inp / 1_000_000) * PRICE_INPUT_PER_1M
        + (cached / 1_000_000) * PRICE_CACHE_READ_PER_1M
        + (out / 1_000_000) * PRICE_OUTPUT_PER_1M
    )
    return round(cost, 6)


def ensure_blind_git_repo() -> None:
    """Đảm bảo dataset_dvd18_blind có .git riêng để cô lập hoàn toàn phạm vi code_search của ocr khỏi thư mục gốc."""
    git_dir = os.path.join(BLIND_ROOT, ".git")
    if not os.path.exists(git_dir):
        subprocess.run(["git", "-C", BLIND_ROOT, "init"], capture_output=True, text=True)


def run_ocr_single_file(blind_rel_in_repo: str, blind_file: str, orig_file: str, model: str) -> dict:
    """Quét 1 file blind contract_XX.sol với --repo trỏ vào dataset_dvd18_blind:
    - Cô lập 100% tool code_search của ocr bên trong dataset_dvd18_blind (không thể đọc src/ hay test/ gốc).
    - Có sẵn .git hợp lệ của riêng tập blind nên ocr không bị treo git subprocess.
    - Quét từng file (--batch none) giúp mỗi request hoàn tất dưới ngưỡng 100-120s của Cloudflare gateway."""
    start_time = time.perf_counter()
    tmp_json = os.path.join(tempfile.gettempdir(), f"ocr_dvd_{uuid.uuid4().hex}.json")

    ocr_bin = shutil.which("ocr") or "ocr"
    cmd = [
        ocr_bin,
        "scan",
        "--repo",
        BLIND_ROOT,
        "--path",
        blind_rel_in_repo,
        "--batch",
        "none",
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

    proc = None
    try:
        proc = subprocess.Popen(
            cmd,
            cwd=BLIND_ROOT,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        stdout_str, stderr_str = proc.communicate(timeout=TIMEOUT_SEC)
        duration = round(time.perf_counter() - start_time, 3)

        if not os.path.exists(tmp_json) or os.path.getsize(tmp_json) == 0:
            err_msg = (stderr_str or stdout_str or "").strip()[-500:]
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
            err_msg = str(raw_data.get("error") or stderr_str or "").strip()[-500:]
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
                    "file": orig_file,
                    "blind_file": blind_file,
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
        if proc is not None:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
        return {
            "status": "timeout",
            "duration_sec": float(TIMEOUT_SEC),
            "error": f"Timeout after {TIMEOUT_SEC}s",
            "tokens": {},
            "findings": [],
        }
    finally:
        if os.path.exists(tmp_json):
            os.remove(tmp_json)


def run_ocr_challenge(ch_map: dict, model: str) -> dict:
    ensure_blind_git_repo()
    blind_ch_name = ch_map["blind_challenge"]
    in_scope_entries = [f for f in ch_map["files"] if f["is_in_scope"]]

    total_dur = 0.0
    tot_tok = {"input_tokens": 0, "output_tokens": 0, "cache_read_tokens": 0, "total_tokens": 0}
    all_findings = []
    statuses = []
    errors = []

    for f_entry in in_scope_entries:
        rel_in_repo = f"{blind_ch_name}/{f_entry['blind_file']}"
        res = run_ocr_single_file(rel_in_repo, f_entry["blind_file"], f_entry["original_path"], model)
        if res["status"] != "success":
            res2 = run_ocr_single_file(rel_in_repo, f_entry["blind_file"], f_entry["original_path"], model)
            res2["duration_sec"] = round(res["duration_sec"] + res2["duration_sec"], 3)
            res = res2

        total_dur += res["duration_sec"]
        statuses.append(res["status"])
        if res["error"]:
            errors.append(f"{f_entry['blind_file']}: {res['error']}")
        for k in tot_tok:
            tot_tok[k] += (res.get("tokens") or {}).get(k, 0)
        all_findings.extend(res["findings"])

    if all(s == "success" for s in statuses) or ("success" in statuses):
        final_status = "success"
    elif "timeout" in statuses:
        final_status = "timeout"
    else:
        final_status = "error"

    return {
        "status": final_status,
        "duration_sec": round(total_dur, 3),
        "error": " | ".join(errors) if errors else None,
        "tokens": tot_tok,
        "findings": all_findings,
    }


def save_summary(results: list[dict], total_challenges: int, model: str) -> dict:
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
        "total_challenges": total_challenges,
        "stats": stats,
        "total_duration_sec": round(sum(r.get("duration_sec", 0) for r in results), 2),
        "token_usage": token_totals,
        "estimated_cost_usd": compute_cost_usd(token_totals),
        "results": results,
    }
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    return summary


def main():
    parser = argparse.ArgumentParser(description="Chạy Alibaba OpenCodeReview (ocr) trên 18 blind challenges DVD")
    parser.add_argument("--model", default=os.environ.get("OPENAI_MODEL", MODEL_NAME))
    parser.add_argument("--resume", action="store_true", help="Bỏ qua các challenge đã success")
    parser.add_argument("--limit", type=int, default=0, help="Giới hạn số challenge chạy thử (0 = tất cả 18)")
    args = parser.parse_args()

    sync_ocr_config_from_env(args.model)

    with open(MAPPING_FILE, "r", encoding="utf-8") as f:
        mapping_data = json.load(f)

    challenges = mapping_data["challenges"]
    if args.limit > 0:
        challenges = challenges[: args.limit]

    existing = {}
    if args.resume and os.path.exists(OUTPUT_FILE):
        with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
            prev = json.load(f)
        for r in prev.get("results", []):
            if r.get("status") == "success":
                existing[r["challenge"]] = r
        print(f"Chế độ --resume: giữ lại {len(existing)} challenge đã success.\n")

    results = []
    for idx, ch_map in enumerate(challenges, start=1):
        orig_ch = ch_map["original_challenge"]
        if orig_ch in existing:
            results.append(existing[orig_ch])
            print(f"[{idx:02d}/{len(challenges)}] {ch_map['blind_challenge']} ({orig_ch})... SKIP (đã success)")
            continue

        in_scope_files = [f["original_path"] for f in ch_map["files"] if f["is_in_scope"]]
        print(f"[{idx:02d}/{len(challenges)}] {ch_map['blind_challenge']} ({orig_ch})...", end=" ", flush=True)
        run_res = run_ocr_challenge(ch_map, args.model)
        tok = (run_res.get("tokens") or {}).get("total_tokens", 0)
        print(f"{run_res['status'].upper()} ({len(run_res['findings'])} comments, {tok} tok, {run_res['duration_sec']}s)")
        if run_res["error"]:
            print(f"   -> Lỗi: {run_res['error'][:250]}")

        results.append(
            {
                "id": ch_map["id"],
                "challenge": orig_ch,
                "blind_challenge": ch_map["blind_challenge"],
                "title": ch_map["title"],
                "pragma": ch_map["pragma"],
                "files": in_scope_files,
                "status": run_res["status"],
                "duration_sec": run_res["duration_sec"],
                "error": run_res["error"],
                "tokens": run_res["tokens"],
                "ground_truth": ch_map["vulnerabilities"],
                "findings": run_res["findings"],
            }
        )
        summary = save_summary(results, len(challenges), args.model)

    summary = save_summary(results, len(challenges), args.model)
    print(f"\nHoàn tất OCR! Đã lưu kết quả tại '{OUTPUT_FILE}'")
    print(f"Thống kê: {summary['stats']} | Tổng thời gian: {summary['total_duration_sec']}s")
    print(f"Tổng token: {summary['token_usage']} | Chi phí ước tính: ${summary['estimated_cost_usd']:.4f}")


if __name__ == "__main__":
    main()
