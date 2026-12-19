# Báo cáo Thực nghiệm Đánh giá Baseline LLM Chat Thuần trên Benchmark 2 — Damn Vulnerable DeFi (v4.1.0 Blind)

---

## 1. Tổng quan & Thiết kế Thực nghiệm

| Thành phần | Phiên bản / Cấu hình |
|---|---|
| Hệ điều hành | Windows (PowerShell), Python `3.13.1` |
| Model LLM | `gpt-6.2-sol` (OpenAI-compatible `/chat/completions`, đọc cấu hình tự động từ `.env`) |
| Chế độ gọi | **Zero-shot, Single-turn** (1 lượt prompt đa file / challenge, `temperature = 0`, `reasoning_effort = medium`, `response_format = json_object`) |
| Biểu giá tham chiếu | Input: `\$2.00 / 1M` \| Cache Read: `\$0.10 / 1M` \| Output: `\$10.00 / 1M` |
| Tập dữ liệu Blind | `dataset_dvd18_blind/` (**18 challenges**, **59 files** gồm 49 file in-scope + 10 bản sao dependency dùng chung, xóa 100% comment & ẩn danh toàn bộ tên contract/token đặc trưng DVD, bảo toàn 100% số dòng) |

### Xử lý kỹ thuật chống rò rỉ nhãn & ổn định API
1. **Ẩn danh toàn diện 4 lớp (`prepare_blind_dvd.py`):** Đổi tên thư mục (`challenge_01..18`), đổi tên file (`contract_01.sol..`), xóa sạch comment giữ nguyên dòng, và thay thế tất định mọi định danh đặc trưng (`TrusterLenderPool` → `PoolFlashLender`, `ClimberTimelock` → `VaultTimelock`, `DamnValuableToken` → `ProtocolToken`...).
2. **Tránh ngưỡng cắt `HTTP 524` (~100–120s) của proxy Cloudflare:** Sử dụng `reasoning_effort = "medium"` giúp toàn bộ 18 challenges đa file hoàn tất trong một lượt gọi duy nhất (trung bình `19.30s/challenge`, tối đa `59.55s`), đạt **18/18 challenges thành công (0 lỗi, 0 timeout)**.

### Hướng dẫn tái lập
```powershell
python damn-vulnerable-defi\run_llm_chat_dvd.py
python damn-vulnerable-defi\evaluate_dvd.py --tool llm_chat
```

---

## 2. Thống kê Hiệu năng, Token & Chi phí

- **Tỉ lệ chạy thành công:** **18/18 challenges (100%)** — `0 error`, `0 timeout`
- **Tổng thời gian chạy:** **`347.42s`** (~`5.79 phút`)
- **Thời gian / challenge:** Trung bình **`19.301s`** | Trung vị `15.770s` | Min `3.928s` (`truster`) | Max `59.546s` (`shards`)
- **Tổng token tiêu thụ:** **`61,768` tokens** (`Input: 46,228` | `Cache Read: 0` | `Output: 15,540`)
- **Tổng chi phí ước tính:** **`\$0.2479`** (~**`\$0.0138 / challenge`**)

---

## 3. Kết quả Định lượng (Dual-Taxonomy)

### 3.1. Hệ Chính — DeFi / OWASP Smart Contract Top 10 (2025)
| Cấp độ đánh giá | GT | TP | FP | FN | Micro Precision | Micro Recall | Micro F1 | Macro F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Challenge-level (18 bài)** | 18 | **15** | 46 | 3 | 24.6% | **83.3%** | **38.0%** | **50.6%** |
| **File-level (49 files)** | 22 | **16** | 60 | 6 | 21.1% | **72.7%** | **32.7%** | **41.1%** |
| **Function-level (22 GT)** | 22 | **16** | 72 | 6 | 18.2% | **72.7%** | **29.1%** | **38.6%** |

### 3.2. Hệ Phụ Đối sánh Benchmark 1 — DASP Top 10
- **Challenge-level (18 GT):** `16 TP`, `44 FP`, `2 FN` → **Precision = 26.7%**, **Recall = 88.9%**, **Micro F1 = 41.0%** *(giảm **-17.6 điểm %** so với **58.6%** trên Benchmark 1)*.
- **Function-level (22 GT):** `18 TP`, `72 FP`, `4 FN` → **Precision = 20.0%**, **Recall = 81.8%**, **Micro F1 = 32.1%** *(giảm **-22.0 điểm %** so với **54.1% Line F1** trên Benchmark 1)*.

---

## 4. Phân tích Chuyên sâu: Sức mạnh Ngữ nghĩa vs Hội chứng Báo tràn lan trên DeFi

1. **Khả năng suy luận liên hợp đồng vượt trội ngay cả khi đã ẩn danh hoàn toàn:**
   - Dù không còn bất kỳ tên bài hay tên hợp đồng gốc nào của Damn Vulnerable DeFi, `gpt-6.2-sol` vẫn phát hiện đúng **15/18 challenges (83.3% Recall)** theo hệ DeFi/OWASP và **16/18 challenges (88.9% Recall)** theo hệ DASP.
   - Đặc biệt, mô hình bắt chính xác toàn bộ các nhóm lỗi mà cả 3 công cụ truyền thống đều hoàn toàn mù (`0%`):
     - **Xung đột slot 0 Proxy (`upgradeability_storage` — F1 = 100%):** Chỉ ra `upgrader` ở slot 0 của `ManagedProxy` ghi đè `needsInit` của `RoleGuardUpgradeable` (`wallet-mining`).
     - **Thao túng giá AMM & TWAP (`oracle_manipulation` — F1 = 80.0%):** Bắt đủ cả 4 bài `compromised`, `puppet`, `puppet-v2` và cửa sổ TWAP 10 phút quá ngắn ở `puppet-v3`.
     - **ABI Calldata Smuggling (`calldata_validation` — Recall = 100%):** Nhận diện lỗi đọc cứng `calldataload(4 + 32 * 3)` trong `abi-smuggling`.
     - **Read-only Reentrancy & Kế toán DeFi (`100% Recall` ở `accounting_logic` & `denial_of_service`):** Bắt trọn `curvy-puppet` (`get_virtual_price()`), `unstoppable`, `side-entrance`, `the-rewarder`, `free-rider`, `shards`.
   - Ngay cả ở 3 bài bị tính `FN` theo nhãn nghiêm ngặt của hệ DeFi (`selfie`, `backdoor`, `climber`), mô hình thực chất vẫn chỉ ra đúng hàm lỗi nhưng gán sang nhãn lân cận (`selfie` và `climber` gán `access_control`, `backdoor` gán `calldata_validation` cho tham số `initializer`).
2. **Điểm yếu chí mạng — Nhiễu cảnh báo giả nghiêm trọng (`Precision = 24.6%` Challenge / `18.2%` Function):**
   - Trên tổng cộng **98 findings** sinh ra cho 18 bài, có tới **72 findings cấp hàm là False Positive** (trung bình ~5.4 cảnh báo/challenge, riêng `shards` sinh tới 15 cảnh báo thuộc 6 nhóm lỗ hổng khác nhau).
   - Khi số lượng file và tương tác hợp đồng tăng lên, LLM ở chế độ hỏi–đáp một lượt có xu hướng "liệt kê phòng thủ" mọi nghi vấn lý thuyết (`front_running` 7 FP, `denial_of_service` 12 FP, `unchecked_calls` 9 FP, `access_control` 16 FP) mà **không có cơ chế thực thi kiểm chứng trên EVM** để tự bác bỏ các giả thuyết không khai thác được — đây chính là động lực trực tiếp cho tầng **Foundry PoC Verification (`L3`) & Verdict Engine** của VeriAgent.
