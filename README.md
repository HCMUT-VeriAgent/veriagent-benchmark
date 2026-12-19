# VeriAgent Benchmark

Kho lưu trữ phục vụ chạy và đánh giá các công cụ phát hiện lỗ hổng trong smart contract. Repo lưu lại tập dữ liệu sử dụng, scripts, kết quả thô, metrics và báo cáo để người đọc có thể kiểm tra quy trình và đối chiếu kết quả.

## Các benchmark

### Benchmark 1 — SmartBugs Curated (ICSE 69)

Đánh giá trên tập con 69 smart contract của SmartBugs Curated. Các công cụ được so sánh gồm Slither, Mythril, W3GoAudit, LLM Chat và OCR. Dữ liệu có bản gốc và bản ẩn danh để hạn chế việc mô hình dựa vào tên hoặc nhãn có sẵn trong mã nguồn.

Thư mục: `benchmark1-smartbugs/`

### Benchmark 2 — Damn Vulnerable DeFi

Đánh giá trên 18 challenge của Damn Vulnerable DeFi v4.1, tập trung vào các lỗi và tình huống bảo mật trong ứng dụng DeFi. Benchmark sử dụng quy trình ẩn danh cho đầu vào của nhóm LLM và so sánh cùng các công cụ ở Benchmark 1.

Thư mục: `benchmark2-dvd/`

## Cấu trúc mỗi benchmark

- `data/`: dữ liệu đầu vào, ground truth và mapping dùng để đánh giá.
- `scripts/`: scripts chuẩn bị dữ liệu, chạy từng công cụ, tính metrics và tạo biểu đồ.
- `results/`: kết quả thô dạng JSON và bảng metrics dạng CSV/Markdown.
- `reports/`: báo cáo tổng hợp và báo cáo chi tiết theo từng công cụ.

Các file `*_results_*.json` lưu đầu ra theo từng lần chạy; `*_metrics_*.csv` và `*_metrics_*.md` trình bày các chỉ số sau khi đối chiếu với ground truth. Báo cáo mô tả phương pháp, kết quả và nhận xét.

## Quy trình tái lập

1. Cài đặt phiên bản các công cụ và môi trường được nêu trong báo cáo tương ứng.
2. Dùng scripts trong `scripts/` để chuẩn bị dữ liệu và chạy từng công cụ.
3. Chạy script đánh giá tương ứng để so sánh kết quả với ground truth và tạo metrics.
4. Đối chiếu kết quả được tạo với các file trong `results/` và nhận xét trong `reports/`.

Lệnh cụ thể và tham số có thể khác theo công cụ; xem phần trợ giúp của từng script hoặc nội dung script trước khi chạy. Để kết quả có thể kiểm chứng, cần ghi lại hệ điều hành, phiên bản công cụ, commit mã nguồn, tham số, ngày chạy và cấu hình model/API. Không lưu API key hoặc thông tin bí mật trong repo.

## Lưu ý

- Kết quả chỉ có ý nghĩa khi giữ nguyên phiên bản dataset, ground truth, cấu hình công cụ và cách tính metrics.
- Ground truth và mapping có thể làm lộ nhãn của bộ dữ liệu ẩn danh. Không công khai chúng trước khi kết thúc đánh giá blind.
- Dataset có nguồn gốc từ các dự án khác; cần giữ thông tin trích dẫn và tuân thủ giấy phép của từng nguồn khi chia sẻ repo.