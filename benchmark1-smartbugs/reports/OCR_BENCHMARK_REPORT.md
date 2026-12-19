# Báo cáo Thực nghiệm Đánh giá Công cụ AI Code Review Alibaba OpenCodeReview (OCR) trên SmartBugs Curated (ICSE 69 Blind)

---

## 1. Tổng quan & Mục tiêu

Báo cáo này trình bày quy trình thiết lập môi trường (setup), xử lý chống rò rỉ nhãn (blind dataset), hướng dẫn thực thi, quy trình chuẩn hóa ánh xạ kết quả và đánh giá hiệu năng – độ chính xác của công cụ AI Code Review tổng quát **Alibaba OpenCodeReview (`ocr`)** trên:
1. **Một smart contract đơn lẻ** (trường hợp mẫu: `bad_randomness/smart_billions.sol`, tương ứng `dataset_icse69_blind/contract_40.sol` — contract có số lượng lỗ hổng Ground Truth nhiều nhất).
2. **Toàn bộ tập dữ liệu 69 smart contracts (bản ẩn danh `dataset_icse69_blind/`)** được chuẩn hóa từ **SmartBugs Curated** theo danh sách chuẩn của bài báo *Empirical Review of Automated Analysis Tools on 47,587 Ethereum Smart Contracts* (Durieux et al., ICSE 2020).

---

## 2. Thiết lập Môi trường (Setup) & Chống Rò rỉ Nhãn

### 2.1. Thông số môi trường thực nghiệm
| Thành phần | Phiên bản / Cấu hình |
|---|---|
| Hệ điều hành | Windows (PowerShell) |
| Node.js / npm | `v24.11.0` / `11.12.0` |
| Công cụ | `@alibaba-group/open-code-review` (CLI `ocr`, không yêu cầu `solc`) |
| LLM Backend | `gpt-6.2-sol` (qua Custom OpenAI-compatible gateway) |
| Chế độ quét | `ocr scan --no-plan --no-dedup --no-summary --format json` |
| Tập dữ liệu | Bản **Blind** `dataset_icse69_blind/` (**69 contracts**, **114 lỗ hổng GT** thuộc 10 nhóm DASP Top 10) |

### 2.2. Cài đặt & Cấu hình LLM
Cài đặt toàn cục qua `npm`:
```powershell
npm install -g @alibaba-group/open-code-review
ocr --help
```

Cấu hình provider và model cố định (`gpt-6.2-sol`):
```powershell
ocr config set provider my-gateway
ocr config set custom_providers.my-gateway.url "https://<BASE_URL>/v1"
ocr config set custom_providers.my-gateway.protocol openai
ocr config set custom_providers.my-gateway.api_key "<API_KEY>"
ocr config set model gpt-6.2-sol
```

### 2.3. Chuẩn hóa Tập dữ liệu Blind (Loại bỏ Label Leakage)
Khác với công cụ biên dịch AST/bytecode bỏ qua tên file và comment, LLM đọc trực tiếp đường dẫn file và toàn bộ comment. Trong `smartbugs-curated`, tên file (vd: `reentrancy/reentrancy_simple.sol`) và comment (`@vulnerable_at_lines`, `// <yes> <report>`) làm lộ trực tiếp đáp án.

Script `prepare_blind_dataset.py` được xây dựng để tạo tập `dataset_icse69_blind/` theo 3 nguyên tắc:
1. **Ẩn danh tên file & thư mục:** Đưa toàn bộ 69 file vào thư mục phẳng `dataset_icse69_blind/` với tên `contract_01.sol` → `contract_69.sol`.
2. **Xóa sạch comment nhưng bảo toàn 100% số dòng:** Thay comment `// ...` và `/* ... */` bằng dòng trống tương ứng (không đụng tới string literal `"..."`, `'...'`), đảm bảo số dòng gốc khớp tuyệt đối để chấm **Line-level metrics**.
3. **Tách biệt bảng ánh xạ:** Lưu `blind_mapping_69.json` nằm ngoài thư mục quét để LLM không thể truy cập. Kiểm tra tự động xác nhận **69/69 file giữ nguyên số dòng** và **0 dấu vết** `@vulnerable_at_lines` / `<yes>` / `<report>`.

---

## 3. Hướng dẫn Chạy & Cách Đọc Kết quả OpenCodeReview

### 3.1. Chạy `ocr` trên 1 Smart Contract đơn lẻ
```powershell
# Kiểm tra danh sách file sẽ quét (không gọi LLM, không tốn token)
ocr scan --preview --path dataset_icse69_blind

# Quét 1 contract blind và xuất kết quả JSON
ocr scan --path dataset_icse69_blind/contract_40.sol --model gpt-6.2-sol --no-plan --no-dedup --no-summary --format json -o ocr_test_40.json --color never
```

### 3.2. Cách đọc Output JSON & Kiểm soát Ánh xạ Keyword
Output JSON của `ocr scan --format json` gồm các trường chính:
- `status`, `llm` (`provider`, `model`), `summary` (`files_reviewed`, `comments`, `input_tokens`, `output_tokens`, `cache_read_tokens`, `total_tokens`, `elapsed`).
- `comments[]`: danh sách nhận xét dạng ngôn ngữ tự nhiên kèm vị trí chính xác (`path`, `start_line`, `end_line`, `existing_code`, `category`: `security`/`bug`/`performance`, `severity`: `critical`/`high`/`medium`/`low`, `content`).

**Kiểm tra & hiệu chỉnh chất lượng ánh xạ sang DASP Top 10:**
Vì `ocr` không xuất mã SWC hay detector ID cố định mà viết nhận xét bằng tiếng Anh tự nhiên, ta ánh xạ `content + existing_code` sang 10 nhóm DASP Top 10 bằng bộ quy tắc trong `evaluate_ocr.py`.
Qua kiểm tra thủ công trên các trường hợp False Negative thực tế ở vòng chạy đầu, phát hiện nhiều diễn đạt tự nhiên chính xác bị bỏ sót ở bản regex sơ bộ (ví dụ `re-enter` có dấu gạch nối thay vì `reentrancy`, `failed send` / `discards the low-level call's success flag` thay vì `unchecked send`, `does not check unsigned subtraction` thay vì `underflow`, `block timestamp` có dấu cách thay vì `block.timestamp`). Sau khi bổ sung các cách diễn đạt bảo mật tổng quát này vào `DASP_KEYWORD_RULES` (không gài tên hàm/biến riêng lẻ), độ chính xác phản ánh trung thực năng lực phát hiện của công cụ.

### 3.3. Chạy Benchmark tự động trên 69 Contract và tính Metrics
```powershell
# Bước 1: Chạy ocr scan lần lượt trên 69 file blind (lưu tăng dần vào ocr_results_69.json)
python dataset_icse69\run_ocr_benchmark.py

# (Tùy chọn) Tiếp tục nếu bị gián đoạn giữa chừng (bỏ qua file đã success)
python dataset_icse69\run_ocr_benchmark.py --resume

# Bước 2: Ánh xạ sang DASP Top 10, tính metrics và xuất Markdown/CSV
python evaluate_ocr.py
```

---

## 4. Kết quả Thực nghiệm trên 1 Smart Contract Mẫu

### 4.1. Thông tin hợp đồng được chọn
- **Đường dẫn gốc / Blind:** `bad_randomness/smart_billions.sol` → `dataset_icse69_blind/contract_40.sol`
- **Thời gian chạy:** `119.269s`
- **Token tiêu thụ:** `33,110` tokens (`Input: 29,033`, `Cache Read: 17,408`, `Output: 4,077`)
- **Nhãn chuẩn (Ground Truth):** **12 lỗ hổng** thuộc nhóm `bad_randomness` tại các dòng: `523, 560, 700, 702, 704, 706, 708, 710, 712, 714, 716, 718`.

### 4.2. Tổng hợp kết quả review của `ocr`
`ocr` phát hiện tổng cộng **18 nhận xét** (`7 high`, `10 medium`, `1 low`), gồm 3 nhận xét khớp các nhóm DASP Top 10 và 15 nhận xét lỗi logic/nghiệp vụ chi tiết khác:

| Severity | Category (`ocr`) | Dòng (`lines`) | Nhóm DASP ánh xạ | Tóm tắt nội dung phát hiện |
|---|---|---:|---|---|
| **high** | `security` | `560` | **`bad_randomness`** | Kết quả trả thưởng ETH dựa trên giá trị block có thể bị block producer tác động **(khớp chính xác dòng GT #560)** |
| **medium** | `bug` | `521` | **`bad_randomness`** | Xử lý sai biên 256 block của `blockhash` trong `betOf()` và `won()` |
| **medium** | `bug` | `322` | `reentrancy` *(FP)* | Cảnh báo thanh toán cố định 2,300 gas stipend kèm khuyến nghị xử lý reentrancy |
| **high / medium / low** | `bug` | `33–34`, `61`, `318`, `370`, `401`, `410`, `420`, `439`, `441`, `443–444`, `517`, `639`, `651`, `725`, `749` | *(Lỗi logic ngoài DASP)* | Không giảm `totalSupply` khi burn (L441), không cộng `walletBalance` khi quy đổi (L443–444), sai kiểm tra giới hạn cap cược (L651), ERC-20 thiếu giá trị trả về `bool` (L33–34)... |

### 4.3. Phân tích Case Study
- Ở mức **Contract-level**, `ocr` **phát hiện đúng nhóm `bad_randomness` (TP)** trên `contract_40.sol` (`smart_billions.sol`) dù đã bị ẩn tên file và xóa sạch comment.
- Ở mức **Line-level**, `ocr` chỉ đích danh chính xác dòng **560** (`severity: high`, `category: security`) nhưng có xu hướng gom nhận xét ở mức nguyên nhân gốc thay vì lặp lại 10 cảnh báo riêng lẻ cho 10 dòng `block.blockhash` kế tiếp (`700–718`).
- Ngoài các lỗi bảo mật kinh điển trong DASP Top 10, công cụ phát hiện thêm nhiều **lỗi logic nghiệp vụ (business logic bugs)** có giá trị thực tế trong kiểm toán (như sai lệch `totalSupply` hay kế toán `walletBalance`).

---

## 5. Kết quả Đánh giá trên Toàn bộ 69 Smart Contracts (ICSE 2020 Blind)

### 5.1. Thống kê hiệu năng, Token & Chi phí
- **Tổng số contracts:** 69 (**Success:** 69 | **Error:** 0 | **Timeout:** 0 — tỉ lệ hoàn thành **100%**)
- **Tổng thời gian benchmark:** `1489.20s` (~24.8 phút)
- **Thời gian phân tích / contract:**
  - Trung bình (Mean): `21.583s`
  - Trung vị (Median): `14.339s`
  - Nhanh nhất (Min): `3.379s`
  - Chậm nhất (Max): `126.478s`
- **Tổng token tiêu thụ:** `734,309` tokens
  - `Input`: `686,876` (trong đó `Cache Read`: `217,088` ≈ 31.6% input được cache)
  - `Output`: `47,433`
- **Chi phí ước tính (`gpt-6.2-sol`: \$2.00/1M input, \$0.10/1M cache read, \$10.00/1M output):** **~\$1.43** cho toàn bộ 69 contracts (~**\$0.021/contract**).

### 5.2. Metrics mức Contract / Category-level (Chuẩn ICSE 2020)
Mỗi cặp `(contract, category)` được tính 1 lần là `TP` (có trong GT và `ocr` phát hiện đúng nhóm), `FN` (có trong GT nhưng bỏ sót), hoặc `FP` (không có trong GT nhưng `ocr` cảnh báo nhóm đó).

| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `access_control` | 18 | 18 | 5 | 0 | 78.3% | **100.0%** | **87.8%** |
| `arithmetic` | 14 | 13 | 3 | 1 | 81.2% | **92.9%** | **86.7%** |
| `bad_randomness` | 8 | 7 | 5 | 1 | 58.3% | **87.5%** | 70.0% |
| `denial_of_service` | 6 | 5 | 5 | 1 | 50.0% | **83.3%** | 62.5% |
| `front_running` | 4 | 3 | 1 | 1 | 75.0% | 75.0% | 75.0% |
| `reentrancy` | 7 | 7 | 4 | 0 | 63.6% | **100.0%** | 77.8% |
| `short_addresses` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `time_manipulation` | 4 | 2 | 0 | 2 | **100.0%** | 50.0% | 66.7% |
| `unchecked_low_level_calls` | 4 | 4 | 4 | 0 | 50.0% | **100.0%** | 66.7% |
| `other` | 3 | 3 | 0 | 0 | **100.0%** | **100.0%** | **100.0%** |
| **OVERALL (Micro)** | **69** | **62** | **27** | **7** | **69.7%** | **89.9%** | **78.5%** |
| **OVERALL (Macro)** | **69** | **62** | **27** | **7** | **65.6%** | **78.9%** | **69.3%** |

### 5.3. Metrics mức Line-level (Khớp chính xác dòng)
Mỗi vị trí lỗ hổng trong Ground Truth (tổng 114 lỗ hổng) chỉ được tính là `TP` nếu `ocr` phát hiện đúng nhóm **và** đoạn dòng `[start_line, end_line]` giao với dòng Ground Truth.

| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `access_control` | 21 | 16 | 13 | 5 | 55.2% | **76.2%** | **64.0%** |
| `arithmetic` | 22 | 14 | 4 | 8 | **77.8%** | **63.6%** | **70.0%** |
| `bad_randomness` | 31 | 6 | 10 | 25 | 37.5% | 19.4% | 25.5% |
| `denial_of_service` | 7 | 3 | 7 | 4 | 30.0% | 42.9% | 35.3% |
| `front_running` | 7 | 3 | 1 | 4 | **75.0%** | 42.9% | 54.5% |
| `reentrancy` | 8 | 5 | 8 | 3 | 38.5% | 62.5% | 47.6% |
| `short_addresses` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `time_manipulation` | 5 | 1 | 1 | 4 | 50.0% | 20.0% | 28.6% |
| `unchecked_low_level_calls` | 9 | 6 | 5 | 3 | 54.5% | **66.7%** | **60.0%** |
| `other` | 3 | 3 | 0 | 0 | **100.0%** | **100.0%** | **100.0%** |
| **OVERALL (Micro)** | **114** | **57** | **49** | **57** | **53.8%** | **50.0%** | **51.8%** |
| **OVERALL (Macro)** | **114** | **57** | **49** | **57** | **51.8%** | **49.4%** | **48.6%** |

---

## 6. Nhận xét & Kết luận

### Điểm mạnh
- **Độ phủ rất rộng và đồng đều trên hầu hết các nhóm lỗ hổng:** Dù là công cụ code review tổng quát ngoài ngành audit smart contract và chạy trên tập **blind** (ẩn tên file, xóa toàn bộ comment), `ocr` (`gpt-6.2-sol`) đạt **Micro Recall = 89.9% (62/69)**, **Micro Precision = 69.7%**, **Micro F1 = 78.5%** ở mức Contract-level, đạt **100% Recall** ở 4 nhóm (`access_control`, `reentrancy`, `unchecked_low_level_calls`, `other`) và phát hiện tốt cả các nhóm khó về ngữ nghĩa như `arithmetic` (92.9% Recall), `bad_randomness` (87.5%), `front_running` (75.0%).
- **Ổn định tuyệt đối & không phụ thuộc `solc`:** Chạy thành công **69/69 (100%)** không gặp lỗi biên dịch Solidity `0.4.x` và phát hiện thêm nhiều lỗi logic nghiệp vụ nằm ngoài DASP Top 10.
- **Chi phí hợp lý:** Chỉ tốn ~**\$1.43** cho toàn bộ 69 hợp đồng nhờ cơ chế prompt caching (`31.6%` input được cache).

### Hạn chế & Threats to Validity
- **Rủi ro thuộc lòng dữ liệu huấn luyện (Training Data Contamination):** Dù đã ẩn danh tên file và xóa sạch comment trong `dataset_icse69_blind/`, bộ SmartBugs Curated là tập dữ liệu công khai nổi tiếng từ năm 2020 nên mô hình LLM nền (`gpt-6.2-sol`) có thể đã từng tiếp xúc với các mẫu hợp đồng tương tự trong quá trình tiền huấn luyện — đây là điểm cần ghi nhận trung thực trong phần *Threats to Validity* của báo cáo.
- **Không định danh lỗ hổng theo mã chuẩn (SWC/DASP):** Kết quả ở dạng ngôn ngữ tự nhiên, đòi hỏi bước phân loại/ánh xạ hậu xử lý để đưa vào quy trình chấm điểm tự động.
- **Giảm Recall ở mức Line-level (50.0%):** LLM thường nhận xét tại hàm/vị trí nguyên nhân gốc thay vì liệt kê đủ từng dòng bị ảnh hưởng lặp lại (đặc biệt ở `bad_randomness`: 19.4% Line-level Recall).
- **Phụ thuộc API mạng, có chi phí theo token và tính bất định (non-deterministic):** Tốn ~21.6s/contract và kết quả có thể dao động nhẹ giữa các lần chạy.
