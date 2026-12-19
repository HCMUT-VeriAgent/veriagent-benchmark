import json
import os
import shutil
import subprocess
import tempfile
import time
import uuid

DATASET_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(DATASET_DIR)
GROUND_TRUTH_FILE = os.path.join(DATASET_DIR, "ground_truth_69.json")
OUTPUT_FILE = os.path.join(REPO_ROOT, "w3goaudit_results_69.json")

# Đường dẫn mặc định tới binary w3goaudit.exe và thư mục official templates
DATASET_PARENT = os.path.dirname(os.path.dirname(REPO_ROOT))
W3GOAUDIT_BIN = os.path.join(DATASET_PARENT, "w3goaudit", "w3goaudit.exe")
TEMPLATES_DIR = os.path.join(DATASET_PARENT, "w3goaudit-templates", "official")

TIMEOUT_SEC = 60  # Giới hạn thời gian chạy mỗi contract (giây)


def extract_lines(finding: dict) -> list[int]:
    """Gom tất cả các dòng code liên quan từ location và related của 1 finding."""
    lines = set()
    loc = finding.get("location") or {}
    start_line = loc.get("line")
    end_line = loc.get("endLine") or start_line
    if isinstance(start_line, int) and start_line > 0:
        end = end_line if (isinstance(end_line, int) and end_line >= start_line) else start_line
        lines.update(range(start_line, end + 1))

    for rel in finding.get("related") or []:
        r_start = rel.get("line")
        r_end = rel.get("endLine") or r_start
        if isinstance(r_start, int) and r_start > 0:
            end = r_end if (isinstance(r_end, int) and r_end >= r_start) else r_start
            lines.update(range(r_start, end + 1))

    return sorted(lines)


def run_w3goaudit(sol_file: str) -> dict:
    """Chạy w3goaudit trên 1 file .sol và trả về kết quả chuẩn hóa giống Slither."""
    start_time = time.perf_counter()
    tmp_out_dir = os.path.join(tempfile.gettempdir(), f"w3goaudit_{uuid.uuid4().hex}")

    try:
        cmd = [
            W3GOAUDIT_BIN,
            sol_file,
            "-t",
            TEMPLATES_DIR,
            "-o",
            tmp_out_dir,
            "--no-color",
        ]
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=TIMEOUT_SEC,
        )
        duration = round(time.perf_counter() - start_time, 3)

        findings_json = os.path.join(tmp_out_dir, "data", "findings.json")
        if proc.returncode != 0 or not os.path.exists(findings_json):
            err_msg = (proc.stderr or proc.stdout or "").strip()[-500:]
            return {
                "status": "error",
                "duration_sec": duration,
                "error": err_msg or f"Exit code {proc.returncode}",
                "findings": [],
            }

        with open(findings_json, "r", encoding="utf-8") as f:
            raw_data = json.load(f)

        findings = []
        for item in raw_data.get("findings") or []:
            title = (item.get("title") or "").strip()
            msg = (item.get("message") or "").strip()
            desc = f"{title}: {msg}" if title and msg else (title or msg)
            findings.append(
                {
                    "check": item.get("template_id"),
                    "impact": item.get("severity"),
                    "confidence": item.get("confidence"),
                    "lines": extract_lines(item),
                    "description": desc,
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
            "duration_sec": TIMEOUT_SEC,
            "error": f"Timeout after {TIMEOUT_SEC}s",
            "findings": [],
        }
    finally:
        if os.path.exists(tmp_out_dir):
            shutil.rmtree(tmp_out_dir, ignore_errors=True)


def main():
    if not os.path.exists(W3GOAUDIT_BIN):
        raise FileNotFoundError(f"Không tìm thấy binary w3goaudit tại: {W3GOAUDIT_BIN}")
    if not os.path.exists(TEMPLATES_DIR):
        raise FileNotFoundError(f"Không tìm thấy thư mục templates tại: {TEMPLATES_DIR}")

    with open(GROUND_TRUTH_FILE, "r", encoding="utf-8") as f:
        contracts = json.load(f)

    results = []
    stats = {"success": 0, "error": 0, "timeout": 0}
    total_start = time.perf_counter()

    for idx, item in enumerate(contracts, start=1):
        short_path = item["path"].replace("\\", "/").removeprefix("dataset/")
        sol_file = os.path.join(DATASET_DIR, short_path)
        pragma = item.get("pragma", "")

        print(f"[{idx}/{len(contracts)}] {short_path}...", end=" ", flush=True)

        run_res = run_w3goaudit(sol_file)
        stats[run_res["status"]] += 1
        print(f"{run_res['status'].upper()} ({len(run_res['findings'])} findings, {run_res['duration_sec']}s)")

        results.append(
            {
                "name": item.get("name"),
                "path": short_path,
                "pragma": pragma,
                "status": run_res["status"],
                "duration_sec": run_res["duration_sec"],
                "error": run_res["error"],
                "ground_truth": item.get("vulnerabilities", []),
                "findings": run_res["findings"],
            }
        )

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
