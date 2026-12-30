# TỪ ĐIỂN DỮ LIỆU

> Mô tả các file trong `data/processed/`, sinh từ dữ liệu gốc `vn_lastmile_tanbinh` (`data/vn_lastmile_tanbinh/vn_lastmile_tanbinh/orders_delivery.csv`, Giao Hàng Nhanh, quận Tân Bình, TP.HCM, 97.630 đơn, 03–11/2026) bởi các notebook 02, 03, 06, 07. Dùng cho Chương 2 (mục từ điển dữ liệu) và cho mọi thành phần đọc dữ liệu: dự báo, bài toán A, bài toán B, bộ chạy lại, web demo.
>
> Phạm vi: **1 trạm** (`tram = "TB"`), 8 khu vực địa lý `khu_goc` R01–R08. Train 01/06–31/08, validation tháng 9, test tháng 10 (đặc tả mục 6.2).

## 0. Cách đọc bảng

| Cột trong bảng | Ý nghĩa |
|---|---|
| **Nguồn** | **Gốc** = lấy thẳng từ `vn_lastmile_tanbinh`; **Tính** = nhóm tính từ cột gốc; **Quy tắc** = do nhóm đặt (chỉ có hạn giao); **Ước lượng** = học từ tập train |
| **Biết lúc nào** | Thời điểm giá trị đã có trong thực tế. Đây là cột quan trọng nhất để **chống rò rỉ dữ liệu**: mô hình dự báo `p_o` chạy lúc trạm nhận đơn, nên **chỉ được dùng cột "biết lúc nhận đơn" hoặc sớm hơn** |
| **Thiếu / sai** | Cách xử lý khi giá trị thiếu hoặc sai (đặc tả mục 6.6) |

Thời gian gốc có dạng `MM-DD HH:MM:SS`, **không có năm**. Nhóm gán năm giả định 2000 để tính toán; không suy ra thứ trong tuần.

---

## 1. `don.parquet`: mỗi dòng là một đơn

49.766 đơn (tháng 6–10): train 29.746, validation 9.558, test 10.462. Tỷ lệ trễ chung 22,0% (hạn 4 giờ).

| Tên cột | Ý nghĩa nghiệp vụ | Kiểu | Đơn vị | Nguồn | Miền giá trị | Biết lúc nào | Thiếu / sai |
|---|---|---|---|---|---|---|---|
| `order_id` | Mã đơn (ẩn danh) | số nguyên | – | Gốc | 49.766 mã, không trùng | Lúc nhận đơn | Trùng thì dừng chương trình |
| `tram` | Trạm giao hàng | chuỗi | – | Tính | Hằng số `TB` (hub Tân Bình) | Lúc nhận đơn | – |
| `khu_goc` | Khu vực địa lý của người nhận (cột `region_id` gốc) | chuỗi | – | Gốc | 8 giá trị R01–R08 | Lúc nhận đơn | Không có thiếu. Không phải trạm riêng: shipper giao ở nhiều khu (đặc tả mục 4.1) |
| `courier_id` | Shipper **thật** đã giao đơn | số nguyên | – | Gốc | 43 shipper | Lúc nhận đơn (trong cách làm thật) | Thiếu: loại khi làm sạch. **Không dùng làm đặc trưng của `p_o`**: trong phương án đề xuất, shipper do bài toán B chọn |
| `aoi_id` | Khu nhỏ chứa người nhận (toà nhà, khu dân cư…) | số nguyên | – | Gốc | 450 AOI | Lúc nhận đơn | Thiếu: loại khi làm sạch. AOI chưa có trong bản đồ khu: gán khu gần nhất, trạng thái `NGOAI_KHU` |
| `aoi_type` | Loại AOI | số nguyên (mã) | – | Gốc | 1–5; mã 1 chiếm 63%, mã 2 chiếm 24%, mã 3 chiếm 10% | Lúc nhận đơn | Dữ liệu chỉ cho mã số, dùng như biến phân loại |
| `lng`, `lat` | Toạ độ GPS người nhận | số thực | độ (WGS84) | Gốc | lng 106,58–106,72; lat 10,74–10,88 | Lúc nhận đơn | Thiếu, bằng 0 hoặc hoán đổi: loại khi làm sạch; khi chạy: dùng tâm AOI, trạng thái `THIEU_TOA_DO`. Dùng để gộp **điểm dừng** (mục 6) |
| `accept_gps_lng`, `accept_gps_lat` | Vị trí GPS của shipper lúc nhận hàng | số thực | độ | Gốc | Trung vị cách vị trí trạm khoảng 34 m | Lúc nhận đơn | Thiếu ở 21.201 đơn: giữ đơn. Dùng để ước lượng vị trí trạm |
| `delivery_gps_lng`, `delivery_gps_lat` | Vị trí GPS của shipper lúc giao | số thực | độ | Gốc | Trong quận Tân Bình và lân cận | **Sau khi giao** | Thiếu ở 6.994 đơn. Không dùng trong tính toán. **Cấm dùng cho `p_o`** |
| `ds` | Ngày, dạng `MMDD` | số nguyên | – | Gốc | 601–1101 | Lúc nhận đơn | Không dùng; dùng `ngay` |
| `accept_time` | Lúc trạm nhận đơn, shipper lấy hàng tại trạm (chuỗi gốc) | chuỗi | `MM-DD HH:MM:SS` | Gốc | 01/06–31/10 | Lúc nhận đơn | Thiếu: loại khi làm sạch |
| `delivery_time` | Lúc giao xong (chuỗi gốc) | chuỗi | `MM-DD HH:MM:SS` | Gốc | | **Sau khi giao** | Thiếu: loại khi làm sạch. **Cấm dùng cho `p_o`** |
| `t_nhan` | `accept_time` dạng ngày giờ | ngày giờ | – | Tính | 01/06 07:47 – 31/10 20:48 | Lúc nhận đơn | Như `accept_time` |
| `t_giao` | `delivery_time` dạng ngày giờ | ngày giờ | – | Tính | đến 01/11 18:43 | **Sau khi giao** | Giao trước khi nhận: loại khi làm sạch. **Cấm dùng cho `p_o`** |
| `gio_giao` | Thời gian từ lúc nhận đến lúc giao | số thực | giờ | Tính: `t_giao − t_nhan` | 0,1–35,4; trung vị 2,34 | **Sau khi giao** | Giữ cả đơn rất lâu (đều là đơn trễ thật). **Cấm dùng cho `p_o`** |
| `ngay` | Ngày nhận đơn | ngày | – | Tính | 152 ngày | Lúc nhận đơn | – |
| `gio_nhan` | Giờ trong ngày lúc nhận đơn | số nguyên | giờ | Tính | 7–22 | Lúc nhận đơn | – |
| `han_giao` | Hạn giao `h_o` | ngày giờ | – | **Quy tắc**: `t_nhan + 4 giờ` | | Lúc nhận đơn | – (đặc tả mục 4.3) |
| `tre` | **Nhãn trễ**: 1 nếu `t_giao > han_giao` | số nguyên | 0/1 | Tính | Tỷ lệ 1: train 20,7%, val 22,7%, test 25,2% | **Sau khi giao** | Là **nhãn** của mô hình dự báo, không phải đặc trưng |
| `tap` | Tập dữ liệu | phân loại | – | Tính theo `ngay` | `train`, `val`, `test` | – | Test **chỉ dùng cho đánh giá cuối** |

### Gợi ý đặc trưng cho mô hình `p_o` (chỉ dùng thông tin biết lúc nhận đơn)

- Trực tiếp: `khu_goc`, `aoi_id`, `aoi_type`, `lng`, `lat`, `gio_nhan`, khoảng cách từ trạm đến đơn.
- Tính thêm được, **nếu chỉ dùng đơn đã nhận trước thời điểm đó**: số đơn trạm đã nhận từ đầu ngày, số đơn đang chờ giao, số shipper đã có mặt.
- Tính từ tập train rồi giữ cố định: tỷ lệ trễ lịch sử theo AOI, theo khu, theo giờ.
- **Không dùng**: `courier_id`, `delivery_*`, `t_giao`, `gio_giao`, `tre`, và mọi đại lượng tính trên cả ngày (ví dụ "tổng số đơn của shipper trong ngày"), vì chỉ biết được khi ngày đã kết thúc.

---

## 2. `tram.csv`: thông tin trạm (1 dòng)

| Tên cột | Ý nghĩa nghiệp vụ | Kiểu | Đơn vị | Nguồn | Giá trị |
|---|---|---|---|---|---|
| `tram` | Mã trạm | chuỗi | – | Tính | `TB` |
| `hub_lat`, `hub_lng` | Vị trí trạm | số thực | độ | Ước lượng: trung vị `accept_gps_*` trên **train** | 10,8078; 106,6591 |
| `K` | Số shipper thường trực, dùng cho bài toán A | số thực | người | Ước lượng: trung vị `K_D` trên **train** | 13 |
| `so_don` | Tổng số đơn (3 tập) | số nguyên | đơn | Tính | 49.766 |
| `so_aoi` | Số AOI có đơn | số nguyên | AOI | Tính | 450 |
| `so_shipper` | Số shipper từng giao đơn ở trạm | số nguyên | người | Tính | 43 |

`so_don`, `so_aoi`, `so_shipper` tính trên cả 3 tập, **chỉ để mô tả**, không dùng cho mô hình hay chọn tham số.

## 3. `shipper_ngay.csv`: mỗi dòng là một ngày

| Tên cột | Ý nghĩa nghiệp vụ | Kiểu | Đơn vị | Nguồn | Miền giá trị |
|---|---|---|---|---|---|
| `tram` | Mã trạm | chuỗi | – | Tính | `TB` |
| `ngay` | Ngày | ngày | – | Tính | 01/06–31/10 (152 ngày) |
| `K_D` | Số shipper thật có giao đơn trong ngày | số nguyên | người | Tính | 6–18, trung bình 12,3 |
| `so_don` | Số đơn trạm nhận trong ngày | số nguyên | đơn | Tính | 126–620, trung bình 327 |
| `tap` | Tập của ngày đó | chuỗi | – | Tính | `train`, `val`, `test` |

Dùng `K_D` làm **số shipper có mặt** trong bài toán B và bộ chạy lại (mọi phương án dùng cùng `K_D`), làm cơ sở chọn shipper nghỉ ở KB3 và bớt shipper ở KB4.

---

## 4. `tham_so.json`: tham số vận hành

Học trên **train**, kiểm chứng trên **validation**; cách ước lượng và kết quả kiểm chứng xem `notebooks/03_tham_so.ipynb` và đặc tả mục 4.4.

| Khoá | Ý nghĩa nghiệp vụ | Đơn vị | Ghi chú |
|---|---|---|---|
| `tram.TB.hub_lat`, `hub_lng` | Vị trí trạm, điểm xuất phát mọi chuyến | độ | Như `tram.csv` |
| `tram.TB.K` | Số shipper thường trực | người | Như `tram.csv` |
| `khu_goc.<khu>.v_kmh` | Tốc độ di chuyển, đã gộp đường vòng | km/h | Hồi quy trên các cặp đơn giao liên tiếp |
| `khu_goc.<khu>.t_dv_phut` | Thời gian giao mỗi điểm dừng | phút | Hệ số chặn của hồi quy trên |
| `khu_goc.<khu>.t_cb_phut` | Thời gian chuẩn bị đầu chuyến (bản chung) | phút | Dùng `t_cho_phut` theo đợt khi tính giờ giao |
| `khu_goc.<khu>.Q` | Số đơn tối đa một chuyến | đơn | Phân vị 95 số đơn mỗi chuyến; 7–17 tuỳ khu |
| `khu_goc.<khu>.dot[]` | Các đợt giao trong ngày | – | 6 đợt mỗi khu |
| `dot[].bat_dau`, `ket_thuc` | Giờ bắt đầu và kết thúc đợt | `HH:MM` | Đợt cuối kết thúc 21:00 |
| `dot[].H_w` | Độ dài đợt | giờ | `ket_thuc − bat_dau` |
| `dot[].t_cho_phut` | Khoảng chờ trước khi xuất phát của đợt | phút | Áp dụng như nhau cho mọi phương án (đặc tả mục 4.4) |
| `bien_the`, `kiem_chung_val`, `kiem_chung_val_co_t_cho` | Cách ước lượng được chọn và sai số bộ tính giờ giao trên validation | – | Đưa vào báo cáo cùng mọi kết quả |

## 5. Kết quả bài toán A (notebook 06)

| File | Nội dung |
|---|---|
| `khu_de_xuat.csv` | Mỗi dòng một AOI: `tram`, `aoi_id`, `khu` (mã khu đề xuất) |
| `phan_vung.json` | Theo trạm: số khu `Z`, `beta_da_dung`, `trang_thai`, toạ độ tâm từng khu (`tam`), tỷ lệ tải (`ty_le_shipper`), số shipper mỗi khu với `K` thường trực (`so_shipper_khu_theo_K`), `canh_bao` |

## 6. `diem_dung.csv`: tỷ lệ đơn trùng điểm dừng (notebook 07)

**Điểm dừng** = các đơn của cùng shipper, cùng chuyến (nhận hàng cách nhau không quá 30 phút), có toạ độ GPS người nhận trùng nhau khi làm tròn 4 chữ số thập phân (khoảng 11 m) (đặc tả mục 4.4).

| Tên cột | Ý nghĩa |
|---|---|
| `pham_vi` | Tên khu (R01–R08, "Cả trạm (TB)") hoặc tên tập (`train`, `val`, `test`, "Tất cả") |
| `so_don`, `so_diem_dung` | Số đơn và số điểm dừng |
| `ty_le_don_trung_%` | Phần trăm đơn thuộc điểm dừng có từ 2 đơn trở lên |
| `don_moi_diem_dung` | Số đơn trung bình mỗi điểm dừng |
| `giam_lan_dung_%` | `1 − số điểm dừng / số đơn` |
| `cot_nhom` | `khu_goc (train)` hoặc `tap` |
| `so_le_lam_tron` | Số chữ số thập phân khi làm tròn toạ độ (4) |

---

## 7. Vấn đề chất lượng dữ liệu đã ghi nhận

| Vấn đề | Số dòng (dữ liệu gốc) | Xử lý |
|---|---|---|
| Thiếu `courier_id` | 1.122 | Loại khi làm sạch |
| Thiếu `aoi_id` | 4.897 | Loại khi làm sạch |
| Thiếu toạ độ người nhận | 743 | Loại khi làm sạch |
| Toạ độ hoán đổi hoặc bằng 0 (cách tâm quá 100 km) | – | Loại khi làm sạch |
| Thiếu `accept_time` / `delivery_time` | 153 / 3.009 | Loại khi làm sạch |
| Dòng trùng hoàn toàn | 54 | Loại khi làm sạch |
| Thiếu GPS lúc nhận hàng | 21.201 (sau làm sạch) | Giữ đơn; vị trí trạm ước lượng từ các đơn có GPS |
| Thời gian giao trên 24 giờ | 2.715 (sau làm sạch) | Giữ; đều được gắn nhãn trễ |
| Không có năm trong thời gian | Toàn bộ | Gán năm 2000; không dùng thứ trong tuần |
| Tháng 3–5 và 11 | – | Chưa dùng (đặc tả mục 6.2) |
