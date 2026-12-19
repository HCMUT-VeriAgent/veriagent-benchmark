# Kết quả Đánh giá Mythril v0.24.8 trên Benchmark 2 — Damn Vulnerable DeFi (18 Challenges)

## 1. Thống kê Hiệu năng & Chi phí
- **Công cụ:** Mythril v0.24.8
- **Tổng số challenges:** 18 (Success: 18, Error: 0, Timeout: 0)
- **Tổng thời gian chạy:** 1719.63s
- **Thời gian / challenge:** Trung bình 95.535s | Trung vị 94.949s | Min 14.609s | Max 161.128s

## 2. Hệ Chính — DeFi / OWASP SC Top 10 (Challenge-level, 18 Challenges)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `reentrancy` | 2 | 1 | 2 | 1 | 33.3% | 50.0% | 40.0% |
| `access_control` | 4 | 0 | 1 | 4 | 0.0% | 0.0% | 0.0% |
| `oracle_manipulation` | 5 | 0 | 0 | 5 | 0.0% | 0.0% | 0.0% |
| `accounting_logic` | 4 | 0 | 0 | 4 | 0.0% | 0.0% | 0.0% |
| `upgradeability_storage` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `denial_of_service` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `front_running` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `bad_randomness` | 0 | 0 | 4 | 0 | 0.0% | 0.0% | 0.0% |
| `calldata_validation` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `unchecked_calls` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Micro)** | 18 | 1 | 7 | 17 | 12.5% | 5.6% | 7.7% |
| **OVERALL (Macro)** | 18 | 1 | 7 | 17 | 4.8% | 7.1% | 5.7% |

## 3. Hệ Chính — DeFi / OWASP SC Top 10 (File-level, 49 Files)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `reentrancy` | 2 | 1 | 2 | 1 | 33.3% | 50.0% | 40.0% |
| `access_control` | 6 | 0 | 1 | 6 | 0.0% | 0.0% | 0.0% |
| `oracle_manipulation` | 6 | 0 | 0 | 6 | 0.0% | 0.0% | 0.0% |
| `accounting_logic` | 4 | 0 | 0 | 4 | 0.0% | 0.0% | 0.0% |
| `upgradeability_storage` | 2 | 0 | 0 | 2 | 0.0% | 0.0% | 0.0% |
| `denial_of_service` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `front_running` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `bad_randomness` | 0 | 0 | 4 | 0 | 0.0% | 0.0% | 0.0% |
| `calldata_validation` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `unchecked_calls` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Micro)** | 22 | 1 | 7 | 21 | 12.5% | 4.5% | 6.7% |
| **OVERALL (Macro)** | 22 | 1 | 7 | 21 | 4.8% | 7.1% | 5.7% |

## 4. Hệ Chính — DeFi / OWASP SC Top 10 (Function-level, 22 GT Vulns)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `reentrancy` | 2 | 0 | 3 | 2 | 0.0% | 0.0% | 0.0% |
| `access_control` | 6 | 0 | 1 | 6 | 0.0% | 0.0% | 0.0% |
| `oracle_manipulation` | 6 | 0 | 0 | 6 | 0.0% | 0.0% | 0.0% |
| `accounting_logic` | 4 | 0 | 0 | 4 | 0.0% | 0.0% | 0.0% |
| `upgradeability_storage` | 2 | 0 | 0 | 2 | 0.0% | 0.0% | 0.0% |
| `denial_of_service` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `front_running` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `bad_randomness` | 0 | 0 | 5 | 0 | 0.0% | 0.0% | 0.0% |
| `calldata_validation` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `unchecked_calls` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Micro)** | 22 | 0 | 9 | 22 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Macro)** | 22 | 0 | 9 | 22 | 0.0% | 0.0% | 0.0% |

## 5. Hệ Phụ Đối sánh Benchmark 1 — DASP Top 10 (Challenge-level)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `access_control` | 7 | 0 | 1 | 7 | 0.0% | 0.0% | 0.0% |
| `arithmetic` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `bad_randomness` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `denial_of_service` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `front_running` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `reentrancy` | 2 | 1 | 2 | 1 | 33.3% | 50.0% | 40.0% |
| `short_addresses` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `time_manipulation` | 0 | 0 | 4 | 0 | 0.0% | 0.0% | 0.0% |
| `unchecked_low_level_calls` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `other` | 7 | 0 | 0 | 7 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Micro)** | 18 | 1 | 7 | 17 | 12.5% | 5.6% | 7.7% |
| **OVERALL (Macro)** | 18 | 1 | 7 | 17 | 6.7% | 10.0% | 8.0% |

## 6. Hệ Phụ Đối sánh Benchmark 1 — DASP Top 10 (Function-level)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `access_control` | 10 | 0 | 1 | 10 | 0.0% | 0.0% | 0.0% |
| `arithmetic` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `bad_randomness` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `denial_of_service` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `front_running` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `reentrancy` | 2 | 0 | 3 | 2 | 0.0% | 0.0% | 0.0% |
| `short_addresses` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `time_manipulation` | 0 | 0 | 5 | 0 | 0.0% | 0.0% | 0.0% |
| `unchecked_low_level_calls` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `other` | 8 | 0 | 0 | 8 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Micro)** | 22 | 0 | 9 | 22 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Macro)** | 22 | 0 | 9 | 22 | 0.0% | 0.0% | 0.0% |
