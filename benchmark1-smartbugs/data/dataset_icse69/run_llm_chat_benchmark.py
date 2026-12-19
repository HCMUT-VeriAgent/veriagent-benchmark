import argparse
import json
import os
import re
import time
import urllib.error
import urllib.request

DATASET_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(DATASET_DIR)
MAPPING_FILE = os.path.join(REPO_ROOT, "blind_mapping_69.json")
OUTPUT_FILE = os.path.join(REPO_ROOT, "llm_chat_results_69.json")

DEFAULT_BASE_URL = "https://api.openai.com/v1"
DEFAULT_MODEL = "gpt-6.2-sol"
TIMEOUT_SEC = 120

# Bảng giá tham chiếu cho gpt-6.2-sol (USD / 1M tokens)
PRICE_INPUT_PER_1M = 2.00
PRICE_CACHE_READ_PER_1M = 0.10
PRICE_OUTPUT_PER_1M = 10.00

VALID_CATEGORIES = [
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
    "You are a smart contract security auditor. Analyze the given Solidity smart contract "
    "for security vulnerabilities. Return ONLY a valid JSON object with a single key \"findings\" "
    "containing an array of vulnerability objects. Each object must have:\n"
    "- \"category\": strictly one of [\"access_control\", \"arithmetic\", \"bad_randomness\", "
    "\"denial_of_service\", \"front_running\", \"reentrancy\", \"short_addresses\", "
    "\"time_manipulation\", \"unchecked_low_level_calls\", \"other\"]\n"
    "- \"severity\": \"high\", \"medium\", or \"low\"\n"
    "- \"lines\": array of 1-based integer line numbers directly causing the vulnerability\n"
    "- \"description\": concise explanation of the vulnerability\n"
    "Do not include style, naming, or compiler-version remarks. If no security vulnerabilities exist, "
    "return {\"findings\": []}."
)


def add_line_numbers(source: str) -> str:
    lines = source.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    return "\n".join(f"{i}: {line}" for i, line in enumerate(lines, start=1))


def normalize_category(cat: str) -> str:
    c = re.sub(r"[\s\-]+", "_", (cat or "").strip().lower())
    return c if c in VALID_CATEGORIES else "other"


def extract_json_object(text: str) -> dict | None:
    text = (text or "").strip()
    if not text:
        return None
    # Bóc khỏi markdown code fence nếu có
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


def call_chat_api(base_url: str, api_key: str, model: str, numbered_code: str, use_json_mode: bool = True) -> dict:
    url = base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        "temperature": 0,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Audit the following Solidity smart contract (with 1-based line numbers):\n\n```solidity\n{numbered_code}\n```",
            },
        ],
    }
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


def run_llm_chat(blind_file_path: str, base_url: str, api_key: str, model: str) -> dict:
    start_time = time.perf_counter()
    with open(blind_file_path, "r", encoding="utf-8", errors="replace") as f:
        source = f.read()
    numbered_code = add_line_numbers(source)

    try:
        try:
            resp_data = call_chat_api(base_url, api_key, model, numbered_code, use_json_mode=True)
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")
            # Nếu gateway không hỗ trợ response_format=json_object, thử lại không kèm cờ này
            if e.code == 400 and "response_format" in err_body.lower():
                resp_data = call_chat_api(base_url, api_key, model, numbered_code, use_json_mode=False)
            else:
                duration = round(time.perf_counter() - start_time, 3)
                return {
                    "status": "error",
                    "duration_sec": duration,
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
        content = ""
        if choices:
            msg = choices[0].get("message") or {}
            content = msg.get("content") or ""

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
            raw_lines = item.get("lines") or []
            if isinstance(raw_lines, int):
                raw_lines = [raw_lines]
            lines = sorted({int(x) for x in raw_lines if isinstance(x, int) and x > 0})
            findings.append(
                {
                    "check": normalize_category(item.get("category", "")),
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
            "duration_sec": TIMEOUT_SEC,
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


def save_summary(results: list[dict], total_contracts: int, model: str, base_url: str) -> dict:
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
        "base_url": base_url,
        "total_contracts": total_contracts,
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
    parser = argparse.ArgumentParser(description="Chạy baseline LLM chat thuần (zero-shot) trên 69 blind contracts")
    parser.add_argument("--model", default=os.environ.get("OPENAI_MODEL", DEFAULT_MODEL), help="Tên model LLM")
    parser.add_argument(
        "--base-url",
        default=os.environ.get("OPENAI_BASE_URL", DEFAULT_BASE_URL),
        help="Base URL của OpenAI-compatible API",
    )
    parser.add_argument("--resume", action="store_true", help="Bỏ qua các contract đã success trong llm_chat_results_69.json")
    parser.add_argument("--limit", type=int, default=0, help="Giới hạn số contract chạy thử (0 = chạy hết 69)")
    args = parser.parse_args()

    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise EnvironmentError(
            "Thiếu biến môi trường OPENAI_API_KEY. Hãy thiết lập trước khi chạy:\n"
            '  $env:OPENAI_API_KEY = "sk-..."\n'
            '  $env:OPENAI_BASE_URL = "https://<BASE_URL>/v1"'
        )

    with open(MAPPING_FILE, "r", encoding="utf-8") as f:
        mapping = json.load(f)

    if args.limit > 0:
        mapping = mapping[: args.limit]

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
        abs_blind_path = os.path.join(REPO_ROOT, blind_path)

        if orig_path in existing_by_path:
            results.append(existing_by_path[orig_path])
            print(f"[{idx}/{len(mapping)}] {item['blind_name']} ({orig_path})... SKIP (đã success)")
            continue

        print(f"[{idx}/{len(mapping)}] {item['blind_name']} ({orig_path})...", end=" ", flush=True)
        run_res = run_llm_chat(abs_blind_path, args.base_url, api_key, args.model)
        tok = (run_res.get("tokens") or {}).get("total_tokens", 0)
        print(
            f"{run_res['status'].upper()} ({len(run_res['findings'])} findings, {tok} tok, {run_res['duration_sec']}s)"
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
        summary = save_summary(results, len(mapping), args.model, args.base_url)

    summary = save_summary(results, len(mapping), args.model, args.base_url)
    print(f"\nHoàn tất! Đã lưu kết quả tại '{OUTPUT_FILE}'")
    print(f"Thống kê: {summary['stats']} | Tổng thời gian: {summary['total_duration_sec']}s")
    print(f"Tổng token: {summary['token_usage']} | Chi phí ước tính: ${summary['estimated_cost_usd']:.4f}")


if __name__ == "__main__":
    main()
