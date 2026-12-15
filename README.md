# TigerGraph và phân tích mạng liên hệ email

Đồ án Lý thuyết đồ thị sử dụng TigerGraph Savanna, Python và SQLite để phân tích đồ thị có hướng và kiểm chứng BFS theo giới hạn số bước. Dữ liệu SNAP được biểu diễn bằng cặp người gửi–người nhận. Một cạnh ghi nhận sự tồn tại của liên hệ, còn tần suất email nằm ngoài phạm vi tập dữ liệu này.

- Đồ thị mẫu `Email_Sample` gồm 8 đỉnh, 9 cạnh và PID 7 cô lập.
- Đồ thị SNAP `Email_Real` gồm 1.005 đỉnh, 24.929 cạnh và 42 phòng ban. Tập nguồn có 25.571 cạnh, trong đó 642 cạnh tự nối được loại bỏ.

[Bản luận văn](https://docs.google.com/document/d/1CbIQLSHe9cO0h6AzHmxgIckX03zeRsZw_Q5DHNBhi-A/edit?tab=t.6lrctzyk3c5p) · [Nguồn Stanford SNAP](https://snap.stanford.edu/data/email-Eu-core.html)

## Nhóm thực hiện

| Thành viên | Phần phụ trách |
| --- | --- |
| Minh Nhân | Khung đề tài và báo cáo, quản lý repo, tổng hợp, tích hợp và hoàn thiện bàn giao. |
| Minh Nhật | Lược đồ, tiền xử lý, nạp SNAP và ảnh minh chứng Savanna trong [PR #1](https://github.com/VoidX-SS/LTDT_TigerGraph/pull/1). |
| Ngọc Oanh | GSQL Q1b–Q3, truy vấn trực quan và phần giải thích, kiểm thử trên Docs. |
| Phương Nguyên | Tính tay đồ thị mẫu, thiết kế kiểm thử, SQL đệ quy và thực nghiệm Python/SQLite. |
| Trọng Nguyễn | Q4, phân tích WCC/SCC và kết quả luồng phòng ban. |

Các script đối chứng và đồ thị mẫu kế thừa từ TigerGraph_Project_Full_Kit, sau đó được nối với cấu trúc tệp của repo và quy trình thực nghiệm trong Docs. Mã GSQL tích hợp từ các bản của thành viên. Tệp Q4 của Trọng Nguyễn có lịch sử nguồn tại [results/README.md](results/README.md).

## Cấu trúc

| Đường dẫn | Nội dung |
| --- | --- |
| `data/` | CSV đồ thị mẫu, CSV SNAP và manifest SHA-256. |
| `gsql/` | Lược đồ, Loading Job, các truy vấn Q1a–Q4 và lệnh cài. |
| `src/` | Tiền xử lý, đối chứng BFS/WCC/SCC, SQL đệ quy, đo cục bộ, kiểm tra JSON Savanna và tạo hình. |
| `figures/` | Sơ đồ mẫu và ảnh minh chứng thực nghiệm. |
| `results/` | Kết quả đối chứng, bảng tổng hợp và nhật ký thời gian. |
| [`Extras/`](Extras/README.md) | JSON Savanna gốc, gồm kết quả truy vấn và các lượt Profile. |

## 1. Kiểm tra và đo cục bộ

Mở PowerShell ở thư mục repo. Dùng Python 3.10 trở lên. Trên Windows, nếu `python` mở Microsoft Store thì dùng `py -3` hoặc đường dẫn đầy đủ đến `python.exe`. Các lệnh dưới đây dùng `python`.

```powershell
python -m unittest discover -s src -p test_correctness.py -v
python src/run_demo.py --dataset sample
python src/run_demo.py --dataset real
python src/benchmark.py --dataset real --source 0 --hops 1 2 3 --warmup 3 --repeats 20
```

Lệnh benchmark ghi riêng từng lượt đo, trung vị và môi trường. Python và SQLite đều dùng dữ liệu đã nạp cục bộ. SQLite chạy trong bộ nhớ với chỉ mục tự động tắt để phép thử bỏ chỉ mục có ý nghĩa. Lấy số ở `local_benchmark_summary.csv` cho Bảng 4.2 và §4.4.1. So sánh chỉ mục tại cùng PID 0, cùng k = 2 và cùng lượt benchmark.

Khi cần tái tạo hai CSV SNAP từ nguồn chính thức, chạy `python src/prepare_data.py --download`. Kết quả mặc định vào `data/processed/` để có thể so hash với các tệp trong repo.

## 2. Nạp và cài trên Savanna

1. Trong Savanna, chọn workspace và kiểm tra hai đồ thị `Email_Sample` và `Email_Real`. Nếu chưa tạo, chạy các tệp `gsql/00_schema_sample.gsql` và `gsql/00_schema_real.gsql` trong GSQL Shell. Workspace đã có đúng schema và dữ liệu thì chuyển sang bước kiểm tra.
2. Trong **Load Data**, mỗi đồ thị nạp hai CSV của nó. Đánh dấu có dòng tiêu đề. Nạp đỉnh trước, ánh xạ `pid` vào PRIMARY_ID và `department` vào thuộc tính. Sau đó nạp cạnh, ánh xạ `src` vào FROM và `dst` vào TO của `EMAIL` hoặc `RealEMAIL` tương ứng. Hệ thống tạo cạnh đảo từ schema. Các tệp `01_loading_*.gsql` là định nghĩa Loading Job cho môi trường có đường dẫn CSV máy chủ.
3. Trong GSQL Shell, mở đúng graph, chạy `gsql/02_queries_sample.gsql` hoặc `gsql/02_queries_real.gsql`, rồi chạy tệp `03_install_*.gsql` tương ứng. Hai graph dùng cùng tên query. Qua Query Editor, cài từng query bằng nút **Install** rồi chạy bản đã cài. Kiểm tra tên graph trước khi thay một truy vấn hiện có bằng `CREATE OR REPLACE QUERY`.
4. Chạy `RUN QUERY tg_counts()` trên từng graph. Nếu xuất hiện `EmailCourse`, chuyển sang `Email_Sample` hoặc `Email_Real` trước khi ghi minh chứng. Số lượng kỳ vọng tương ứng là 8/9/1 và 1.005/24.929/19 (đỉnh/cạnh/đỉnh cô lập).

## 3. Chạy và lưu minh chứng Savanna

Mỗi dòng là một nhóm ca kiểm thử. Lưu phần JSON kết quả vào `Extras/savanna/` theo tên ở dưới và chụp màn hình có tên graph, query, tham số và bảng kết quả. Xem [quy ước lưu tệp](results/README.md).

| Ca | Lệnh GSQL | Tệp JSON và điểm kiểm tra |
| --- | --- | --- |
| Q1a | `RUN QUERY tg_counts()` | `sample_q1a.json`, `real_q1a.json`. PID 7 cô lập trên mẫu, 19 PID cô lập trên SNAP. |
| Q1b mẫu | `RUN QUERY SELECT_FROM_WHERE(2)` | `sample_q1b_dept2.json`, PID 4, 5, 6. |
| Q1b thật | `RUN QUERY SELECT_FROM_WHERE(36)` | `real_q1b_dept36.json`. Đối chiếu `(Import-Csv data/real_vertices.csv \| Where-Object department -eq 36).pid`. |
| Q2 | `RUN QUERY tg_degree(3)` | `sample_q2_k3.json`, `real_q2_k3.json`. Mẫu: PID 0, 5, 1. SNAP: PID 160 có bậc ra 333 và bậc vào 211. |
| Q3 mẫu | `RUN QUERY tg_bfs_dist("0", 3)` | `sample_q3_pid0_k3.json`, khoảng cách 0:0, 1:1, 2:1, 3:2, 4:3. |
| Q3 ca biên | `RUN QUERY tg_bfs_dist("0", 0)` và `RUN QUERY tg_bfs_dist("7", 3)` | `sample_q3_pid0_k0.json` và `sample_q3_pid7_k3.json`. Mỗi ca chỉ trả chính nguồn với khoảng cách 0. |
| Q3 thật | `RUN QUERY tg_bfs_dist("0", 1)`, rồi k = 2, 3 | `real_q3_pid0_k1.json`, `real_q3_pid0_k2.json`, `real_q3_pid0_k3.json`. Kết quả có 41, 595, 948 đỉnh tính cả nguồn. |
| Q4 | `RUN QUERY tg_department_flows()` | `sample_q4.json` và `real_q4.json`. SNAP: 8.645 nội bộ, 16.284 liên phòng ban, 1.241 ô khác 0. |
| Trực quan | `RUN QUERY view_sample_graph()` | Ảnh Graph View của `Email_Sample`, kiểm tra 8 đỉnh và 9 cạnh. |

Kiểm tra toàn bộ ánh xạ khoảng cách Q3 và toàn bộ ma trận, tổng biên Q4 của các JSON đã lưu. Đổi tham số và tên file để đối chiếu từng ca.

```powershell
python src/check_savanna.py q3 real Extras/savanna/real_q3_pid0_k3.json --source 0 --hops 3
python src/check_savanna.py q4 real Extras/savanna/real_q4.json
```

## 4. Ghi thời gian Profile và tạo hình

1. Dùng query BFS đã cài, graph `Email_Real`, PID nguồn 0. Bật Profile trong giao diện nếu có hoặc dùng GSQL Shell. Chạy lần lượt ba lệnh sau.

   ```gsql
   USE GRAPH Email_Real
   RUN QUERY -PROFILE BASIC tg_bfs_dist("0", 1)
   RUN QUERY -PROFILE BASIC tg_bfs_dist("0", 2)
   RUN QUERY -PROFILE BASIC tg_bfs_dist("0", 3)
   ```

2. Làm nóng mỗi k một lượt rồi ghi ít nhất 5 lượt cho mỗi k. Lưu JSON Profile theo lượt và điền một dòng mỗi lần vào `results/savanna_profile_log.csv`. Lấy `profile.overall.time.execution.executionTimeMs` làm thời gian thực thi. Ghi riêng `scheduling.schedulingTimeMs` và `totalTimeMs`, đều nằm trong `profile.overall.time`. Nếu giao diện chỉ có tổng thời gian, ghi đúng cột tổng và để trống cột thực thi. Lưu cùng tên workspace hoặc mã định danh đã lược, phiên bản hệ thống và điều kiện đo. Cột Savanna ở Bảng 4.2 dùng trung vị thời gian thực thi theo từng k. Một số đo từ `tg_counts()` thuộc Q1a, còn bảng này đo Q3.
3. Chạy lệnh dưới đây để tạo hai PNG. Hình luồng đọc kết quả Q4 đã đối chiếu. Hình latency biểu diễn trung vị Python/SQLite cục bộ, còn trung vị Savanna được trình bày trong bảng với phạm vi thời gian riêng.

   ```powershell
   python -m pip install "Pillow>=10.1"
   python src/plot_results.py --q4 Extras/savanna/real_q4.json --benchmark results/local_benchmark_summary.csv
   ```

4. Điền Bảng 3.4, mục 4.2.3, Bảng 4.2 và mục 4.4.1 trong luận văn, rồi bổ sung ảnh và đường dẫn từ PR. Đo thông qua REST là tùy chọn, xem `python src/tg_client.py --help`. Script REST đo thời gian phía máy gọi, gồm mạng và giải mã JSON.

[Tài liệu TigerGraph về chạy và bật Profile](https://www.tigergraph.com/docs/gsql-ref/4.2/querying/run-manage-queries)
