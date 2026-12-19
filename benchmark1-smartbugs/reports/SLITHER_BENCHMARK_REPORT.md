# Báo cáo Thực nghiệm Đánh giá Công cụ Phân tích Tĩnh Slither trên SmartBugs Curated (ICSE 69)

---

## 1. Tổng quan & Mục tiêu

Báo cáo này trình bày quy trình thiết lập môi trường (setup), hướng dẫn thực thi, cách đọc kết quả và đánh giá hiệu năng – độ chính xác của công cụ phân tích tĩnh **Slither** trên:
1. **Một smart contract đơn lẻ** (trường hợp mẫu: `bad_randomness/smart_billions.sol` — contract có số lượng lỗ hổng Ground Truth nhiều nhất).
2. **Toàn bộ tập dữ liệu 69 smart contracts** được trích xuất từ **SmartBugs Curated** theo danh sách chuẩn của bài báo *Empirical Review of Automated Analysis Tools on 47,587 Ethereum Smart Contracts* (Durieux et al., ICSE 2020).

---

## 2. Thiết lập Môi trường (Setup)

### 2.1. Thông số môi trường thực nghiệm
| Thành phần | Phiên bản / Cấu hình |
|---|---|
| Hệ điều hành | Windows (PowerShell) |
| Python | `3.13.1` |
| `slither-analyzer` | `0.11.6` (tích hợp sẵn 102 detectors) |
| `solc-select` | `1.2.0` |
| Tập dữ liệu | SmartBugs Curated — tập con ICSE 2020 (**69 contracts**, **114 lỗ hổng GT** thuộc 10 nhóm DASP Top 10) |

### 2.2. Cài đặt công cụ
Cài đặt Slither và công cụ quản lý đa phiên bản trình biên dịch Solidity (`solc-select`):

```powershell
pip install slither-analyzer solc-select
```

Kiểm tra cài đặt:
```powershell
slither --version
solc-select versions
```

### 2.3. Trích xuất bộ 69 Smart Contracts
Chạy script `extract_icse69.py` tại thư mục gốc `smartbugs-curated` để lọc đúng 69 hợp đồng từ `ICSE2020_curated_69.txt` và trích xuất nhãn chuẩn (Ground Truth) tương ứng từ `vulnerabilities.json`:

```powershell
python extract_icse69.py
```

Kết quả tạo ra thư mục `dataset_icse69/` chứa:
- 69 file `.sol` chia theo 10 thư mục nhóm lỗ hổng DASP Top 10.
- File `dataset_icse69/ground_truth_69.json` lưu danh sách 69 contract kèm vị trí dòng (`lines`) và phân loại (`category`) của 114 lỗ hổng thật.

### 2.4. Các vấn đề kỹ thuật gặp phải trên Windows & Cách khắc phục
Trong quá trình triển khai thực nghiệm trên Windows, có 3 lỗi thực tế đã được phát hiện và xử lý triệt để:

1. **Thiếu 1 contract khi trích xuất (68/69):**
   - *Nguyên nhân:* Dòng 11 trong `ICSE2020_curated_69.txt` ghi `./dataset/unchecked_low_level_calls/FibonacciBalance.sol [MOVED TO: ./access_control/FibonacciBalance.sol]`, khiến việc so khớp chuỗi trực tiếp bỏ sót `FibonacciBalance.sol`.
   - *Khắc phục:* Cập nhật `extract_icse69.py` dùng regex nhận diện `[MOVED TO: ...]` để lấy đúng đường dẫn mới `access_control/FibonacciBalance.sol` → đạt đủ **69/69 contracts**.
2. **Lỗi Slither từ chối ghi đè file JSON tạm (`exists already, the overwrite is prevented`):**
   - *Nguyên nhân:* `tempfile.NamedTemporaryFile(delete=False)` tạo sẵn file rỗng trên đĩa, trong khi Slither mặc định không ghi đè file đã tồn tại khi truyền cờ `--json`.
   - *Khắc phục:* Tạo đường dẫn file tạm chưa tồn tại bằng `uuid.uuid4().hex` trong `run_slither_benchmark.py`.
3. **Lỗi tương thích `solc` cũ trên Windows (`0.4.0`, `0.4.2`, và `0.4.15`):**
   - *Nguyên nhân:* `solc-select` trên Windows không có bản build cho `solc < 0.4.9`, đồng thời bản `0.4.15` tải về là bản pre-release (`0.4.15-nightly`) bị trình biên dịch đánh giá nhỏ hơn `^0.4.15`.
   - *Khắc phục:* Tự động nâng tối thiểu các bản `< 0.4.9` lên `0.4.9`, và ánh xạ `0.4.15` → `0.4.16` (đều tương thích với `pragma solidity ^0.4.x;`) → đạt **69/69 biên dịch và phân tích thành công (0 lỗi, 0 timeout)**.

---

## 3. Hướng dẫn Chạy & Cách Đọc Kết quả Slither

### 3.1. Chạy Slither trên 1 Smart Contract đơn lẻ
Chuyển đúng phiên bản `solc` theo dòng `pragma` của hợp đồng, sau đó chạy `slither`:

```powershell
# Chuyển phiên bản solc phù hợp
solc-select use 0.4.13

# Chạy phân tích đầy đủ (tất cả 102 detectors)
slither dataset_icse69\bad_randomness\smart_billions.sol

# Chỉ xem các cảnh báo bảo mật (High / Medium / Low), bỏ nhiễu style & tối ưu gas
slither dataset_icse69\bad_randomness\smart_billions.sol --exclude-informational --exclude-optimization

# Xuất dạng bảng checklist có ghi rõ Impact và Confidence
slither dataset_icse69\bad_randomness\smart_billions.sol --checklist

# Xem tóm tắt tổng quan hợp đồng
slither dataset_icse69\bad_randomness\smart_billions.sol --print human-summary
```

### 3.2. Cách đọc Output và khái niệm Detector
- **Detector** là các mô-đun phân tích tĩnh chuyên biệt trong Slither (tổng cộng 102 detector, xem danh sách bằng `slither --list-detectors`). Mỗi detector kiểm tra 1 mẫu lỗ hổng hoặc vấn đề mã nguồn cụ thể (vd: `reentrancy-eth`, `weak-prng`, `unchecked-send`, `naming-convention`...).
- **Cấu trúc mỗi cảnh báo (finding):**
  - **Tiêu đề:** Tên Contract/Hàm bị ảnh hưởng và mô tả lỗi.
  - **Dòng thụt lề (`- ...`):** Chỉ rõ dòng lệnh gây lỗi (`file.sol#dòng`).
  - **Mức độ nghiêm trọng (`Impact`):**
    - `High` (đỏ): Lỗi bảo mật nghiêm trọng, cần ưu tiên kiểm tra trước.
    - `Medium` / `Low` (vàng): Lỗi logic trung bình/nhẹ hoặc tiềm ẩn rủi ro.
    - `Informational` / `Optimization` (xanh lá): Cảnh báo quy ước đặt tên, phiên bản `solc`, tối ưu gas — không phải lỗ hổng bảo mật.
  - **Độ tin cậy (`Confidence`):** `High` / `Medium` / `Low` — mức độ chắc chắn của Slither (Confidence càng cao, khả năng báo nhầm FP càng thấp).
  - **Reference:** Đường dẫn tài liệu wiki giải thích cơ chế lỗi và hướng khắc phục.

### 3.3. Chạy Benchmark tự động trên 69 Contract và tính Metrics
Chạy lần lượt 2 script từ thư mục gốc `smartbugs-curated`:

```powershell
# Bước 1: Chạy Slither trên toàn bộ 69 contract, lưu kết quả vào slither_results_69.json
python dataset_icse69\run_slither_benchmark.py

# Bước 2: Tính toán metrics (TP, FP, FN, Precision, Recall, F1) và xuất báo cáo Markdown/CSV
python evaluate_slither.py
```

---

## 4. Kết quả Thực nghiệm trên 1 Smart Contract Mẫu

### 4.1. Thông tin hợp đồng được chọn
- **Đường dẫn:** `dataset_icse69/bad_randomness/smart_billions.sol`
- **Phiên bản trình biên dịch:** `solc 0.4.13`
- **Số contract/interface bên trong:** 6 (khi lọc) / 9 (đầy đủ)
- **Nhãn chuẩn (Ground Truth):** **12 lỗ hổng** thuộc nhóm `bad_randomness` tại các dòng: `523, 560, 700, 702, 704, 706, 708, 710, 712, 714, 716, 718` (sử dụng `block.blockhash(...)` để sinh số ngẫu nhiên cho xổ số).

### 4.2. Tổng hợp kết quả audit của Slither
- **Chạy đầy đủ (102 detectors):** phát hiện tổng cộng **79 cảnh báo**, gồm:
  - `High`: **3**
  - `Medium`: **16**
  - `Low`: **5**
  - `Informational`: **53**
  - `Optimization`: **2**
- **Chạy lọc bảo mật (`--exclude-informational --exclude-optimization`, 76 detectors):** còn lại **24 cảnh báo bảo mật** chi tiết như sau:

| Impact | Confidence | Detector (`check`) | Số lượng | Ý nghĩa ngắn gọn |
|---|---|---|---:|---|
| **High** | Medium | `controlled-array-length` | 3 | Thay đổi kích thước mảng `dividends.push(0)` phụ thuộc thao tác người dùng |
| **Medium** | High | `incorrect-equality` | 8 | So sánh bằng (`==`) nguy hiểm với biến số dư/trạng thái |
| **Medium** | High | `erc20-interface` | 6 | Giao diện hàm ERC20 không khớp hoàn toàn chuẩn ERC20 |
| **Medium** | Medium | `divide-before-multiply` | 2 | Thực hiện phép chia trước phép nhân gây sai số làm tròn (dòng 405, 465) |
| **Low** | Medium | `events-access` | 2 | Thiếu phát event khi thay đổi quyền quản trị |
| **Low** | Medium | `events-maths` | 2 | Thiếu phát event khi thay đổi tham số tính toán quan trọng |
| **Low** | High | `shadowing-local` | 1 | Biến cục bộ trùng tên che khuất biến khác |
| **Tổng** | | **7 loại detector bảo mật** | **24** | |

### 4.3. Phân tích Case Study
- Slither phát hiện được nhiều vấn đề thực tế khác trong mã nguồn `smart_billions.sol` (như `controlled-array-length` ở mức `High`, `divide-before-multiply` ở mức `Medium`).
- Tuy nhiên, Slither **bỏ sót toàn bộ 12 lỗ hổng `bad_randomness`** trong Ground Truth của hợp đồng này (không kích hoạt detector `weak-prng`), vì `smart_billions.sol` dùng `block.blockhash(...)` qua nhiều bước biến đổi thay vì biểu thức modulo `%` trực tiếp theo mẫu nhận diện tĩnh của `weak-prng`. Đây là minh họa rõ nét cho giới hạn của phân tích tĩnh dựa trên mẫu (pattern-based static analysis).

---

## 5. Kết quả Đánh giá trên Toàn bộ 69 Smart Contracts (ICSE 2020)

### 5.1. Thống kê hiệu năng thực thi
- **Tổng số contracts:** 69 (**Success:** 69 | **Error:** 0 | **Timeout:** 0 — tỉ lệ chạy thành công **100%**)
- **Tổng thời gian benchmark:** `124.19s` (bao gồm cả thời gian chuyển đổi `solc-select`)
- **Thời gian phân tích Slither / contract:**
  - Trung bình (Mean): `1.502s`
  - Trung vị (Median): `1.343s`
  - Nhanh nhất (Min): `1.195s`
  - Chậm nhất (Max): `4.149s`

### 5.2. Bảng ánh xạ Slither Detector → DASP Top 10
Để đánh giá công bằng theo chuẩn SmartBugs ICSE 2020, các cảnh báo `Informational` / `Optimization` được loại bỏ và các detector bảo mật được ánh xạ sang 10 nhóm DASP như sau:

| Nhóm DASP Top 10 | Slither Detectors tương ứng |
|---|---|
| `access_control` | `arbitrary-send-eth`, `arbitrary-send`, `suicidal`, `controlled-delegatecall`, `tx-origin`, `unprotected-upgrade`, `protected-vars` |
| `arithmetic` | `divide-before-multiply` |
| `bad_randomness` | `weak-prng` |
| `denial_of_service` | `calls-loop`, `costly-loop`, `locked-ether`, `controlled-array-length` |
| `front_running` | *(Không có detector chuyên biệt)* |
| `reentrancy` | `reentrancy-eth`, `reentrancy-no-eth`, `reentrancy-benign`, `reentrancy-events` |
| `short_addresses` | *(Không có detector chuyên biệt)* |
| `time_manipulation` | `timestamp` |
| `unchecked_low_level_calls` | `unchecked-lowlevel`, `unchecked-send`, `unchecked-transfer`, `unused-return` |
| `other` | `uninitialized-storage`, `uninitialized-state`, `uninitialized-local` |

### 5.3. Metrics mức Contract / Category-level (Chuẩn ICSE 2020)
Mỗi cặp `(contract, category)` được tính 1 lần là `TP` (có trong GT và Slither bắt đúng nhóm), `FN` (có trong GT nhưng Slither bỏ sót), hoặc `FP` (không có trong GT nhưng Slither cảnh báo nhóm đó).

| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `access_control` | 18 | 7 | 8 | 11 | 46.7% | 38.9% | 42.4% |
| `arithmetic` | 14 | 0 | 3 | 14 | 0.0% | 0.0% | 0.0% |
| `bad_randomness` | 8 | 3 | 5 | 5 | 37.5% | 37.5% | 37.5% |
| `denial_of_service` | 6 | 4 | 10 | 2 | 28.6% | 66.7% | 40.0% |
| `front_running` | 4 | 0 | 0 | 4 | 0.0% | 0.0% | 0.0% |
| `reentrancy` | 7 | 7 | 2 | 0 | 77.8% | **100.0%** | **87.5%** |
| `short_addresses` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `time_manipulation` | 4 | 4 | 10 | 0 | 28.6% | **100.0%** | 44.4% |
| `unchecked_low_level_calls` | 4 | 4 | 5 | 0 | 44.4% | **100.0%** | 61.5% |
| `other` | 3 | 3 | 6 | 0 | 33.3% | **100.0%** | 50.0% |
| **OVERALL (Micro)** | **69** | **32** | **49** | **37** | **39.5%** | **46.4%** | **42.7%** |
| **OVERALL (Macro)** | **69** | **32** | **49** | **37** | **29.7%** | **54.3%** | **36.3%** |

### 5.4. Metrics mức Line-level (Khớp chính xác dòng)
Mỗi vị trí lỗ hổng trong Ground Truth (tổng 114 lỗ hổng) chỉ được tính là `TP` nếu Slither phát hiện đúng nhóm **và** tập dòng cảnh báo giao với dòng Ground Truth.

| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `access_control` | 21 | 7 | 9 | 14 | 43.8% | 33.3% | 37.8% |
| `arithmetic` | 22 | 0 | 9 | 22 | 0.0% | 0.0% | 0.0% |
| `bad_randomness` | 31 | 8 | 5 | 23 | 61.5% | 25.8% | 36.4% |
| `denial_of_service` | 7 | 5 | 17 | 2 | 22.7% | 71.4% | 34.5% |
| `front_running` | 7 | 0 | 0 | 7 | 0.0% | 0.0% | 0.0% |
| `reentrancy` | 8 | 8 | 19 | 0 | 29.6% | **100.0%** | 45.7% |
| `short_addresses` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `time_manipulation` | 5 | 4 | 22 | 1 | 15.4% | 80.0% | 25.8% |
| `unchecked_low_level_calls` | 9 | 9 | 18 | 0 | 33.3% | **100.0%** | 50.0% |
| `other` | 3 | 3 | 10 | 0 | 23.1% | **100.0%** | 37.5% |
| **OVERALL (Micro)** | **114** | **44** | **109** | **70** | **28.8%** | **38.6%** | **33.0%** |
| **OVERALL (Macro)** | **114** | **44** | **109** | **70** | **22.9%** | **51.1%** | **26.8%** |

---

## 6. Nhận xét & Kết luận

### Điểm mạnh
- **Tốc độ vượt trội và ổn định:** Phân tích toàn bộ 69 hợp đồng chỉ mất ~2 phút (trung bình **1.50s/contract**), không có trường hợp nào bị timeout.
- **Độ phủ rất cao ở các lỗi cấu trúc/luồng dữ liệu:** Đạt **100% Recall** ở 4 nhóm (`reentrancy`, `unchecked_low_level_calls`, `time_manipulation`, `other`), trong đó `reentrancy` đạt **F1 = 87.5%** ở mức contract-level.

### Hạn chế
- **Không phát hiện được các lỗ hổng số học & ngữ nghĩa giao dịch:** Đạt **0% Recall** ở `arithmetic` (integer overflow/underflow), `front_running`, và `short_addresses` do bản chất phân tích tĩnh không giải ràng buộc biểu thức số học như symbolic execution.
- **Tỉ lệ False Positive còn cao:** Ở mức Contract-level có **49 FP** (Precision Micro = 39.5%) và ở mức Line-level có **109 FP** (Precision Micro = 28.8%), đặc biệt ở `time_manipulation` và `denial_of_service` do detector cảnh báo mọi vị trí dùng `block.timestamp` hoặc vòng lặp mà không kiểm tra ngữ cảnh khai thác thực tế.

### Gợi ý ứng dụng cho đồ án
Slither rất phù hợp làm **lớp sàng lọc nhanh ban đầu (baseline static analyzer)** cho các nhóm `reentrancy`, `unchecked_low_level_calls`, `time_manipulation`, và `other`; đồng thời cần kết hợp với các phương pháp bổ trợ (như **Symbolic Execution** — Mythril/Manticore, **Fuzzing** — Echidna, hoặc **LLM-based Auditing**) để phát hiện các nhóm `arithmetic`, `access_control`, `bad_randomness`, `front_running` và lọc giảm False Positive.
