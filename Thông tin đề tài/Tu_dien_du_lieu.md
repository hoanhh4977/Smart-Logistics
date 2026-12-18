# TỪ ĐIỂN DỮ LIỆU

> Soạn ngày 18/12/2026 (TN). Mô tả các file trong `data/processed/` do `notebooks/02_lam_sach.ipynb` và `notebooks/03_tham_so.ipynb` sinh ra. Dùng cho Chương 2 (mục từ điển dữ liệu) và cho mọi thành phần đọc dữ liệu: dự báo, bài toán A, bài toán B, bộ chạy lại, web demo.
>
> Nguồn gốc: LaDe-D, file `delivery_sh.csv` (Cainiao, Thượng Hải), 5 trạm 42, 87, 71, 8, 45; train 01/06–31/08, validation tháng 9, test tháng 10 (đặc tả mục 4.3, 4.5, 6.2).

## 0. Cách đọc bảng

| Cột trong bảng | Ý nghĩa |
|---|---|
| **Nguồn** | **Gốc** = lấy thẳng từ LaDe-D; **Tính** = nhóm tính từ cột gốc; **Quy tắc** = do nhóm đặt (chỉ có hạn giao); **Ước lượng** = học từ tập train |
| **Biết lúc nào** | Thời điểm giá trị đã có trong thực tế. Đây là cột quan trọng nhất để **chống rò rỉ dữ liệu**: mô hình dự báo `p_o` chạy lúc trạm nhận đơn, nên **chỉ được dùng cột "biết lúc nhận đơn" hoặc sớm hơn** |
| **Thiếu / sai** | Cách xử lý khi giá trị thiếu hoặc sai (đặc tả mục 6.6) |

Thời gian trong LaDe có dạng `MM-DD HH:MM:SS`, **không có năm**. Nhóm gán năm giả định 2000 để tính toán; không suy ra thứ trong tuần.

---

## 1. `don.parquet`: mỗi dòng là một đơn

269.810 đơn: train 149.132, validation 60.178, test 60.500. Tỷ lệ trễ chung 16,8%.

| Tên cột | Ý nghĩa nghiệp vụ | Kiểu | Đơn vị | Nguồn | Miền giá trị | Biết lúc nào | Thiếu / sai |
|---|---|---|---|---|---|---|---|
| `order_id` | Mã đơn (ẩn danh) | số nguyên | – | Gốc | 269.810 mã, không trùng | Lúc nhận đơn | Không có thiếu; trùng thì dừng chương trình |
| `region_id` | Trạm giao hàng phụ trách đơn | số nguyên | – | Gốc | 5 giá trị: 42, 87, 71, 8, 45 | Lúc nhận đơn | Không có thiếu |
| `courier_id` | Shipper **thật** đã giao đơn | số nguyên | – | Gốc | 224 shipper | Lúc nhận đơn (trong cách làm thật) | Không có thiếu. **Không dùng làm đặc trưng của `p_o`**: trong phương án đề xuất, shipper do bài toán B chọn, nên đây là kết quả điều phối chứ không phải đầu vào |
| `aoi_id` | Khu nhỏ chứa người nhận (toà nhà, khu dân cư…) | số nguyên | – | Gốc | 2.167 AOI | Lúc nhận đơn | Không có thiếu. AOI chưa có trong bản đồ khu: gán khu gần nhất, trạng thái `NGOAI_KHU` |
| `aoi_type` | Loại AOI | số nguyên (mã) | – | Gốc | 0–14; mã 1 chiếm 79%, mã 14 chiếm 16% | Lúc nhận đơn | Không có thiếu. LaDe chỉ cho mã số; nhóm chưa tìm được bảng ý nghĩa từng mã, nên dùng như biến phân loại |
| `lng`, `lat` | Toạ độ người nhận | số thực | độ (WGS84) | Gốc | lng 121,21–121,94; lat 30,92–31,47 | Lúc nhận đơn | Thiếu: dùng tâm AOI, trạng thái `THIEU_TOA_DO`. Cách tâm thành phố (học trên train) quá 100 km: loại khi làm sạch (37 đơn). LaDe làm nhiễu toạ độ khoảng 10 m để ẩn danh |
| `accept_gps_lng`, `accept_gps_lat` | Vị trí GPS của shipper lúc nhận hàng | số thực | độ | Gốc | Luôn cách vị trí trạm dưới 14 m | Lúc nhận đơn | Không có thiếu. Dùng để ước lượng vị trí trạm |
| `delivery_gps_lng`, `delivery_gps_lat` | Vị trí GPS của shipper lúc giao | số thực | độ | Gốc | Phần lớn trong Thượng Hải; **54 đơn ghi 0** (GPS mất tín hiệu) | **Sau khi giao** | Không dùng trong tính toán; nếu cần thì bỏ các giá trị 0. **Cấm dùng cho `p_o`** |
| `ds` | Ngày, dạng `MMDD` | số nguyên | – | Gốc | 601–1031 | Lúc nhận đơn | Không dùng; dùng `ngay` |
| `accept_time` | Lúc trạm nhận đơn, shipper lấy hàng tại trạm (chuỗi gốc) | chuỗi | `MM-DD HH:MM:SS` | Gốc | 01/06–31/10 | Lúc nhận đơn | Không đọc được: loại khi chia tập (0 đơn) |
| `delivery_time` | Lúc giao xong (chuỗi gốc) | chuỗi | `MM-DD HH:MM:SS` | Gốc | | **Sau khi giao** | Thiếu: loại khi làm sạch (0 đơn). **Cấm dùng cho `p_o`** |
| `t_nhan` | `accept_time` dạng ngày giờ | ngày giờ | – | Tính | 01/06 08:03 – 31/10 19:07 | Lúc nhận đơn | Như `accept_time` |
| `t_giao` | `delivery_time` dạng ngày giờ | ngày giờ | – | Tính | đến 31/10 23:16 | **Sau khi giao** | Giao trước khi nhận: loại khi làm sạch (0 đơn). **Cấm dùng cho `p_o`** |
| `gio_giao` | Thời gian từ lúc nhận đến lúc giao | số thực | giờ | Tính: `t_giao − t_nhan` | 0–224; trung vị 1,2; 46 đơn trên 24 giờ | **Sau khi giao** | Giữ cả đơn rất lâu (đều là đơn trễ thật). **Cấm dùng cho `p_o`** |
| `ngay` | Ngày nhận đơn | ngày | – | Tính | 153 ngày | Lúc nhận đơn | – |
| `gio_nhan` | Giờ trong ngày lúc nhận đơn | số nguyên | giờ | Tính | 5–23 | Lúc nhận đơn | – |
| `han_giao` | Hạn giao `h_o` | ngày giờ | – | **Quy tắc**: `t_nhan + 3 giờ` | | Lúc nhận đơn | – (đặc tả mục 4.3) |
| `tre` | **Nhãn trễ**: 1 nếu `t_giao > han_giao` | số nguyên | 0/1 | Tính | Tỷ lệ 1: train 16,3%, val 18,6%, test 16,3% | **Sau khi giao** | Là **nhãn** của mô hình dự báo, không phải đặc trưng |
| `tap` | Tập dữ liệu | phân loại | – | Tính theo `ngay` | `train`, `val`, `test` | – | Test **chỉ dùng cho đánh giá cuối** |

### Gợi ý đặc trưng cho mô hình `p_o` (chỉ dùng thông tin biết lúc nhận đơn)

- Trực tiếp: `region_id`, `aoi_id`, `aoi_type`, `lng`, `lat`, `gio_nhan`, khoảng cách từ trạm đến đơn.
- Tính thêm được, **nếu chỉ dùng đơn đã nhận trước thời điểm đó**: số đơn trạm đã nhận từ đầu ngày, số đơn đang chờ giao, số shipper đã có mặt.
- Tính từ tập train rồi giữ cố định: tỷ lệ trễ lịch sử theo AOI, theo trạm, theo giờ.
- **Không dùng**: `courier_id`, `delivery_*`, `t_giao`, `gio_giao`, `tre`, và mọi đại lượng tính trên cả ngày (ví dụ "tổng số đơn của shipper trong ngày"), vì chỉ biết được khi ngày đã kết thúc.

---

## 2. `tram.csv`: mỗi dòng là một trạm

| Tên cột | Ý nghĩa nghiệp vụ | Kiểu | Đơn vị | Nguồn | Miền giá trị |
|---|---|---|---|---|---|
| `region_id` | Mã trạm | số nguyên | – | Gốc | 42, 87, 71, 8, 45 |
| `hub_lat`, `hub_lng` | Vị trí trạm | số thực | độ | Ước lượng: trung vị `accept_gps_*` trên **train** | Trong Thượng Hải |
| `K` | Số shipper thường trực, dùng cho bài toán A | số thực | người | Ước lượng: trung vị `K_D` trên **train** | 10–16 |
| `so_don` | Tổng số đơn của trạm (3 tập) | số nguyên | đơn | Tính | 46.467–64.445 |
| `so_aoi` | Số AOI có đơn | số nguyên | AOI | Tính | 278–561 |
| `so_shipper` | Số shipper từng giao đơn ở trạm | số nguyên | người | Tính | 33–61 |

`so_don`, `so_aoi`, `so_shipper` tính trên cả 3 tập, **chỉ để mô tả**, không dùng cho mô hình hay chọn tham số.

## 3. `shipper_ngay.csv`: mỗi dòng là một trạm trong một ngày

| Tên cột | Ý nghĩa nghiệp vụ | Kiểu | Đơn vị | Nguồn | Miền giá trị |
|---|---|---|---|---|---|
| `region_id` | Mã trạm | số nguyên | – | Gốc | 5 trạm |
| `ngay` | Ngày | ngày | – | Tính | 01/06–31/10 |
| `K_D` | Số shipper thật có giao đơn trong ngày | số nguyên | người | Tính | 2–25 |
| `so_don` | Số đơn trạm nhận trong ngày | số nguyên | đơn | Tính | 2–811 |
| `tap` | Tập của ngày đó | chuỗi | – | Tính | `train`, `val`, `test` |

Dùng `K_D` làm **số shipper có mặt** trong bài toán B và bộ chạy lại (mọi phương án dùng cùng `K_D`), và làm cơ sở chọn shipper nghỉ ở KB3.

---

## 4. `tham_so.json`: tham số vận hành theo trạm

Học trên **train**, kiểm chứng trên **validation**; cách ước lượng và kết quả kiểm chứng xem `notebooks/03_tham_so.ipynb` và đặc tả mục 4.4.

| Khoá | Ý nghĩa nghiệp vụ | Đơn vị | Ghi chú |
|---|---|---|---|
| `tram.<mã>.hub_lat`, `hub_lng` | Vị trí trạm, điểm xuất phát mọi chuyến | độ | Như `tram.csv` |
| `tram.<mã>.K` | Số shipper thường trực | người | Như `tram.csv` |
| `tram.<mã>.v_kmh` | Tốc độ di chuyển, đã gộp đường vòng | km/h | Hồi quy trên các cặp đơn giao liên tiếp |
| `tram.<mã>.t_dv_phut` | Thời gian giao mỗi điểm | phút | Hệ số chặn của hồi quy trên |
| `tram.<mã>.t_cb_phut` | Thời gian chuẩn bị đầu chuyến (bản chung) | phút | Thay bằng `t_cho_phut` theo đợt khi tính giờ giao |
| `tram.<mã>.Q` | Số đơn tối đa một chuyến | đơn | Phân vị 95 số đơn mỗi chuyến |
| `tram.<mã>.dot[]` | Các đợt giao trong ngày | – | 4 đợt mỗi trạm |
| `dot[].bat_dau`, `ket_thuc` | Giờ bắt đầu và kết thúc đợt | `HH:MM` | Đợt cuối kết thúc 21:00 |
| `dot[].H_w` | Độ dài đợt | giờ | `ket_thuc − bat_dau` |
| `dot[].t_cho_phut` | Khoảng chờ trước khi xuất phát của đợt | phút | Áp dụng như nhau cho mọi phương án (đặc tả mục 4.4) |
| `bien_the`, `kiem_chung_val`, `kiem_chung_val_co_t_cho` | Cách ước lượng được chọn và sai số bộ tính giờ giao trên validation | – | Đưa vào báo cáo cùng mọi kết quả |

---

## 5. Vấn đề chất lượng dữ liệu đã ghi nhận

| Vấn đề | Số đơn | Xử lý |
|---|---|---|
| Toạ độ người nhận cách tâm thành phố quá 100 km (cả thành phố, trước khi lọc 5 trạm) | 37 (train 31, val 1, test 5) | Loại khi làm sạch |
| Tháng 5 gần như không có đơn | 20.916 (cả thành phố) | Không dùng (đặc tả mục 6.2) |
| GPS lúc giao ghi 0 | 54 | Giữ đơn; không dùng cột GPS lúc giao |
| Thời gian giao trên 24 giờ | 46 | Giữ; đều được gắn nhãn trễ |
| Không có năm trong thời gian | Toàn bộ | Gán năm 2000; không dùng thứ trong tuần |
| Toạ độ bị làm nhiễu khoảng 10 m để ẩn danh | Toàn bộ | Chấp nhận; sai số nhỏ so với khoảng cách giao |
