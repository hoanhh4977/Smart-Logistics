# TỪ ĐIỂN DỮ LIỆU

> Mô tả các file trong `data/processed/`, sinh từ dữ liệu gốc `vn_lastmile_tanbinh` (`data/vn_lastmile_tanbinh/vn_lastmile_tanbinh/orders_delivery.csv`, Giao Hàng Nhanh, quận Tân Bình, TP.HCM, 97.630 đơn, 03–11/2026) bởi các notebook 02, 03, 06–09 và 11. Dùng cho Chương 2 (mục từ điển dữ liệu) và cho mọi thành phần đọc dữ liệu: dự báo, bài toán A, bài toán B, bộ chạy lại, web demo.
>
> Phạm vi: **1 trạm** (`tram = "TB"`), 8 khu vực địa lý `khu_goc` R01–R08. Train 01/06–31/08, validation tháng 9, test tháng 10 (đặc tả mục 6.2).

## 0. Cách đọc bảng

| Cột trong bảng | Ý nghĩa |
|---|---|
| **Nguồn** | **Gốc** = lấy thẳng từ `vn_lastmile_tanbinh`; **Tính** = nhóm tính từ cột gốc; **Quy tắc** = do nhóm đặt (chỉ có hạn giao); **Ước lượng** = học từ tập train |
| **Biết lúc nào** | Thời điểm giá trị đã có trong thực tế. Đây là cột quan trọng nhất để **chống rò rỉ dữ liệu**: mô hình dự báo `p_o` chạy lúc trạm nhận đơn, nên **chỉ được dùng cột "biết lúc nhận đơn" hoặc sớm hơn** |
| **Thiếu / sai** | Cách xử lý khi giá trị thiếu hoặc sai (đặc tả mục 6.6) |

Thời gian gốc có dạng `MM-DD HH:MM:SS`, **không có năm**. Khi đọc, nhóm gán năm giả định 2000. Mọi phép tính khoảng cách thời gian không bị ảnh hưởng. Riêng **thứ trong tuần** lệch đều 3 ngày so với lịch thật của năm 2026: thứ Hai thật được ghi là thứ Năm. Đặc trưng `thu` của mô hình dự báo dùng nhãn này, chu kỳ 7 ngày vẫn đúng; khi trình bày thì phải quy về thứ thật.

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

### Đặc trưng của mô hình `p_o` (16 cột, tính từ `don.parquet` bằng `src/forecast.py: tao_dac_trung`)

Các cột này không lưu thành file, notebook 08 tính lại mỗi lần chạy. Mọi cột chỉ dùng thông tin đã có lúc nhận đơn.

| Tên cột | Ý nghĩa nghiệp vụ | Đơn vị | Cách tính, thời điểm có |
|---|---|---|---|
| `km_tram` | Khoảng cách chim bay từ trạm đến điểm giao | km | Từ `lat`, `lng` và vị trí trạm |
| `khu_goc`, `aoi_type` | Khu vực địa lý, loại AOI | nhãn | Lấy thẳng từ đơn |
| `gio` | Giờ nhận đơn | giờ (số lẻ) | Từ `t_nhan` |
| `gio_con_lai` | Thời gian còn lại đến 21:00 | giờ | `21 − gio`; âm nếu nhận sau 21:00 |
| `thu` | Nhãn thứ trong tuần | 0–6 | Theo lịch năm giả định 2000 (mục 0) |
| `don_den_nay_tram`, `don_den_nay_khu` | Số đơn trạm, khu đã nhận từ đầu ngày | đơn | Chỉ đếm đơn nhận **trước** đơn đang xét |
| `ton_tram`, `ton_khu` | Số đơn đã nhận trong ngày mà chưa giao | đơn | Như trên, trừ đơn đã giao trước lúc đó |
| `K_D` | Số shipper đi làm trong ngày | người | Từ `shipper_ngay.csv`; giả định biết từ đầu ca (điểm danh) |
| `don_moi_shipper` | Số đơn đã nhận trên mỗi shipper | đơn/người | `don_den_nay_tram / K_D` |
| `tre_aoi_lich_su`, `so_don_aoi_lich_su` | Tỷ lệ trễ và số đơn của AOI trong các ngày trước | tỷ lệ, đơn | Cộng dồn các ngày **trước** ngày của đơn; tỷ lệ được làm mượt về tỷ lệ của khu (20 đơn giả) |
| `tre_khu_lich_su` | Tỷ lệ trễ của khu trong các ngày trước | tỷ lệ | Như trên |
| `tre_tram_7ngay` | Tỷ lệ trễ của trạm trong 7 ngày gần nhất | tỷ lệ | Không gồm hôm nay |

**Không dùng**: `courier_id`, `delivery_*`, `t_giao`, `gio_giao`, `tre` của chính đơn đó, và các đại lượng chỉ biết khi ngày đã kết thúc (ví dụ tổng số đơn của shipper trong ngày).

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
| `khu_goc.<khu>.v_kmh` | Tốc độ di chuyển, đã gộp đường vòng | km/h | Hồi quy trên các cặp đơn giao liên tiếp; 14,8 cho mọi khu (biến thể chung) |
| `khu_goc.<khu>.t_dv_phut` | Thời gian giao mỗi điểm dừng | phút | Hệ số chặn của hồi quy trên; 9,6 cho mọi khu |
| `khu_goc.<khu>.t_cb_phut` | Thời gian chuẩn bị đầu chuyến (bản chung) | phút | Dùng `t_cho_phut` theo đợt khi tính giờ giao |
| `khu_goc.<khu>.Q` | Số đơn tối đa một chuyến | đơn | Phân vị 95 số đơn mỗi chuyến; 7–17 tuỳ khu |
| `khu_goc.<khu>.dot[]` | Các đợt giao trong ngày | – | 6 đợt mỗi khu |
| `dot[].bat_dau`, `ket_thuc` | Giờ bắt đầu và kết thúc đợt | `HH:MM` | Đợt cuối kết thúc 21:00 |
| `dot[].H_w` | Độ dài đợt | giờ | `ket_thuc − bat_dau` |
| `dot[].t_cho_phut` | Khoảng chờ trước khi xuất phát của đợt | phút | Áp dụng như nhau cho mọi phương án (đặc tả mục 4.4) |
| `bien_the`, `kiem_chung_val`, `kiem_chung_val_co_t_cho` | Cách ước lượng được chọn và sai số bộ tính giờ giao trên validation | – | Đưa vào báo cáo cùng mọi kết quả |

Các đợt và `Q` ở đây tính riêng cho từng `khu_goc`. Bài toán B chạy trên các khu của bài toán A nên **không** dùng chúng, mà dùng đợt và `Q` ở mức trạm trong `tham_so_B.json` (mục 8).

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

## 7. Kết quả dự báo (notebook 08)

`nguy_co_tre.parquet`: mỗi dòng một đơn, đủ 49.766 đơn. Bài toán B đọc file này qua `interfaces.du_bao`.

| Tên cột | Ý nghĩa | Kiểu | Ghi chú |
|---|---|---|---|
| `order_id` | Mã đơn | số nguyên | Khoá nối với `don.parquet` |
| `p_o` | Nguy cơ trễ dự báo lúc nhận đơn | số thực 0–1 | Từ 0,03 đến 0,93, trung bình 0,20. Với tập train là dự báo **ngoài lát** của kiểm định chéo theo thời gian; lát đầu chưa có mô hình nên dùng tỷ lệ trễ lịch sử của AOI |
| `tap` | Tập dữ liệu | chuỗi | `train`, `val`, `test` |

`mo_hinh_du_bao.pkl`: mô hình đã học, lưu bằng `joblib`, là một `dict` có `mo_hinh` (LightGBM), `hieu_chinh` (bộ hiệu chỉnh xác suất; LightGBM để nguyên xác suất), `tham_so` (siêu tham số Optuna chọn), `dac_trung` (tên 16 cột). Dùng khi cần tính `p_o` cho đơn mới.

## 8. Bài toán B (notebook 09)

`tham_so_B.json`: tham số dùng cho mọi lần chạy lại, chọn trên validation.

| Khoá | Ý nghĩa nghiệp vụ | Đơn vị | Giá trị |
|---|---|---|---|
| `phuong_an` | Phương án chính | – | `de_xuat` |
| `H_phut` | Thời lượng tối đa một chuyến | phút | 360 |
| `Z` | Số khu, giữ theo bài toán A | khu | 2 |
| `Q` | Sức chứa một chuyến (phân vị 95 số đơn mỗi chuyến thật) | đơn | 22 |
| `v_kmh`, `t_dv_phut` | Tốc độ, thời gian phục vụ mỗi điểm dừng | km/h, phút | 14,806; 9,562 |
| `dot_goc` | Giờ bắt đầu các đợt gốc ở mức trạm | `HH:MM` | 08:00, 09:15, 14:45 |
| `t_cho_phut` | Khoảng chờ trước khi xuất phát, theo đợt gốc | phút | 9,9; 13,0; 9,1 |
| `buoc_dot_phu_phut` | Khoảng cách giữa các đợt phụ trong một đợt gốc | phút | 60 |
| `hub` | Vị trí trạm | độ | Như `tram.csv` |
| `so_sanh` | Tham số riêng của phương án so sánh | – | `gmm`, `kmeans`: `H_phut` 360, `lam` 0,03; `khong_do_gap`: `H_phut` 240 |
| `ghi_chu` | Cách chọn tham số | – | – |

`lo_trinh_mau.json`: lộ trình mẫu cho web demo, ngày đông đơn nhất của test (10/10), 48 chuyến, 579 đơn. Cấu trúc: `ngay`, `tram` và danh sách `chuyen`. Mỗi chuyến có `shipper`, `khu`, `dot` và `diem`, là danh sách đơn theo thứ tự giao, mỗi đơn có `order_id`, `lat`, `lng`, `gio_giao` (giờ giao mô phỏng), `han_giao`, `tre` (`true` nếu trễ).

## 9. Lộ trình theo đường phố (notebook 11)

`lo_trinh_mau_duong.geojson`: cùng 48 chuyến của `lo_trinh_mau.json`, vẽ theo đường OSM (EPSG:4326, toạ độ theo thứ tự kinh độ, vĩ độ).

| Loại đối tượng | Thuộc tính |
|---|---|
| `LineString`, mỗi chuyến một đường | `shipper`, `khu`, `dot`, `km_duong` (km theo đường phố), `so_diem` (số đơn trong chuyến), `nut_osm` (chuỗi nút OSM đi qua) |
| `Point`, mỗi đơn một điểm | `order_id`, `gio_giao`, `han_giao`, `tre`, `shipper` |

Mạng đường gốc nằm ở `data/raw/osm/`, tải bằng `osmnx`, không đẩy lên git.

---

## 10. Vấn đề chất lượng dữ liệu đã ghi nhận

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
| Không có năm trong thời gian | Toàn bộ | Gán năm 2000; thứ trong tuần lệch đều 3 ngày so với lịch 2026 (mục 0) |
| Tháng 3–5 và 11 | – | Chỉ dùng cho phân tích khám phá (notebook 01), không dùng để huấn luyện hay đánh giá (đặc tả mục 6.2) |
