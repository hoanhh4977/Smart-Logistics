# W2 – Kiểm thử khung Tân Bình

Chạy từ gốc repo theo [hướng dẫn Replay](W2_replay.md). Dùng python -X utf8 -m pytest tests/test_khung.py -v để chạy riêng K01–K40. Các mã tương ứng tiền tố hàm, gồm 74 lượt với tham số. Bộ tests/test_ngoai_le.py thêm 19 lượt, tests/test_smoke.py có 1 lượt. Khi thiếu bất kỳ tệp nào trong sáu tệp riêng, hai lượt K13 được bỏ qua.

| Mã ca thử | Yêu cầu hoặc quy tắc | Đầu vào và trạng thái ban đầu | Kết quả mong đợi | Kết quả thực tế | Trạng thái |
|---|---|---|---|---|---|
| K01 | Gộp điểm, hạn 4 giờ | Hai đơn cùng GPS, hạn lệch 1 giây, hai bộ chia | Cùng giờ giao, chỉ một đơn trễ | 08:13:36, một đơn trễ ở mỗi phương án | Đạt |
| K02 | Chốt theo giờ đi | 08:00 chờ 7,6 phút, nhận đúng mốc và sau 1 giây | Tách làm hai chuyến | 08:07:36 nhận 1 đơn, chiều nhận đơn sau | Đạt |
| K03 | Dời qua đêm | Q bằng 1, hai đơn chiều và hai đơn sau giờ cuối hôm sau | Dời một, giao hôm sau, hai đơn chờ | Tồn về 0, hai đơn chưa đến lượt | Đạt |
| K04 | W1 đọc JSON | Hai đơn thuộc hai khu | Trả đúng mã, từ chối khu sai | Khu 0,1 đúng đơn, khu 9 báo KeyError | Đạt |
| K05 | KB3 | 10 người, nghỉ 10% và 20%, seed 0–4 | Nghỉ 1 hoặc 2, không giao khi nghỉ | Đúng số, cùng seed tái lập | Đạt |
| K06 | Không trùng chuyến | Hai lịch đồng thời, một người cùng khu | Lượt sau phải dời | Dời một rồi giao chiều | Đạt |
| K07 | Đảo giờ | R03 chờ 61,5 và 27,2 phút | Giữ mã đợt và sắp giờ đi | Đợt 2 trước 1, đợt 1 đi 09:01:30 | Đạt |
| K08 | Lỗi tọa độ | Hai đơn thiếu vĩ độ, một có tâm | Thay một, cách ly một | Một giao, một cách ly, hai sự kiện | Đạt |
| K09 | Hết giờ | Giả lập TimeoutError và RuntimeError | Chỉ dự phòng khi hết giờ | Giao 2 bằng dự phòng, lỗi lập trình được báo | Đạt |
| K10 | Bảo toàn mã | Một đơn bị mất hoặc lặp trong danh sách dời | Từ chối cả hai | Hai ValueError | Đạt |
| K11 | Phân người | 13 hoặc 1 người cho hai khu | Chia 7/6 hoặc từ chối | 7/6 và báo K nhỏ hơn Z | Đạt |
| K12 | Sức chứa | Hai điểm có 2 và 1 đơn | Q bằng 2 tách tuyến, Q bằng 3 ghép | Hai tuyến rồi một tuyến | Đạt |
| K13 | Dữ liệu thật | Train, validation, hai phương án ngày đầu | 450 AOI, 48 lịch, 96 lượt, cân đối từng lượt | Đúng số lượng, không truyền nhãn thật cho bộ chia | Đạt |
| K14 | CLI | main mặc định và KB3 với val | Phân tích đủ tùy chọn một lần | Đúng tập, phương án, ngày và tỷ lệ | Đạt |
| K15 | Khoảng ngày | Hai biên, đảo ngày, khoảng rỗng | Lấy hai biên, từ chối hai lỗi | Đúng ba trường hợp | Đạt |
| K16 | Khoảng cách | Hai đơn cùng điểm, mỗi chiều 1,5 km | Tổng 3 km, 0,3 giờ | Cả hai bộ chia khớp | Đạt |
| K17 | Bộ giải | Trả k_w và danh sách người | Ghi nhận và kiểm tra người có mặt | Từ chối sai số hoặc sai người | Đạt |
| K18 | KB3 | K_D sai | Báo lỗi trước khi chọn người | ValueError | Đạt |
| K19 | Đường một chiều | Đi 1 km, về 20 km | Dời khi quá thời lượng | Không chọn tuyến | Đạt |
| K20 | H độc lập độ dài đợt | Chuyến 6 giờ, đợt 5 giờ, chờ 7,6 phút | Giao khi H bằng 360, dời khi H bằng 359 | Hai bộ chia đúng, người bận không nhận chuyến kế | Đạt |
| K21 | Giờ về | Lịch thiếu H_w, đi 20 giờ 57 | Về sau 21 giờ theo giả định thử | Về 21 giờ 03 | Đạt |
| K22 | H không hợp lệ | 0, âm, NaN, vô cực | Từ chối | 4 lỗi đúng dự kiến | Đạt |
| K23 | Đối chiếu k | Bộ giải giả lập, thay lambda và nhóm M | So sánh mọi k từ cận dưới | Chọn được k lớn hơn cận dưới khi điểm thấp hơn | Đạt |
| K24 | Lịch trạm | Đơn đúng mốc, sau mốc và sau lượt cuối | Chốt trước khi chờ, có đợt phụ, tính trễ đơn chưa giao | Hai giờ giao đúng, 1 đơn trễ | Đạt |
| K25 | CLI lịch trạm | Tệp dự báo và cấu hình tự tạo | Đọc H theo phương án, λ chỉ cho phân cụm | Sáu cấu hình khớp | Đạt |
| K26 | CLI 3c24245 | Sáu phương án và tùy chọn trạm cũ | Đọc tên mới, từ chối --tram | Đạt cả sáu lượt | Đạt |
| K27 | Cách làm thật | Hai ngày giả lập, chọn ngày đầu | Hai đơn trễ thật, không trễ khi tính lại, từ chối KB3 | Đúng ba điều kiện | Đạt |
| K28 | W1 lịch trạm | Hai khu, có đợt rỗng | Đọc đúng đợt và bảo toàn kết quả TN | Khớp kết quả đối chiếu | Đạt |
| K29 | Thu hồi KB3 | Shipper nghỉ, đơn dời | Phân biệt kế hoạch và giao cuối | Không đếm trùng | Đạt |
| K30 | Báo cáo cũ | Thiếu dot | Báo lỗi rõ nguyên nhân | ValueError | Đạt |
| K31 | Đồ thị có hướng | GraphML tự tạo | Đúng khoảng cách hai chiều và tuyến | 150 m và 200 m | Đạt |
| K32 | Từ chối cấu hình sai | 14 biến thể tốc độ, phục vụ, Q và chờ | Báo ValueError kèm khu | 14 lượt đạt | Đạt |
| K33 | Tốc độ biên | 5 và 40 km/h, chờ 120 phút | Xuất phát 10 giờ, bỏ qua t_cb | Hai tốc độ hợp lệ | Đạt |
| K34 | Ghi lại báo cáo | Cùng thư mục, hai lần ghi có ngoại lệ | JSONL khớp JSON, không nhân đôi | Khớp cả hai nhật ký | Đạt |
| K35 | Tồn nhiều đợt | Q = 1, hai ngày, hai bộ chia | Dời hai lần, giao đúng giờ chốt, đơn sau mốc cuối chờ | Bốn đơn giao, một đơn chờ | Đạt |
| K36 | Dữ liệu tương lai | Đảo nhãn trễ và xóa giờ giao thật | Kế hoạch khung khu gốc giữ nguyên | Hai báo cáo bằng nhau | Đạt |
| K37 | Tham số B | Mặc định, tệp mới và H từ CLI | Đúng thứ tự ưu tiên, từ chối λ âm | Khớp notebook 09 | Đạt |
| K38 | Điểm quá tải | Một shipper, Q = 1, hai đơn cùng điểm | Đề xuất giữ đủ hai mã đơn | Không lập chuyến và dời cả hai | Đạt |
| K39 | Ưu tiên | Một đơn về sớm và một đơn gấp, Q = 1 | Đề xuất lấy đơn gấp, bản gốc lấy đơn sớm | Hai lựa chọn khác nhau đúng quy tắc | Đạt |
| K40 | Đổi tên | clarke_wright qua hai điểm vào | Báo lỗi tham số | Cả hai trả mã 2 | Đạt |
| NL | Ngoại lệ | Các ca tests/test_ngoai_le.py | Đúng cờ, đơn dời, nới beta, dự phòng và log | 19 lượt đạt | Đạt |
| SM | Import | Mô-đun dùng chung | Nạp được giao diện | Import thành công | Đạt |

Có thư viện OSM và sáu tệp dữ liệu thì 94 lượt đạt. Khi thiếu dữ liệu riêng, 92 lượt đạt và 2 lượt K13 bỏ qua. Thiếu osmnx thì K31 được bỏ qua thêm.

### Đối chiếu với các ca replay và Clarke–Wright cũ

| Phạm vi cũ | Ca hiện tại | Điều chỉnh theo Tân Bình |
|---|---|---|
| Bảo toàn, giao sớm, sức chứa, tồn, sau đợt cuối | K01–K03, K10, K12, K19–K21, K35 | Hạn 4 giờ, Q theo đơn, phục vụ theo điểm, H bao gồm chiều về |
| KB3, W1, nhật ký | K04–K05, K18, K28–K30, K34 | Phân biệt đơn dời và đơn thu hồi, giữ cả đợt rỗng |
| GPS, quá giờ giải, thiếu năng lực | K08–K09, K17, K35 và tests/test_ngoai_le.py | Tâm trạm từ cấu hình, có kiểm tra dự phòng trong khung khu gốc |
| Giờ thực tế và bộ mẫu cũ | K13, K25, K36 | Bỏ mốc 776 đơn LaDe. Kiểm tra tách dữ liệu và trường hợp giao hết bằng dữ liệu tự tạo |
| Trạm, lịch, tốc độ, mốc đi | K02, K07, K14, K21–K22, K26, K32–K33 | Chỉ dùng TB. Đọc tham số theo khu, chấp nhận giờ đi vượt khung nếu vẫn trong ngày |

## Khung cũ theo khu gốc – Chạy thử validation với H bằng 360 phút, seed 0

Mỗi lần chạy có 9.558 đơn, 29 ngày, 2.784 lượt và 0 đơn cách ly. Đã kiểm tra giới hạn chuyến, sức chứa, thời gian nhận, giao, về và đối chiếu số đơn trễ từ nhật ký.

| Phương án | Đã giao | Tồn | Chưa đến lượt | Đã giao trễ | Tổng km |
|---|---:|---:|---:|---:|---:|
| Chia tạm KB1 | 9.244 | 306 | 8 | 6.087 | 22.972,936 |
| Clarke–Wright KB1 | 9.495 | 55 | 8 | 4.621 | 14.967,919 |
| Clarke–Wright KB3 nghỉ 10% | 9.387 | 163 | 8 | 5.034 | 14.474,236 |
| Clarke–Wright KB3 nghỉ 20% | 9.259 | 291 | 8 | 5.551 | 13.639,703 |

Đây là số liệu thử khung với lịch từng khu gốc. Cần xác nhận quy định kết thúc ngày và tích hợp bộ giải TN trước đánh giá chính thức.


## Lịch trạm 3c24245 trên val, seed 0, 2-opt

Kết quả kiểm tra tích hợp với sáu tệp đầu vào, H = 360 phút, khoảng cách chim bay. Dùng lịch sử train khi chưa có dự báo. Không dùng các giá trị này thay kết quả thực nghiệm chính thức của notebook 09.

| Kịch bản | Số đơn giao | Đơn trễ | Lượt thu hồi | Tổng km |
|---|---:|---:|---:|---:|
| KB1 nghỉ 0% | 9558 | 665 | 0 | 14114.895 |
| KB3 nghỉ 10% | 9558 | 855 | 61 | 14133.451 |
| KB3 nghỉ 20% | 9558 | 1196 | 137 | 14082.175 |

Mỗi lần có 870 bản ghi theo đợt và khu. Đối chiếu don_da_giao với mã chuyến cuối trong don.jsonl cho thấy 9.558 đơn duy nhất ở cả ba lần chạy.
