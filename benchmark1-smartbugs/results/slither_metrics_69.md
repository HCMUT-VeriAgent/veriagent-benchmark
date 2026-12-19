# Kết quả đánh giá Slither trên SmartBugs Curated (ICSE 69)

## 1. Thống kê hiệu năng
- **Tổng số contracts:** 69 (Success: 69, Error: 0, Timeout: 0)
- **Tổng thời gian chạy:** 124.19s
- **Thời gian / contract:** Trung bình 1.502s | Trung vị 1.343s | Min 1.195s | Max 4.149s

## 2. Metrics mức Contract / Category-level (chuẩn ICSE 2020)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| access_control | 18 | 7 | 8 | 11 | 46.7% | 38.9% | 42.4% |
| arithmetic | 14 | 0 | 3 | 14 | 0.0% | 0.0% | 0.0% |
| bad_randomness | 8 | 3 | 5 | 5 | 37.5% | 37.5% | 37.5% |
| denial_of_service | 6 | 4 | 10 | 2 | 28.6% | 66.7% | 40.0% |
| front_running | 4 | 0 | 0 | 4 | 0.0% | 0.0% | 0.0% |
| reentrancy | 7 | 7 | 2 | 0 | 77.8% | 100.0% | 87.5% |
| short_addresses | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| time_manipulation | 4 | 4 | 10 | 0 | 28.6% | 100.0% | 44.4% |
| unchecked_low_level_calls | 4 | 4 | 5 | 0 | 44.4% | 100.0% | 61.5% |
| other | 3 | 3 | 6 | 0 | 33.3% | 100.0% | 50.0% |
| **OVERALL (Micro)** | 69 | 32 | 49 | 37 | 39.5% | 46.4% | 42.7% |
| **OVERALL (Macro)** | 69 | 32 | 49 | 37 | 29.7% | 54.3% | 36.3% |

## 3. Metrics mức Line-level (khớp chính xác dòng)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| access_control | 21 | 7 | 9 | 14 | 43.8% | 33.3% | 37.8% |
| arithmetic | 22 | 0 | 9 | 22 | 0.0% | 0.0% | 0.0% |
| bad_randomness | 31 | 8 | 5 | 23 | 61.5% | 25.8% | 36.4% |
| denial_of_service | 7 | 5 | 17 | 2 | 22.7% | 71.4% | 34.5% |
| front_running | 7 | 0 | 0 | 7 | 0.0% | 0.0% | 0.0% |
| reentrancy | 8 | 8 | 19 | 0 | 29.6% | 100.0% | 45.7% |
| short_addresses | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| time_manipulation | 5 | 4 | 22 | 1 | 15.4% | 80.0% | 25.8% |
| unchecked_low_level_calls | 9 | 9 | 18 | 0 | 33.3% | 100.0% | 50.0% |
| other | 3 | 3 | 10 | 0 | 23.1% | 100.0% | 37.5% |
| **OVERALL (Micro)** | 114 | 44 | 109 | 70 | 28.8% | 38.6% | 33.0% |
| **OVERALL (Macro)** | 114 | 44 | 109 | 70 | 22.9% | 51.1% | 26.8% |
