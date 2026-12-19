# Kết quả Đánh giá Alibaba OpenCodeReview (gpt-6.2-sol) trên Benchmark 2 — Damn Vulnerable DeFi (18 Challenges)

## 1. Thống kê Hiệu năng & Chi phí
- **Công cụ:** Alibaba OpenCodeReview (gpt-6.2-sol)
- **Tổng số challenges:** 18 (Success: 18, Error: 0, Timeout: 0)
- **Tổng thời gian chạy:** 964.29s
- **Thời gian / challenge:** Trung bình 53.571s | Trung vị 48.895s | Min 9.210s | Max 110.386s
- **Tổng token tiêu thụ:** 900,884 (Input: 869,023, Cache Read: 413,184, Output: 31,861)
- **Chi phí ước tính:** \$1.2716 (~\$0.0706/challenge)

## 2. Hệ Chính — DeFi / OWASP SC Top 10 (Challenge-level, 18 Challenges)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `reentrancy` | 2 | 1 | 2 | 1 | 33.3% | 50.0% | 40.0% |
| `access_control` | 4 | 4 | 4 | 0 | 50.0% | 100.0% | 66.7% |
| `oracle_manipulation` | 5 | 4 | 0 | 1 | 100.0% | 80.0% | 88.9% |
| `accounting_logic` | 4 | 4 | 4 | 0 | 50.0% | 100.0% | 66.7% |
| `upgradeability_storage` | 1 | 1 | 0 | 0 | 100.0% | 100.0% | 100.0% |
| `denial_of_service` | 1 | 1 | 3 | 0 | 25.0% | 100.0% | 40.0% |
| `front_running` | 0 | 0 | 1 | 0 | 0.0% | 0.0% | 0.0% |
| `bad_randomness` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `calldata_validation` | 1 | 1 | 0 | 0 | 100.0% | 100.0% | 100.0% |
| `unchecked_calls` | 0 | 0 | 4 | 0 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Micro)** | 18 | 16 | 18 | 2 | 47.1% | 88.9% | 61.5% |
| **OVERALL (Macro)** | 18 | 16 | 18 | 2 | 65.5% | 90.0% | 71.7% |

## 3. Hệ Chính — DeFi / OWASP SC Top 10 (File-level, 49 Files)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `reentrancy` | 2 | 1 | 2 | 1 | 33.3% | 50.0% | 40.0% |
| `access_control` | 6 | 5 | 6 | 1 | 45.5% | 83.3% | 58.8% |
| `oracle_manipulation` | 6 | 4 | 1 | 2 | 80.0% | 66.7% | 72.7% |
| `accounting_logic` | 4 | 4 | 4 | 0 | 50.0% | 100.0% | 66.7% |
| `upgradeability_storage` | 2 | 2 | 1 | 0 | 66.7% | 100.0% | 80.0% |
| `denial_of_service` | 1 | 1 | 3 | 0 | 25.0% | 100.0% | 40.0% |
| `front_running` | 0 | 0 | 1 | 0 | 0.0% | 0.0% | 0.0% |
| `bad_randomness` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `calldata_validation` | 1 | 1 | 0 | 0 | 100.0% | 100.0% | 100.0% |
| `unchecked_calls` | 0 | 0 | 4 | 0 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Micro)** | 22 | 18 | 22 | 4 | 45.0% | 81.8% | 58.1% |
| **OVERALL (Macro)** | 22 | 18 | 22 | 4 | 57.2% | 85.7% | 65.5% |

## 4. Hệ Chính — DeFi / OWASP SC Top 10 (Function-level, 22 GT Vulns)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `reentrancy` | 2 | 1 | 3 | 1 | 25.0% | 50.0% | 33.3% |
| `access_control` | 6 | 5 | 6 | 1 | 45.5% | 83.3% | 58.8% |
| `oracle_manipulation` | 6 | 4 | 1 | 2 | 80.0% | 66.7% | 72.7% |
| `accounting_logic` | 4 | 4 | 7 | 0 | 36.4% | 100.0% | 53.3% |
| `upgradeability_storage` | 2 | 2 | 1 | 0 | 66.7% | 100.0% | 80.0% |
| `denial_of_service` | 1 | 1 | 3 | 0 | 25.0% | 100.0% | 40.0% |
| `front_running` | 0 | 0 | 1 | 0 | 0.0% | 0.0% | 0.0% |
| `bad_randomness` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `calldata_validation` | 1 | 1 | 0 | 0 | 100.0% | 100.0% | 100.0% |
| `unchecked_calls` | 0 | 0 | 5 | 0 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Micro)** | 22 | 18 | 27 | 4 | 40.0% | 81.8% | 53.7% |
| **OVERALL (Macro)** | 22 | 18 | 27 | 4 | 54.1% | 85.7% | 62.6% |

## 5. Hệ Phụ Đối sánh Benchmark 1 — DASP Top 10 (Challenge-level)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `access_control` | 7 | 7 | 2 | 0 | 77.8% | 100.0% | 87.5% |
| `arithmetic` | 1 | 1 | 2 | 0 | 33.3% | 100.0% | 50.0% |
| `bad_randomness` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `denial_of_service` | 1 | 1 | 3 | 0 | 25.0% | 100.0% | 40.0% |
| `front_running` | 0 | 0 | 1 | 0 | 0.0% | 0.0% | 0.0% |
| `reentrancy` | 2 | 1 | 2 | 1 | 33.3% | 50.0% | 40.0% |
| `short_addresses` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `time_manipulation` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `unchecked_low_level_calls` | 0 | 0 | 4 | 0 | 0.0% | 0.0% | 0.0% |
| `other` | 7 | 6 | 3 | 1 | 66.7% | 85.7% | 75.0% |
| **OVERALL (Micro)** | 18 | 16 | 17 | 2 | 48.5% | 88.9% | 62.7% |
| **OVERALL (Macro)** | 18 | 16 | 17 | 2 | 47.2% | 87.1% | 58.5% |

## 6. Hệ Phụ Đối sánh Benchmark 1 — DASP Top 10 (Function-level)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `access_control` | 10 | 9 | 8 | 1 | 52.9% | 90.0% | 66.7% |
| `arithmetic` | 1 | 1 | 3 | 0 | 25.0% | 100.0% | 40.0% |
| `bad_randomness` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `denial_of_service` | 1 | 1 | 3 | 0 | 25.0% | 100.0% | 40.0% |
| `front_running` | 0 | 0 | 1 | 0 | 0.0% | 0.0% | 0.0% |
| `reentrancy` | 2 | 1 | 3 | 1 | 25.0% | 50.0% | 33.3% |
| `short_addresses` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `time_manipulation` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `unchecked_low_level_calls` | 0 | 0 | 5 | 0 | 0.0% | 0.0% | 0.0% |
| `other` | 8 | 6 | 5 | 2 | 54.5% | 75.0% | 63.2% |
| **OVERALL (Micro)** | 22 | 18 | 28 | 4 | 39.1% | 81.8% | 52.9% |
| **OVERALL (Macro)** | 22 | 18 | 28 | 4 | 36.5% | 83.0% | 48.6% |
