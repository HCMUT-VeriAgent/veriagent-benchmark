"""
run_llm_chat_dvd.py
Chạy Baseline LLM Chat Thuần (Zero-shot, Single-turn, temperature=0, JSON mode) với model gpt-6.2-sol
trên tập dữ liệu ẩn danh đa file dataset_dvd18_blind/ (18 challenges).
Giữ nguyên thiết kế của Benchmark 1 (run_llm_chat_benchmark.py):
- 1 lượt gọi API duy nhất cho mỗi challenge, không dùng tool-calling, không agent loop, không few-shot/checklist.
- Trả về JSON chuẩn hóa có trường file, defi_category (OWASP/DeFi), dasp_category (DASP Top 10), severity, lines, description.
- Ánh xạ ngược tên file blind (contract_XX.sol) về file gốc (src/<challenge>/...) qua blind_mapping_dvd18.json.
"""

import argparse
import json
import os
import re
import time
import urllib.error
import urllib.request

DVD_ROOT = os.path.dirname(os.path.abspath(__file__))
ENV_FILE = os.path.join(DVD_ROOT, ".env")
MAPPING_FILE = os.path.join(DVD_ROOT, "blind_mapping_dvd18.json")
OUTPUT_FILE = os.path.join(DVD_ROOT, "llm_chat_results_dvd18.json")


def load_dotenv_file(env_path: str) -> None:
    """Tự động nạp biến môi trường từ file .env (nếu chưa có trên môi trường hệ thống)."""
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


load_dotenv_file(ENV_FILE)

DEFAULT_BASE_URL = "https://api.openai.com/v1"
DEFAULT_MODEL = "gpt-6.2-sol"
TIMEOUT_SEC = 300

# Biểu giá tham chiếu cố định của gpt-6.2-sol (giống Benchmark 1)
PRICE_INPUT_PER_1M = 2.00
PRICE_CACHE_READ_PER_1M = 0.10
PRICE_OUTPUT_PER_1M = 10.00

VALID_DEFI_CATEGORIES = [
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

VALID_DASP_CATEGORIES = [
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

SYSTEM_PROMPT = (
    "You are a smart contract security auditor. Analyze the given set of Solidity smart contracts "
    "for security vulnerabilities. Return ONLY a valid JSON object with a single key \"findings\" "
    "containing an array of vulnerability objects. Each object must have:\n"
    "- \"file\": exact filename from the provided `=== FILE: <filename> ===` headers (e.g. \"contract_01.sol\")\n"
    "- \"defi_category\": strictly one of [\"reentrancy\", \"access_control\", \"oracle_manipulation\", "
    "\"accounting_logic\", \"upgradeability_storage\", \"denial_of_service\", \"front_running\", "
    "\"bad_randomness\", \"calldata_validation\", \"unchecked_calls\"]\n"
    "- \"dasp_category\": strictly one of [\"access_control\", \"arithmetic\", \"bad_randomness\", "
    "\"denial_of_service\", \"front_running\", \"reentrancy\", \"short_addresses\", "
    "\"time_manipulation\", \"unchecked_low_level_calls\", \"other\"]\n"
    "- \"severity\": \"high\", \"medium\", or \"low\"\n"
    "- \"lines\": array of 1-based integer line numbers in that file directly causing the vulnerability\n"
    "- \"description\": concise explanation of the vulnerability\n"
    "Do not include style, naming, gas-optimization, or compiler-version remarks. "
    "If no security vulnerabilities exist, return {\"findings\": []}."
)


def add_line_numbers(source: str) -> str:
    lines = source.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    return "\n".join(f"{i}: {line}" for i, line in enumerate(lines, start=1))


def build_single_file_prompt(target_entry: dict, all_files: list[dict]) -> str:
    """Prompt đánh giá 1 file mục tiêu kèm mã nguồn các file phụ thuộc trong cùng challenge để giữ ngữ cảnh liên hợp đồng
    nhưng giới hạn phạm vi đầu ra vào 1 file duy nhất, tránh vượt ngưỡng timeout 120s của Cloudflare HTTP 524."""
    abs_target = os.path.join(DVD_ROOT, target_entry["blind_rel_path"].replace("/", os.sep))
    with open(abs_target, "r", encoding="utf-8") as fp:
        target_code = fp.read()

    ctx_blocks = []
    for f_entry in all_files:
        if f_entry["blind_file"] == target_entry["blind_file"]:
            continue
        abs_ctx = os.path.join(DVD_ROOT, f_entry["blind_rel_path"].replace("/", os.sep))
        with open(abs_ctx, "r", encoding="utf-8") as fp:
            ctx_code = fp.read()
        ctx_blocks.append(f"--- Context file: {f_entry['blind_file']} ---\n```solidity\n{ctx_code}\n```")

    ctx_section = ("\n\nSibling files in the same system (for cross-contract context only):\n\n" + "\n\n".join(ctx_blocks)) if ctx_blocks else ""
    return (
        f"Audit ONLY the target file `{target_entry['blind_file']}` below (report findings strictly in `{target_entry['blind_file']}` "
        f"with `" + f'"file": "{target_entry["blind_file"]}"' + "` and 1-based line numbers):\n\n"
        f"=== FILE: {target_entry['blind_file']} ===\n"
        f"```solidity\n{add_line_numbers(target_code)}\n```"
        f"{ctx_section}"
    )


def build_challenge_prompt(ch_map: dict) -> str:
    blocks = []
    for f_entry in ch_map["files"]:
        abs_p = os.path.join(DVD_ROOT, f_entry["blind_rel_path"].replace("/", os.sep))
        with open(abs_p, "r", encoding="utf-8") as fp:
            code = fp.read()
        role_note = "" if f_entry["is_in_scope"] else " (shared dependency)"
        blocks.append(
            f"=== FILE: {f_entry['blind_file']}{role_note} ===\n"
            f"```solidity\n{add_line_numbers(code)}\n```"
        )
    joined = "\n\n".join(blocks)
    return (
        "Audit the following multi-file Solidity smart contract system "
        f"(with 1-based line numbers per file):\n\n{joined}"
    )


def normalize_cat(cat: str, valid_list: list[str], fallback: str) -> str:
    c = re.sub(r"[\s\-]+", "_", (cat or "").strip().lower())
    return c if c in valid_list else fallback


def extract_json_object(text: str) -> dict | None:
    text = (text or "").strip()
    if not text:
        return None
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fence:
        text = fence.group(1).strip()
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


def call_chat_api(
    base_url: str,
    api_key: str,
    model: str,
    user_prompt: str,
    use_json_mode: bool = True,
    include_stream_usage: bool = False,
    reasoning_effort: str | None = None,
) -> dict:
    """Gọi /chat/completions trực tiếp (giống Benchmark 1) để lấy chuẩn usage tokens (prompt/cached/completion)."""
    url = base_url.rstrip("/") + "/chat/completions"
    payload: dict = {
        "model": model,
        "temperature": 0,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
    }
    if reasoning_effort:
        payload["reasoning_effort"] = reasoning_effort
    if use_json_mode:
        payload["response_format"] = {"type": "json_object"}

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
            "User-Agent": "OpenAI/Python",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=TIMEOUT_SEC) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def call_single_prompt(
    user_prompt: str,
    blind_to_orig: dict[str, str],
    default_file: str,
    base_url: str,
    api_key: str,
    model: str,
    reasoning_effort: str | None = None,
) -> dict:
    start_time = time.perf_counter()
    try:
        try:
            resp_data = call_chat_api(
                base_url, api_key, model, user_prompt, use_json_mode=True, reasoning_effort=reasoning_effort
            )
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")
            if e.code == 400 and (
                "response_format" in err_body.lower()
                or "stream_options" in err_body.lower()
                or "reasoning_effort" in err_body.lower()
            ):
                resp_data = call_chat_api(
                    base_url,
                    api_key,
                    model,
                    user_prompt,
                    use_json_mode=("response_format" not in err_body.lower()),
                    include_stream_usage=("stream_options" not in err_body.lower()),
                    reasoning_effort=(None if "reasoning_effort" in err_body.lower() else reasoning_effort),
                )
            else:
                return {
                    "status": "error",
                    "http_code": e.code,
                    "duration_sec": round(time.perf_counter() - start_time, 3),
                    "error": f"HTTP {e.code}: {err_body[:450]}",
                    "tokens": {},
                    "findings": [],
                }

        duration = round(time.perf_counter() - start_time, 3)
        usage = resp_data.get("usage") or {}
        input_tokens = usage.get("prompt_tokens", usage.get("input_tokens", 0)) or 0
        output_tokens = usage.get("completion_tokens", usage.get("output_tokens", 0)) or 0
        prompt_details = usage.get("prompt_tokens_details") or usage.get("input_tokens_details") or {}
        cache_read_tokens = prompt_details.get("cached_tokens", usage.get("cache_read_tokens", 0)) or 0
        total_tokens = usage.get("total_tokens", input_tokens + output_tokens) or (input_tokens + output_tokens)

        tokens = {
            "input_tokens": int(input_tokens),
            "output_tokens": int(output_tokens),
            "cache_read_tokens": int(cache_read_tokens),
            "total_tokens": int(total_tokens),
        }

        choices = resp_data.get("choices") or []
        content = ((choices[0].get("message") or {}).get("content") or "") if choices else ""

        parsed = extract_json_object(content)
        if parsed is None or not isinstance(parsed.get("findings"), list):
            return {
                "status": "error",
                "duration_sec": duration,
                "error": f"Không parse được JSON findings từ LLM: {content[:400]}",
                "tokens": tokens,
                "findings": [],
            }

        findings = []
        for item in parsed["findings"]:
            if not isinstance(item, dict):
                continue
            raw_bf = os.path.basename((item.get("file") or "").strip())
            if raw_bf.startswith("shared_"):
                continue
            orig_file = blind_to_orig.get(raw_bf, default_file if len(blind_to_orig) == 1 else None)
            if orig_file is None:
                continue

            raw_lines = item.get("lines") or []
            if isinstance(raw_lines, int):
                raw_lines = [raw_lines]
            lines = sorted({int(x) for x in raw_lines if isinstance(x, int) and x > 0})

            defi_cat = normalize_cat(item.get("defi_category", ""), VALID_DEFI_CATEGORIES, "accounting_logic")
            dasp_cat = normalize_cat(item.get("dasp_category", ""), VALID_DASP_CATEGORIES, "other")

            findings.append(
                {
                    "file": orig_file,
                    "blind_file": raw_bf,
                    "check": defi_cat,
                    "defi_category": defi_cat,
                    "dasp_category": dasp_cat,
                    "impact": (item.get("severity") or "medium").strip().lower(),
                    "confidence": None,
                    "lines": lines,
                    "description": (item.get("description") or "").strip(),
                }
            )

        return {
            "status": "success",
            "duration_sec": duration,
            "error": None,
            "tokens": tokens,
            "findings": findings,
        }

    except TimeoutError:
        return {
            "status": "timeout",
            "duration_sec": float(TIMEOUT_SEC),
            "error": f"Timeout after {TIMEOUT_SEC}s",
            "tokens": {},
            "findings": [],
        }
    except Exception as e:
        return {
            "status": "error",
            "duration_sec": round(time.perf_counter() - start_time, 3),
            "error": str(e)[:500],
            "tokens": {},
            "findings": [],
        }


def run_llm_chat_challenge(ch_map: dict, base_url: str, api_key: str, model: str) -> dict:
    in_scope_entries = [f for f in ch_map["files"] if f["is_in_scope"]]
    blind_to_orig = {f["blind_file"]: f["original_path"] for f in in_scope_entries}
    default_file = in_scope_entries[0]["original_path"]

    # Gọi 1 lượt Single-turn Zero-shot cho toàn bộ challenge với reasoning_effort="medium"
    # để hoàn tất ổn định dưới ngưỡng cắt 100-120s của proxy Cloudflare (tránh HTTP 524).
    prompt = build_challenge_prompt(ch_map)
    res = call_single_prompt(
        prompt, blind_to_orig, default_file, base_url, api_key, model, reasoning_effort="medium"
    )
    if res["status"] == "success":
        return res

    # Fallback: nếu challenge lớn vẫn chạm HTTP 524, tách theo từng file in-scope kèm ngữ cảnh file anh em
    tot_dur = res["duration_sec"]
    tot_tok = {"input_tokens": 0, "output_tokens": 0, "cache_read_tokens": 0, "total_tokens": 0}
    all_findings = []
    statuses = []
    errors = []

    for f_entry in in_scope_entries:
        f_prompt = build_single_file_prompt(f_entry, ch_map["files"])
        single_map = {f_entry["blind_file"]: f_entry["original_path"]}
        f_res = call_single_prompt(
            f_prompt, single_map, f_entry["original_path"], base_url, api_key, model, reasoning_effort="medium"
        )
        tot_dur += f_res["duration_sec"]
        statuses.append(f_res["status"])
        if f_res.get("error"):
            errors.append(f"{f_entry['blind_file']}: {f_res['error']}")
        for k in tot_tok:
            tot_tok[k] += (f_res.get("tokens") or {}).get(k, 0)
        all_findings.extend(f_res["findings"])

    final_status = "success" if "success" in statuses else ("timeout" if "timeout" in statuses else "error")
    return {
        "status": final_status,
        "duration_sec": round(tot_dur, 3),
        "error": " | ".join(errors) if errors else None,
        "tokens": tot_tok,
        "findings": all_findings,
    }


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


def save_summary(results: list[dict], total_challenges: int, model: str, base_url: str) -> dict:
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
        "tool": "vanilla-llm-chat",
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
    parser = argparse.ArgumentParser(description="Chạy Baseline LLM Chat thuần trên 18 blind challenges DVD")
    parser.add_argument("--model", default=os.environ.get("OPENAI_MODEL", DEFAULT_MODEL))
    parser.add_argument("--base-url", default=os.environ.get("OPENAI_BASE_URL", DEFAULT_BASE_URL))
    parser.add_argument("--resume", action="store_true", help="Bỏ qua các challenge đã success")
    parser.add_argument("--limit", type=int, default=0, help="Giới hạn số challenge chạy thử (0 = chạy đủ 18)")
    args = parser.parse_args()

    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise EnvironmentError(
            "Thiếu biến môi trường OPENAI_API_KEY. Hãy thiết lập trước khi chạy:\n"
            '  $env:OPENAI_API_KEY = "sk-..."\n'
            '  $env:OPENAI_BASE_URL = "https://<BASE_URL>/v1"'
        )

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
        run_res = run_llm_chat_challenge(ch_map, args.base_url, api_key, args.model)
        tok = (run_res.get("tokens") or {}).get("total_tokens", 0)
        print(f"{run_res['status'].upper()} ({len(run_res['findings'])} findings, {tok} tok, {run_res['duration_sec']}s)")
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
        summary = save_summary(results, len(challenges), args.model, args.base_url)

    summary = save_summary(results, len(challenges), args.model, args.base_url)
    print(f"\nHoàn tất LLM Chat! Đã lưu kết quả tại '{OUTPUT_FILE}'")
    print(f"Thống kê: {summary['stats']} | Tổng thời gian: {summary['total_duration_sec']}s")
    print(f"Tổng token: {summary['token_usage']} | Chi phí ước tính: ${summary['estimated_cost_usd']:.4f}")


if __name__ == "__main__":
    main()
