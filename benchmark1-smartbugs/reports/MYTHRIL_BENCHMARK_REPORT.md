# Báo cáo Thực nghiệm Đánh giá Công cụ Phân tích Symbolic Execution Mythril trên SmartBugs Curated (ICSE 69)

---

## 1. Tổng quan & Mục tiêu

Báo cáo này trình bày quy trình thiết lập môi trường (setup), hướng dẫn thực thi, cách đọc kết quả và đánh giá hiệu năng – độ chính xác của công cụ thực thi biểu tượng (**Symbolic Execution**) **Mythril** trên:
1. **Một smart contract đơn lẻ** (trường hợp mẫu: `bad_randomness/smart_billions.sol` — contract có số lượng lỗ hổng Ground Truth nhiều nhất, kèm minh họa cấu trúc output trên `arithmetic/integer_overflow_1.sol`).
2. **Toàn bộ tập dữ liệu 69 smart contracts** được trích xuất từ **SmartBugs Curated** theo danh sách chuẩn của bài báo *Empirical Review of Automated Analysis Tools on 47,587 Ethereum Smart Contracts* (Durieux et al., ICSE 2020).

---

## 2. Thiết lập Môi trường (Setup)

### 2.1. Thông số môi trường thực nghiệm
| Thành phần | Phiên bản / Cấu hình |
|---|---|
| Hệ điều hành | Windows (PowerShell + Docker Desktop / WSL2) |
| Docker image | `mythril/myth:latest` (đã vá domain tải `solc` thành `mythril-fixed`) |
| `mythril` | `v0.24.8` (Symbolic Execution + SMT Solver Z3, ánh xạ theo chuẩn SWC Registry) |
| `solc` quản lý | `py-solc-x` (`solcx`), cache cục bộ tại `.solcx_cache/` |
| Cấu hình chạy | `--execution-timeout 60` giây/contract (giới hạn cứng Docker: `300s`) |
| Tập dữ liệu | SmartBugs Curated — tập con ICSE 2020 (**69 contracts**, **114 lỗ hổng GT** thuộc 10 nhóm DASP Top 10) |

### 2.2. Cài đặt & Build image `mythril-fixed`
Trên Windows, Mythril được triển khai qua Docker Desktop (đã bật Virtualization trong BIOS và kích hoạt WSL2 / Virtual Machine Platform).

Do domain `solc-bin.ethereum.org` cũ trong `py-solc-x` của image `mythril/myth:latest` đã ngừng hoạt động và chuyển sang `binaries.soliditylang.org`, ta build image cục bộ `mythril-fixed` từ `Dockerfile.mythril`:

```dockerfile
FROM mythril/myth:latest
USER root
RUN sed -i 's/solc-bin\.ethereum\.org/binaries.soliditylang.org/g' /usr/local/lib/python3.10/site-packages/solcx/install.py
ENV SOLCX_BINARY_PATH=/solcx_cache
```

Chạy lệnh tải image gốc và build image đã vá:
```powershell
docker pull mythril/myth
docker build -f Dockerfile.mythril -t mythril-fixed .
docker run --rm mythril-fixed version
```

### 2.3. Tập dữ liệu 69 Smart Contracts
Sử dụng đúng thư mục `dataset_icse69/` đã trích xuất từ `smartbugs-curated` bằng `extract_icse69.py`, gồm:
- 69 file `.sol` chia theo 10 nhóm DASP Top 10.
- File nhãn chuẩn `dataset_icse69/ground_truth_69.json` (114 vị trí lỗ hổng thật).

### 2.4. Các vấn đề kỹ thuật gặp phải & Cách khắc phục
1. **Lỗi DNS / Domain `solc-bin.ethereum.org` ngừng hoạt động:**
   - *Khắc phục:* Vá URL trong `solcx/install.py` sang `binaries.soliditylang.org` và mount thư mục `.solcx_cache:/solcx_cache` để tái sử dụng binary `solc` đã tải qua các container `--rm`.
2. **Phiên bản `solc` cũ trên Linux (`< 0.4.11`):**
   - *Nguyên nhân:* Kho binary Linux chính thức (`binaries.soliditylang.org/linux-amd64`) chỉ bắt đầu từ `0.4.11`.
   - *Khắc phục:* Tự động nâng các bản `< 0.4.11` có pragma tương thích (`^0.4.x`) lên `0.4.11`. Riêng `access_control/parity_wallet_bug_1.sol` khóa cứng `pragma solidity 0.4.9;` (không dùng `^`) nên không thể biên dịch bằng `0.4.11` (1 `error` khách quan).
3. **Timeout ở các file chứa nhiều contract con:**
   - *Nguyên nhân:* `--execution-timeout 60` áp dụng trong Mythril kết hợp với thời gian giải SMT/Z3 khiến các file lớn (`BECToken.sol`, `smart_billions.sol`, `spank_chain_payment.sol`) vượt ngưỡng cứng 120s ban đầu.
   - *Khắc phục:* Nâng giới hạn cứng Docker lên `300s` và chạy lại nhóm lỗi bằng `--retry-failed` → cải thiện lên **67/69 `success`**, chỉ còn 1 `error` (`parity_wallet_bug_1.sol`) và 1 `timeout` (`spank_chain_payment.sol` > 300s).

---

## 3. Hướng dẫn Chạy & Cách Đọc Kết quả Mythril

### 3.1. Chạy Mythril trên 1 Smart Contract đơn lẻ
Chạy từ thư mục `smartbugs-curated` bằng PowerShell:

```powershell
# Chạy và xem output dạng văn bản dễ đọc
docker run --rm -v "${PWD}:/src" -v "${PWD}\.solcx_cache:/solcx_cache" mythril-fixed analyze /src/dataset_icse69/arithmetic/integer_overflow_1.sol --solv 0.4.15 --execution-timeout 60

# Xuất kết quả dạng JSON để xử lý tự động
docker run --rm -v "${PWD}:/src" -v "${PWD}\.solcx_cache:/solcx_cache" mythril-fixed analyze /src/dataset_icse69/bad_randomness/smart_billions.sol --solv 0.4.13 --execution-timeout 60 -o json
```

### 3.2. Cách đọc Output JSON của Mythril
Khi chạy với `-o json`, Mythril trả về đối tượng gồm `success`, `error`, và mảng `issues`. Mỗi phần tử trong `issues` có các trường chính:
- `swc-id`: mã chuẩn **SWC Registry** (vd: `101` = Integer Overflow/Underflow, `107` = Reentrancy, `104` = Unchecked Call Return Value, `105` = Unprotected Ether Withdrawal, `110` = Assert Violation...).
- `title` & `description`: tên lỗ hổng và mô tả cơ chế khai thác.
- `severity`: mức độ nghiêm trọng (`High`, `Medium`, `Low`).
- `contract`, `function`, `lineno`, `code`: tên contract, tên hàm, số dòng và đoạn code cụ thể xảy ra lỗi.
- `tx_sequence`: **chuỗi giao dịch minh họa (concrete exploit trace)** do bộ giải Z3 sinh ra kèm input cụ thể để tái hiện lỗi — đây là điểm đặc trưng của Symbolic Execution.

*(Lưu ý kỹ thuật: Mythril trả về mã thoát `exit code = 1` khi tìm thấy lỗ hổng, nên script tự động cần đọc trực tiếp JSON từ `stdout` thay vì coi `returncode != 0` là lỗi).*

### 3.3. Chạy Benchmark tự động trên 69 Contract và tính Metrics
Chạy lần lượt từ thư mục gốc `smartbugs-curated`:

```powershell
# Bước 1: Chạy Mythril trên toàn bộ 69 contract (lưu tăng dần vào mythril_results_69.json)
python dataset_icse69\run_mythril_benchmark.py

# (Tùy chọn) Chỉ chạy lại các contract bị error hoặc timeout
python dataset_icse69\run_mythril_benchmark.py --retry-failed

# Bước 2: Tính toán metrics (TP, FP, FN, Precision, Recall, F1) và xuất báo cáo Markdown/CSV
python evaluate_mythril.py
```

---

## 4. Kết quả Thực nghiệm trên 1 Smart Contract Mẫu

### 4.1. Thông tin hợp đồng được chọn
- **Đường dẫn:** `dataset_icse69/bad_randomness/smart_billions.sol`
- **Phiên bản trình biên dịch:** `solc 0.4.13`
- **Trạng thái & thời gian chạy:** `success` trong `119.767s`
- **Nhãn chuẩn (Ground Truth):** **12 lỗ hổng** thuộc nhóm `bad_randomness` tại các dòng: `523, 560, 700, 702, 704, 706, 708, 710, 712, 714, 716, 718`.

### 4.2. Chi tiết các cảnh báo Mythril phát hiện
Mythril phát hiện tổng cộng **2 cảnh báo** trên `smart_billions.sol`:

| Severity | Mã SWC (`check`) | Dòng (`lineno`) | Mô tả ngắn gọn |
|---|---|---:|---|
| **Medium** | `SWC-110` | `84` | Exception State — phát hiện đầu vào có thể kích hoạt vi phạm `assert(...)` (trong `SafeMath` / hàm nội bộ) |
| **Medium** | `SWC-110` | `298` | Exception State — phát hiện đầu vào có thể kích hoạt vi phạm `assert(...)` |
| **Tổng** | **1 loại SWC** | **2 findings** | |

### 4.3. Phân tích Case Study
- Trên `smart_billions.sol` (hợp đồng lớn dài 771 dòng gồm 6 contract/library con), Symbolic Execution gặp hiện tượng **bùng nổ không gian trạng thái (path explosion)** và chạm giới hạn `--execution-timeout 60` trước khi đi sâu tới các nhánh hàm xổ số chứa `block.blockhash(...)`, dẫn đến bỏ sót toàn bộ 12 lỗ hổng `bad_randomness` và chỉ kịp ghi nhận 2 cảnh báo `SWC-110` (Assertion Violation).
- Ngược lại, trên các hợp đồng vừa và nhỏ có lỗi số học (ví dụ `arithmetic/integer_overflow_1.sol`), Mythril giải ràng buộc Z3 rất hiệu quả: phát hiện chính xác **`SWC-101` (Integer Arithmetic Bugs)** tại dòng `14` (`sellerBalance += value`) và sinh ra `tx_sequence` với tham số đầu vào cụ thể gây tràn số `uint256`.

---

## 5. Kết quả Đánh giá trên Toàn bộ 69 Smart Contracts (ICSE 2020)

### 5.1. Thống kê hiệu năng thực thi
- **Tổng số contracts:** 69 (**Success:** 67 | **Error:** 1 | **Timeout:** 1 — tỉ lệ hoàn thành **97.1%**)
  - *1 Error:* `access_control/parity_wallet_bug_1.sol` (khóa cứng `pragma solidity 0.4.9;`, không có binary Linux `0.4.9`).
  - *1 Timeout:* `reentrancy/spank_chain_payment.sol` (vượt giới hạn cứng `300s`).
- **Tổng thời gian benchmark:** `2875.04s` (~47.9 phút)
- **Thời gian phân tích / contract (trên 67 file thành công):**
  - Trung bình (Mean): `38.374s`
  - Trung vị (Median): `21.272s`
  - Nhanh nhất (Min): `3.793s`
  - Chậm nhất (Max): `220.999s`

### 5.2. Bảng ánh xạ Mythril SWC → DASP Top 10
Các mã SWC của Mythril được ánh xạ sang 10 nhóm DASP Top 10 theo chuẩn SmartBugs (ICSE 2020):

| Nhóm DASP Top 10 | Mã SWC của Mythril |
|---|---|
| `access_control` | `SWC-105` (Unprotected Ether Withdrawal), `SWC-106` (Unprotected SELFDESTRUCT), `SWC-112` (Delegatecall to Untrusted Callee), `SWC-115` (tx.origin), `SWC-124` (Arbitrary Storage Write) |
| `arithmetic` | `SWC-101` (Integer Overflow and Underflow) |
| `bad_randomness` | `SWC-120` (Weak Sources of Randomness from Chain Attributes) |
| `denial_of_service` | `SWC-113` (DoS with Failed Call), `SWC-128` (DoS With Block Gas Limit) |
| `front_running` | `SWC-114` (Transaction Order Dependence) |
| `reentrancy` | `SWC-107` (Reentrancy) |
| `short_addresses` | *(Không có mã SWC chuyên biệt)* |
| `time_manipulation` | `SWC-116` (Block values as a proxy for time) |
| `unchecked_low_level_calls` | `SWC-104` (Unchecked Call Return Value) |
| `other` | `SWC-110` (Assert Violation), `SWC-123` (Requirement Violation), `SWC-127` (Arbitrary Jump) |

### 5.3. Metrics mức Contract / Category-level (Chuẩn ICSE 2020)
Mỗi cặp `(contract, category)` được tính 1 lần là `TP` (có trong GT và Mythril bắt đúng nhóm), `FN` (có trong GT nhưng bỏ sót), hoặc `FP` (không có trong GT nhưng Mythril cảnh báo nhóm đó).

| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `access_control` | 18 | 13 | 8 | 5 | 61.9% | **72.2%** | **66.7%** |
| `arithmetic` | 14 | 12 | 10 | 2 | 54.5% | **85.7%** | **66.7%** |
| `bad_randomness` | 8 | 2 | 1 | 6 | **66.7%** | 25.0% | 36.4% |
| `denial_of_service` | 6 | 1 | 2 | 5 | 33.3% | 16.7% | 22.2% |
| `front_running` | 4 | 1 | 16 | 3 | 5.9% | 25.0% | 9.5% |
| `reentrancy` | 7 | 6 | 3 | 1 | **66.7%** | **85.7%** | **75.0%** |
| `short_addresses` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `time_manipulation` | 4 | 2 | 4 | 2 | 33.3% | 50.0% | 40.0% |
| `unchecked_low_level_calls` | 4 | 3 | 5 | 1 | 37.5% | **75.0%** | 50.0% |
| `other` | 3 | 1 | 22 | 2 | 4.3% | 33.3% | 7.7% |
| **OVERALL (Micro)** | **69** | **41** | **71** | **28** | **36.6%** | **59.4%** | **45.3%** |
| **OVERALL (Macro)** | **69** | **41** | **71** | **28** | **36.4%** | **46.9%** | **37.4%** |

### 5.4. Metrics mức Line-level (Khớp chính xác dòng)
Mỗi vị trí lỗ hổng trong Ground Truth (tổng 114 lỗ hổng) chỉ được tính là `TP` nếu Mythril phát hiện đúng nhóm **và** dòng cảnh báo (`lineno`) trùng khớp với dòng Ground Truth.

| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `access_control` | 21 | 8 | 16 | 13 | 33.3% | 38.1% | 35.6% |
| `arithmetic` | 22 | 15 | 21 | 7 | **41.7%** | **68.2%** | **51.7%** |
| `bad_randomness` | 31 | 0 | 4 | 31 | 0.0% | 0.0% | 0.0% |
| `denial_of_service` | 7 | 1 | 2 | 6 | 33.3% | 14.3% | 20.0% |
| `front_running` | 7 | 1 | 17 | 6 | 5.6% | 14.3% | 8.0% |
| `reentrancy` | 8 | 5 | 19 | 3 | 20.8% | **62.5%** | 31.2% |
| `short_addresses` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `time_manipulation` | 5 | 1 | 6 | 4 | 14.3% | 20.0% | 16.7% |
| `unchecked_low_level_calls` | 9 | 5 | 8 | 4 | 38.5% | **55.6%** | **45.5%** |
| `other` | 3 | 0 | 55 | 3 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Micro)** | **114** | **36** | **148** | **78** | **19.6%** | **31.6%** | **24.2%** |
| **OVERALL (Macro)** | **114** | **36** | **148** | **78** | **18.7%** | **27.3%** | **20.9%** |

---

## 6. Nhận xét & Kết luận

### Điểm mạnh
- **Độ phủ rộng và hiệu quả cao nhờ Symbolic Execution:** Phát hiện được **41/69** lỗ hổng ở mức Contract-level (**Recall Micro = 59.4%**, **F1 Micro = 45.3%**), đặc biệt nổi bật ở 4 nhóm trọng yếu:
  - `arithmetic`: **85.7% Recall**, **66.7% F1** (mức Line-level đạt **68.2% Recall**, **51.7% F1**).
  - `reentrancy`: **85.7% Recall**, **75.0% F1**.
  - `access_control`: **72.2% Recall**, **66.7% F1**.
  - `unchecked_low_level_calls`: **75.0% Recall**, **50.0% F1**.
- **Sinh được bằng chứng khai thác (`tx_sequence`):** Cung cấp chuỗi giao dịch và giá trị đầu vào cụ thể giúp kiểm toán viên xác minh trực tiếp khả năng khai thác.

### Hạn chế
- **Chi phí thời gian lớn và dễ bị path explosion:** Tổng thời gian chạy 69 contract là **2875.04s** (~48 phút, trung bình **38.37s/contract**), có 1 contract phức tạp (`spank_chain_payment.sol`) bị timeout sau 300s và các file lớn như `smart_billions.sol` khó duyệt hết nhánh trong giới hạn timeout.
- **Tỉ lệ False Positive cao ở `other` (`SWC-110`) và `front_running` (`SWC-114`):** Riêng `SWC-110` (Assertion Violation) phát sinh tới **55 cảnh báo** (22 FP ở mức Contract-level, 55 FP ở mức Line-level) và `SWC-114` phát sinh **16 FP** (Contract-level), kéo Precision tổng thể xuống còn **36.6%** (Contract-level) và **19.6%** (Line-level).
- **Khả năng định vị dòng ở `bad_randomness` hạn chế:** Ở mức Line-level đạt 0% cho `bad_randomness` dù Contract-level bắt được 2/8 hợp đồng.
