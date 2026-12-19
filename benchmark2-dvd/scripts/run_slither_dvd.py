"""
run_slither_dvd.py
Chạy Slither v0.11.6 (với solc 0.8.25 và Foundry remappings) trên 18 challenges của Damn Vulnerable DeFi v4.1.0.
- Tự động xác định tập root files tối thiểu trong mỗi challenge để phân tích đầy đủ mọi file in-scope mà không biên dịch trùng lặp.
- Chỉ giữ các findings có source_mapping nằm trong file in-scope của challenge (loại bỏ hoàn toàn cảnh báo từ lib/).
- Khử trùng lặp (deduplicate) theo (file, check, lines) trong phạm vi từng challenge.
"""

import json
import os
import re
import subprocess
import tempfile
import time
import uuid

DVD_ROOT = os.path.dirname(os.path.abspath(__file__))
WORKSPACE_ROOT = os.path.dirname(DVD_ROOT)
DVD_DIRNAME = os.path.basename(DVD_ROOT)
GROUND_TRUTH_FILE = os.path.join(DVD_ROOT, "ground_truth_dvd18.json")
REMAPPINGS_FILE = os.path.join(DVD_ROOT, "remappings.txt")
OUTPUT_FILE = os.path.join(DVD_ROOT, "slither_results_dvd18.json")

SOLC_VERSION = "0.8.25"
TIMEOUT_SEC = 120


def resolve_solc_binary() -> str:
    """Tìm đường dẫn binary solc 0.8.25 trực tiếp (tránh gọi mạng qua solc-select nếu đã cài)."""
    artifact = os.path.join(
        os.path.expanduser("~"), ".solc-select", "artifacts", f"solc-{SOLC_VERSION}", f"solc-{SOLC_VERSION}.exe"
    )
    if os.path.exists(artifact):
        return artifact
    ver_check = subprocess.run(["solc", "--version"], capture_output=True, text=True)
    if ver_check.returncode == 0 and SOLC_VERSION in (ver_check.stdout or ""):
        return "solc"
    res = subprocess.run(
        ["solc-select", "use", SOLC_VERSION, "--always-install"],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        raise RuntimeError(f"Không thể kích hoạt solc {SOLC_VERSION}: {res.stderr or res.stdout}")
    return artifact if os.path.exists(artifact) else "solc"


def load_remappings() -> str:
    """Nạp remappings.txt và ánh xạ tương đối từ WORKSPACE_ROOT để tránh crytic-compile tự gọi forge config (evm_version=osaka)."""
    remaps = []
    with open(REMAPPINGS_FILE, "r", encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s or "=" not in s:
                continue
            prefix, target = s.split("=", 1)
            target = target.lstrip("./")
            remaps.append(f"{prefix}={DVD_DIRNAME}/{target}")
    # Bổ sung remap cho import kiểu 'src/...' (vd puppet-v3 import '../../src/DamnValuableToken.sol')
    remaps.append(f"src/={DVD_DIRNAME}/src/")
    return " ".join(remaps)


def find_challenge_root_files(ch_files: list[str]) -> list[str]:
    """Tìm tập file gốc tối thiểu trong ch_files sao cho mọi file trong ch_files đều được bao phủ qua đồ thị import."""
    adj: dict[str, set[str]] = {f: set() for f in ch_files}
    by_base = {os.path.basename(f): f for f in ch_files}

    for f in ch_files:
        abs_p = os.path.join(DVD_ROOT, f.replace("/", os.sep))
        with open(abs_p, "r", encoding="utf-8") as fp:
            code = fp.read()
        for m in re.finditer(r'import\s+[^;]*?["\'](\.[^"\']+)["\']', code):
            imp_base = os.path.basename(m.group(1))
            if imp_base in by_base and by_base[imp_base] != f:
                adj[f].add(by_base[imp_base])

    # Tìm bao đóng bắc cầu cho từng file
    reachable: dict[str, set[str]] = {}
    for f in ch_files:
        seen = {f}
        stack = [f]
        while stack:
            cur = stack.pop()
            for nxt in adj[cur]:
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append(nxt)
        reachable[f] = seen

    # Các file không được bất kỳ file nào khác trong challenge import chắc chắn là root
    imported_by_other = {nxt for f in ch_files for nxt in adj[f]}
    roots = [f for f in ch_files if f not in imported_by_other]

    covered = set()
    for r in roots:
        covered |= reachable[r]

    # Phòng trường hợp có chu trình import hiếm gặp
    while len(covered) < len(ch_files):
        best = max(
            (f for f in ch_files if f not in roots),
            key=lambda x: len(reachable[x] - covered),
        )
        roots.append(best)
        covered |= reachable[best]

    return roots


def normalize_filename(raw_path: str, ch_files_set: set[str], by_base: dict[str, str]) -> str | None:
    if not raw_path:
        return None
    norm = raw_path.replace("\\", "/").lstrip("./")
    if norm.startswith(f"{DVD_DIRNAME}/"):
        norm = norm[len(DVD_DIRNAME) + 1 :]
    if norm in ch_files_set:
        return norm
    # Thử chuẩn hóa relpath từ DVD_ROOT
    for base_dir in (WORKSPACE_ROOT, DVD_ROOT):
        try:
            rel = os.path.relpath(os.path.abspath(os.path.join(base_dir, raw_path)), DVD_ROOT).replace("\\", "/")
            if rel in ch_files_set:
                return rel
        except ValueError:
            pass
    # Không khớp theo basename nếu đường dẫn rõ ràng nằm trong lib/
    if norm.startswith("lib/") or "/lib/" in norm:
        return None
    base = os.path.basename(norm)
    if base in by_base and f"/{base}" in f"/{norm}":
        cand = by_base[base]
        if norm.endswith(cand):
            return cand
    return None


def run_slither_on_root(root_rel: str, remaps_str: str, ch_files: list[str], solc_bin: str) -> dict:
    tmp_json = os.path.join(tempfile.gettempdir(), f"slither_dvd_{uuid.uuid4().hex}.json")
    ch_files_set = set(ch_files)
    by_base = {os.path.basename(f): f for f in ch_files}
    ws_target = f"{DVD_DIRNAME}/{root_rel}"

    cmd = [
        "slither",
        ws_target,
        "--compile-force-framework",
        "solc",
        "--solc",
        solc_bin,
        "--solc-remaps",
        remaps_str,
        "--solc-args",
        "--optimize --optimize-runs 200 --evm-version cancun",
        "--json",
        tmp_json,
    ]

    env = os.environ.copy()
    env["FOUNDRY_EVM_VERSION"] = "cancun"

    start_time = time.perf_counter()
    try:
        proc = subprocess.run(
            cmd,
            cwd=WORKSPACE_ROOT,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=TIMEOUT_SEC,
        )
        duration = time.perf_counter() - start_time

        if not os.path.exists(tmp_json) or os.path.getsize(tmp_json) == 0:
            return {
                "status": "error",
                "duration_sec": duration,
                "error": (proc.stderr or proc.stdout or "").strip()[-500:],
                "findings": [],
            }

        with open(tmp_json, "r", encoding="utf-8") as f:
            raw_data = json.load(f)

        if not raw_data.get("success", False):
            return {
                "status": "error",
                "duration_sec": duration,
                "error": str(raw_data.get("error") or proc.stderr or "")[-500:],
                "findings": [],
            }

        findings = []
        for d in raw_data.get("results", {}).get("detectors", []):
            # Gom dòng theo từng file in-scope
            lines_by_file: dict[str, set[int]] = {}
            for elem in d.get("elements", []):
                sm = elem.get("source_mapping") or {}
                raw_fn = sm.get("filename_relative") or sm.get("filename_short") or ""
                matched_file = normalize_filename(raw_fn, ch_files_set, by_base)
                if matched_file:
                    lines_by_file.setdefault(matched_file, set()).update(
                        ln for ln in (sm.get("lines") or []) if isinstance(ln, int) and ln > 0
                    )

            for matched_file, line_set in lines_by_file.items():
                findings.append(
                    {
                        "file": matched_file,
                        "check": d.get("check"),
                        "impact": d.get("impact"),
                        "confidence": d.get("confidence"),
                        "lines": sorted(line_set),
                        "description": (d.get("description") or "").strip(),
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
            "duration_sec": float(TIMEOUT_SEC),
            "error": f"Timeout after {TIMEOUT_SEC}s",
            "findings": [],
        }
    finally:
        if os.path.exists(tmp_json):
            os.remove(tmp_json)


def main():
    solc_bin = resolve_solc_binary()
    remaps_str = load_remappings()

    with open(GROUND_TRUTH_FILE, "r", encoding="utf-8") as f:
        gt_data = json.load(f)

    challenges = gt_data["challenges"]
    results = []
    stats = {"success": 0, "error": 0, "timeout": 0}
    total_start = time.perf_counter()

    for idx, ch in enumerate(challenges, start=1):
        roots = find_challenge_root_files(ch["files"])
        print(
            f"[{idx:02d}/{len(challenges)}] {ch['challenge']} ({len(ch['files'])} files, {len(roots)} root)...",
            end=" ",
            flush=True,
        )

        ch_duration = 0.0
        ch_status = "success"
        ch_errors = []
        dedup_map = {}

        for r_file in roots:
            res = run_slither_on_root(r_file, remaps_str, ch["files"], solc_bin)
            ch_duration += res["duration_sec"]
            if res["status"] == "timeout":
                ch_status = "timeout"
                ch_errors.append(f"{r_file}: {res['error']}")
            elif res["status"] == "error" and ch_status != "timeout":
                ch_status = "error"
                ch_errors.append(f"{r_file}: {res['error']}")
            for fd in res["findings"]:
                key = (fd["file"], fd["check"], tuple(fd["lines"]))
                if key not in dedup_map:
                    dedup_map[key] = fd

        ch_duration = round(ch_duration, 3)
        ch_findings = list(dedup_map.values())
        stats[ch_status] += 1
        print(f"{ch_status.upper()} ({len(ch_findings)} in-scope findings, {ch_duration}s)")
        if ch_errors:
            print("   -> Lỗi:", " | ".join(ch_errors))

        results.append(
            {
                "id": ch["id"],
                "challenge": ch["challenge"],
                "title": ch["title"],
                "pragma": ch["pragma"],
                "files": ch["files"],
                "root_files_analyzed": roots,
                "status": ch_status,
                "duration_sec": ch_duration,
                "error": " | ".join(ch_errors) if ch_errors else None,
                "ground_truth": ch["vulnerabilities"],
                "findings": ch_findings,
            }
        )

    summary = {
        "tool": "slither",
        "version": "v0.11.6",
        "solc_version": SOLC_VERSION,
        "dataset": gt_data["dataset"],
        "total_challenges": len(challenges),
        "total_in_scope_files": gt_data["total_in_scope_files"],
        "stats": stats,
        "total_duration_sec": round(time.perf_counter() - total_start, 2),
        "results": results,
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print(f"\nHoàn tất Slither! Đã lưu kết quả tại '{OUTPUT_FILE}'")
    print(f"Thống kê: {stats} | Tổng thời gian: {summary['total_duration_sec']}s")


if __name__ == "__main__":
    main()
