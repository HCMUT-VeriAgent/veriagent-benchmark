# Báo cáo So sánh Tổng hợp các Baseline trên Benchmark 2 — Damn Vulnerable DeFi (v4.1.0: Lỗ hổng Đa Hợp đồng & Logic Kinh tế DeFi)

---

## 1. Phạm vi & Thiết kế Thực nghiệm Benchmark 2

- **Tập dữ liệu Benchmark 2:** **Damn Vulnerable DeFi v4.1.0** gồm **18 challenges DeFi thực tế** (**49 tệp `.sol` in-scope**, tổng `3,595` dòng mã + 4 tệp token dùng chung, đồng nhất **`Solidity =0.8.25`** trên nền Foundry) với **22 vị trí hàm chứa lỗ hổng gốc (Ground Truth)** bao phủ các cơ chế cốt lõi của DeFi hiện đại: *Flash Loans, AMM Spot & Uniswap V3 TWAP Oracles, Governance Snapshot, Read-only Reentrancy, ERC-4626 Tokenized Vaults, UUPS & Transparent Proxy Storage Collision, Safe Callback Modules, EIP-2771 Multicall Meta-Transactions, Merkle/Bitmap Distributors, Fractional NFT Rounding, ABI Calldata Offset Smuggling, và L1–L2 Token Bridge*.
- **Hệ phân loại Kép (Dual-Taxonomy):**
  1. **Hệ chính — DeFi / OWASP Smart Contract Top 10 (2025)** (10 nhóm khớp [AUDIT_METHODOLOGY.md](file:///C:/HCMUT/4.%20Senior/Specialized%20Project/dataset/smartbugs/smartbugs-curated/Report/docs/AUDIT_METHODOLOGY.md)): `reentrancy` (SC01, 2 bài), `access_control` (SC02, 4 bài), `oracle_manipulation` (SC03, 5 bài), `accounting_logic` (SC04, 4 bài), `upgradeability_storage` (SC05, 1 bài), `denial_of_service` (SC06, 1 bài), `calldata_validation` (SC09, 1 bài), cùng 3 nhóm bẫy cảnh báo giả `front_running` (SC07), `bad_randomness` (SC08), `unchecked_calls`.
  2. **Hệ phụ — DASP Top 10 (2018):** Giữ đối sánh trực tiếp xuyên suốt với Benchmark 1 (trong đó tới **7/18 bài = 38.9%** rơi vào nhóm `other` do DASP 2018 ra đời trước kỷ nguyên AMM/Flash-loan DeFi).
- **Quy trình Ẩn danh 4 Lớp Chống Rò rỉ Nhãn (`dataset_dvd18_blind/`):**
  - Nhóm công cụ truyền thống chạy trên dự án gốc đã nạp đủ 13 git submodules (`lib/`).
  - Nhóm LLM chạy trên `dataset_dvd18_blind/` (loại bỏ 100% `README.md` và `test/`, đổi tên thư mục thành `challenge_01..18`, đổi tên file `contract_01.sol..`, xóa 100% comment giữ nguyên tuyệt đối số dòng, thay thế toàn bộ tên contract/token đặc trưng của DVD, và khởi tạo `.git` riêng để cô lập công cụ `code_search` của `ocr`).
- **Giữ nguyên 100% Công cụ & Model giống Benchmark 1:**
  - **Baseline 1 (Truyền thống):** `W3GoAudit v0.8.0`, `Slither v0.11.6`, `Mythril v0.24.8` *(kèm khảo sát `Foundry forge lint v1.10.1` và `Echidna`)*.
  - **Baseline 2 (LLM — cùng model `gpt-6.2-sol`):** `LLM Chat Thuần` (Zero-shot Single-turn) và `Alibaba OpenCodeReview (ocr)`.

---

## 2. So sánh Nội bộ Baseline 1 — Các Công cụ Truyền thống

### 2.1. Tổng quan Hiệu năng & Độ chính xác trên 18 Challenges DeFi
| Chỉ số | W3GoAudit (`v0.8.0`) | Slither (`v0.11.6`) | Mythril (`v0.24.8`) |
|---|---:|---:|---:|
| **Phương pháp cốt lõi** | AST + WQL (`xref` đa file, 20 rules) | SlithIR / SSA (102 detectors, lọc style) | Symbolic Execution + Z3 (35 concrete targets) |
| **Tỉ lệ chạy thành công** | **18/18 (100%)** | **18/18 (100%)** | **18/18 (100%)** |
| **Tổng thời gian chạy** | **8.51s** | 76.71s (~1.3 phút) | 1719.63s (~28.7 phút) |
| **Thời gian TB / challenge** | **0.461s** | 4.217s | 95.535s |
| **Chi phí API** | \$0 | \$0 | \$0 |
| **DeFi Challenge-level — P / R / F1** | 0.0% / 0.0% / **0.0%** | 8.5% / **22.2%** / **12.3%** | **12.5%** / 5.6% / **7.7%** |
| **DeFi Challenge-level (`TP / FP / FN`)** | 0 / 12 / 18 | **4** / 43 / **14** | 1 / **7** / 17 |
| **DeFi File-level (49 files) — Micro F1** | 0.0% | **10.7%** (`4 TP / 49 FP`) | 6.7% (`1 TP / 7 FP`) |
| **DeFi Function-level (22 GT) — P / R / F1** | 0.0% / 0.0% / **0.0%** | **4.7%** / **18.2%** / **7.5%** | 0.0% / 0.0% / **0.0%** |
| **DASP Challenge-level — Micro F1** | 0.0% *(B1: 30.4%)* | **18.5%** *(B1: 42.7%)* | 7.7% *(B1: 45.3%)* |

### 2.2. Nhận xét Baseline 1 trên Benchmark 2
- **Sự sụp đổ đồng loạt của phân tích cú pháp & symbolic đơn hợp đồng trước lỗ hổng logic DeFi:**
  - Dù cả 3 công cụ đều đạt **100% tỉ lệ thực thi thành công (`18/18`, 0 lỗi biên dịch, 0 timeout)** trên `Solidity 0.8.25`, không công cụ truyền thống nào vượt quá **12.3% F1** ở hệ chính DeFi/OWASP.
  - **Mythril** sụt giảm mạnh nhất (**từ #1 Baseline 1 ở Benchmark 1 với `45.3% F1` xuống chỉ còn `7.7% Challenge F1` và `0.0% Function F1`** dù tốn gần 29 phút chạy). Khi `Solidity 0.8.25` loại bỏ tràn số `SWC-101` mặc định và các lỗ hổng chuyển sang tương tác liên hợp đồng (AMM reserves, Curve pool, proxy storage, governance votes), Z3 phân tích từng bytecode cô lập không thể dựng được trạng thái giao thức.
  - **Slither** dẫn đầu nhóm truyền thống nhưng cũng chỉ bắt được **4/18 challenges (`22.2% Recall`)**, trong đó chỉ có **2 bài trúng đúng cơ chế hàm gốc** (`free-rider` nhờ detector chuyên biệt `msg-value-loop` và `climber` tại `ClimberTimelock.execute`), đổi lại phát sinh tới **43 FP cấp bài / 81 FP cấp hàm** (chủ yếu ở `unchecked-transfer`, `reentrancy-events`, `timestamp`, `calls-loop`).
  - **W3GoAudit** giữ vững tốc độ nhanh nhất (**`0.46s/challenge`**), có chỉ điểm đáng chú ý `HIGH-ARBITRARY-LOW-LEVEL-CALL` ngay dòng `91` của `ClimberTimelock.sol`, nhưng không nhận diện được mối quan hệ đảo ngược thứ tự kiểm tra `OperationState` nên đạt `0% F1` theo phân loại chuẩn.
- **Khảo sát bổ sung `Foundry forge lint v1.10.1` trên `Solidity 0.8.25`:** Khác với Benchmark 1 (`0/69` trên `0.4.x`), trình phân tích `Solar` chạy thành công 100% trên `0.8.25` và xuất **153 cảnh báo trên 35/53 file `src/`**, nhưng phân bố cảnh báo tương tự Slither (`erc20-unchecked-transfer: 25`, `missing-zero-check: 21`, `reentrancy-no-eth: 15`, `msg-value-loop: 1`) và hoàn toàn không bắt được nhóm lỗi Oracle, Flash Loan, Storage Collision hay ABI Smuggling.

---

## 3. So sánh Nội bộ Baseline 2 — Các Phương pháp Dựa trên LLM (`gpt-6.2-sol`)

| Chỉ số | LLM Chat Thuần (Zero-shot) | Alibaba OpenCodeReview (`ocr`) | Chênh lệch (`OCR` vs `LLM Chat`) |
|---|---:|---:|---|
| **Kiến trúc** | 1 lượt prompt đa file, không tool | Pipeline + Agent + `code_search` cô lập | Thêm tầng Agent & lọc cấu trúc |
| **Tỉ lệ chạy thành công** | **18/18 (100%)** | **18/18 (100%)** | Ngang nhau |
| **Tổng thời gian chạy** | **347.42s** (~5.8 phút) | 964.29s (~16.1 phút) | Chậm hơn `2.8×` |
| **Thời gian TB / challenge** | **19.301s** | 53.571s | Chậm hơn `2.8×` |
| **Tổng token tiêu thụ** | **61,768** (In: 46,228 \| Out: 15,540) | 900,884 (In: 869,023 \| Cache: 413,184 \| Out: 31,861) | Tốn token hơn `14.6×` |
| **Tổng chi phí ước tính** | **\$0.2479** (~\$0.0138/bài) | \$1.2716 (~\$0.0706/bài) | Đắt hơn `5.1×` (nhờ 47.5% cache) |
| **DeFi Challenge Micro — P / R / F1** | 24.6% / 83.3% / 38.0% | **47.1%** / **88.9%** / **61.5%** | **+22.5% P, +5.6% R, +23.5% F1** |
| **DeFi Challenge Macro — P / R / F1** | 41.9% / 86.4% / 50.6% | **65.5%** / **90.0%** / **71.7%** | **+23.6% P, +21.1% Macro F1** |
| **DeFi Challenge (`TP / FP / FN`)** | 15 / 46 / 3 | **16** / **18** / **2** | **Giảm 60.9% số FP** (46 → 18) |
| **DeFi File-level (49 files) — Micro F1** | 32.7% (`16 TP / 60 FP`) | **58.1%** (`18 TP / 22 FP`) | **+25.4% F1, giảm 63.3% FP** |
| **DeFi Function-level (22 GT) — P / R / F1** | 18.2% / 72.7% / 29.1% | **40.0%** / **81.8%** / **53.7%** | **+21.8% P, +9.1% R, +24.6% F1** |
| **DeFi Function (`TP / FP / FN`)** | 16 / 72 / 6 | **18** / **27** / **4** | **Giảm 62.5% số FP** (72 → 27) |

---

## 4. So sánh Tổng thể Toàn bộ 5 Baseline & Đối sánh Xuyên Benchmark (B1 vs B2)

### 4.1. Bảng Tổng hợp Toàn diện trên Benchmark 2 (Damn Vulnerable DeFi — 18 Challenges)
| Công cụ | Nhóm | Thành công | TB / bài | Chi phí (18 bài) | DeFi Challenge P / R / **F1** | DeFi Macro **F1** | DeFi Function P / R / **F1** | DASP Challenge **F1** |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **W3GoAudit** | Baseline 1 (Static) | 18/18 | **0.46s** | **\$0** | 0.0% / 0.0% / **0.0%** | 0.0% | 0.0% / 0.0% / **0.0%** | 0.0% |
| **Mythril** | Baseline 1 (Symbolic) | 18/18 | 95.54s | **\$0** | 12.5% / 5.6% / **7.7%** | 5.7% | 0.0% / 0.0% / **0.0%** | 7.7% |
| **Slither** | Baseline 1 (Static) | 18/18 | 4.22s | **\$0** | 8.5% / 22.2% / **12.3%** | 13.3% | 4.7% / 18.2% / **7.5%** | 18.5% |
| **LLM Chat Thuần** | Baseline 2 (LLM) | 18/18 | 19.30s | \$0.25 | 24.6% / 83.3% / **38.0%** | 50.6% | 18.2% / 72.7% / **29.1%** | 41.0% |
| **Alibaba OCR** | Baseline 2 (AI Agent) | 18/18 | 53.57s | \$1.27 | **47.1%** / **88.9%** / **61.5%** | **71.7%** | **40.0%** / **81.8%** / **53.7%** | **62.7%** |

### 4.2. Ma trận F1-Score theo Nhóm Lỗ hổng DeFi / OWASP SC Top 10 (Challenge-level)
| Nhóm lỗ hổng DeFi / OWASP (GT) | W3GoAudit | Slither | Mythril | LLM Chat Thuần | Alibaba OCR |
|---|---:|---:|---:|---:|---:|
| `reentrancy` — SC01 (2) | 0.0% | 30.8% | **40.0%** | 28.6% | **40.0%** |
| `access_control` — SC02 (4) | 0.0% | 22.2% | 0.0% | 40.0% | **66.7%** |
| `oracle_manipulation` — SC03 (5) | 0.0% | 0.0% | 0.0% | 80.0% | **88.9%** |
| `accounting_logic` — SC04 (4) | 0.0% | 40.0% | 0.0% | 50.0% | **66.7%** |
| `upgradeability_storage` — SC05 (1) | 0.0% | 0.0% | 0.0% | **100.0%** | **100.0%** |
| `denial_of_service` — SC06 (1) | 0.0% | 0.0% | 0.0% | 22.2% | **40.0%** |
| `calldata_validation` — SC09 (1) | 0.0% | 0.0% | 0.0% | 33.3% | **100.0%** |
| **OVERALL (Micro F1)** | **0.0%** | **12.3%** | **7.7%** | **38.0%** | **61.5%** |
| **OVERALL (Macro F1)** | **0.0%** | **13.3%** | **5.7%** | **50.6%** | **71.7%** |

### 4.3. Đối sánh Xuyên Benchmark: Sự dịch chuyển từ Benchmark 1 (Đơn file kinh điển) sang Benchmark 2 (Đa file DeFi)
| Công cụ | B1 Contract F1 (`ICSE 69`) | B2 Challenge F1 (`DVD 18`) | Độ sụt giảm Cấp hệ thống | B1 Line F1 (`ICSE 69`) | B2 Function F1 (`DVD 18`) | Độ biến thiên Cấp vị trí |
|---|---:|---:|---:|---:|---:|---:|
| **W3GoAudit** | 30.4% | **0.0%** | `-30.4%` | 20.1% | **0.0%** | `-20.1%` |
| **Slither** | 42.7% | **12.3%** | `-30.4%` | 33.0% | **7.5%** | `-25.5%` |
| **Mythril** | 45.3% | **7.7%** | **`-37.6%`** | 24.2% | **0.0%** | `-24.2%` |
| **LLM Chat Thuần** | 58.6% | **38.0%** | `-20.6%` | 54.1% | **29.1%** | `-25.0%` |
| **Alibaba OCR** | **78.5%** | **61.5%** | **`-17.0%`** | 51.8% | **53.7%** | **`+1.9%`** |

---

## 5. Kết luận Thực nghiệm & Cơ sở Định hình Kiến trúc VeriAgent

1. **Khoảng cách thế hệ giữa Công cụ Truyền thống và LLM trên DeFi Đa hợp đồng:**
   - Khi chuyển từ hợp đồng đơn lẻ `0.4.x` (Benchmark 1) sang hệ sinh thái đa hợp đồng DeFi `0.8.25` (Benchmark 2), F1 cấp hệ thống của cả 3 công cụ truyền thống sụt giảm **30.4 – 37.6 điểm phần trăm** (xuống còn `0.0% – 12.3%`). Ngược lại, hai phương pháp dựa trên `gpt-6.2-sol` duy trì **Recall từ `83.3%` đến `88.9%`** ngay cả khi toàn bộ tên hợp đồng và chú thích DVD đã bị ẩn danh hoàn toàn.
2. **Giá trị của Kiến trúc Tác nhân nhưng Giới hạn của Tác nhân Không có Thực thi EVM:**
   - So sánh trên cùng model `gpt-6.2-sol`, kiến trúc tác nhân có công cụ tra cứu mã nguồn (`Alibaba OCR`) vượt xa `LLM Chat Thuần` (`61.5%` vs `38.0%` Challenge F1; `53.7%` vs `29.1%` Function F1).
   - Tuy nhiên, ngay cả `Alibaba OCR` — công cụ dẫn đầu cả hai benchmark — vẫn chỉ đạt **Precision `47.1%` (Challenge) và `40.0%` (Function)** trên Benchmark 2 (cứ ~2.5 cảnh báo cấp hàm mới có 1 lỗ hổng thật, và **0% bằng chứng khai thác thực thi được**), đồng thời bỏ sót lỗ hổng tinh vi liên giao thức như **Curve Read-only Reentrancy** (`curvy-puppet`).
3. **Động lực Trực tiếp cho VeriAgent ở Giai đoạn Tiếp theo:**
   - Kết quả hai bộ benchmark chứng minh rõ khoảng trống mà **VeriAgent** giải quyết: kết hợp **sàng lọc tĩnh siêu nhanh (`Slither` + `W3GoAudit`, <5s, \$0)** ở pha `RECON`, **suy luận giả thuyết chuyên biệt miền DeFi** ở pha `HYPOTHESIS`, và quyết định nhất là **tầng kiểm chứng động bằng Foundry PoC (`L3`) + `PoC Lint` + `VerdictEngine`** ở pha `VERIFY` để triệt tiêu 60%–80% cảnh báo giả lý thuyết mà cả `LLM Chat` lẫn `Alibaba OCR` đang mắc phải trên DeFi thực tế.
