# 3.5. Kiểm thử và hướng dẫn tái lập (phần thuật toán)

*Người viết: TN. W2 đưa mục 3.5.1–3.5.3 vào thân bài (khoảng 1,6 trang nếu để hẹp cột đầu và cột cuối), mục 3.5.4 vào phụ lục, rồi bổ sung phần của W2 (danh sách ở cuối file). Kết quả thực tế chạy ngày 02/01/2027.*

## 3.5.1. Cách kiểm thử

Phần thuật toán có 52 ca kiểm thử trong thư mục `tests/`. Các ca dùng dữ liệu tự tạo nên chạy được ngay sau khi cài đặt, không cần dữ liệu của trạm; cả bộ chạy dưới một phút. Kết quả mong đợi của mỗi ca là con số tính tay (chọn tốc độ 15 km/h để 1 km đi mất 4 phút, mỗi điểm dừng 10 phút), kết quả của một cách tính độc lập (vét cạn, `networkx`), hoặc một quy tắc phải luôn đúng.

```
pytest                  # chạy tất cả
pytest -k B05 -rP       # chạy một ca theo mã, in kết quả thực tế
```

**Kết quả: 49 ca đạt, 3 ca chưa đạt.** Ba ca chưa đạt là các giới hạn đã biết, nêu ở mục 3.5.3.

Lần chạy đầu còn phát hiện ba lỗi khác, nay đã sửa: điểm dừng có nhiều hơn `Q` đơn không được tách nên chuyến vượt sức chứa (B15), thiếu shipper phải dời đơn mà vẫn báo `OK` (B16), số đơn tồn cuối ngày bỏ sót đơn nhận sau đợt cuối (C13). Chạy lại 31 ngày test sau khi sửa: các chuyến và giờ giao của mọi đơn không đổi ở cả 5 phương án, chỉ số đơn tồn cuối ngày tăng thêm 4,2 đơn mỗi ngày.

## 3.5.2. Các ca tiêu biểu

| Mã ca thử | Yêu cầu hoặc quy tắc được kiểm tra | Đầu vào và trạng thái ban đầu | Kết quả mong đợi | Kết quả thực tế | Trạng thái |
|---|---|---|---|---|---|
| A04 | Mỗi AOI thuộc một khu, tải cân bằng | 40 AOI ngẫu nhiên; ba cụm 23, 23, 14 đơn. Chia 3 khu, `β` = 0,15 | Đủ AOI, lệch tải không quá 15% | Lệch 13,8% và 15,0% | Đạt |
| D01 | Dự báo không dùng thông tin sau lúc nhận đơn | 200 đơn, 5 ngày; xoá đơn nhận sau 12:00 ngày 4, đổi nhãn đơn chưa giao | Đặc trưng của các đơn nhận trước đó giữ nguyên | 131 đơn × 16 đặc trưng không đổi | Đạt |
| B04 | Clarke–Wright khớp ví dụ tính tay | 4 điểm cách trạm 10 km, hai cặp cách nhau 2 km | `Q` = 2: hai chuyến 22 km; `Q` = 4: một chuyến 42 km | 22, 22 và 42 km | Đạt |
| B05 | Không ghép khi làm trễ đơn đang kịp hạn | 2 đơn đi riêng thì kịp, đi chung thì đơn sau trễ 4 phút | Đề xuất: 2 chuyến, không trễ. Clarke–Wright gốc: 1 chuyến, trễ 1 đơn | Đúng như mong đợi | Đạt |
| B06 | Sức chứa, thời lượng, mỗi đơn xếp một lần, ở cả 5 phương án | 4 bộ 40 đơn ngẫu nhiên, 4 shipper, `Q` = 8, `H` = 200 phút | Không vi phạm | 80 chuyến, không vi phạm | Đạt |
| B09 | Vượt năng lực thì dời đơn ít gấp | 5 đơn, 2 shipper, `Q` = 2 | Giao 4 đơn, dời đơn có `p_o` thấp nhất, `THIEU_NANG_LUC` | Đúng như mong đợi | Đạt |
| G02 | Đơn thiếu toạ độ | 3 đơn: đủ; thiếu nhưng có tâm AOI; thiếu cả hai | Giao 2 đơn đầu, loại đơn thứ ba kèm cảnh báo | Giao 2, loại 1, `THIEU_TOA_DO` | Đạt |
| C02 | Mỗi đơn giao một lần, shipper chỉ đi tiếp khi đã về trạm | 3 ngày, 180 đơn, 6 shipper, 2 khu | Không vi phạm | 180 đơn, 71 chuyến, không vi phạm | Đạt |
| C04 | Đơn tồn chuyển sang ngày sau | 2 đơn nhận 19:30, 1 shipper, `Q` = 1, đợt cuối 20:00 | Cuối ngày 1 tồn 1 đơn, giao 08:22 hôm sau, cuối ngày 2 tồn 0 | Tồn 1 rồi 0, giao 08:22 | Đạt |
| C07 | Shipper nghỉ giữa ngày | 2 shipper đi lúc 11:00, một người nghỉ lúc 12:00 khi chưa giao xong | Đơn quay lại hàng chờ, người kia giao lúc 15:10 | Giao 15:10, không mất đơn | Đạt |
| M01 | Dijkstra và A* đúng | Mạng 64 giao lộ, có đường một chiều | Khớp `networkx`, A* xét ít nút hơn | 4.096 cặp khớp, A* xét 48% số nút | Đạt |

## 3.5.3. Giới hạn còn tồn tại

| Mã ca thử | Giới hạn | Khi nào xảy ra | Ảnh hưởng tới Chương 4 |
|---|---|---|---|
| B17 | Hai đơn sát nhau nhưng khác ô làm tròn (11 m) thì không gộp | 7,6% số đơn tháng 10 | Tính dư thời gian dừng, cùng quy tắc cho mọi phương án. Gộp rộng hơn (110 m) thì đề xuất trễ 3,9% thay vì 6,7% |
| C12 | Bộ chạy lại không giao đơn của AOI chưa có trong bản đồ khu | Có AOI mới | Không có: tháng 9 và 10 không có AOI mới |
| D06 | Ngày đầu của dữ liệu dùng tỷ lệ trễ của chính ngày đó làm giá trị khởi đầu | 283 trong 29.746 đơn train | Không đáng kể: bỏ ngày này, PR-AUC trên test là 0,514 thay vì 0,515 |

## 3.5.4. Phụ lục: bảng ca kiểm thử đầy đủ

Mã ca trùng với tên hàm trong `tests/`, ví dụ ca B05 là hàm `test_B05_…`. Ca của bài toán B và bộ chạy lại dùng tốc độ 15 km/h, mỗi điểm dừng 10 phút. Bộ chạy lại dùng hạn giao 4 giờ; ca của bài toán B đặt hạn giao riêng cho từng đơn.

**Bài toán A: phân vùng, chia shipper (`tests/test_bai_toan_A.py`)**

| Mã ca thử | Yêu cầu hoặc quy tắc được kiểm tra | Đầu vào và trạng thái ban đầu | Kết quả mong đợi | Kết quả thực tế | Trạng thái |
|---|---|---|---|---|---|
| A01 | Liệt kê đủ mọi cách chia shipper | (`K`, `Z`) = (13, 2), (6, 3), (13, 5) | `C(K−1, Z−1)` = 12, 10, 495 cách, không trùng, mỗi khu ít nhất 1 người, tổng đúng `K` | 12, 10, 495 cách | Đạt |
| A02 | Cách chia được chọn là tốt nhất | Tải 50/30/20 với 6 shipper; 30 bộ tải ngẫu nhiên cho 3 khu | 3, 2, 1 người; tải lớn nhất mỗi shipper bằng giá trị nhỏ nhất tìm bằng vòng lặp riêng | 3, 2, 1 người; 30/30 bộ khớp | Đạt |
| A03 | Số shipper bằng hoặc ít hơn số khu | 3 khu: 3 shipper, rồi 2 shipper | Mỗi khu 1 người; `THIEU_NANG_LUC` và không gán AOI nào | 1, 1, 1 người; `THIEU_NANG_LUC`, gợi ý giảm `Z` | Đạt |
| A04 | Mỗi AOI thuộc một khu, tải cân bằng, chia hết shipper, chạy lại ra cùng kết quả | 40 AOI ngẫu nhiên; ba cụm 23, 23, 14 đơn. Chia 3 khu, 10 shipper, `β` = 0,15 | Đủ AOI, lệch tải không quá 15%, tổng 10 người | Lệch 13,8% và 15,0%; cụm nhỏ nhận thêm thành 17 đơn | Đạt |
| A05 | Nới `β` khi không cân bằng được | 3 AOI bằng nhau chia 2 khu, lệch ít nhất 33% | Nới từng bước 0,05 đến 0,35, mỗi bước một cảnh báo, vẫn `OK` | `β` = 0,35, 4 cảnh báo, `OK` | Đạt |
| A06 | Không khả thi thì dùng phương án dự phòng | 2 AOI, một AOI chiếm 99% số đơn | Nới đến 0,60 vẫn không được thì dùng K-means, `PHUONG_AN_DU_PHONG` | `β` = 0,60, `PHUONG_AN_DU_PHONG`, đủ 2 AOI và 3 shipper | Đạt |
| A07 | AOI thiếu toạ độ | 5 AOI, 1 AOI thiếu toạ độ | Loại AOI đó kèm cảnh báo `THIEU_TOA_DO`, vẫn chia 4 AOI còn lại | Loại 1, chia 4 AOI | Đạt |
| A08 | AOI mới vào khu gần nhất | 2 AOI chưa có trong bản đồ khu | Khu có tâm gần nhất | Khu 0 và khu 1, đúng khu gần nhất | Đạt |

**Dự báo nguy cơ trễ (`tests/test_du_bao.py`)**

| Mã ca thử | Yêu cầu hoặc quy tắc được kiểm tra | Đầu vào và trạng thái ban đầu | Kết quả mong đợi | Kết quả thực tế | Trạng thái |
|---|---|---|---|---|---|
| D01 | Đặc trưng không dùng thông tin sau lúc nhận đơn | 200 đơn, 5 ngày. Xoá đơn nhận sau 12:00 ngày 4; đổi giờ giao và nhãn của đơn chưa giao lúc đó; đổi mã shipper | Đặc trưng của các đơn nhận trước 12:00 ngày 4 giữ nguyên | 131 đơn × 16 đặc trưng không đổi, sau khi xoá 69 đơn và sửa 9 đơn | Đạt |
| D02 | Số đơn đã nhận và đang tồn | 4 đơn trong một buổi sáng, 2 khu, 4 shipper | Lúc nhận đơn cuối: trạm đã nhận 3, tồn 1; khu đã nhận 2, tồn 1; 0,75 đơn mỗi shipper | 3, 1, 2, 1 và 0,75 | Đạt |
| D03 | Tỷ lệ trễ lịch sử chỉ tính các ngày trước | 3 ngày, mỗi ngày 10 đơn, trễ 4, 1 và 10 đơn | Ngày 3 chỉ thấy 5/20: trạm 0,25; khu 0,325; AOI 0,2875 (hai số sau đã làm mượt) | 0,25; 0,325; 0,2875 | Đạt |
| D04 | K-fold theo thời gian, không xáo trộn | 120 đơn theo thứ tự thời gian, 5 lát | Đơn huấn luyện luôn đứng trước đơn kiểm tra, các lát kiểm tra không chồng nhau | 5 lát đúng thứ tự, huấn luyện trên 20, 40, 60, 80, 100 đơn | Đạt |
| D05 | Thiếu dự báo thì trả NaN | 3 đơn, 1 đơn không có trong bảng `p_o`; rồi chưa có file bảng | NaN đúng đơn đó; NaN cho cả 3 đơn, chương trình không dừng | 0,3, NaN, 0,7; rồi NaN cả 3 đơn | Đạt |
| D06 | Ngày đầu tiên không dùng nhãn của chính ngày đó | 40 đơn một ngày, đổi nhãn các đơn buổi chiều | Đặc trưng của đơn buổi sáng giữ nguyên | 3 đặc trưng tỷ lệ trễ lịch sử bị đổi | Chưa đạt |

**Bài toán B: chia đơn một đợt (`tests/test_bai_toan_B.py`), đợt 08:00, đợt sau 09:00**

| Mã ca thử | Yêu cầu hoặc quy tắc được kiểm tra | Đầu vào và trạng thái ban đầu | Kết quả mong đợi | Kết quả thực tế | Trạng thái |
|---|---|---|---|---|---|
| B01 | Giờ giao và số km khớp tính tay | 2 điểm cùng hướng, cách trạm 3 và 6 km | Giao 08:22 và 08:44, về trạm 09:08, 12 km | Đúng như mong đợi | Đạt |
| B02 | Đơn cùng toạ độ chỉ dừng một lần | 3 đơn, 2 đơn cùng toạ độ | 2 điểm dừng, thời gian dừng tính một lần: giao 08:22 (2 đơn) và 08:44 | Đúng như mong đợi | Đạt |
| B03 | Thứ tự ưu tiên | 5 đơn, năng lực 3 đơn: 1 đơn hạn 08:50, 1 đơn đã quá hạn, 3 đơn còn 2–7 giờ | Chọn đơn hạn 08:50, rồi đơn quá hạn, rồi đơn có `p_o` / số giờ còn lại lớn nhất | Chọn đúng 3 đơn theo thứ tự đó, dời 2 đơn | Đạt |
| B04 | Clarke–Wright khớp ví dụ tính tay | 4 điểm cách trạm 10 km, hai cặp cách nhau 2 km | `Q` = 2: hai chuyến 22 km; `Q` = 4: một chuyến 42 km | 22, 22 và 42 km | Đạt |
| B05 | Không ghép khi làm trễ đơn đang kịp hạn | 2 đơn đi riêng thì kịp, đi chung thì đơn sau trễ 4 phút; 2 shipper | Đề xuất: 2 chuyến, không trễ. Clarke–Wright gốc: 1 chuyến, trễ 1 đơn | Đúng như mong đợi | Đạt |
| B06 | Ràng buộc luôn đúng ở cả 5 phương án | 4 bộ 40 đơn ngẫu nhiên (8 đơn trùng toạ độ), 4 shipper, `Q` = 8, `H` = 200 phút | Mỗi đơn giao hoặc dời đúng một lần; mỗi shipper tối đa một chuyến; không quá `Q`, `H`; đề xuất không làm trễ đơn vốn kịp hạn | 80 chuyến, không vi phạm | Đạt |
| B07 | Nhiều chuyến hơn shipper thì giữ chuyến gấp nhất | 3 đơn ở 3 hướng, cách 20 km, không ghép được vì hạn giao; 1 shipper | Giao đơn có `p_o` = 0,9, dời 2 đơn kia | Đúng như mong đợi | Đạt |
| B08 | Không có shipper, không có đơn | 2 đơn và 0 shipper; 0 đơn và 1 shipper | Dời cả 2 đơn, `THIEU_NANG_LUC`; `OK`, không có chuyến | Đúng như mong đợi | Đạt |
| B09 | Vượt năng lực thì dời đơn ít gấp | 5 đơn, 2 shipper, `Q` = 2 | Giao 4 đơn, dời đơn có `p_o` thấp nhất, `THIEU_NANG_LUC` | Đúng như mong đợi | Đạt |
| B10 | Thứ tự giao so với vét cạn | 20 chuyến ngẫu nhiên, mỗi chuyến 6 điểm | OR-Tools không dài hơn cách ngắn nhất trong 720 cách quá 1% | 20/20 chuyến bằng cách ngắn nhất | Đạt |
| B11 | OR-Tools lỗi thì dùng dự phòng | Giả lập OR-Tools báo lỗi; 4 đơn, 1 shipper; rồi cũng vậy với `Q` = 3 | Láng giềng gần nhất và 2-opt, `PHUONG_AN_DU_PHONG`, giao đủ 4 đơn; `Q` = 3: dời 1 đơn, `THIEU_NANG_LUC`, vẫn ghi nhận đã dùng dự phòng | Đúng như mong đợi | Đạt |
| B12 | 2-opt dừng được khi có đường một chiều | 30 ma trận khoảng cách không đối xứng, 9 điểm | Chạy xong, mỗi điểm đúng một lần | 30/30 ma trận | Đạt |
| B13 | Gõ sai tên phương án | `phuong_an` = "clarke_wright" | Báo `ValueError` kèm các tên hợp lệ | Đúng như mong đợi | Đạt |
| B14 | Giữ thứ tự lúc ghép nếu ít trễ hơn thứ tự TSP | Điểm cách 2 km không gấp, điểm cách 4 km hạn 08:30 | Giao điểm 4 km trước, không trễ | Giao 08:26 và 08:54, không trễ | Đạt |
| B15 | Không chuyến nào quá `Q` đơn, ở cả 5 phương án | `Q` = 3, 2 shipper: 4 đơn cùng toạ độ; rồi 3 chỗ, mỗi chỗ 2 đơn | Tách thành điểm dừng 3 đơn đến hạn sớm nhất và điểm dừng 1 đơn, đi 2 chuyến; giao 2 chỗ, dời chỗ thứ ba | Đúng như mong đợi | Đạt |
| B16 | Có đơn phải dời thì báo thiếu năng lực | 3 chuyến mà có 1 shipper (như B07); 3 đơn, 1 shipper, `Q` = 2; một đơn cách trạm 50 km, đi về 410 phút, quá `H` | Dời 2, 1 và 1 đơn, đều trả `THIEU_NANG_LUC` | Đúng như mong đợi | Đạt |
| B17 | Hai đơn sát nhau là một điểm dừng | 2 đơn cách 2,2 m, làm tròn ra hai toạ độ khác nhau | 1 điểm dừng | 2 điểm dừng | Chưa đạt |

**Giao diện `chia_don`, `tinh_gio_giao` (`tests/test_giao_dien.py`)**

| Mã ca thử | Yêu cầu hoặc quy tắc được kiểm tra | Đầu vào và trạng thái ban đầu | Kết quả mong đợi | Kết quả thực tế | Trạng thái |
|---|---|---|---|---|---|
| G01 | Số liệu trả về đúng, bảng đơn đầu vào không bị sửa | 24 đơn, 3 shipper, `Q` = 8, chờ 5 phút trước khi đi | Mỗi đơn ở đúng một chỗ; số đơn trễ, km, giờ làm khớp khi tính lại bằng `tinh_gio_giao`; có đơn dời thì `THIEU_NANG_LUC` | Giao 18, dời 6, `THIEU_NANG_LUC`; trễ 2 đơn, 42,58 km, hai cách tính khớp | Đạt |
| G02 | Đơn thiếu toạ độ | 3 đơn: đủ; thiếu nhưng có tâm AOI; thiếu cả hai | Đơn thứ hai dùng tâm AOI, loại đơn thứ ba kèm cảnh báo, `THIEU_TOA_DO` | Giao 2, loại 1, `THIEU_TOA_DO` | Đạt |
| G03 | Đơn thiếu `p_o` | 10 đơn, 4 shipper, 5 đơn thiếu `p_o` | Dùng 0,2, có cảnh báo, vẫn `OK`, kết quả như khi điền sẵn 0,2 | Đúng như mong đợi | Đạt |
| G04 | OR-Tools lỗi trong lúc phải dời đơn | 6 đơn còn 12 giờ mới đến hạn, 1 shipper, `Q` = 4; OR-Tools không trả lời giải | Giao 4, dời 2, `THIEU_NANG_LUC`, cảnh báo nói đã dùng 2-opt dự phòng | Đúng như mong đợi | Đạt |

**Bộ đánh giá và bộ chạy lại (`tests/test_chay_lai.py`)**

| Mã ca thử | Yêu cầu hoặc quy tắc được kiểm tra | Đầu vào và trạng thái ban đầu | Kết quả mong đợi | Kết quả thực tế | Trạng thái |
|---|---|---|---|---|---|
| C01 | Lịch các đợt | Đợt gốc 08:00 và 10:30, hết lúc 12:00, đợt phụ mỗi 60 phút | 08:00, 09:00, 10:00, 10:30, 11:30 | Đúng như mong đợi | Đạt |
| C02 | Mỗi đơn giao một lần, shipper chỉ đi tiếp khi đã về trạm | 3 ngày, 180 đơn, 6 shipper, 2 khu, `Q` = 8, `H` = 240 phút | Đơn chỉ được chở sau khi đã tới trạm; không quá `Q`, `H`; không shipper nào đi hai chuyến cùng lúc | 180 đơn, 71 chuyến, không vi phạm | Đạt |
| C03 | Đơn bị dời được giao ở đợt sau | 2 đơn, 1 shipper, `Q` = 1, chờ 5 phút | Giao 08:27 và 09:27, đơn thứ hai ghi 1 lần dời | Đúng như mong đợi | Đạt |
| C04 | Đơn tồn chuyển sang ngày sau | 2 đơn nhận 19:30, 1 shipper, `Q` = 1, đợt cuối 20:00; trường hợp khác: 1 đơn nhận 20:30 | Cuối ngày 1 tồn 1 đơn, giao 08:22 hôm sau, cuối ngày 2 tồn 0; đơn nhận 20:30 cũng giao 08:22 hôm sau | Tồn 1 rồi 0; cả hai đơn giao 08:22 | Đạt |
| C05 | Giới hạn số shipper, chạy lại ra cùng kết quả | 60 đơn, 6 shipper, 2 khu; `K` = 3 rồi `K` = 1 | Dùng 3 người; giữ 2 người để mỗi khu có 1; cùng seed thì cùng kết quả | 3 và 2 người; hai lần chạy giống nhau | Đạt |
| C06 | Chỉ điều shipper trong giờ làm | 6 shipper, giờ làm 10:00–15:00 | Không chuyến nào xuất phát ngoài giờ làm | 41 chuyến, từ 10:00 đến 15:00 | Đạt |
| C07 | Shipper nghỉ giữa ngày | 2 đơn ở hai hướng, cách 15 km; 2 shipper cùng đi 11:00; một người nghỉ lúc 12:00 | Đơn của người nghỉ quay lại hàng chờ, người kia giao lúc 15:10; mỗi đơn giao một lần | Giao 12:10 và 15:10, cùng một người, đúng ở cả 6 seed | Đạt |
| C08 | Tách và tính lại chuyến thật | Nhận hàng 08:00, 08:06 và 10:00, chờ 5 phút | 2 chuyến; giao 08:33, 08:33, 10:19; 8 km | Đúng như mong đợi | Đạt |
| C09 | Xếp lại thứ tự giao, giữ cách chia đơn (đối chứng 2b) | Một chuyến thật giao các điểm cách 6, 2, 4 km | Từ 16 km còn 12 km; shipper, chuyến và đơn không đổi | 16 còn 12 km, không đổi | Đạt |
| C10 | Chỉ số: đơn chưa giao tính là trễ, đếm được chuyến dùng dự phòng | 4 đơn: 2 đúng hạn, 1 trễ 30 phút, 1 chưa giao; thêm một lượt chạy lại khi OR-Tools lỗi | Tỷ lệ trễ 50%, tổng giờ trễ 0,5, chưa giao 1; lượt thêm: mọi chuyến được đếm là dùng dự phòng | Đúng như mong đợi | Đạt |
| C11 | Giờ làm suy từ nhật ký | 2 shipper, 3 đơn, 1 đơn giao sang ngày sau | S1 có mặt từ đầu ngày đến 15:00; S2 từ 14:00 đến 16:00 | Đúng như mong đợi | Đạt |
| C12 | Đơn của AOI mới vẫn được giao | 2 đơn, 1 đơn thuộc AOI chưa có trong bản đồ khu | Giao cả 2 đơn | Giao 1 đơn, đơn kia tính là trễ | Chưa đạt |
| C13 | Tồn cuối ngày gồm cả đơn nhận sau đợt cuối | 2 khu, 2 ngày; ngày 1 khu D có 1 đơn nhận 20:30, sau đợt cuối 20:00 | Cuối ngày 1 khu D tồn 1 đơn, khu T không tồn; cuối ngày 2 không còn tồn | Đúng như mong đợi | Đạt |

**Bản đồ đường (`tests/test_ban_do.py`)**

| Mã ca thử | Yêu cầu hoặc quy tắc được kiểm tra | Đầu vào và trạng thái ban đầu | Kết quả mong đợi | Kết quả thực tế | Trạng thái |
|---|---|---|---|---|---|
| M01 | Dijkstra và A* đúng | Mạng 64 giao lộ, khoảng 1/4 số đoạn một chiều, mọi cặp nút | Độ dài khớp `networkx`, đường trả về đi được, A* xét ít nút hơn | 4.096 cặp khớp, A* xét 48% số nút của Dijkstra | Đạt |
| M02 | Không có đường đi | Một nút không có đường tới | Vô cực và đường rỗng; ma trận dùng đường chim bay × 1,4 | 5,160 km = 1,4 × 3,686 km | Đạt |
| M03 | Ma trận khoảng cách đường thật | 12 điểm, gọi hai lần | Khớp `networkx` theo cả hai chiều; phần đã lưu cho cùng kết quả với tính từ đầu | Lệch 0,000 m; 55/66 cặp có chiều đi khác chiều về | Đạt |
| M04 | Bài toán B dùng khoảng cách đường | 5 đơn, 2 shipper, `Q` = 3 | Km của chuyến bằng tổng các đoạn đường ngắn nhất theo thứ tự giao | 13,642 và 6,118 km, khớp | Đạt |

---

## Việc còn lại của W2 (không đưa vào tiểu luận)

- **`main.py`:** ca chạy một kịch bản nhỏ từ đầu đến cuối, ca sai tham số, ca có AOI mới. Muốn giao đơn của AOI mới thì `main.py` gán khu bằng `gan_khu_gan_nhat` trước khi gọi `chay_lai` và trả `NGOAI_KHU`. Kiểm tra trước hai đầu vào mà phần thuật toán chưa báo riêng (dừng với `ValueError`): ít AOI hơn số khu, ngày có ít shipper hơn số khu.
- **Ghi nhật ký và web demo:** mỗi phần ít nhất một ca luồng thường và một ca thiếu dữ liệu.
- **README:** sau khi có `main.py`, kiểm tra người chấm chạy lại được một ca kiểm thử và một kịch bản chỉ bằng README.
- **Khi sửa một giới hạn ở mục 3.5.3:** ca tương ứng sẽ báo hỏng (`XPASS(strict)`). Lúc đó bỏ dòng `@pytest.mark.xfail` phía trên ca và đổi trạng thái trong bảng thành "Đạt".
- `pytest` in `54 passed, 3 xfailed` chứ không phải 52 ca: ca B06 chạy riêng cho 5 phương án, và `test_smoke.py` có thêm một ca thử nạp mô-đun.
