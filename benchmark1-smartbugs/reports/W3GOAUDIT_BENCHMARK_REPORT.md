# Báo cáo Thực nghiệm Đánh giá Công cụ Phân tích Tĩnh W3GoAudit trên SmartBugs Curated (ICSE 69)

---

## 1. Tổng quan & Mục tiêu

Báo cáo này trình bày quy trình thiết lập môi trường (setup), hướng dẫn thực thi, cách đọc kết quả và đánh giá hiệu năng – độ chính xác của công cụ phân tích tĩnh **W3GoAudit** trên:
1. **Một smart contract đơn lẻ** (trường hợp mẫu: `bad_randomness/smart_billions.sol` — contract có số lượng lỗ hổng Ground Truth nhiều nhất).
2. **Toàn bộ tập dữ liệu 69 smart contracts** được trích xuất từ **SmartBugs Curated** theo danh sách chuẩn của bài báo *Empirical Review of Automated Analysis Tools on 47,587 Ethereum Smart Contracts* (Durieux et al., ICSE 2020).

---

## 2. Thiết lập Môi trường (Setup)

### 2.1. Thông số môi trường thực nghiệm
| Thành phần | Phiên bản / Cấu hình |
|---|---|
| Hệ điều hành | Windows (CMD / PowerShell) |
| Go toolchain | `go1.25.1` (tự tải `go1.26.10` theo `go.mod`) |
| `w3goaudit` | `v0.8.0` (parser AST `solast-go/v0.1.14`, không yêu cầu `solc`) |
| `w3goaudit-templates` | Official pack `v3.0.1` (**20 templates**: 2 Critical, 10 High, 8 Medium) |
| Tập dữ liệu | SmartBugs Curated — tập con ICSE 2020 (**69 contracts**, **114 lỗ hổng GT** thuộc 10 nhóm DASP Top 10) |

### 2.2. Cài đặt & Build công cụ
Clone mã nguồn `w3goaudit`, build binary từ `./cmd/w3goaudit`, và tải kho rule chính thức `w3goaudit-templates`:

```cmd
# 1. Clone và build w3goaudit
git clone https://github.com/th13vn/w3goaudit.git
cd w3goaudit
go build -o w3goaudit.exe ./cmd/w3goaudit

# 2. Tải kho official templates (WQL rules)
cd ..
git clone https://github.com/th13vn/w3goaudit-templates.git
```

Kiểm tra cài đặt và danh sách template:
```cmd
w3goaudit\w3goaudit.exe version
w3goaudit\w3goaudit.exe --list-templates -t w3goaudit-templates\official
```

### 2.3. Tập dữ liệu 69 Smart Contracts
Sử dụng đúng thư mục `dataset_icse69/` đã trích xuất từ `smartbugs-curated` bằng `extract_icse69.py`, gồm:
- 69 file `.sol` chia theo 10 nhóm DASP Top 10.
- File nhãn chuẩn `dataset_icse69/ground_truth_69.json` (114 vị trí lỗ hổng thật).

### 2.4. Các vấn đề kỹ thuật gặp phải trên Windows & Cách khắc phục
Trong quá trình triển khai trên Windows, có 2 lỗi kỹ thuật đã được xử lý:

1. **Lỗi `no Go files` khi build ở thư mục gốc:**
   - *Nguyên nhân:* Entrypoint `main.go` của `w3goaudit` nằm trong `./cmd/w3goaudit` theo chuẩn cấu trúc dự án Go.
   - *Khắc phục:* Build bằng lệnh `go build -o w3goaudit.exe ./cmd/w3goaudit`.
2. **Lỗi `rename <outDir> <outDir>.backup-...: Access is denied` khi ghi báo cáo ra thư mục `-o`:**
   - *Nguyên nhân:* Trong `cmd/w3goaudit/scan_options.go`, file `run.log` mở bên trong thư mục output chỉ được đóng bằng `defer` sau khi hàm kết thúc, trong khi `report.WriteBundle` thực hiện đổi tên thư mục output trước đó. Windows khóa thư mục đang có file handle mở nên trả về `Access is denied`.
   - *Khắc phục:* Thêm `_ = closeLog()` ngay trước lời gọi `report.WriteBundle(...)` trong `cmd/w3goaudit/scan_options.go` và build lại `w3goaudit.exe` → xuất đầy đủ `audit.md`, `results.sarif`, `data/findings.json` thành công trên **69/69 contracts (0 lỗi, 0 timeout)**.

---

## 3. Hướng dẫn Chạy & Cách Đọc Kết quả W3GoAudit

### 3.1. Chạy W3GoAudit trên 1 Smart Contract đơn lẻ
Không cần chuyển phiên bản `solc`, chạy trực tiếp trên file `.sol`:

```cmd
# Quét và xuất đầy đủ thư mục kết quả (audit.md, results.sarif, data/findings.json)
w3goaudit.exe "..\smartbugs\smartbugs-curated\dataset_icse69\bad_randomness\smart_billions.sol" -t "..\w3goaudit-templates\official" -o "..\w3goaudit_test_single"

# Chỉ in tóm tắt ra terminal, không ghi file
w3goaudit.exe "..\smartbugs\smartbugs-curated\dataset_icse69\bad_randomness\smart_billions.sol" -t "..\w3goaudit-templates\official" -q

# Lọc theo mức độ nghiêm trọng (chỉ lấy critical và high)
w3goaudit.exe "..\smartbugs\smartbugs-curated\dataset_icse69\bad_randomness\smart_billions.sol" -t "..\w3goaudit-templates\official" -s high,critical -q
```

### 3.2. Cách đọc Output và cấu trúc thư mục kết quả
- **WQL Template (Detector):** Mỗi file `.yaml` trong `w3goaudit-templates/official/` là một rule truy vấn AST/ngữ nghĩa bằng ngôn ngữ WQL (gồm 20 rule chia làm 3 mức: `critical`, `high`, `medium`).
- **Cấu trúc thư mục output (`-o <dir>`):**
  - `audit.md`: báo cáo Markdown tổng hợp, dễ đọc cho người kiểm toán.
  - `results.sarif`: báo cáo chuẩn SARIF 2.1.0.
  - `data/findings.json`: dữ liệu JSON máy đọc được, mỗi finding gồm `template_id`, `severity`, `confidence`, `title`, `message`, `location` (`file`, `contract`, `function`, `line`, `endLine`), và `reachability`.
  - `contracts/*.md`: phân tích sâu cho từng main contract.
  - `run.log`: nhật ký chi tiết toàn bộ quá trình phân tích.

### 3.3. Chạy Benchmark tự động trên 69 Contract và tính Metrics
Chạy lần lượt 2 script từ thư mục gốc `smartbugs-curated`:

```cmd
# Bước 1: Chạy W3GoAudit trên toàn bộ 69 contract, lưu kết quả vào w3goaudit_results_69.json
python dataset_icse69\run_w3goaudit_benchmark.py

# Bước 2: Tính toán metrics (TP, FP, FN, Precision, Recall, F1) và xuất báo cáo Markdown/CSV
python evaluate_w3goaudit.py
```

---

## 4. Kết quả Thực nghiệm trên 1 Smart Contract Mẫu

### 4.1. Thông tin hợp đồng được chọn
- **Đường dẫn:** `dataset_icse69/bad_randomness/smart_billions.sol`
- **Phiên bản Solidity:** `^0.4.13`
- **Kết quả phân tích cấu trúc:** 1 file, 5 contracts (1 library, 1 main contract `SmartBillions`), 50 functions (26 entry points).
- **Thời gian chạy:** `0.793s` (trong chế độ xuất đầy đủ bundle).
- **Nhãn chuẩn (Ground Truth):** **12 lỗ hổng** thuộc nhóm `bad_randomness` tại các dòng: `523, 560, 700, 702, 704, 706, 708, 710, 712, 714, 716, 718`.

### 4.2. Chi tiết các cảnh báo W3GoAudit phát hiện
W3GoAudit chạy qua **20 templates** và phát hiện tổng cộng **7 cảnh báo** (`6 HIGH`, `1 MEDIUM`):

| Severity | Confidence | Template ID (`check`) | Dòng (`line`) | Ý nghĩa ngắn gọn |
|---|---|---|---:|---|
| **HIGH** | MEDIUM | `HIGH-WEAK-PRNG` | `258`, `685` | Dùng phép chia lấy dư (`%`) trên giá trị dẫn xuất từ biến block (`block.number` / `blockhash`) |
| **HIGH** | LOW | `HIGH-REENTRANCY-PATTERN` | `322`, `372`, `407` | Thay đổi biến trạng thái sau lời gọi ra ngoài (`coldStore`, `disinvest`, `invest`) |
| **HIGH** | MEDIUM | `HIGH-INCORRECT-EXP` | `484` | Dùng toán tử `^` (bitwise XOR) ở ngữ cảnh có khả năng nhầm với lũy thừa `**` |
| **MEDIUM** | LOW | `MEDIUM-DIVIDE-BEFORE-MULTIPLY` | `416` | Thực hiện phép chia trước phép nhân gây sai số làm tròn |
| **Tổng** | | **4 loại template** | **7 findings** | |

### 4.3. Phân tích Case Study
- Ở mức **Contract-level**, W3GoAudit **phát hiện đúng nhóm `bad_randomness` (TP)** trên `smart_billions.sol` nhờ 2 cảnh báo `HIGH-WEAK-PRNG` tại dòng `258` và `685`.
- Ở mức **Line-level**, 2 vị trí dòng `258` và `685` không trùng khớp trực tiếp với 12 dòng gán nhãn Ground Truth (`523, 560, 700–718`, là các vị trí gọi `block.blockhash(...)` không gắn `%` trực tiếp), nên khi so khớp dòng chính xác bị tính là chưa khớp vị trí GT. Đồng thời, `HIGH-REENTRANCY-PATTERN` có độ tin cậy `LOW` phát sinh 3 cảnh báo ngoài Ground Truth.

---

## 5. Kết quả Đánh giá trên Toàn bộ 69 Smart Contracts (ICSE 2020)

### 5.1. Thống kê hiệu năng thực thi
- **Tổng số contracts:** 69 (**Success:** 69 | **Error:** 0 | **Timeout:** 0 — tỉ lệ chạy thành công **100%**)
- **Tổng thời gian benchmark:** `14.90s`
- **Thời gian phân tích / contract:**
  - Trung bình (Mean): `0.208s`
  - Trung vị (Median): `0.170s`
  - Nhanh nhất (Min): `0.130s`
  - Chậm nhất (Max): `0.793s`

### 5.2. Bảng ánh xạ W3GoAudit Template → DASP Top 10
Toàn bộ 20 official templates (`v3.0.1`) được ánh xạ sang 10 nhóm DASP Top 10 như sau:

| Nhóm DASP Top 10 | W3GoAudit Templates tương ứng |
|---|---|
| `access_control` | `CRITICAL-DELEGATECALL-USER-INPUT`, `CRITICAL-SELFDESTRUCT-UNPROTECTED`, `HIGH-ARBITRARY-LOW-LEVEL-CALL`, `HIGH-UNPROTECTED-INITIALIZER`, `HIGH-UNRESTRICTED-TRANSFEROWNERSHIP`, `MEDIUM-TX-ORIGIN-AUTH` |
| `arithmetic` | `HIGH-INCORRECT-EXP`, `MEDIUM-DIVIDE-BEFORE-MULTIPLY`, `MEDIUM-UNCHECKED-ARITHMETIC` |
| `bad_randomness` | `HIGH-WEAK-PRNG` |
| `denial_of_service` | `HIGH-MSG-VALUE-IN-LOOP` |
| `front_running` | `HIGH-NO-SLIPPAGE-CHECK` |
| `reentrancy` | `HIGH-REENTRANCY-PATTERN` |
| `short_addresses` | *(Không có template chuyên biệt)* |
| `time_manipulation` | *(Không có template chuyên biệt)* |
| `unchecked_low_level_calls` | `HIGH-UNCHECKED-ERC20-TRANSFER`, `MEDIUM-UNCHECKED-LOWLEVEL-CALL`, `MEDIUM-UNCHECKED-SEND` |
| `other` | `HIGH-ENCODE-PACKED-COLLISION`, `MEDIUM-BIDI-CHARACTERS`, `MEDIUM-DANGEROUS-STRICT-EQUALITY`, `MEDIUM-VIEW-PURE-MODIFIES-STATE` |

### 5.3. Metrics mức Contract / Category-level (Chuẩn ICSE 2020)
Mỗi cặp `(contract, category)` được tính 1 lần là `TP` (có trong GT và W3GoAudit bắt đúng nhóm), `FN` (có trong GT nhưng bỏ sót), hoặc `FP` (không có trong GT nhưng công cụ cảnh báo nhóm đó).

| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `access_control` | 18 | 6 | 5 | 12 | 54.5% | 33.3% | 41.4% |
| `arithmetic` | 14 | 0 | 2 | 14 | 0.0% | 0.0% | 0.0% |
| `bad_randomness` | 8 | 3 | 2 | 5 | **60.0%** | 37.5% | 46.2% |
| `denial_of_service` | 6 | 0 | 0 | 6 | 0.0% | 0.0% | 0.0% |
| `front_running` | 4 | 0 | 0 | 4 | 0.0% | 0.0% | 0.0% |
| `reentrancy` | 7 | 6 | 21 | 1 | 22.2% | **85.7%** | 35.3% |
| `short_addresses` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `time_manipulation` | 4 | 0 | 0 | 4 | 0.0% | 0.0% | 0.0% |
| `unchecked_low_level_calls` | 4 | 4 | 6 | 0 | 40.0% | **100.0%** | **57.1%** |
| `other` | 3 | 0 | 1 | 3 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Micro)** | **69** | **19** | **37** | **50** | **33.9%** | **27.5%** | **30.4%** |
| **OVERALL (Macro)** | **69** | **19** | **37** | **50** | **17.7%** | **25.7%** | **18.0%** |

### 5.4. Metrics mức Line-level (Khớp chính xác dòng)
Mỗi vị trí lỗ hổng trong Ground Truth (tổng 114 lỗ hổng) chỉ được tính là `TP` nếu W3GoAudit phát hiện đúng nhóm **và** tập dòng cảnh báo giao với dòng Ground Truth.

| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `access_control` | 21 | 4 | 7 | 17 | 36.4% | 19.0% | 25.0% |
| `arithmetic` | 22 | 0 | 3 | 22 | 0.0% | 0.0% | 0.0% |
| `bad_randomness` | 31 | 2 | 4 | 29 | 33.3% | 6.5% | 10.8% |
| `denial_of_service` | 7 | 0 | 0 | 7 | 0.0% | 0.0% | 0.0% |
| `front_running` | 7 | 0 | 0 | 7 | 0.0% | 0.0% | 0.0% |
| `reentrancy` | 8 | 6 | 30 | 2 | 16.7% | **75.0%** | 27.3% |
| `short_addresses` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `time_manipulation` | 5 | 0 | 0 | 5 | 0.0% | 0.0% | 0.0% |
| `unchecked_low_level_calls` | 9 | 7 | 11 | 2 | **38.9%** | **77.8%** | **51.9%** |
| `other` | 3 | 0 | 1 | 3 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Micro)** | **114** | **19** | **56** | **95** | **25.3%** | **16.7%** | **20.1%** |
| **OVERALL (Macro)** | **114** | **19** | **56** | **95** | **12.5%** | **17.8%** | **11.5%** |

---

## 6. Nhận xét & Kết luận

### Điểm mạnh
- **Tốc độ cực nhanh và không phụ thuộc `solc`:** Toàn bộ 69 hợp đồng Solidity `0.4.x` được phân tích xong chỉ trong **14.90s** (trung bình **0.208s/contract**, max 0.793s) với tỉ lệ hoàn thành **69/69 (100%)**, không cần quản lý phiên bản trình biên dịch.
- **Độ phủ tốt ở các nhóm có template phù hợp:** Đạt **100% Recall** (F1 = **57.1%**) ở `unchecked_low_level_calls`, **85.7% Recall** ở `reentrancy`, và Precision tương đối khá ở `bad_randomness` (**60.0%**) và `access_control` (**54.5%**).
- **Khả năng mở rộng linh hoạt:** Các quy tắc được viết bằng WQL dạng YAML nên dễ dàng bổ sung hoặc tinh chỉnh template riêng cho các nhóm lỗ hổng còn thiếu.

### Hạn chế
- **Độ phủ bộ rule chính thức còn hẹp với tập lỗ hổng cổ điển (Solidity 0.4.x):** Bộ `v3.0.1` chỉ có **20 templates** và tập trung nhiều vào các lỗ hổng DeFi/Solidity hiện đại (như `HIGH-NO-SLIPPAGE-CHECK`, `MEDIUM-UNCHECKED-ARITHMETIC` trong khối `unchecked {}` của Solidity `0.8+`), nên đạt **0% Recall** ở 6 nhóm (`arithmetic`, `denial_of_service`, `front_running`, `short_addresses`, `time_manipulation`, `other`).
- **False Positive tập trung mạnh ở `reentrancy`:** Riêng detector `HIGH-REENTRANCY-PATTERN` tạo ra **21 FP** (Contract-level) và **30 FP** (Line-level), kéo giảm đáng kể Precision chung của công cụ (Micro Precision còn 33.9% ở Contract-level và 25.3% ở Line-level).
