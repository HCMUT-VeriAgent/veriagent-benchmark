# Kết quả đánh giá W3GoAudit trên SmartBugs Curated (ICSE 69)

## 1. Thống kê hiệu năng
- **Tổng số contracts:** 69 (Success: 69, Error: 0, Timeout: 0)
- **Tổng thời gian chạy:** 14.90s
- **Thời gian / contract:** Trung bình 0.208s | Trung vị 0.170s | Min 0.130s | Max 0.793s

## 2. Metrics mức Contract / Category-level (chuẩn ICSE 2020)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| access_control | 18 | 6 | 5 | 12 | 54.5% | 33.3% | 41.4% |
| arithmetic | 14 | 0 | 2 | 14 | 0.0% | 0.0% | 0.0% |
| bad_randomness | 8 | 3 | 2 | 5 | 60.0% | 37.5% | 46.2% |
| denial_of_service | 6 | 0 | 0 | 6 | 0.0% | 0.0% | 0.0% |
| front_running | 4 | 0 | 0 | 4 | 0.0% | 0.0% | 0.0% |
| reentrancy | 7 | 6 | 21 | 1 | 22.2% | 85.7% | 35.3% |
| short_addresses | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| time_manipulation | 4 | 0 | 0 | 4 | 0.0% | 0.0% | 0.0% |
| unchecked_low_level_calls | 4 | 4 | 6 | 0 | 40.0% | 100.0% | 57.1% |
| other | 3 | 0 | 1 | 3 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Micro)** | 69 | 19 | 37 | 50 | 33.9% | 27.5% | 30.4% |
| **OVERALL (Macro)** | 69 | 19 | 37 | 50 | 17.7% | 25.7% | 18.0% |

## 3. Metrics mức Line-level (khớp chính xác dòng)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| access_control | 21 | 4 | 7 | 17 | 36.4% | 19.0% | 25.0% |
| arithmetic | 22 | 0 | 3 | 22 | 0.0% | 0.0% | 0.0% |
| bad_randomness | 31 | 2 | 4 | 29 | 33.3% | 6.5% | 10.8% |
| denial_of_service | 7 | 0 | 0 | 7 | 0.0% | 0.0% | 0.0% |
| front_running | 7 | 0 | 0 | 7 | 0.0% | 0.0% | 0.0% |
| reentrancy | 8 | 6 | 30 | 2 | 16.7% | 75.0% | 27.3% |
| short_addresses | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| time_manipulation | 5 | 0 | 0 | 5 | 0.0% | 0.0% | 0.0% |
| unchecked_low_level_calls | 9 | 7 | 11 | 2 | 38.9% | 77.8% | 51.9% |
| other | 3 | 0 | 1 | 3 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Micro)** | 114 | 19 | 56 | 95 | 25.3% | 16.7% | 20.1% |
| **OVERALL (Macro)** | 114 | 19 | 56 | 95 | 12.5% | 17.8% | 11.5% |
