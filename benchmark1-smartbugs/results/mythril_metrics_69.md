# Kết quả đánh giá Mythril trên SmartBugs Curated (ICSE 69)

## 1. Thống kê hiệu năng
- **Tổng số contracts:** 69 (Success: 67, Error: 1, Timeout: 1)
- **Tổng thời gian chạy:** 2875.04s
- **Thời gian / contract:** Trung bình 38.374s | Trung vị 21.272s | Min 3.793s | Max 220.999s

## 2. Metrics mức Contract / Category-level (chuẩn ICSE 2020)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| access_control | 18 | 13 | 8 | 5 | 61.9% | 72.2% | 66.7% |
| arithmetic | 14 | 12 | 10 | 2 | 54.5% | 85.7% | 66.7% |
| bad_randomness | 8 | 2 | 1 | 6 | 66.7% | 25.0% | 36.4% |
| denial_of_service | 6 | 1 | 2 | 5 | 33.3% | 16.7% | 22.2% |
| front_running | 4 | 1 | 16 | 3 | 5.9% | 25.0% | 9.5% |
| reentrancy | 7 | 6 | 3 | 1 | 66.7% | 85.7% | 75.0% |
| short_addresses | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| time_manipulation | 4 | 2 | 4 | 2 | 33.3% | 50.0% | 40.0% |
| unchecked_low_level_calls | 4 | 3 | 5 | 1 | 37.5% | 75.0% | 50.0% |
| other | 3 | 1 | 22 | 2 | 4.3% | 33.3% | 7.7% |
| **OVERALL (Micro)** | 69 | 41 | 71 | 28 | 36.6% | 59.4% | 45.3% |
| **OVERALL (Macro)** | 69 | 41 | 71 | 28 | 36.4% | 46.9% | 37.4% |

## 3. Metrics mức Line-level (khớp chính xác dòng)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| access_control | 21 | 8 | 16 | 13 | 33.3% | 38.1% | 35.6% |
| arithmetic | 22 | 15 | 21 | 7 | 41.7% | 68.2% | 51.7% |
| bad_randomness | 31 | 0 | 4 | 31 | 0.0% | 0.0% | 0.0% |
| denial_of_service | 7 | 1 | 2 | 6 | 33.3% | 14.3% | 20.0% |
| front_running | 7 | 1 | 17 | 6 | 5.6% | 14.3% | 8.0% |
| reentrancy | 8 | 5 | 19 | 3 | 20.8% | 62.5% | 31.2% |
| short_addresses | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| time_manipulation | 5 | 1 | 6 | 4 | 14.3% | 20.0% | 16.7% |
| unchecked_low_level_calls | 9 | 5 | 8 | 4 | 38.5% | 55.6% | 45.5% |
| other | 3 | 0 | 55 | 3 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Micro)** | 114 | 36 | 148 | 78 | 19.6% | 31.6% | 24.2% |
| **OVERALL (Macro)** | 114 | 36 | 148 | 78 | 18.7% | 27.3% | 20.9% |
