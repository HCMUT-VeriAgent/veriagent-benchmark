"""
run_w3goaudit_dvd.py
Chạy W3GoAudit v0.8.0 (với 20 official WQL templates v3.0.1) trên 18 challenges của Damn Vulnerable DeFi v4.1.0.
Quét từng thư mục src/<challenge> để tận dụng cross-file AST/xref và lưu kết quả chuẩn hóa vào w3goaudit_results_dvd18.json.
"""

import json
import os
import shutil
import subprocess
import tempfile
import time
import uuid

DVD_ROOT = os.path.dirname(os.path.abspath(__file__))
WORKSPACE_ROOT = os.path.dirname(DVD_ROOT)
GROUND_TRUTH_FILE = os.path.join(DVD_ROOT, "ground_truth_dvd18.json")
OUTPUT_FILE = os.path.join(DVD_ROOT, "w3goaudit_results_dvd18.json")

W3GOAUDIT_BIN = os.path.join(WORKSPACE_ROOT, "w3goaudit", "w3goaudit.exe")
TEMPLATES_DIR = os.path.join(WORKSPACE_ROOT, "w3goaudit-templates", "official")
TIMEOUT_SEC = 60


def normalize_rel_file(raw_file: str, ch_files: list[str]) -> str:
    if not raw_file:
        return ""
    norm = raw_file.replace("\\", "/")
    try:
        rel = os.path.relpath(os.path.abspath(os.path.join(DVD_ROOT, raw_file)), DVD_ROOT).replace("\\", "/")
        if rel in ch_files:
            return rel
    except ValueError:
        pass
    base = os.path.basename(norm)
    for cf in ch_files:
        if norm.endswith(cf) or os.path.basename(cf) == base:
            return cf
    return norm


def extract_lines(finding: dict, target_file: str, ch_files: list[str]) -> list[int]:
    lines = set()
    loc = finding.get("location") or {}
    start_line = loc.get("line")
    end_line = loc.get("endLine") or start_line
    if isinstance(start_line, int) and start_line > 0:
        end = end_line if (isinstance(end_line, int) and end_line >= start_line) else start_line
        lines.update(range(start_line, end + 1))

    for rel in finding.get("related") or []:
        rel_file = normalize_rel_file(rel.get("file", ""), ch_files)
        if not rel_file or rel_file == target_file:
            r_start = rel.get("line")
            r_end = rel.get("endLine") or r_start
            if isinstance(r_start, int) and r_start > 0:
                end = r_end if (isinstance(r_end, int) and r_end >= r_start) else r_start
                lines.update(range(r_start, end + 1))

    return sorted(lines)


def run_w3goaudit_challenge(ch: dict) -> dict:
    ch_dir = os.path.join(DVD_ROOT, "src", ch["challenge"])
    ch_files = ch["files"]
    start_time = time.perf_counter()
    tmp_out_dir = os.path.join(tempfile.gettempdir(), f"w3goaudit_dvd_{uuid.uuid4().hex}")

    try:
        cmd = [
            W3GOAUDIT_BIN,
            ch_dir,
            "-t",
            TEMPLATES_DIR,
            "-o",
            tmp_out_dir,
            "--no-color",
        ]
        proc = subprocess.run(
            cmd,
            cwd=DVD_ROOT,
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
            loc = item.get("location") or {}
            rel_file = normalize_rel_file(loc.get("file", ""), ch_files)
            if rel_file not in ch_files:
                continue
            title = (item.get("title") or "").strip()
            msg = (item.get("message") or "").strip()
            desc = f"{title}: {msg}" if title and msg else (title or msg)
            findings.append(
                {
                    "file": rel_file,
                    "contract": loc.get("contract"),
                    "function": loc.get("function"),
                    "check": item.get("template_id"),
                    "impact": item.get("severity"),
                    "confidence": item.get("confidence"),
                    "lines": extract_lines(item, rel_file, ch_files),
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
        raise FileNotFoundError(f"Không tìm thấy binary w3goaudit: {W3GOAUDIT_BIN}")
    if not os.path.exists(TEMPLATES_DIR):
        raise FileNotFoundError(f"Không tìm thấy thư mục templates: {TEMPLATES_DIR}")

    with open(GROUND_TRUTH_FILE, "r", encoding="utf-8") as f:
        gt_data = json.load(f)

    challenges = gt_data["challenges"]
    results = []
    stats = {"success": 0, "error": 0, "timeout": 0}
    total_start = time.perf_counter()

    for idx, ch in enumerate(challenges, start=1):
        print(f"[{idx:02d}/{len(challenges)}] {ch['challenge']} ({len(ch['files'])} files)...", end=" ", flush=True)
        run_res = run_w3goaudit_challenge(ch)
        stats[run_res["status"]] += 1
        print(f"{run_res['status'].upper()} ({len(run_res['findings'])} findings, {run_res['duration_sec']}s)")

        results.append(
            {
                "id": ch["id"],
                "challenge": ch["challenge"],
                "title": ch["title"],
                "pragma": ch["pragma"],
                "files": ch["files"],
                "status": run_res["status"],
                "duration_sec": run_res["duration_sec"],
                "error": run_res["error"],
                "ground_truth": ch["vulnerabilities"],
                "findings": run_res["findings"],
            }
        )

    summary = {
        "tool": "w3goaudit",
        "version": "v0.8.0 (templates v3.0.1)",
        "dataset": gt_data["dataset"],
        "total_challenges": len(challenges),
        "total_in_scope_files": gt_data["total_in_scope_files"],
        "stats": stats,
        "total_duration_sec": round(time.perf_counter() - total_start, 2),
        "results": results,
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print(f"\nHoàn tất W3GoAudit! Đã lưu kết quả tại '{OUTPUT_FILE}'")
    print(f"Thống kê: {stats} | Tổng thời gian: {summary['total_duration_sec']}s")


if __name__ == "__main__":
    main()
