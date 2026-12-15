# Kết quả thực nghiệm

## Minh chứng có trước đợt chạy lại

- `Extras/savanna_2026-12-11/tg_department_flows_result.json` là JSON Q4 do Trọng Nguyễn lưu trong Drive ngày 11/12/2026. Bản trong repo giữ nội dung JSON, với xuống dòng theo repo. Kết quả khớp toàn bộ ma trận, tổng nội bộ/liên phòng ban và tổng bậc từng phòng ban khi đối chiếu CSV bằng `python src/check_savanna.py q4 real Extras/savanna_2026-12-11/tg_department_flows_result.json`. [Tệp gốc](https://drive.google.com/file/d/1168O8jh6gMw9N4vQI8BhNTJjKUYnDJRn/view)
- Ảnh schema, hai lượt nạp, đếm dữ liệu SNAP và Explore Graph mẫu nằm trong `figures/`. [PR #1](https://github.com/VoidX-SS/LTDT_TigerGraph/pull/1)
- `figures/savanna_schema_loading.png` ghép hai ảnh schema và nạp dữ liệu của Minh Nhật. `figures/savanna_explore_sample.png` là bản PNG từ ảnh Explore Graph trong cùng PR.
- `figures/savanna_query_results.png` ghép sáu ảnh thật từ Google Docs, gồm log truy vấn trực quan, kết quả đếm trên mẫu, lọc phòng ban SNAP, bảng bậc và BFS trên mẫu, và kết quả Q4. Tệp ghi minh chứng đã lưu của nhóm. [Bản luận và các tab của thành viên](https://docs.google.com/document/d/1CbIQLSHe9cO0h6AzHmxgIckX03zeRsZw_Q5DHNBhi-A/edit?tab=t.6lrctzyk3c5p)

## Lượt chạy ngày 15/12/2026

Minh Nhân đã lưu hai tệp đối chứng Python và bảy JSON Savanna trên dữ liệu SNAP. Q1a khớp số đỉnh và cạnh. Q1b khớp toàn bộ 22 PID của phòng 36. Q2 khớp thứ tự ba PID đầu và bậc vào, bậc ra. Q3 khớp toàn bộ ánh xạ khoảng cách tại k = 1, 2, 3. Q4 xuất ma trận dạng `flows`, khớp từng cặp phòng ban với CSV. Có thể dùng tệp này để tạo biểu đồ.

Hai tệp Q1b và Q2 chứa kiểu đỉnh `Person`. Chúng xác nhận kết quả trên dữ liệu SNAP của đợt chạy, còn lược đồ bàn giao `Email_Real` trong repo định nghĩa `RealPerson`. Khi lưu Profile, ghi tên đồ thị thực tế bên cạnh phiên bản truy vấn. Minh chứng Savanna của đồ thị mẫu hiện là ảnh trong `figures/savanna_query_results.png`. Các ca cần xuất JSON khi chạy lại mẫu được liệt kê trong README.

15 tệp Profile gốc Minh Nhân lưu nằm trong `Extras/savanna/` theo mẫu `real_q3_pid0_k*_profile_*.json`. Tất cả có mã yêu cầu riêng và ánh xạ khoảng cách khớp đối chứng. Trung vị `executionTimeMs` là 2, 3 và 5 ms cho k = 1, 2, 3. `savanna_profile_log.csv` ghi từng lượt, kết quả và đường dẫn minh chứng. Nhân xác nhận các lượt BFS này chạy trên graph `EmailCourse`. [Thông tin môi trường Savanna](../Extras/savanna/environment.md)

Benchmark cục bộ dùng Python 3.12.10, SQLite 3.49.1, PID nguồn 0 và k = 1, 2, 3. Tệp gốc có 180 lượt đo, gồm 20 lượt cho mỗi cặp công cụ và k. Trung vị tại k = 2 lần lượt là 0,62875 ms (Python), 1,15075 ms (SQLite có chỉ mục) và 33,68955 ms (SQLite không chỉ mục). Đối chiếu cấu hình và kế hoạch truy vấn trong `local_benchmark_environment.json`.

## Tệp sinh ở đợt chạy lại

| Tệp hoặc thư mục | Nguồn và cách lưu |
| --- | --- |
| `sample_analysis.json`, `real_analysis.json` | Python, tạo bằng `src/run_demo.py`. |
| `local_benchmark_raw.csv`, `local_benchmark_summary.csv`, `local_benchmark_environment.json` | Python/SQLite, tạo bằng `src/benchmark.py`. |
| `../Extras/savanna/*_q*.json` | Kết quả JSON Savanna Q1a–Q4 theo tên trong README. |
| `../Extras/savanna/real_q3_pid0_k1_profile_01.json`, v.v. | JSON của từng lượt Profile. Cột `evidence_file` ghi đường dẫn tính từ thư mục gốc của repo. |
| `savanna_profile_log.csv` | Cột `run_local_time` dùng mẫu ISO kèm múi giờ, ví dụ `2026-12-15T16:00:00+07:00`. `repeat` bắt đầu từ 1 cho mỗi k. Ghi số thập phân bằng dấu chấm. |
| `../Extras/savanna/environment.md` | Tên graph, dữ liệu và phạm vi lượt đo. |
| `../figures/savanna_query_results.png` | Ảnh kết quả query đã cài trên Savanna. Có thể lưu thêm từng ảnh nếu một ảnh làm chữ quá nhỏ. |
| `../figures/department_flow_42.png`, `../figures/latency_comparison.png` | Tạo bằng `src/plot_results.py` từ dữ liệu vừa thu. |

Kiểm tra ảnh và tệp lưu trước khi đưa lên PR. Loại thông tin xác thực và chi tiết truy cập workspace khỏi bản chia sẻ.
