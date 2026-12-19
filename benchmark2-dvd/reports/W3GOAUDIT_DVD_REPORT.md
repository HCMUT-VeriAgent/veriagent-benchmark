# Báo cáo Thực nghiệm Đánh giá W3GoAudit trên Benchmark 2 — Damn Vulnerable DeFi (v4.1.0)

---

## 1. Tổng quan & Cấu hình Thực nghiệm

| Thành phần | Phiên bản / Cấu hình |
|---|---|
| Hệ điều hành | Windows (PowerShell) |
| `w3goaudit` | `v0.8.0` (AST parser `solast-go` + cross-file `xref`, không phụ thuộc `solc`) |
| `w3goaudit-templates` | Official pack `v3.0.1` (**20 WQL templates**: 2 Critical, 10 High, 8 Medium) |
| Tập dữ liệu | Damn Vulnerable DeFi `v4.1.0` — **18 challenges**, **49 file `.sol` in-scope** (`3,595` dòng, `Solidity =0.8.25`), **22 vị trí lỗ hổng GT** |
| Đơn vị quét | Quét cấp thư mục `src/<challenge>/` để kích hoạt phân tích liên tệp (`xref`) |

### Hướng dẫn tái lập
```powershell
python damn-vulnerable-defi\run_w3goaudit_dvd.py
python damn-vulnerable-defi\evaluate_dvd.py --tool w3goaudit
```

---

## 2. Thống kê Hiệu năng Thực thi

- **Tỉ lệ chạy thành công:** **18/18 challenges (100%)** — `0 error`, `0 timeout`
- **Tổng thời gian chạy:** **`8.51s`** (toàn bộ 49 file `.sol`)
- **Thời gian / challenge:** Trung bình **`0.461s`** | Trung vị `0.368s` | Min `0.126s` (`side-entrance`) | Max `1.585s` (`unstoppable`)
- **Chi phí API:** `\$0`

---

## 3. Kết quả Định lượng (Dual-Taxonomy)

### 3.1. Hệ Chính — DeFi / OWASP Smart Contract Top 10 (2025)
| Cấp độ đánh giá | GT | TP | FP | FN | Micro Precision | Micro Recall | Micro F1 | Macro F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Challenge-level (18 bài)** | 18 | 0 | 12 | 18 | 0.0% | 0.0% | **0.0%** | 0.0% |
| **File-level (49 files)** | 22 | 0 | 12 | 22 | 0.0% | 0.0% | **0.0%** | 0.0% |
| **Function-level (22 GT)** | 22 | 0 | 15 | 22 | 0.0% | 0.0% | **0.0%** | 0.0% |

### 3.2. Hệ Phụ Đối sánh Benchmark 1 — DASP Top 10
- **Challenge-level (18 GT):** `0 TP`, `12 FP`, `18 FN` → **Micro F1 = 0.0%** *(so với **30.4%** trên Benchmark 1 SmartBugs Curated)*.

---

## 4. Phân tích Kỹ thuật Hành vi của W3GoAudit trên DeFi `0.8.25`

Tổng cộng `W3GoAudit` sinh **15 cảnh báo** trên 18 challenges:
1. **`HIGH-UNCHECKED-ERC20-TRANSFER` (10 cảnh báo trên 7 challenges):** Bắt các lệnh `token.transfer(...)` / `weth.transferFrom(...)` không kiểm tra giá trị trả về `bool` ở `NaiveReceiverPool`, `TrusterLenderPool`, `PuppetV2Pool`, `WalletDeployer`, `PuppetV3Pool`, `ShardsNFTMarketplace`, `TokenBridge`. Dù đúng về mặt coding standard cho token không chuẩn, trong bối cảnh DVD sử dụng `DamnValuableToken` (Solmate `ERC20` tự `revert` khi thất bại), các cảnh báo này không phải nguyên nhân gốc gây mất quỹ (`FP`).
2. **`MEDIUM-UNCHECKED-ARITHMETIC` (3 cảnh báo):** Phát hiện các khối `unchecked { ... }` tối ưu gas hợp lệ trong `FlashLoanReceiver.sol#L31`, `Exchange.sol#L43` và `PuppetPool.sol#L39` (sau khi đã có câu lệnh `if (msg.value < price) revert` bảo vệ phía trên) → cảnh báo giả (`FP`).
3. **`MEDIUM-TX-ORIGIN-AUTH` (1 cảnh báo):** Cờ `tx.origin` tại `FreeRiderRecoveryManager.sol#L45` (cơ chế kiểm tra chủ đích của hợp đồng trao thưởng CTF, không phải lỗ hổng của `FreeRiderNFTMarketplace`).
4. **Điểm sáng định tính đáng chú ý — `HIGH-ARBITRARY-LOW-LEVEL-CALL` trên `climber` (`ClimberTimelock.sol#L91`):**
   - `W3GoAudit` chỉ đúng dòng `91` (`targets[i].functionCallWithValue(dataElements[i], values[i])`) trong hàm `ClimberTimelock.execute()`.
   - Tuy nhiên, bản chất mọi hợp đồng Timelock đều được thiết kế để thực thi lời gọi tùy ý; lỗi thật sự của `ClimberTimelock` nằm ở **thứ tự kiểm tra trạng thái đảo ngược (CEI / Reentrancy)** khi gọi `targets[i]` ở dòng `91` **trước** khi kiểm tra `getOperationState(id) == ReadyForExecution` ở dòng `94`. Do WQL rule chỉ kiểm tra cú pháp AST cục bộ của lời gọi cấp thấp mà không suy diễn được máy trạng thái `OperationState`, cảnh báo rơi vào `access_control` thay vì `reentrancy`.
5. **Khoảng trống ngữ nghĩa:** Toàn bộ các nhóm lỗi đặc trưng DeFi như **thao túng AMM/TWAP Oracle** (`puppet`, `puppet-v2`, `puppet-v3`, `compromised`), **Flash-loan Governance** (`selfie`), **Read-only Reentrancy** (`curvy-puppet`), **Xung đột slot 0 Proxy** (`wallet-mining`), **ABI Calldata Offset Smuggling** (`abi-smuggling`), và **Kế toán/Làm tròn** (`unstoppable`, `side-entrance`, `the-rewarder`, `free-rider`, `shards`) nằm hoàn toàn ngoài khả năng biểu diễn của mẫu AST tĩnh.
