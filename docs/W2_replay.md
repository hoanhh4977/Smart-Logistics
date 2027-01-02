# W2 – Chạy lại trên dữ liệu GHN Tân Bình

## Cài đặt

Dùng bản main 3c24245. Giải nén gói cập nhật W2 vào bản sao riêng của thư mục có main.py. Giữ cấu trúc src/, tests/, docs/. Cài môi trường theo README của repo và đặt sáu tệp riêng của TB trong data/processed/. Chạy từ gốc repo bằng Python 3.11 trở lên. Không đưa dữ liệu hoặc outputs/ lên Git.

- Sáu tệp cần có gồm don.parquet, tham_so.json, tram.csv, shipper_ngay.csv, phan_vung.json và khu_de_xuat.csv.
- Đặt thêm nguy_co_tre.parquet của notebook 08 và tham_so_B.json của notebook 09 khi có. Khi thiếu dự báo, chương trình dùng tỷ lệ trễ AOI rồi tỷ lệ trạm từ train. Khi thiếu tham số B, dùng H bằng 360 phút (240 cho khong_do_gap), λ bằng 0,03 chỉ cho gmm và kmeans theo kết quả notebook 09. Báo cáo ghi nguồn qua co_bang_du_bao, co_tham_so_B và so_don_dung_lich_su.
- Trong quá trình phát triển luôn chỉ định --tap val. Mặc định test tháng 10 dành cho đánh giá cuối. Dùng --tu-ngay và --den-ngay theo năm 2000 của Parquet, lấy cả hai biên. Chạy khoảng ngắn bắt đầu với tồn bằng 0.

## Cập nhật cho 3c24245

Trạm TB được chọn sẵn. Lịch trạm dùng mã dispatch.py của TN. Tệp tham_so_B.json mới có H_phut, Z và so_sanh theo từng phương án. Ví dụ so_sanh.gmm gồm H_phut và lam. Tùy chọn --h-phut có ưu tiên cao hơn tệp. Dùng --phuong-an gmm để chạy lại hướng phân cụm. Không dùng tên clarke_wright từ phiên bản cũ.

## Lịch trạm của TN (mặc định)

```powershell
python -X utf8 -m pytest -q
python -X utf8 main.py --tap val --phuong-an thuc_te --kich-ban KB1
python -X utf8 main.py --tap val --phuong-an kmeans --kich-ban KB1 --tu-ngay 2000-09-01 --den-ngay 2000-09-02
python -X utf8 main.py --lich tram --tap val --phuong-an de_xuat --kich-ban KB1 --tu-ngay 2000-09-01 --den-ngay 2000-09-02
python -X utf8 main.py --lich tram --tap val --phuong-an de_xuat --kich-ban KB1
python -X utf8 main.py --lich tram --tap val --phuong-an de_xuat --kich-ban KB3 --nghi 0.1 --seed 0
python -X utf8 main.py --lich tram --tap val --phuong-an de_xuat --kich-ban KB3 --nghi 0.2 --seed 0
```

W2 gọi chay_lai của TN. Hàm chay_tram dùng tach_chuyen, dot_tram và uoc_luong_t_cho trên train. Ba mốc gốc là 08:00, 09:15 và 14:45. Đợt dài thêm lượt mỗi giờ trước 21:00. Chốt đơn tại đầu đợt, xuất phát sau t_cho. H không gồm chờ. Q tính theo phân vị 95 số đơn mỗi chuyến của train, bằng 22 trên bộ dữ liệu đã thử. Chia người theo phan_bo_shipper của TN. KB3 đưa đơn chưa giao của người nghỉ về hàng chờ theo logic TN.

- de_xuat ghép tuyến bằng Clarke–Wright có xét hạn giao và mức ưu tiên. khong_do_gap dùng bản nguyên gốc. gmm và kmeans phân cụm trước rồi chèn theo độ gấp. Chỉ hai phương án này dùng lambda. Các lựa chọn còn lại gồm xoay_vong, khong_p_o, muc_tran và thuc_te.
- thuc_te chỉ chạy KB1. bao_cao.json chứa gio_thuc_te theo thời điểm giao gốc và tinh_lai theo bộ đánh giá TN. don.jsonl ghi hai mốc từng đơn. Không giả lập nghỉ cho lịch sử thật.
- muc_tran dùng nhãn trễ thật giới hạn trong [0,02, 0,98] như notebook 09. Chỉ dùng làm đối chứng mức trần. khong_p_o dùng tỷ lệ trễ trung bình của train. Cả hai chạy qua bộ giải de_xuat.
- Mặc định dùng 2-opt như notebook 10 và khoảng cách mặc định của dispatch. Có thể chọn --tsp ortools, có dự phòng 2-opt theo TN.
- Đọc outputs/logs/TB_tram_.../bao_cao.json, dot.jsonl, don.jsonl, chuyen.jsonl và ngoai_le.jsonl. Các bản ghi đợt 0 của chuyen.jsonl là tồn cuối ngày. Số trễ theo tong_hop bao gồm đơn chưa giao cuối kỳ. Đơn cách ly được báo riêng. Chạy lại cùng tên sẽ ghi đè nhật ký.
- Khi dự báo thiếu, kết quả chỉ dùng kiểm tra tích hợp. Dữ liệu và kết quả đối chiếu test của TN cần được đánh giá riêng.

## Lịch khu gốc để tái hiện khung W2 cũ

```powershell
python -X utf8 main.py --lich khu_goc --tap val --phuong-an de_xuat --kich-ban KB1 --h-phut 360
```

Hàm thử đã đổi tên thành chay_lai_khung. Chỉ chế độ này dùng 8 lịch R01–R08, chốt đơn lúc xuất phát và gọi bộ tiết kiệm cũ trong src/tiet_kiem.py khi chọn de_xuat. Ở chế độ này KB3 cho hoàn tất chuyến đang chạy, số trễ chỉ tính trên đơn đã giao. Không đối chiếu trực tiếp hai tỷ lệ trễ.

## W1 tra cứu lịch trạm

Chạy lại mô phỏng để tạo nhật ký đợt. Nếu cần giữ nhật ký cũ, sao lưu thư mục kết quả trước khi chạy.

```powershell
python -X utf8 main.py --lich tram --tap val --phuong-an de_xuat --kich-ban KB1 --tu-ngay 2000-09-01 --den-ngay 2000-09-02
```

```python
from src.replay import lay_ket_qua

thu_muc = "outputs/logs/TB_tram_val_de_xuat_KB1_0pct_seed0_H360_0901-0902"
k = lay_ket_qua(thu_muc, "09-01", 1, 0)
print(k["trang_thai"], k["chi_so"])
for tuyen in k["phuong_an"]:
    print(tuyen["don_da_giao"], tuyen["don_thu_hoi"])
print(k["don_doi_dot"])
```

- Đầu vào là thư mục, đường dẫn bao_cao.json hoặc dict đã đọc. Khi tra nhiều lần nên đọc JSON một lần. Chọn ngày MM-DD, đợt từ 1 theo thứ tự trong ngày kể cả lượt bổ sung và khu đề xuất 0 hoặc 1. Xem dot_goc trong dot.jsonl để biết mốc gốc. Bỏ khu_goc khi dùng lịch trạm.
- Đợt rỗng có phuong_an rỗng. Khóa ngoài phạm vi gây KeyError. Báo cáo cũ thiếu dot và thuc_te gây ValueError do thiếu kế hoạch theo đợt.
- Dùng don, diem và gio_giao để dựng kế hoạch ban đầu. Khi shipper nghỉ, don_thu_hoi liệt kê đơn bị thu hồi. Chỉ cộng don_da_giao để thống kê giao thành công. don_doi_dot phản ánh lượt dời, một đơn có thể bị dời nhiều lần. Số trễ trong chi_so theo kế hoạch đợt. Dùng tong_hop cho kết quả cuối kỳ.
- Để vẽ đường, cài `python -m pip install osmnx networkx` và thêm `--osm duong_dan.graphml` vào lệnh mô phỏng lịch trạm. Dùng đồ thị địa phương đã chuẩn bị sẵn. duong_osm chứa từng đoạn A* dưới dạng danh sách [vĩ độ, kinh độ]. Bỏ qua đoạn rỗng có chỉ số trong doan_thieu, bắt đầu từ 0.

## W1 tra cứu lịch khu gốc

Thư mục outputs/logs/TB_val_tiet_kiem_KB1_0pct_seed0_H360 chứa bao_cao.json, dot.jsonl và ngoai_le.jsonl. Một ngày có 48 mốc theo khu gốc, mỗi mốc có 2 bản ghi khu đề xuất, kể cả lượt rỗng. Ngoại lệ chuẩn bị đầu vào có dot = 0. Chi tiết xuất phát, về trạm và giờ giao theo mã đơn nằm trong từng tuyến.

```python
import json
from pathlib import Path
from src.replay import lay_ket_qua

tep = Path("outputs/logs/TB_val_tiet_kiem_KB1_0pct_seed0_H360/bao_cao.json")
bao_cao = json.loads(tep.read_text(encoding="utf8"))
ket_qua = lay_ket_qua(bao_cao, "09-01", 3, 0, khu_goc="R04")
print(ket_qua["chi_so"])
```

Ngày theo MM-DD. Bỏ khu_goc để tổng hợp theo số đợt trên cả 8 lịch. Các chuyến trong bản tổng hợp có thể xuất phát khác giờ. Dùng từng lượt trong dot.jsonl để dựng dòng thời gian. Nếu K nhỏ hơn số khu, khung từ chối phân bổ và yêu cầu giảm số khu.

## Xử lý ngoại lệ và nhật ký

| Tình huống | Cách xử lý | Dấu hiệu cần xem |
|---|---|---|
| Tọa độ thiếu, sai hoặc cách trạm hơn 100 km | Thử tâm AOI từ train. Cách ly nếu tâm này cũng không hợp lệ | `THIEU_TOA_DO` và lý do |
| AOI chưa được gán | Chọn tâm khu hợp lệ gần nhất. Nếu không còn tâm, tách đơn chờ xử lý | `NGOAI_KHU` |
| Xác suất trễ thiếu hoặc ngoài [0, 1] | Dùng lịch sử AOI rồi tỷ lệ trạm. Nếu thiếu cả hai thì cách ly. Xác suất 0 hợp lệ | `DUNG_TY_LE_LICH_SU_AOI`, `DUNG_TY_LE_TRAM` hoặc `THIEU_CA_LICH_SU_CHO_XAC_MINH` |
| Không đủ năng lực | Theo dõi đơn dời và số lần dời qua các đợt | `THIEU_NANG_LUC`, `don_doi_dot` |
| Bộ giải khung khu gốc phát sinh TimeoutError | Chuyển sang chia tham lam | `PHUONG_AN_DU_PHONG` |

Đọc `ngoai_le.jsonl` trong thư mục kết quả tương ứng. Một đơn có thể có nhiều sự kiện. Đối chiếu số đơn cách ly bằng báo cáo tổng hợp. Hàm `luu` của khung khu gốc ghi lại nhật ký mỗi lần chạy, còn `ghi_nhat_ky` độc lập ghi nối. Các thử nghiệm nới beta và kiểm tra K nhỏ hơn Z thuộc hàm `thu_phan_vung` riêng.

Chạy `python -X utf8 -m pytest tests/test_ngoai_le.py -q` để kiểm tra quy tắc ngoại lệ bằng dữ liệu tự tạo.
