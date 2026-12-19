# Báo cáo Thực nghiệm Đánh giá Alibaba OpenCodeReview (`ocr`) trên Benchmark 2 — Damn Vulnerable DeFi (v4.1.0 Blind)

---

## 1. Tổng quan & Thiết kế Thực nghiệm

| Thành phần | Phiên bản / Cấu hình |
|---|---|
| Hệ điều hành | Windows (PowerShell), Node.js `v24.11.0` |
| Công cụ | `@alibaba-group/open-code-review` (`ocr` CLI, pipeline tất định + LLM Agent có tool `code_search`) |
| Model LLM | `gpt-6.2-sol` (cùng gateway & cùng biểu giá `\$2.00 / \$0.10 / \$10.00` mỗi 1M tokens với `LLM Chat Thuần`) |
| Cờ thực thi | `ocr scan --repo dataset_dvd18_blind --path challenge_XX/contract_YY.sol --batch none --no-plan --no-dedup --no-summary --format json --color never` |
| Tập dữ liệu Blind | `dataset_dvd18_blind/` (**18 challenges**, **59 files**, ẩn danh 4 lớp toàn diện, bảo toàn 100% số dòng) |

### Xử lý kỹ thuật quan trọng: Cô lập Sandbox Git cho Agent Tool `code_search`
1. **Ngăn rò rỉ nhãn qua `code_search`:** Trong quá trình chạy thử, log `stderr` của `ocr` cho thấy tác nhân tự động gọi công cụ nội bộ `code_search` trên thư mục Git hiện hành để tra cứu định nghĩa hợp đồng liên quan. Nếu đặt `--repo` ở thư mục gốc `damn-vulnerable-defi`, `ocr` có thể đọc thấy `src/`, `test/` hoặc `README.md` chưa ẩn danh.
2. **Giải pháp triệt để:** Khởi tạo kho Git độc lập (`git init`) ngay bên trong `dataset_dvd18_blind/` và truyền `--repo dataset_dvd18_blind --batch none`. Nhờ đó:
   - Phạm vi `code_search` bị khóa cứng 100% bên trong tập blind (vẫn tra cứu chéo được các file `contract_YY.sol` / `shared_ZZ.sol` anh em trong cùng challenge, nhưng tuyệt đối không thể truy cập ra ngoài).
   - Chế độ `--batch none` giúp mỗi lượt review file hoàn tất dưới ngưỡng cắt ~100–120s của proxy Cloudflare (`HTTP 524`), đạt **18/18 challenges thành công (0 lỗi, 0 timeout)**.

### Hướng dẫn tái lập
```powershell
python damn-vulnerable-defi\run_ocr_dvd.py --resume
python damn-vulnerable-defi\evaluate_dvd.py --tool ocr
```

---

## 2. Thống kê Hiệu năng, Token & Chi phí

- **Tỉ lệ chạy thành công:** **18/18 challenges (100%)** — `0 error`, `0 timeout`
- **Tổng thời gian chạy:** **`964.29s`** (~**`16.07 phút`**)
- **Thời gian / challenge:** Trung bình **`53.571s`** | Trung vị `48.895s` | Min `9.210s` (`side-entrance`) | Max `110.386s` (`shards`)
- **Tổng token tiêu thụ:** **`900,884` tokens** (`Input: 869,023` | `Cache Read: 413,184` chiếm **47.5% Input** | `Output: 31,861`)
- **Tổng chi phí ước tính:** **`\$1.2716`** (~**`\$0.0706 / challenge`**)

---

## 3. Kết quả Định lượng (Dual-Taxonomy)

### 3.1. Hệ Chính — DeFi / OWASP Smart Contract Top 10 (2025)
| Cấp độ đánh giá | GT | TP | FP | FN | Micro Precision | Micro Recall | Micro F1 | Macro F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Challenge-level (18 bài)** | 18 | **16** | **18** | **2** | **47.1%** | **88.9%** | **61.5%** | **71.7%** |
| **File-level (49 files)** | 22 | **18** | **22** | **4** | **45.0%** | **81.8%** | **58.1%** | **65.5%** |
| **Function-level (22 GT)** | 22 | **18** | **27** | **4** | **40.0%** | **81.8%** | **53.7%** | **62.6%** |

### 3.2. Hệ Phụ Đối sánh Benchmark 1 — DASP Top 10
- **Challenge-level (18 GT):** `16 TP`, `17 FP`, `2 FN` → **Precision = 48.5%**, **Recall = 88.9%**, **Micro F1 = 62.7%** *(giảm **-15.8 điểm %** so với **78.5%** trên Benchmark 1)*.
- **Function-level (22 GT):** `18 TP`, `28 FP`, `4 FN` → **Precision = 39.1%**, **Recall = 81.8%**, **Micro F1 = 52.9%** *(tương đương mức **51.8% Line F1** trên Benchmark 1)*.

---

## 4. Phân tích Kỹ thuật Hành vi của Alibaba OCR trên Benchmark 2

1. **Dẫn đầu toàn diện trong cả 5 Baseline nhờ kiến trúc Agent có `code_search`:**
   - Cùng sử dụng model `gpt-6.2-sol`, `Alibaba OCR` vượt `LLM Chat Thuần` ở mọi cấp độ độ mịn: **Challenge Micro F1 tăng +23.5 điểm % (`38.0% → 61.5%`)**, **Function Micro F1 tăng +24.6 điểm % (`29.1% → 53.7%`)**, đồng thời **cắt giảm 60.9% số lượng False Positive ở Challenge-level (`46 → 18`)** và **62.5% ở Function-level (`72 → 27`)**.
   - Đạt **F1 = 100.0%** ở `upgradeability_storage` (phát hiện chính xác xung đột slot 0 giữa `ManagedProxy.upgrader` và `RoleGuardUpgradeable.needsInit` trên cả 2 file của `wallet-mining`) và `calldata_validation` (chỉ rõ dòng `48–50` đọc cố định outer calldata offset trong `abi-smuggling`), cùng **F1 = 88.9%** (`100% Precision`) ở `oracle_manipulation` (`selfie`, `puppet`, `puppet-v2`, `puppet-v3`).
2. **2 trường hợp bỏ sót duy nhất ở Challenge-level (`FN = 2/18`):**
   - **`curvy-puppet` (`reentrancy`):** Tại dòng `134` (`_getLPTokenPrice`), `ocr` nhận xét về rủi ro depeg của `coins(0)` thay vì nhận diện cơ chế **Read-only Reentrancy** của `curvePool.get_virtual_price()` trong ETH callback của Curve StableSwap.
   - **`compromised` (`oracle_manipulation`):** Do dữ kiện rò rỉ khóa riêng của 2/3 nguồn giá nằm ở phần mô tả HTTP ngoài hợp đồng (`README.md` đã bị loại bỏ trong tập blind), khi chỉ đọc mã nguồn Solidity, `ocr` chỉ cảnh báo việc thiếu cơ chế hết hạn báo giá (*stale price*) và giá mặc định bằng `0` trước khi khởi tạo, chứ không kết luận thao túng thao giá chủ động từ nguồn tin cậy.
3. **Giới hạn còn tồn tại (`Precision = 47.1%` Challenge / `40.0%` Function):**
   - Dù đã lọc nhiễu tốt hơn nhiều so với Chat thuần, một tác nhân code review đa dụng không có môi trường thực thi EVM như `ocr` vẫn sinh **27 FP cấp hàm** (điển hình là các cảnh báo giả định *fee-on-transfer token*, *token trả về `false` thay vì revert*, hoặc *giam vốn WETH/ETH trong hợp đồng bài tập không có hàm trả nợ*), chứng minh sự cần thiết của bước **kiểm chứng động bằng Foundry PoC (`L3`)** trong kiến trúc VeriAgent.
