# Báo cáo Thực nghiệm Đánh giá Slither trên Benchmark 2 — Damn Vulnerable DeFi (v4.1.0)

---

## 1. Tổng quan & Cấu hình Thực nghiệm

| Thành phần | Phiên bản / Cấu hình |
|---|---|
| Hệ điều hành | Windows (PowerShell) |
| Python | `3.13.1` |
| `slither-analyzer` | `0.11.6` (102 detectors, lọc bỏ `Informational` và `Optimization`) |
| `solc` | `0.8.25` (`--optimize --optimize-runs 200 --evm-version cancun`) |
| Tập dữ liệu | Damn Vulnerable DeFi `v4.1.0` — **18 challenges**, **49 file `.sol` in-scope** (`3,595` dòng), **22 vị trí lỗ hổng GT** |

### Khắc phục vấn đề kỹ thuật trên dự án Foundry + `solc 0.8.25`
1. **Xung đột `--evm-version osaka` giữa Foundry `v1.10.1` và `solc 0.8.25`:**
   - *Nguyên nhân:* `crytic-compile` tự gọi `forge config --json` khi thấy `foundry.toml` và chèn `--evm-version osaka` (mặc định mới của Foundry `1.10.1`), làm `solc 0.8.25` báo lỗi biên dịch trên toàn bộ 18 challenges.
   - *Khắc phục:* Truyền tường minh `--evm-version cancun`, thiết lập `FOUNDRY_EVM_VERSION=cancun` và ánh xạ `remappings.txt` tương đối từ thư mục gốc workspace → đạt **18/18 challenges biên dịch và phân tích thành công (100%)**.
2. **Chống biên dịch trùng lặp & lọc nhiễu thư viện `lib/`:**
   - Phân tích đồ thị `import` nội bộ mỗi challenge để chỉ chạy Slither trên tập **root files tối thiểu**, khử trùng lặp cảnh báo theo `(file, check, lines)` và loại bỏ triệt để mọi cảnh báo phát sinh trong `lib/` (`OpenZeppelin`, `Solady`, `Solmate`, `Safe`, `Uniswap`).

### Hướng dẫn tái lập
```powershell
python damn-vulnerable-defi\run_slither_dvd.py
python damn-vulnerable-defi\evaluate_dvd.py --tool slither
```

---

## 2. Thống kê Hiệu năng Thực thi

- **Tỉ lệ chạy thành công:** **18/18 challenges (100%)** — `0 error`, `0 timeout`
- **Tổng thời gian chạy:** **`76.71s`** (~`1.28 phút`)
- **Thời gian / challenge:** Trung bình **`4.217s`** | Trung vị `3.846s` | Min `1.818s` (`puppet-v2`) | Max `7.531s` (`compromised`)
- **Chi phí API:** `\$0`

---

## 3. Kết quả Định lượng (Dual-Taxonomy)

### 3.1. Hệ Chính — DeFi / OWASP Smart Contract Top 10 (2025)
| Cấp độ đánh giá | GT | TP | FP | FN | Micro Precision | Micro Recall | Micro F1 | Macro F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Challenge-level (18 bài)** | 18 | 4 | 43 | 14 | 8.5% | 22.2% | **12.3%** | 13.3% |
| **File-level (49 files)** | 22 | 4 | 49 | 18 | 7.5% | 18.2% | **10.7%** | 12.7% |
| **Function-level (22 GT)** | 22 | 4 | 81 | 18 | 4.7% | 18.2% | **7.5%** | 10.8% |

### 3.2. Hệ Phụ Đối sánh Benchmark 1 — DASP Top 10
- **Challenge-level (18 GT):** `6 TP`, `41 FP`, `12 FN` → **Micro Precision = 12.8%**, **Micro Recall = 33.3%**, **Micro F1 = 18.5%** *(sụt giảm mạnh từ **42.7%** ở Benchmark 1)*.
- **Function-level (22 GT):** `5 TP`, `78 FP`, `17 FN` → **Micro F1 = 9.5%** *(sụt giảm từ **33.0% Line F1** ở Benchmark 1)*.

---

## 4. Phân tích Kỹ thuật Hành vi của Slither trên Benchmark 2

1. **4 phát hiện đúng (TP) ở Hệ chính DeFi/OWASP:**
   - **`free-rider` (`accounting_logic` — Trúng đích nguyên nhân gốc):** Detector chuyên biệt `msg-value-loop` (`Impact: High`) bắt chính xác hàm `_buyOne` (`FreeRiderNFTMarketplace.sol#L91–111`) tái sử dụng `msg.value` trong vòng lặp `buyMany`.
   - **`climber` (`reentrancy` — Trúng đích nguyên nhân gốc):** Detector `reentrancy-benign` bắt đúng hàm `ClimberTimelock.execute()` (`ClimberTimelock.sol#L72–99`) thực thi lời gọi ngoại vi trước khi kiểm tra và ghi trạng thái `operations[id].executed = true`.
   - **`curvy-puppet` (`reentrancy` — Trúng hợp đồng nhưng lệch hàm cơ chế):** Báo `reentrancy-no-eth` tại `CurvyPuppetLending.redeem()` (`L85–95`, dù hàm đã có `nonReentrant`), trong khi bỏ sót lỗi **Read-only Reentrancy** thực sự qua `curvePool.get_virtual_price()` trong `liquidate()` / `_getLPTokenPrice()`.
   - **`naive-receiver` (`access_control` — Trúng hợp đồng nhưng lệch cơ chế):** Báo `arbitrary-send-erc20` tại `NaiveReceiverPool.flashLoan()` (`L43–64`), nhưng bỏ sót hoàn toàn lỗi giả mạo `_msgSender()` qua `Multicall` + `trustedForwarder` (`L86–92`) và lỗi bỏ qua `initiator` tại `FlashLoanReceiver.onFlashLoan()`.
2. **Nguyên nhân phát sinh 43 FP (Challenge-level) / 81 FP (Function-level):**
   - Nhiễu lớn nhất đến từ `unchecked-transfer` & `unused-return` (`32` cảnh báo cấp hàm), `reentrancy-events` / `reentrancy-benign` trên các hàm đã gắn `nonReentrant` (`17` FP), `calls-loop` & `locked-ether` (`11` FP), và `timestamp` trên các logic timelock/expiry hợp lệ (`10` FP).
3. **Điểm mù trước lỗ hổng logic DeFi (14/18 challenges bị bỏ sót):**
   - **0/5** bài `oracle_manipulation` (`selfie`, `compromised`, `puppet`, `puppet-v2`, `puppet-v3`).
   - **0/1** bài `upgradeability_storage` (`wallet-mining` — không phát hiện xung đột slot 0 giữa `TransparentProxy.upgrader` và `AuthorizerUpgradeable.needsInit`).
   - **0/1** bài `calldata_validation` (`abi-smuggling` — không hiểu ngữ nghĩa đọc sai offset `calldataload(4 + 32 * 3)` trong inline assembly).
   - Bỏ sót 3/4 bài `accounting_logic` (`side-entrance`, `the-rewarder`, `shards`) và bài `denial_of_service` bất biến ERC-4626 (`unstoppable`, dù `incorrect-equality` có bắt một so sánh `== 0` khác ở `SimpleGovernance` nhưng lại không bắt phép `!=` tại `UnstoppableVault.sol#L85`).
