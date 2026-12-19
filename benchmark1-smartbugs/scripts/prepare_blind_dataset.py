import json
import os
import re

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(BASE_DIR, "dataset_icse69")
GROUND_TRUTH_FILE = os.path.join(SRC_DIR, "ground_truth_69.json")
BLIND_DIR = os.path.join(BASE_DIR, "dataset_icse69_blind")
MAPPING_FILE = os.path.join(BASE_DIR, "blind_mapping_69.json")

# Lexer regex: khớp string literal ("...", '...') trước để KHÔNG xóa // hoặc /* bên trong chuỗi,
# sau đó mới khớp single-line comment (//...) và multi-line comment (/*...*/).
TOKEN_PATTERN = re.compile(
    r'"(?:\\.|[^"\\])*"'
    r"|'(?:\\.|[^'\\])*'"
    r"|//[^\r\n]*"
    r"|/\*[\s\S]*?\*/"
)


def strip_comments_preserve_lines(source: str) -> str:
    """Xóa toàn bộ comment Solidity (// và /* */) nhưng giữ nguyên 100% số dòng."""
    def replacer(match: re.Match) -> str:
        token = match.group(0)
        if token.startswith('"') or token.startswith("'"):
            return token
        if token.startswith("//"):
            return ""
        # Multi-line comment: giữ nguyên toàn bộ ký tự xuống dòng \n để không lệch số dòng
        return "\n" * token.count("\n")

    # Chuẩn hóa CRLF -> LF trước khi đếm dòng để tránh lệch dòng trên Windows
    normalized = source.replace("\r\n", "\n").replace("\r", "\n")
    return TOKEN_PATTERN.sub(replacer, normalized)


def main():
    with open(GROUND_TRUTH_FILE, "r", encoding="utf-8") as f:
        contracts = json.load(f)

    os.makedirs(BLIND_DIR, exist_ok=True)
    # Xóa file cũ trong BLIND_DIR nếu chạy lại
    for fname in os.listdir(BLIND_DIR):
        fpath = os.path.join(BLIND_DIR, fname)
        if os.path.isfile(fpath) and fname.endswith(".sol"):
            os.remove(fpath)

    mapping = []
    leaked_warnings = []

    for idx, item in enumerate(contracts, start=1):
        short_path = item["path"].replace("\\", "/").removeprefix("dataset/")
        src_path = os.path.join(SRC_DIR, short_path)

        with open(src_path, "r", encoding="utf-8", errors="replace") as f:
            original = f.read()

        orig_norm = original.replace("\r\n", "\n").replace("\r", "\n")
        cleaned = strip_comments_preserve_lines(orig_norm)

        assert orig_norm.count("\n") == cleaned.count("\n"), (
            f"Lệch số dòng ở {short_path}: gốc {orig_norm.count(chr(10))} != sau xử lý {cleaned.count(chr(10))}"
        )

        # Kiểm tra không còn dấu vết tag nhãn của SmartBugs
        for marker in ("@vulnerable_at_lines", "<yes>", "<report>"):
            if marker in cleaned:
                leaked_warnings.append((short_path, marker))

        blind_name = f"contract_{idx:02d}.sol"
        dst_path = os.path.join(BLIND_DIR, blind_name)
        with open(dst_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(cleaned)

        mapping.append(
            {
                "blind_name": blind_name,
                "blind_path": f"dataset_icse69_blind/{blind_name}",
                "original_name": item.get("name"),
                "original_path": short_path,
                "pragma": item.get("pragma", ""),
                "vulnerabilities": item.get("vulnerabilities", []),
            }
        )

    with open(MAPPING_FILE, "w", encoding="utf-8") as f:
        json.dump(mapping, f, indent=2, ensure_ascii=False)

    print(f"Đã tạo thành công {len(mapping)}/69 blind contracts tại: '{BLIND_DIR}'")
    print(f"Đã lưu bảng ánh xạ (nằm ngoài thư mục quét) tại: '{MAPPING_FILE}'")
    if leaked_warnings:
        print("CẢNH BÁO còn dấu vết nhãn:", leaked_warnings)
    else:
        print("Kiểm tra bảo toàn: 100% khớp số dòng gốc, 0 dấu vết @vulnerable_at_lines / <yes> / <report>.")


if __name__ == "__main__":
    main()
