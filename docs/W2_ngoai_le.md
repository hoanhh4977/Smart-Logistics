# W2 · Xử lý ngoại lệ ngày 18/12/2026

Áp dụng cho bản LaDe tại commit 147059f. Chép hai file Python vào đúng thư mục src và tests, giữ nguyên các file của TN. Mở Terminal tại Smart-Logistics-W2 và dùng môi trường Python của W2.

```powershell
python -m pytest tests/test_ngoai_le.py -v
python -X utf8 -m src.ngoai_le
```

Kỳ vọng 16 kiểm thử mới đạt. Lệnh thứ hai thử 37 đơn thật có tọa độ sai, không cung cấp tâm AOI thay thế. Kết quả kỳ vọng là THIEU_TOA_DO cho cả 37 đơn. Tệp outputs/logs/kiem_tra_toa_do.jsonl ghi nối mỗi lần chạy. Đợt 0 chỉ đánh dấu kiểm tra đầu vào. Không commit outputs.

## Cách ghép vào vòng lặp của W2

1. Trước phân vùng, dùng thu_phan_vung với hàm thử gán của TN. Nếu K < Z, trả THIEU_NANG_LUC và yêu cầu giảm Z. Nếu không khả thi, hàm thử gán phải trả None để nới beta mỗi lần 0,05. Mặc định tối đa 10 lần và beta không vượt 1, đây là giới hạn tạm để tránh lặp vô hạn.
2. Với mỗi trạm, đưa đơn mới và đơn tồn đã bỏ trùng vào chuan_bi_don. Dùng khóa aoi_id dạng chuỗi, tâm theo thứ tự lat, lng. Kết quả gồm DataFrame dùng được, DataFrame cách ly và danh sách sự kiện. Truyền tâm thành phố nếu cần lọc điểm quá xa. Kiểm thử dùng tâm tham chiếu Thượng Hải (31.2304, 121.4737), bán kính 100 km theo data/README.md. Đổi tâm khi chạy thành phố khác.
3. Tọa độ sai được thay bằng tâm AOI nếu có, nếu thiếu cả hai thì cách ly. AOI mới về khu gần nhất. Thiếu nguy cơ trễ thì dùng tỷ lệ lịch sử AOI. Không dùng dữ liệu tương lai. Khi thiếu cả lịch sử, tạm cách ly, ghi cờ THIEU_CA_LICH_SU_CHO_XAC_MINH. Mã OK kèm cờ theo quy ước thiếu p_o, phải đọc cả bảng cách ly. Chờ TN chốt quy tắc thay thế.
4. Tách đơn theo khu. Với phương án đề xuất, gọi chon_theo_suc_chua trước bước tối ưu nếu TN chưa chọn đơn. Truyền hạn giao, giờ đợt sau dưới dạng Timestamp đầy đủ ngày và năm thống nhất. Hàm trả trạng thái, đơn chọn, danh sách dời và cảnh báo cho quản lý. Khi ghép vào replay, lấy lại bản ghi gốc theo order_id, tăng số lần dời đúng một lần khi chốt đợt. Không chạy bước chọn hai lần.
5. giai_co_du_phong nhận hàm không đối số và phương án tham lam tính sẵn của TN. Khi bộ giải báo hết giờ bằng mã trạng thái, bộ điều hợp cần chuyển mã đó thành TimeoutError. W2 không tự xây dựng tuyến, không tự kiểm tra thời lượng H_w trong mô-đun này.
6. Gọi ghi_nhat_ky với danh sách sự kiện và các tham số tram, ngay, dot. Lưu riêng cảnh báo của từng giai đoạn để giữ được nhiều ngoại lệ trên một đơn. Cảnh báo quản lý là bản ghi, chưa gửi thông báo bên ngoài.

## Phạm vi đã kiểm tra

16 ca mới gồm dữ liệu đầu vào, sức chứa, đường dự phòng khi quá giờ, điều chỉnh beta và ghi nhật ký. Hai ca đọc CSV gốc của nhóm, các ca còn lại dùng đầu vào kiểm thử có kiểm soát. Ca 1.163 đơn trạm 42 chỉ xác minh không bị gắn THIEU_TOA_DO. Chưa chạy toàn bộ thuật toán A, B hoặc tích hợp giao diện W1.

## Nhật ký AI

ChatGPT, W2, 18/12/2026. Cùng một yêu cầu cho mã nguồn và kiểm thử, ghi nguyên văn ở đầu hai file Python. Các quyết định tạm nêu trên do AI đề xuất. Cần đối chiếu với TN khi ghép vào src/replay.py.
