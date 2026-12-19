# Kết quả Đánh giá LLM Chat Thuần (gpt-6.2-sol) trên Benchmark 2 — Damn Vulnerable DeFi (18 Challenges)

## 1. Thống kê Hiệu năng & Chi phí
- **Công cụ:** LLM Chat Thuần (gpt-6.2-sol)
- **Tổng số challenges:** 18 (Success: 18, Error: 0, Timeout: 0)
- **Tổng thời gian chạy:** 347.42s
- **Thời gian / challenge:** Trung bình 19.301s | Trung vị 15.770s | Min 3.928s | Max 59.546s
- **Tổng token tiêu thụ:** 61,768 (Input: 46,228, Cache Read: 0, Output: 15,540)
- **Chi phí ước tính:** \$0.2479 (~\$0.0138/challenge)

## 2. Hệ Chính — DeFi / OWASP SC Top 10 (Challenge-level, 18 Challenges)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `reentrancy` | 2 | 1 | 4 | 1 | 20.0% | 50.0% | 28.6% |
| `access_control` | 4 | 3 | 8 | 1 | 27.3% | 75.0% | 40.0% |
| `oracle_manipulation` | 5 | 4 | 1 | 1 | 80.0% | 80.0% | 80.0% |
| `accounting_logic` | 4 | 4 | 8 | 0 | 33.3% | 100.0% | 50.0% |
| `upgradeability_storage` | 1 | 1 | 0 | 0 | 100.0% | 100.0% | 100.0% |
| `denial_of_service` | 1 | 1 | 7 | 0 | 12.5% | 100.0% | 22.2% |
| `front_running` | 0 | 0 | 7 | 0 | 0.0% | 0.0% | 0.0% |
| `bad_randomness` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `calldata_validation` | 1 | 1 | 4 | 0 | 20.0% | 100.0% | 33.3% |
| `unchecked_calls` | 0 | 0 | 7 | 0 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Micro)** | 18 | 15 | 46 | 3 | 24.6% | 83.3% | 38.0% |
| **OVERALL (Macro)** | 18 | 15 | 46 | 3 | 41.9% | 86.4% | 50.6% |

## 3. Hệ Chính — DeFi / OWASP SC Top 10 (File-level, 49 Files)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `reentrancy` | 2 | 1 | 4 | 1 | 20.0% | 50.0% | 28.6% |
| `access_control` | 6 | 4 | 13 | 2 | 23.5% | 66.7% | 34.8% |
| `oracle_manipulation` | 6 | 4 | 1 | 2 | 80.0% | 66.7% | 72.7% |
| `accounting_logic` | 4 | 4 | 12 | 0 | 25.0% | 100.0% | 40.0% |
| `upgradeability_storage` | 2 | 1 | 0 | 1 | 100.0% | 50.0% | 66.7% |
| `denial_of_service` | 1 | 1 | 10 | 0 | 9.1% | 100.0% | 16.7% |
| `front_running` | 0 | 0 | 7 | 0 | 0.0% | 0.0% | 0.0% |
| `bad_randomness` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `calldata_validation` | 1 | 1 | 5 | 0 | 16.7% | 100.0% | 28.6% |
| `unchecked_calls` | 0 | 0 | 8 | 0 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Micro)** | 22 | 16 | 60 | 6 | 21.1% | 72.7% | 32.7% |
| **OVERALL (Macro)** | 22 | 16 | 60 | 6 | 39.2% | 76.2% | 41.1% |

## 4. Hệ Chính — DeFi / OWASP SC Top 10 (Function-level, 22 GT Vulns)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `reentrancy` | 2 | 1 | 4 | 1 | 20.0% | 50.0% | 28.6% |
| `access_control` | 6 | 4 | 16 | 2 | 20.0% | 66.7% | 30.8% |
| `oracle_manipulation` | 6 | 4 | 1 | 2 | 80.0% | 66.7% | 72.7% |
| `accounting_logic` | 4 | 4 | 17 | 0 | 19.0% | 100.0% | 32.0% |
| `upgradeability_storage` | 2 | 1 | 0 | 1 | 100.0% | 50.0% | 66.7% |
| `denial_of_service` | 1 | 1 | 12 | 0 | 7.7% | 100.0% | 14.3% |
| `front_running` | 0 | 0 | 7 | 0 | 0.0% | 0.0% | 0.0% |
| `bad_randomness` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `calldata_validation` | 1 | 1 | 6 | 0 | 14.3% | 100.0% | 25.0% |
| `unchecked_calls` | 0 | 0 | 9 | 0 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Micro)** | 22 | 16 | 72 | 6 | 18.2% | 72.7% | 29.1% |
| **OVERALL (Macro)** | 22 | 16 | 72 | 6 | 37.3% | 76.2% | 38.6% |

## 5. Hệ Phụ Đối sánh Benchmark 1 — DASP Top 10 (Challenge-level)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `access_control` | 7 | 7 | 5 | 0 | 58.3% | 100.0% | 73.7% |
| `arithmetic` | 1 | 1 | 7 | 0 | 12.5% | 100.0% | 22.2% |
| `bad_randomness` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `denial_of_service` | 1 | 1 | 7 | 0 | 12.5% | 100.0% | 22.2% |
| `front_running` | 0 | 0 | 7 | 0 | 0.0% | 0.0% | 0.0% |
| `reentrancy` | 2 | 1 | 5 | 1 | 16.7% | 50.0% | 25.0% |
| `short_addresses` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `time_manipulation` | 0 | 0 | 1 | 0 | 0.0% | 0.0% | 0.0% |
| `unchecked_low_level_calls` | 0 | 0 | 7 | 0 | 0.0% | 0.0% | 0.0% |
| `other` | 7 | 6 | 5 | 1 | 54.5% | 85.7% | 66.7% |
| **OVERALL (Micro)** | 18 | 16 | 44 | 2 | 26.7% | 88.9% | 41.0% |
| **OVERALL (Macro)** | 18 | 16 | 44 | 2 | 30.9% | 87.1% | 42.0% |

## 6. Hệ Phụ Đối sánh Benchmark 1 — DASP Top 10 (Function-level)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `access_control` | 10 | 8 | 14 | 2 | 36.4% | 80.0% | 50.0% |
| `arithmetic` | 1 | 1 | 9 | 0 | 10.0% | 100.0% | 18.2% |
| `bad_randomness` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `denial_of_service` | 1 | 1 | 13 | 0 | 7.1% | 100.0% | 13.3% |
| `front_running` | 0 | 0 | 7 | 0 | 0.0% | 0.0% | 0.0% |
| `reentrancy` | 2 | 1 | 5 | 1 | 16.7% | 50.0% | 25.0% |
| `short_addresses` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `time_manipulation` | 0 | 0 | 1 | 0 | 0.0% | 0.0% | 0.0% |
| `unchecked_low_level_calls` | 0 | 0 | 8 | 0 | 0.0% | 0.0% | 0.0% |
| `other` | 8 | 7 | 15 | 1 | 31.8% | 87.5% | 46.7% |
| **OVERALL (Micro)** | 22 | 18 | 72 | 4 | 20.0% | 81.8% | 32.1% |
| **OVERALL (Macro)** | 22 | 18 | 72 | 4 | 20.4% | 83.5% | 30.6% |
