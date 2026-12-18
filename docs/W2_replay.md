# Chạy lại các đợt giao hàng LaDe

Mô-đun `src.replay` kiểm tra luồng điều phối tại một trạm, một khu. Dữ liệu mẫu nằm trong `data/sample/delivery_sh_tram42_0701_0703.csv`. Ngày 01/07 cung cấp lịch sử của 387 đơn. Ngày 02–03/07 có 776 đơn để chạy lại. Thời gian trong CSV chỉ có tháng và ngày. Năm 2000 được dùng làm mốc tính thời gian nội bộ.

## Chạy từ thư mục gốc

Đặt tệp riêng của TN tại `data/processed/tham_so.json` hoặc truyền `--tham-so` kèm đường dẫn. Không đưa tệp lên Git. Dùng `--tep` để chọn CSV cùng định dạng và kỳ mẫu nếu đổi trạm. Kiểm thử tự động dùng dữ liệu cấu hình giả lập.

```bash
python -m pytest -q
python -X utf8 main.py --tram 42 --phuong-an tiet_kiem --kich-ban KB1
python -X utf8 -m src.replay --phuong-an tiet_kiem --kich-ban KB3 --nghi 0.1 --seed 0
python -X utf8 -m src.replay --phuong-an tiet_kiem --kich-ban KB3 --nghi 0.2 --seed 0
```

## Quy ước mô phỏng

Giờ xuất phát bằng `bat_dau` cộng `t_cho_phut` của từng đợt, giữ dấu và làm tròn đến giây. Bỏ qua `t_cb_phut`. W2 chốt đơn tại giờ xuất phát, tính độ gấp từ mốc này và yêu cầu về trạm trước hoặc đúng mốc sớm hơn giữa `ket_thuc` và giờ đi đợt sau. Hạn giao tính từ lúc nhận đơn. Đơn nhận sau chuyến cuối chuyển sang sáng hôm sau hoặc nằm trong `chua_den_dot` nếu hết kỳ.

Dùng tọa độ hub, Q, v_kmh và t_dv_phut chia 60 để tính thời gian theo giờ. Số shipper dựa trên mã người giao có mặt theo ngày trong CSV. K trong tệp chỉ để tham khảo. KB3 lấy mẫu nghỉ từ 12 giờ theo seed, mặc định 10%. Dùng `--mau-tam` để kiểm thử riêng với lịch cũ. Chỉ chế độ này cho phép chỉnh `--gio`, `--v`, `--t-dv`, `--q`.

## Phương án

`tiet_kiem` dùng Clarke–Wright song song. Sau bước chọn theo sức chứa, mỗi đơn khả thi tạo một tuyến. Với trạm 0, mức tiết kiệm là d(0,i) + d(0,j) − d(i,j). Xét từ lớn đến nhỏ và chỉ ghép hai đầu của hai tuyến khác nhau khi tiết kiệm dương, đủ sức chứa và kịp quay về. Nếu thiếu shipper, ưu tiên tuyến chứa đơn được xếp trước. Tính trễ khi hoàn tất phục vụ từng điểm.

`de_xuat` vẫn dùng bộ chia tạm của W2. Các phương án khác và KB2, KB4–KB6 chưa tích hợp. Kết quả một khu chỉ dùng để kiểm tra luồng.

## Luồng và điều kiện kiểm tra

1. Mỗi đợt chỉ nhận đơn đã về trạm và chưa xử lý, sau đó ghép với đơn tồn. Hạn giao bằng thời điểm nhận cộng 3 giờ.
2. Xử lý ngoại lệ theo [quy tắc W2](W2_ngoai_le.md). Tính lại thời gian còn đến hạn. Ưu tiên đơn sẽ trễ nếu dời, rồi xét mức phạt và số lần đã dời.
3. Bộ chia tạm thử shipper theo thứ tự ngẫu nhiên, kiểm tra Q và thời gian đi, phục vụ, quay lại trạm. Khi dùng bộ giải ngoài, truyền `bo_giai` có chữ ký `chia_don` trong `src/interfaces.py`. Nếu bộ giải báo TimeoutError, dùng phương án tham lam dự phòng.
4. Mỗi đơn đi vào đúng một tuyến hoặc danh sách dời. Đơn dời tăng bộ đếm một lần và chuyển sang đợt kế tiếp, kể cả qua đêm. Đơn đến sau đợt cuối kỳ được lưu riêng trong `cho_dot_dau`.

Mỗi đợt phải thỏa **tồn đầu + đơn mới = đã giao + tồn cuối + cách ly mới**. Kiểm thử chuyển tồn qua đêm đặt Q = 4 riêng cho ca thử quá tải. Không cộng dồn tồn cuối của nhiều đợt.

## Nhật ký và giao diện W1

Mỗi lần chạy in thư mục trong `outputs/logs/` theo nguồn cấu hình, trạm, phương án, kịch bản, tỷ lệ nghỉ và seed. Chạy lại cùng tên sẽ ghi đè. Xem `bao_cao.json`, `dot.jsonl` và `ngoai_le.jsonl`. Kiểm tra tổng đầu vào bằng tổng đã giao, tồn, cách ly và chưa đến đợt. Số đơn trễ chỉ tính trên đơn đã giao.

W1 đọc `bao_cao.json` thành đối tượng Python rồi gọi `lay_ket_qua(bao_cao, "07-02", 1, 1)`. Ngày theo MM-DD, đợt đánh số từ 1, khu mẫu là 1. Kết quả theo `KetQuaDot`. Nếu không có ngày, đợt hoặc khu tương ứng, hàm báo `KeyError`.
