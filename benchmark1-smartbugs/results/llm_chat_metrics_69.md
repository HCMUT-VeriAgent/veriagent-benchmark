# Kết quả đánh giá Baseline LLM Chat Thuần trên SmartBugs Curated (ICSE 69 Blind)

## 1. Thống kê hiệu năng, Token & Chi phí
- **Model LLM (Chat thuần / Zero-shot):** `gpt-6.2-sol` (trên tập blind `dataset_icse69_blind/`)
- **Tổng số contracts:** 69 (Success: 69, Error: 0, Timeout: 0)
- **Tổng thời gian chạy:** 593.70s
- **Thời gian / contract:** Trung bình 8.604s | Trung vị 6.241s | Min 2.149s | Max 52.588s
- **Tổng token tiêu thụ:** 94,656 (Input: 72,463, Cache Read: 0, Output: 22,193)
- **Chi phí ước tính:** $0.3669 (~$0.0053/contract)

## 2. Metrics mức Contract / Category-level (chuẩn ICSE 2020)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| access_control | 18 | 18 | 13 | 0 | 58.1% | 100.0% | 73.5% |
| arithmetic | 14 | 13 | 12 | 1 | 52.0% | 92.9% | 66.7% |
| bad_randomness | 8 | 8 | 5 | 0 | 61.5% | 100.0% | 76.2% |
| denial_of_service | 6 | 6 | 20 | 0 | 23.1% | 100.0% | 37.5% |
| front_running | 4 | 4 | 4 | 0 | 50.0% | 100.0% | 66.7% |
| reentrancy | 7 | 7 | 2 | 0 | 77.8% | 100.0% | 87.5% |
| short_addresses | 1 | 1 | 0 | 0 | 100.0% | 100.0% | 100.0% |
| time_manipulation | 4 | 2 | 2 | 2 | 50.0% | 50.0% | 50.0% |
| unchecked_low_level_calls | 4 | 4 | 8 | 0 | 33.3% | 100.0% | 50.0% |
| other | 3 | 2 | 22 | 1 | 8.3% | 66.7% | 14.8% |
| **OVERALL (Micro)** | 69 | 65 | 88 | 4 | 42.5% | 94.2% | 58.6% |
| **OVERALL (Macro)** | 69 | 65 | 88 | 4 | 51.4% | 91.0% | 62.3% |

## 3. Metrics mức Line-level (khớp chính xác dòng)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| access_control | 21 | 18 | 24 | 3 | 42.9% | 85.7% | 57.1% |
| arithmetic | 22 | 18 | 16 | 4 | 52.9% | 81.8% | 64.3% |
| bad_randomness | 31 | 26 | 8 | 5 | 76.5% | 83.9% | 80.0% |
| denial_of_service | 7 | 7 | 38 | 0 | 15.6% | 100.0% | 26.9% |
| front_running | 7 | 6 | 7 | 1 | 46.2% | 85.7% | 60.0% |
| reentrancy | 8 | 8 | 2 | 0 | 80.0% | 100.0% | 88.9% |
| short_addresses | 1 | 1 | 0 | 0 | 100.0% | 100.0% | 100.0% |
| time_manipulation | 5 | 2 | 2 | 3 | 50.0% | 40.0% | 44.4% |
| unchecked_low_level_calls | 9 | 9 | 14 | 0 | 39.1% | 100.0% | 56.2% |
| other | 3 | 1 | 34 | 2 | 2.9% | 33.3% | 5.3% |
| **OVERALL (Micro)** | 114 | 96 | 145 | 18 | 39.8% | 84.2% | 54.1% |
| **OVERALL (Macro)** | 114 | 96 | 145 | 18 | 50.6% | 81.0% | 58.3% |
