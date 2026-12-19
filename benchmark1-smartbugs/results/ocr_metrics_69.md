# Kết quả đánh giá Alibaba OpenCodeReview (OCR) trên SmartBugs Curated (ICSE 69 Blind)

## 1. Thống kê hiệu năng & Token
- **Model LLM:** `gpt-6.2-sol` (chạy trên tập blind `dataset_icse69_blind/`)
- **Tổng số contracts:** 69 (Success: 69, Error: 0, Timeout: 0)
- **Tổng thời gian chạy:** 1489.20s
- **Thời gian / contract:** Trung bình 21.583s | Trung vị 14.339s | Min 3.379s | Max 126.478s
- **Tổng token tiêu thụ:** 734,309 (Input: 686,876, Cache Read: 217,088, Output: 47,433)

## 2. Metrics mức Contract / Category-level (chuẩn ICSE 2020)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| access_control | 18 | 18 | 5 | 0 | 78.3% | 100.0% | 87.8% |
| arithmetic | 14 | 13 | 3 | 1 | 81.2% | 92.9% | 86.7% |
| bad_randomness | 8 | 7 | 5 | 1 | 58.3% | 87.5% | 70.0% |
| denial_of_service | 6 | 5 | 5 | 1 | 50.0% | 83.3% | 62.5% |
| front_running | 4 | 3 | 1 | 1 | 75.0% | 75.0% | 75.0% |
| reentrancy | 7 | 7 | 4 | 0 | 63.6% | 100.0% | 77.8% |
| short_addresses | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| time_manipulation | 4 | 2 | 0 | 2 | 100.0% | 50.0% | 66.7% |
| unchecked_low_level_calls | 4 | 4 | 4 | 0 | 50.0% | 100.0% | 66.7% |
| other | 3 | 3 | 0 | 0 | 100.0% | 100.0% | 100.0% |
| **OVERALL (Micro)** | 69 | 62 | 27 | 7 | 69.7% | 89.9% | 78.5% |
| **OVERALL (Macro)** | 69 | 62 | 27 | 7 | 65.6% | 78.9% | 69.3% |

## 3. Metrics mức Line-level (khớp chính xác dòng)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| access_control | 21 | 16 | 13 | 5 | 55.2% | 76.2% | 64.0% |
| arithmetic | 22 | 14 | 4 | 8 | 77.8% | 63.6% | 70.0% |
| bad_randomness | 31 | 6 | 10 | 25 | 37.5% | 19.4% | 25.5% |
| denial_of_service | 7 | 3 | 7 | 4 | 30.0% | 42.9% | 35.3% |
| front_running | 7 | 3 | 1 | 4 | 75.0% | 42.9% | 54.5% |
| reentrancy | 8 | 5 | 8 | 3 | 38.5% | 62.5% | 47.6% |
| short_addresses | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| time_manipulation | 5 | 1 | 1 | 4 | 50.0% | 20.0% | 28.6% |
| unchecked_low_level_calls | 9 | 6 | 5 | 3 | 54.5% | 66.7% | 60.0% |
| other | 3 | 3 | 0 | 0 | 100.0% | 100.0% | 100.0% |
| **OVERALL (Micro)** | 114 | 57 | 49 | 57 | 53.8% | 50.0% | 51.8% |
| **OVERALL (Macro)** | 114 | 57 | 49 | 57 | 51.8% | 49.4% | 48.6% |
