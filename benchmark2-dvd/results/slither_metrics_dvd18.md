# Kết quả Đánh giá Slither v0.11.6 trên Benchmark 2 — Damn Vulnerable DeFi (18 Challenges)

## 1. Thống kê Hiệu năng & Chi phí
- **Công cụ:** Slither v0.11.6
- **Tổng số challenges:** 18 (Success: 18, Error: 0, Timeout: 0)
- **Tổng thời gian chạy:** 76.71s
- **Thời gian / challenge:** Trung bình 4.217s | Trung vị 3.846s | Min 1.818s | Max 7.531s

## 2. Hệ Chính — DeFi / OWASP SC Top 10 (Challenge-level, 18 Challenges)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `reentrancy` | 2 | 2 | 9 | 0 | 18.2% | 100.0% | 30.8% |
| `access_control` | 4 | 1 | 4 | 3 | 20.0% | 25.0% | 22.2% |
| `oracle_manipulation` | 5 | 0 | 0 | 5 | 0.0% | 0.0% | 0.0% |
| `accounting_logic` | 4 | 1 | 0 | 3 | 100.0% | 25.0% | 40.0% |
| `upgradeability_storage` | 1 | 0 | 2 | 1 | 0.0% | 0.0% | 0.0% |
| `denial_of_service` | 1 | 0 | 7 | 1 | 0.0% | 0.0% | 0.0% |
| `front_running` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `bad_randomness` | 0 | 0 | 8 | 0 | 0.0% | 0.0% | 0.0% |
| `calldata_validation` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `unchecked_calls` | 0 | 0 | 13 | 0 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Micro)** | 18 | 4 | 43 | 14 | 8.5% | 22.2% | 12.3% |
| **OVERALL (Macro)** | 18 | 4 | 43 | 14 | 19.7% | 21.4% | 13.3% |

## 3. Hệ Chính — DeFi / OWASP SC Top 10 (File-level, 49 Files)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `reentrancy` | 2 | 2 | 9 | 0 | 18.2% | 100.0% | 30.8% |
| `access_control` | 6 | 1 | 4 | 5 | 20.0% | 16.7% | 18.2% |
| `oracle_manipulation` | 6 | 0 | 0 | 6 | 0.0% | 0.0% | 0.0% |
| `accounting_logic` | 4 | 1 | 0 | 3 | 100.0% | 25.0% | 40.0% |
| `upgradeability_storage` | 2 | 0 | 3 | 2 | 0.0% | 0.0% | 0.0% |
| `denial_of_service` | 1 | 0 | 8 | 1 | 0.0% | 0.0% | 0.0% |
| `front_running` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `bad_randomness` | 0 | 0 | 9 | 0 | 0.0% | 0.0% | 0.0% |
| `calldata_validation` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `unchecked_calls` | 0 | 0 | 16 | 0 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Micro)** | 22 | 4 | 49 | 18 | 7.5% | 18.2% | 10.7% |
| **OVERALL (Macro)** | 22 | 4 | 49 | 18 | 19.7% | 20.2% | 12.7% |

## 4. Hệ Chính — DeFi / OWASP SC Top 10 (Function-level, 22 GT Vulns)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `reentrancy` | 2 | 2 | 17 | 0 | 10.5% | 100.0% | 19.0% |
| `access_control` | 6 | 1 | 5 | 5 | 16.7% | 16.7% | 16.7% |
| `oracle_manipulation` | 6 | 0 | 0 | 6 | 0.0% | 0.0% | 0.0% |
| `accounting_logic` | 4 | 1 | 0 | 3 | 100.0% | 25.0% | 40.0% |
| `upgradeability_storage` | 2 | 0 | 6 | 2 | 0.0% | 0.0% | 0.0% |
| `denial_of_service` | 1 | 0 | 11 | 1 | 0.0% | 0.0% | 0.0% |
| `front_running` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `bad_randomness` | 0 | 0 | 10 | 0 | 0.0% | 0.0% | 0.0% |
| `calldata_validation` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `unchecked_calls` | 0 | 0 | 32 | 0 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Micro)** | 22 | 4 | 81 | 18 | 4.7% | 18.2% | 7.5% |
| **OVERALL (Macro)** | 22 | 4 | 81 | 18 | 18.2% | 20.2% | 10.8% |

## 5. Hệ Phụ Đối sánh Benchmark 1 — DASP Top 10 (Challenge-level)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `access_control` | 7 | 2 | 3 | 5 | 40.0% | 28.6% | 33.3% |
| `arithmetic` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `bad_randomness` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `denial_of_service` | 1 | 0 | 6 | 1 | 0.0% | 0.0% | 0.0% |
| `front_running` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `reentrancy` | 2 | 2 | 9 | 0 | 18.2% | 100.0% | 30.8% |
| `short_addresses` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `time_manipulation` | 0 | 0 | 8 | 0 | 0.0% | 0.0% | 0.0% |
| `unchecked_low_level_calls` | 0 | 0 | 13 | 0 | 0.0% | 0.0% | 0.0% |
| `other` | 7 | 2 | 2 | 5 | 50.0% | 28.6% | 36.4% |
| **OVERALL (Micro)** | 18 | 6 | 41 | 12 | 12.8% | 33.3% | 18.5% |
| **OVERALL (Macro)** | 18 | 6 | 41 | 12 | 21.6% | 31.4% | 20.1% |

## 6. Hệ Phụ Đối sánh Benchmark 1 — DASP Top 10 (Function-level)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `access_control` | 10 | 1 | 5 | 9 | 16.7% | 10.0% | 12.5% |
| `arithmetic` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `bad_randomness` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `denial_of_service` | 1 | 0 | 10 | 1 | 0.0% | 0.0% | 0.0% |
| `front_running` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `reentrancy` | 2 | 2 | 17 | 0 | 10.5% | 100.0% | 19.0% |
| `short_addresses` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `time_manipulation` | 0 | 0 | 10 | 0 | 0.0% | 0.0% | 0.0% |
| `unchecked_low_level_calls` | 0 | 0 | 32 | 0 | 0.0% | 0.0% | 0.0% |
| `other` | 8 | 2 | 4 | 6 | 33.3% | 25.0% | 28.6% |
| **OVERALL (Micro)** | 22 | 5 | 78 | 17 | 6.0% | 22.7% | 9.5% |
| **OVERALL (Macro)** | 22 | 5 | 78 | 17 | 12.1% | 27.0% | 12.0% |
