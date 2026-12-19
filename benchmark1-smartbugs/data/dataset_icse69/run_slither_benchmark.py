import json
import os
import re
import subprocess
import tempfile
import time
import uuid

DATASET_DIR = os.path.dirname(os.path.abspath(__file__))
GROUND_TRUTH_FILE = os.path.join(DATASET_DIR, "ground_truth_69.json")
OUTPUT_FILE = os.path.join(os.path.dirname(DATASET_DIR), "slither_results_69.json")
TIMEOUT_SEC = 60  # Giới hạn thời gian chạy mỗi contract (giây)
MIN_SOLC_VERSION = (0, 4, 9)  # solc-select trên Windows chỉ có bản build từ 0.4.9 trở lên
SOLC_VERSION_OVERRIDES = {
    "0.4.15": "0.4.16",  # Windows solc-select 0.4.15 là bản nightly (< 0.4.15), gây lỗi pragma ^0.4.15
}


def parse_solc_version(pragma_str: str) -> str:
    """Trích xuất phiên bản dạng X.Y.Z từ trường pragma (mặc định 0.4.25 nếu thiếu)."""
    if not pragma_str:
        return "0.4.25"
    match = re.search(r"(\d+)\.(\d+)\.(\d+)", str(pragma_str))
    if not match:
        return "0.4.25"
    ver_tuple = tuple(int(x) for x in match.groups())
    if ver_tuple < MIN_SOLC_VERSION:
        return ".".join(str(x) for x in MIN_SOLC_VERSION)
    ver_str = match.group(0)
    return SOLC_VERSION_OVERRIDES.get(ver_str, ver_str)


def switch_solc(version: str) -> bool:
    """Chuyển phiên bản solc và tự động cài đặt nếu chưa có."""
    res = subprocess.run(
        ["solc-select", "use", version, "--always-install"],
        capture_output=True,
        text=True,
    )
    return res.returncode == 0


def run_slither(sol_file: str) -> dict:
    """Chạy Slither trên 1 file .sol và trả về kết quả đã chuẩn hóa."""
    start_time = time.perf_counter()

    # Dùng đường dẫn file tạm chưa tồn tại để Slither ghi kết quả JSON mà không bị chặn ghi đè
    tmp_json = os.path.join(tempfile.gettempdir(), f"slither_{uuid.uuid4().hex}.json")

    try:
        proc = subprocess.run(
            ["slither", sol_file, "--json", tmp_json],
            capture_output=True,
            text=True,
            timeout=TIMEOUT_SEC,
        )
        duration = round(time.perf_counter() - start_time, 3)

        if not os.path.exists(tmp_json) or os.path.getsize(tmp_json) == 0:
            return {
                "status": "error",
                "duration_sec": duration,
                "error": proc.stderr.strip()[-500:],  # Lấy 500 ký tự lỗi cuối
                "findings": [],
            }

        with open(tmp_json, "r", encoding="utf-8") as f:
            raw_data = json.load(f)

        detectors = raw_data.get("results", {}).get("detectors", [])
        findings = []
        for d in detectors:
            # Gom tất cả các dòng code liên quan đến cảnh báo
            lines = sorted(
                {
                    line
                    for elem in d.get("elements", [])
                    for line in elem.get("source_mapping", {}).get("lines", [])
                }
            )
            findings.append(
                {
                    "check": d.get("check"),
                    "impact": d.get("impact"),
                    "confidence": d.get("confidence"),
                    "lines": lines,
                    "description": d.get("description", "").strip(),
                }
            )

        return {
            "status": "success" if raw_data.get("success", False) else "error",
            "duration_sec": duration,
            "error": raw_data.get("error"),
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
        if os.path.exists(tmp_json):
            os.remove(tmp_json)


def main():
    with open(GROUND_TRUTH_FILE, "r", encoding="utf-8") as f:
        contracts = json.load(f)

    results = []
    stats = {"success": 0, "error": 0, "timeout": 0}
    total_start = time.perf_counter()

    for idx, item in enumerate(contracts, start=1):
        short_path = item["path"].replace("\\", "/").removeprefix("dataset/")
        sol_file = os.path.join(DATASET_DIR, short_path)
        solc_ver = parse_solc_version(item.get("pragma", ""))

        print(f"[{idx}/{len(contracts)}] {short_path} (solc {solc_ver})...", end=" ", flush=True)

        if not switch_solc(solc_ver):
            print("LỖI SOLC")
            stats["error"] += 1
            results.append(
                {
                    "name": item.get("name"),
                    "path": short_path,
                    "pragma": solc_ver,
                    "status": "error",
                    "duration_sec": 0,
                    "error": f"Không thể chuyển sang solc {solc_ver}",
                    "ground_truth": item.get("vulnerabilities", []),
                    "findings": [],
                }
            )
            continue

        run_res = run_slither(sol_file)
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