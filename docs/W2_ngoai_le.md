# Xử lý ngoại lệ 

Các hàm trong `src/ngoai_le.py` được kiểm tra độc lập với bộ giải của TN. Mô-đun `src.replay` gọi bước chuẩn bị dữ liệu trước khi phân công.

## Quy tắc

| Tình huống | Xử lý | Trạng thái |
|---|---|---|
| Thiếu xác suất trễ | Tra lịch sử AOI, sau đó dùng tỷ lệ trễ chung của trạm | OK kèm cờ nguồn |
| Thiếu hoặc sai tọa độ | Dùng tâm AOI hợp lệ. Nếu không có, cách ly và ghi lý do | THIEU_TOA_DO |
| AOI chưa phân vùng | Chọn tâm khu gần nhất. Nếu không có tâm hợp lệ, chuyển quản lý | NGOAI_KHU |
| Quá tải | Ưu tiên đơn gấp, dời phần vượt sức chứa và ghi cảnh báo | THIEU_NANG_LUC |
| Quá thời gian giải | Dùng phương án tham lam khi nhận TimeoutError | PHUONG_AN_DU_PHONG |
| Không cân bằng được tải | Nới beta từng bước 0,05, tối đa 10 lần và không quá 1 trong bản thử | OK kèm cảnh báo nếu thành công |
| K nhỏ hơn Z | Trả về trước khi gọi hàm gán, yêu cầu giảm số khu | THIEU_NANG_LUC |

`chuan_bi_don` nhận mã AOI dạng chuỗi và tọa độ theo thứ tự vĩ độ, kinh độ. Kết quả gồm bảng đơn hợp lệ, bảng cách ly và danh sách sự kiện. Xác suất 0 hợp lệ. Khi dùng lịch sử, cờ nguồn là `DUNG_TY_LE_LICH_SU_AOI` hoặc `DUNG_TY_LE_TRAM`. Chỉ khi cả ba nguồn xác suất đều thiếu hoặc ngoài [0, 1], hàm mới cách ly vì lý do `THIEU_CA_LICH_SU_CHO_XAC_MINH`. Replay truyền tỷ lệ trạm tính trên đơn lịch sử đã hoàn tất.

`chon_theo_suc_chua` áp dụng cho một khu. Bộ chia tạm kiểm tra tiếp thời lượng tuyến. Bộ giải ngoài phải chuyển mã hết giờ thành TimeoutError để kích hoạt dự phòng. `thu_phan_vung` dành cho bước tích hợp bài toán A, nhận None khi không khả thi.

## Kiểm tra từ thư mục gốc

```bash
python -m pytest tests/test_ngoai_le.py -q
python -X utf8 -m src.ngoai_le
```

Tệp `data/sample/delivery_sh_toa_do_loi.csv` có 37 điểm cách tâm Thượng Hải trên 100 km. Ca thử không truyền tâm AOI thay thế và phải phát hiện 37/37 điểm. Kiểm tra độc lập trên mẫu 1.163 đơn trạm 42 không được gắn cờ sai tọa độ.

`ghi_nhat_ky` ghi nối vào `outputs/logs/ngoai_le.jsonl` tính từ gốc kho mã nguồn, trừ khi truyền đường dẫn riêng. Lệnh kiểm tra tọa độ ghi nối vào `outputs/logs/kiem_tra_toa_do.jsonl`, dùng đợt 0 để đánh dấu kiểm tra đầu vào. Mỗi lần chạy thêm một nhóm sự kiện.
