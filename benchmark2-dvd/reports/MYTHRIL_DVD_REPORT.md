# Báo cáo Thực nghiệm Đánh giá Mythril trên Benchmark 2 — Damn Vulnerable DeFi (v4.1.0)

---

## 1. Tổng quan & Cấu hình Thực nghiệm

| Thành phần | Phiên bản / Cấu hình |
|---|---|
| Hệ điều hành | Windows (PowerShell + Docker Desktop / WSL2) |
| Docker image | `mythril-fixed:latest` (`Mythril v0.24.8` + Z3 SMT Solver) |
| `solc` | `0.8.25` (nạp từ `.solcx_cache/`, `--solc-json` chứa đầy đủ Foundry remappings & optimizer `runs=200`) |
| Ngưỡng thời gian | `--execution-timeout 60` giây / concrete contract (giới hạn cứng Docker `300s`) |
| Tập dữ liệu | Damn Vulnerable DeFi `v4.1.0` — **18 challenges**, **35 concrete deployable contracts** trích xuất từ 49 file in-scope |

### Thiết kế kỹ thuật giúp đạt 100% tỉ lệ thực thi trên dự án đa file Foundry
- Trong dự án Foundry có nhiều `import` thư viện lớn (`OpenZeppelin v5`, `Safe`, `Solady`, `Uniswap V2/V3`, `Permit2`), nếu truyền cả file `.sol` mà không chỉ định tên contract, Mythril sẽ thực thi biểu tượng tràn sang toàn bộ các contract thư viện import kèm theo và gây timeout hàng loạt.
- Script [run_mythril_dvd.py](file:///C:/HCMUT/4.%20Senior/Specialized%20Project/dataset/damn-vulnerable-defi/run_mythril_dvd.py) tự động quét cú pháp để lọc đúng **35 concrete contracts** (`<file>:<ContractName>`, bỏ qua `interface`, `library`, `abstract contract` đứng riêng) và truyền cấu hình remappings chuẩn vào `--solc-json` → đạt **18/18 challenges thành công (0 lỗi biên dịch, 0 hard timeout)**.

### Hướng dẫn tái lập
```powershell
python damn-vulnerable-defi\run_mythril_dvd.py
python damn-vulnerable-defi\evaluate_dvd.py --tool mythril
```

---

## 2. Thống kê Hiệu năng Thực thi

- **Tỉ lệ chạy thành công:** **18/18 challenges (100%)** — `0 error`, `0 timeout`
- **Tổng thời gian chạy:** **`1719.63s`** (~**`28.66 phút`**)
- **Thời gian / challenge:** Trung bình **`95.535s`** | Trung vị `94.949s` | Min `14.609s` (`puppet-v3`) | Max `161.128s` (`withdrawal` — 5 contracts)
- **Chi phí API:** `\$0`

---

## 3. Kết quả Định lượng (Dual-Taxonomy)

### 3.1. Hệ Chính — DeFi / OWASP Smart Contract Top 10 (2025)
| Cấp độ đánh giá | GT | TP | FP | FN | Micro Precision | Micro Recall | Micro F1 | Macro F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Challenge-level (18 bài)** | 18 | 1 | 7 | 17 | 12.5% | 5.6% | **7.7%** | 5.7% |
| **File-level (49 files)** | 22 | 1 | 7 | 21 | 12.5% | 4.5% | **6.7%** | 5.7% |
| **Function-level (22 GT)** | 22 | 0 | 9 | 22 | 0.0% | 0.0% | **0.0%** | 0.0% |

### 3.2. Hệ Phụ Đối sánh Benchmark 1 — DASP Top 10
- **Challenge-level (18 GT):** `1 TP`, `7 FP`, `17 FN` → **Micro F1 = 7.7%** *(sụt giảm **-37.6 điểm phần trăm** từ vị trí dẫn đầu Baseline 1 với **45.3%** trên Benchmark 1)*.
- **Function-level (22 GT):** `0 TP`, `9 FP`, `22 FN` → **Micro F1 = 0.0%** *(so với **24.2% Line F1** trên Benchmark 1)*.

---

## 4. Phân tích Nguyên nhân Sụt giảm Nghiêm trọng của Symbolic Execution trên DeFi

Sự đảo chiều thứ hạng của Mythril (từ **#1 Baseline 1 ở Benchmark 1 với 45.3% F1** xuống **7.7% Challenge F1 và 0.0% Function F1 ở Benchmark 2**, dù chậm gấp **22.6× Slither** và **207× W3GoAudit**) phơi bày hai giới hạn căn bản của Symbolic Execution truyền thống:

1. **Mất lợi thế bắt tràn số (`SWC-101`) trên Solidity `0.8.25`:**
   - Ở Benchmark 1 (`Solidity 0.4.x`), riêng nhóm `arithmetic` đóng góp phần lớn TP cho Mythril (`85.7% Recall`). Trên Solidity `0.8.25`, trình biên dịch tự sinh mã kiểm tra tràn số mặc định, trong khi các lỗi toán học DeFi hiện đại chuyển sang dạng **làm tròn xuống về 0 (`mulDivDown`) hoặc sai công thức tỷ giá** (`shards`), vốn không gây overflow ở tầng opcode EVM nên Z3 không kích hoạt `SWC-101`.
2. **Mù ngữ cảnh liên hợp đồng (Single-Contract Symbolic Isolation):**
   - Mythril phân tích từng bytecode hợp đồng độc lập trong trạng thái khởi tạo rỗng, coi mọi địa chỉ hợp đồng ngoài (`uniswapPair`, `curvePool`, `oracle`, `governance`, `l1Forwarder`, `permit2`) là các tài khoản trừu tượng không có mã nguồn thực thi liên kết.
   - Hệ quả là Mythril chỉ sinh tổng cộng **9 cảnh báo** trên toàn bộ 18 challenges: 5 cảnh báo `SWC-116` (`block.timestamp` trong các phép kiểm tra hạn thời gian hợp lệ), 1 cảnh báo `SWC-115` (`tx.origin` trong `FreeRiderRecoveryManager`), và 3 cảnh báo `SWC-107` (gọi địa chỉ ngoài tại `SideEntranceLenderPool`, `ShardsFeeVault`, và `CurvyPuppetLending._pullAssets` dòng `130`).
   - Ngay cả trường hợp duy nhất khớp nhãn ở cấp Challenge (`curvy-puppet` — `reentrancy`), Mythril chỉ báo `SWC-107` ở lời gọi `permit2.transferFrom` (`L130`) chứ **không phát hiện được Read-only Reentrancy** ở `_getLPTokenPrice()` (`L134`), dẫn tới **Function-level TP = 0/22 (0.0%)**.
