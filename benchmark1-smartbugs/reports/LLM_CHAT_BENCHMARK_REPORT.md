# Báo cáo Thực nghiệm Đánh giá Baseline LLM Chat Thuần trên SmartBugs Curated (ICSE 69 Blind)

---

## 1. Tổng quan & Mục tiêu

Báo cáo này trình bày quy trình thiết lập (setup), thiết kế prompt chuẩn hóa, hướng dẫn thực thi và đánh giá hiệu năng – độ chính xác – chi phí của **Baseline LLM Chat Thuần (Zero-shot, Single-turn LLM)** trên:
1. **Một smart contract đơn lẻ** (trường hợp mẫu: `bad_randomness/smart_billions.sol`, tương ứng `dataset_icse69_blind/contract_40.sol` — contract có số lượng lỗ hổng Ground Truth nhiều nhất).
2. **Toàn bộ tập dữ liệu 69 smart contracts (bản ẩn danh `dataset_icse69_blind/`)** được chuẩn hóa từ **SmartBugs Curated** theo danh sách chuẩn của bài báo *Empirical Review of Automated Analysis Tools on 47,587 Ethereum Smart Contracts* (Durieux et al., ICSE 2020).

---

## 2. Thiết lập Môi trường (Setup) & Thiết kế Prompt

### 2.1. Thông số môi trường thực nghiệm
| Thành phần | Phiên bản / Cấu hình |
|---|---|
| Hệ điều hành | Windows (PowerShell) |
| Python | `3.13.1` (sử dụng thư viện chuẩn `urllib.request`, không cần SDK ngoài) |
| Model LLM | `gpt-6.2-sol` (gọi trực tiếp OpenAI-compatible `/chat/completions`) |
| Chế độ gọi | **Zero-shot, Single-turn** (1 lượt hỏi – 1 lượt đáp, `temperature = 0`, `response_format = json_object`) |
| Bảng giá tham chiếu | Input: `\$2.00 / 1M` \| Cache Read: `\$0.10 / 1M` \| Output: `\$10.00 / 1M` |
| Tập dữ liệu | Bản **Blind** `dataset_icse69_blind/` (**69 contracts**, **114 lỗ hổng GT** thuộc 10 nhóm DASP Top 10) |

### 2.2. Thiết kế Prompt cho Baseline LLM Chat Thuần
Để đại diện trung thực cho kịch bản người dùng dán mã nguồn vào chat LLM (không tool-calling, không agent loop, không RAG, không few-shot, không checklist mẹo chuyên sâu) nhưng vẫn chấm điểm tự động khách quan được cả **Contract-level** và **Line-level**:
- **System Prompt:** Giao vai trò tối giản (*"You are a smart contract security auditor..."*), yêu cầu trả về duy nhất JSON `{"findings": [...]}` với 4 trường: `category` (chọn 1 trong 10 nhóm DASP Top 10), `severity` (`high`/`medium`/`low`), `lines` (mảng số dòng 1-based), và `description`; bỏ qua cảnh báo style/naming/phiên bản compiler.
- **User Prompt:** Gửi đúng 1 câu yêu cầu audit kèm mã nguồn từ file **blind** (`dataset_icse69_blind/contract_XX.sol`) đã được đánh số dòng (`1: ...`, `2: ...`).
- **Chống rò rỉ nhãn (Blind Dataset):** Sử dụng tập `dataset_icse69_blind/` do `prepare_blind_dataset.py` tạo (ẩn tên file/thư mục thành `contract_01.sol` → `contract_69.sol`, xóa toàn bộ comment gồm `@vulnerable_at_lines` và `<yes> <report>`, giữ nguyên 100% số dòng gốc).

### 2.3. Vấn đề kỹ thuật gặp phải & Cách khắc phục
- **Lỗi `HTTP 403: error code: 1010`:** Cloudflare phía API gateway chặn header `User-Agent: Python-urllib/3.13` mặc định của Python.
- *Khắc phục:* Bổ sung header `"User-Agent": "OpenAI/Python"` trong `dataset_icse69/run_llm_chat_benchmark.py` → chạy thành công **69/69 contracts (0 lỗi, 0 timeout)**.

---

## 3. Hướng dẫn Chạy & Cách Đọc Kết quả

### 3.1. Thiết lập biến môi trường & Chạy benchmark (PowerShell)
```powershell
cd "C:\HCMUT\4. Senior\Specialized Project\dataset\smartbugs\smartbugs-curated"

# Đặt biến môi trường API
$env:OPENAI_API_KEY = "sk-YOUR_API_KEY"
$env:OPENAI_BASE_URL = "https://<BASE_URL>/v1"
$env:OPENAI_MODEL = "gpt-6.2-sol"

# (Tùy chọn) Test nhanh 1 contract đầu tiên
python dataset_icse69\run_llm_chat_benchmark.py --limit 1

# Chạy toàn bộ 69 blind contracts (dùng --resume để bỏ qua các file đã success)
python dataset_icse69\run_llm_chat_benchmark.py --resume

# Tính metrics (TP, FP, FN, Precision, Recall, F1, Chi phí USD) và xuất Markdown/CSV
python evaluate_llm_chat.py
```

### 3.2. Cấu trúc Output JSON (`llm_chat_results_69.json`)
File kết quả lưu tổng hợp `stats`, `total_duration_sec`, `token_usage` (`input_tokens`, `output_tokens`, `cache_read_tokens`, `total_tokens`), `estimated_cost_usd`, và danh sách 69 contract với `ground_truth` và `findings` (`check` là 1 trong 10 nhóm DASP, `impact`, `lines`, `description`). Do LLM trả về trực tiếp nhãn DASP theo schema JSON, `evaluate_llm_chat.py` không cần bước ánh xạ keyword hậu xử lý.

---

## 4. Kết quả Thực nghiệm trên 1 Smart Contract Mẫu

### 4.1. Thông tin hợp đồng được chọn
- **Đường dẫn gốc / Blind:** `bad_randomness/smart_billions.sol` → `dataset_icse69_blind/contract_40.sol`
- **Thời gian chạy:** `30.206s`
- **Token tiêu thụ:** `8,175` tokens (`Input: 6,791`, `Output: 1,384`, `Cache Read: 0`) → chi phí **~\$0.0274**
- **Nhãn chuẩn (Ground Truth):** **12 lỗ hổng** thuộc nhóm `bad_randomness` tại các dòng: `523, 560, 700, 702, 704, 706, 708, 710, 712, 714, 716, 718`.

### 4.2. Chi tiết các cảnh báo LLM Chat Thuần phát hiện
LLM trả về tổng cộng **10 findings** (`6 high`, `3 medium`, `1 low`):

| Severity | Category (`check`) | Dòng (`lines`) | Tóm tắt nội dung phát hiện |
|---|---|---:|---|
| **high** | **`bad_randomness`** | `483, 560, 561, 635, 659, 700, 702, 704, 706, 708, 710, 712, 714, 716, 718` | So sánh dự đoán công khai với 24 bit `blockhash` tương lai có thể bị block producer thao túng **(khớp 11/12 dòng GT: `560` và `700–718`)** |
| **high** | `bad_randomness` | `558, 565, 570, 682, 724, 725, 728, 729` | Khe lưu trữ khởi tạo bằng `1` trùng tag epoch với bản ghi hợp lệ |
| **high** | `bad_randomness` | `745, 747, 749, 750, 752, 753, 754` | Lệch căn chỉnh khối 10-block khi đồng bộ hash lưu trữ |
| **high** | `arithmetic` *(FP)* | `364, 439, 442, 443` | Kế toán `walletBalance` khi rút vốn đầu tư |
| **high** | `arithmetic` *(FP)* | `421, 422, 424, 425, 439, 442, 443` | Token thưởng cho owner/animator được quy đổi như vốn gốc |
| **medium** | `denial_of_service` *(FP)* | `372, 382, 586` | Thanh toán bằng `transfer` có thể revert với ví hợp đồng cần >2,300 gas |
| **high / med / low** | `other` *(4 FP)* | `54–88`, `318–586`, `441–468`, `636–659` | Không giới hạn thưởng theo quỹ khả dụng, không giảm `totalSupply` khi burn, sai kiểm tra cap cược, thiếu kiểm tra địa chỉ 0 |

### 4.3. Phân tích Case Study
- LLM chat thuần phát hiện rất đầy đủ lỗi `bad_randomness` trên `smart_billions.sol`, khớp chính xác **11/12 dòng Ground Truth** (`560` và toàn bộ cụm `700–718`, chỉ thiếu dòng `523`).
- Tuy nhiên, mô hình đồng thời sinh ra **7 cảnh báo ngoài Ground Truth** (`arithmetic`, `denial_of_service`, `other`) và gộp rất nhiều dòng vào 1 finding (15 dòng trong 1 finding `bad_randomness`), thể hiện rõ xu hướng **báo rộng (over-reporting)** đặc trưng của LLM chat thuần không có bước lọc/xác minh.

---

## 5. Kết quả Đánh giá trên Toàn bộ 69 Smart Contracts (ICSE 2020 Blind)

### 5.1. Thống kê hiệu năng, Token & Chi phí
- **Tổng số contracts:** 69 (**Success:** 69 | **Error:** 0 | **Timeout:** 0 — tỉ lệ hoàn thành **100%**)
- **Tổng thời gian benchmark:** `593.70s` (~9.9 phút)
- **Thời gian phân tích / contract:**
  - Trung bình (Mean): `8.604s`
  - Trung vị (Median): `6.241s`
  - Nhanh nhất (Min): `2.149s`
  - Chậm nhất (Max): `52.588s`
- **Tổng token tiêu thụ:** `94,656` tokens (`Input: 72,463`, `Cache Read: 0`, `Output: 22,193`)
- **Chi phí ước tính:** **`\$0.3669`** cho toàn bộ 69 contracts (~**`\$0.0053 / contract`**).

### 5.2. Metrics mức Contract / Category-level (Chuẩn ICSE 2020)
Mỗi cặp `(contract, category)` được tính 1 lần là `TP`, `FN`, hoặc `FP`.

| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `access_control` | 18 | 18 | 13 | 0 | 58.1% | **100.0%** | 73.5% |
| `arithmetic` | 14 | 13 | 12 | 1 | 52.0% | **92.9%** | 66.7% |
| `bad_randomness` | 8 | 8 | 5 | 0 | 61.5% | **100.0%** | 76.2% |
| `denial_of_service` | 6 | 6 | 20 | 0 | 23.1% | **100.0%** | 37.5% |
| `front_running` | 4 | 4 | 4 | 0 | 50.0% | **100.0%** | 66.7% |
| `reentrancy` | 7 | 7 | 2 | 0 | **77.8%** | **100.0%** | **87.5%** |
| `short_addresses` | 1 | 1 | 0 | 0 | **100.0%** | **100.0%** | **100.0%** |
| `time_manipulation` | 4 | 2 | 2 | 2 | 50.0% | 50.0% | 50.0% |
| `unchecked_low_level_calls` | 4 | 4 | 8 | 0 | 33.3% | **100.0%** | 50.0% |
| `other` | 3 | 2 | 22 | 1 | 8.3% | 66.7% | 14.8% |
| **OVERALL (Micro)** | **69** | **65** | **88** | **4** | **42.5%** | **94.2%** | **58.6%** |
| **OVERALL (Macro)** | **69** | **65** | **88** | **4** | **51.4%** | **91.0%** | **62.3%** |

### 5.3. Metrics mức Line-level (Khớp chính xác dòng)
Mỗi vị trí lỗ hổng trong Ground Truth (tổng 114 lỗ hổng) chỉ được tính là `TP` nếu LLM báo đúng `category` **và** mảng `lines` giao với dòng Ground Truth.

| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `access_control` | 21 | 18 | 24 | 3 | 42.9% | **85.7%** | 57.1% |
| `arithmetic` | 22 | 18 | 16 | 4 | 52.9% | **81.8%** | 64.3% |
| `bad_randomness` | 31 | 26 | 8 | 5 | **76.5%** | **83.9%** | **80.0%** |
| `denial_of_service` | 7 | 7 | 38 | 0 | 15.6% | **100.0%** | 26.9% |
| `front_running` | 7 | 6 | 7 | 1 | 46.2% | **85.7%** | 60.0% |
| `reentrancy` | 8 | 8 | 2 | 0 | **80.0%** | **100.0%** | **88.9%** |
| `short_addresses` | 1 | 1 | 0 | 0 | **100.0%** | **100.0%** | **100.0%** |
| `time_manipulation` | 5 | 2 | 2 | 3 | 50.0% | 40.0% | 44.4% |
| `unchecked_low_level_calls` | 9 | 9 | 14 | 0 | 39.1% | **100.0%** | 56.2% |
| `other` | 3 | 1 | 34 | 2 | 2.9% | 33.3% | 5.3% |
| **OVERALL (Micro)** | **114** | **96** | **145** | **18** | **39.8%** | **84.2%** | **54.1%** |
| **OVERALL (Macro)** | **114** | **96** | **145** | **18** | **50.6%** | **81.0%** | **58.3%** |

---

## 6. Nhận xét & Kết luận

### Điểm mạnh
- **Recall rất cao và phủ gần như toàn bộ 10 nhóm DASP Top 10:** Đạt **94.2% Micro Recall (65/69)** ở mức Contract-level và **84.2% Micro Recall (96/114)** ở mức Line-level, đạt **100% Recall** trên 7/10 nhóm ở mức Contract-level (kể cả các nhóm khó như `short_addresses`, `front_running`, `bad_randomness`).
- **Tốc độ nhanh và chi phí rất thấp:** Hoàn thành 69/69 hợp đồng trong **9.9 phút** (trung bình **8.60s/contract**) với tổng chi phí chỉ **~\$0.37** (~**\$0.0053/contract**), không gặp lỗi biên dịch `solc`.

### Hạn chế & Threats to Validity
- **Tỉ lệ False Positive rất cao (Over-reporting / Alert Fatigue):** Sinh tới **88 FP** ở mức Contract-level (Micro Precision chỉ **42.5%**) và **145 FP** ở mức Line-level (Micro Precision chỉ **39.8%**), tập trung nặng ở nhóm `other` (22 FP contract / 34 FP line), `denial_of_service` (20 FP contract / 38 FP line), `access_control` (13 FP / 24 FP), và `arithmetic` (12 FP / 16 FP). Điều này cho thấy **LLM chat thuần thiếu cơ chế lọc nhiễu và xác minh khai thác thực tế**, dễ gây quá tải cảnh báo cho kiểm toán viên.
- **Rủi ro thuộc lòng dữ liệu huấn luyện (Training Data Contamination):** Dù đã ẩn danh tên file và xóa sạch comment bằng `dataset_icse69_blind/`, SmartBugs Curated là bộ dữ liệu công khai phổ biến từ năm 2020 nên mô hình nền (`gpt-6.2-sol`) có thể đã từng tiếp xúc với các mẫu hợp đồng tương tự khi tiền huấn luyện. Cần đánh giá thêm trên các tập dữ liệu mới/phức tạp hơn (như Damn Vulnerable DeFi và các báo cáo audit gần đây) để kiểm chứng khả năng tổng quát hóa thực tế.
- **Thiếu bằng chứng thực thi (No Exploit Proof):** Khác với kiểm thử động hoặc thực thi biểu tượng, LLM chat thuần chỉ đưa ra suy luận văn bản mà không chứng minh được lỗ hổng có thể khai thác trên EVM.
