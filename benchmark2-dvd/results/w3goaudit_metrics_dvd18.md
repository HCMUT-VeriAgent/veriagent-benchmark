# Kết quả Đánh giá W3GoAudit v0.8.0 trên Benchmark 2 — Damn Vulnerable DeFi (18 Challenges)

## 1. Thống kê Hiệu năng & Chi phí
- **Công cụ:** W3GoAudit v0.8.0
- **Tổng số challenges:** 18 (Success: 18, Error: 0, Timeout: 0)
- **Tổng thời gian chạy:** 8.51s
- **Thời gian / challenge:** Trung bình 0.461s | Trung vị 0.368s | Min 0.126s | Max 1.585s

## 2. Hệ Chính — DeFi / OWASP SC Top 10 (Challenge-level, 18 Challenges)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `reentrancy` | 2 | 0 | 0 | 2 | 0.0% | 0.0% | 0.0% |
| `access_control` | 4 | 0 | 2 | 4 | 0.0% | 0.0% | 0.0% |
| `oracle_manipulation` | 5 | 0 | 0 | 5 | 0.0% | 0.0% | 0.0% |
| `accounting_logic` | 4 | 0 | 3 | 4 | 0.0% | 0.0% | 0.0% |
| `upgradeability_storage` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `denial_of_service` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `front_running` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `bad_randomness` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `calldata_validation` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `unchecked_calls` | 0 | 0 | 7 | 0 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Micro)** | 18 | 0 | 12 | 18 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Macro)** | 18 | 0 | 12 | 18 | 0.0% | 0.0% | 0.0% |

## 3. Hệ Chính — DeFi / OWASP SC Top 10 (File-level, 49 Files)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `reentrancy` | 2 | 0 | 0 | 2 | 0.0% | 0.0% | 0.0% |
| `access_control` | 6 | 0 | 2 | 6 | 0.0% | 0.0% | 0.0% |
| `oracle_manipulation` | 6 | 0 | 0 | 6 | 0.0% | 0.0% | 0.0% |
| `accounting_logic` | 4 | 0 | 3 | 4 | 0.0% | 0.0% | 0.0% |
| `upgradeability_storage` | 2 | 0 | 0 | 2 | 0.0% | 0.0% | 0.0% |
| `denial_of_service` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `front_running` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `bad_randomness` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `calldata_validation` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `unchecked_calls` | 0 | 0 | 7 | 0 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Micro)** | 22 | 0 | 12 | 22 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Macro)** | 22 | 0 | 12 | 22 | 0.0% | 0.0% | 0.0% |

## 4. Hệ Chính — DeFi / OWASP SC Top 10 (Function-level, 22 GT Vulns)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `reentrancy` | 2 | 0 | 0 | 2 | 0.0% | 0.0% | 0.0% |
| `access_control` | 6 | 0 | 2 | 6 | 0.0% | 0.0% | 0.0% |
| `oracle_manipulation` | 6 | 0 | 0 | 6 | 0.0% | 0.0% | 0.0% |
| `accounting_logic` | 4 | 0 | 3 | 4 | 0.0% | 0.0% | 0.0% |
| `upgradeability_storage` | 2 | 0 | 0 | 2 | 0.0% | 0.0% | 0.0% |
| `denial_of_service` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `front_running` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `bad_randomness` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `calldata_validation` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `unchecked_calls` | 0 | 0 | 10 | 0 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Micro)** | 22 | 0 | 15 | 22 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Macro)** | 22 | 0 | 15 | 22 | 0.0% | 0.0% | 0.0% |

## 5. Hệ Phụ Đối sánh Benchmark 1 — DASP Top 10 (Challenge-level)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `access_control` | 7 | 0 | 2 | 7 | 0.0% | 0.0% | 0.0% |
| `arithmetic` | 1 | 0 | 3 | 1 | 0.0% | 0.0% | 0.0% |
| `bad_randomness` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `denial_of_service` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `front_running` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `reentrancy` | 2 | 0 | 0 | 2 | 0.0% | 0.0% | 0.0% |
| `short_addresses` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `time_manipulation` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `unchecked_low_level_calls` | 0 | 0 | 7 | 0 | 0.0% | 0.0% | 0.0% |
| `other` | 7 | 0 | 0 | 7 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Micro)** | 18 | 0 | 12 | 18 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Macro)** | 18 | 0 | 12 | 18 | 0.0% | 0.0% | 0.0% |

## 6. Hệ Phụ Đối sánh Benchmark 1 — DASP Top 10 (Function-level)
| Category | GT | TP | FP | FN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| `access_control` | 10 | 0 | 2 | 10 | 0.0% | 0.0% | 0.0% |
| `arithmetic` | 1 | 0 | 3 | 1 | 0.0% | 0.0% | 0.0% |
| `bad_randomness` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `denial_of_service` | 1 | 0 | 0 | 1 | 0.0% | 0.0% | 0.0% |
| `front_running` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `reentrancy` | 2 | 0 | 0 | 2 | 0.0% | 0.0% | 0.0% |
| `short_addresses` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `time_manipulation` | 0 | 0 | 0 | 0 | 0.0% | 0.0% | 0.0% |
| `unchecked_low_level_calls` | 0 | 0 | 10 | 0 | 0.0% | 0.0% | 0.0% |
| `other` | 8 | 0 | 0 | 8 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Micro)** | 22 | 0 | 15 | 22 | 0.0% | 0.0% | 0.0% |
| **OVERALL (Macro)** | 22 | 0 | 15 | 22 | 0.0% | 0.0% | 0.0% |
