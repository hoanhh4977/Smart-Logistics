# ĐẶC TẢ BÀI TOÁN

## PHÂN VÙNG VÀ ĐIỀU PHỐI SHIPPER CHẶNG CUỐI KẾT HỢP DỰ BÁO NGUY CƠ GIAO TRỄ TRONG THƯƠNG MẠI ĐIỆN TỬ

**Trường hợp nghiên cứu:** mạng giao hàng chặng cuối thật của Giao Hàng Nhanh tại quận Tân Bình, TP.HCM, bộ dữ liệu `vn_lastmile_tanbinh`
**Nhóm:** 8 thành viên (6 IT, 2 Logistics)
**Trụ cột Smart Logistics:** Tối ưu hóa động (trọng tâm), Dự báo dựa trên AI (đầu vào ưu tiên cho điều phối), kết hợp Tự động hóa (xử lý ngoại lệ, lập lại phương án khi có biến động)

> Sơ đồ luồng xử lý: mục 2.4 và mục 6.1. Phân công: [Phan_cong_nhom.md](Phan_cong_nhom.md).

> **Nguyên tắc dữ liệu:** mọi đơn, vị trí, shipper, thời điểm nhận hàng và thời điểm giao đều là **dữ liệu thật** của `vn_lastmile_tanbinh`.
---

## 1. Tóm tắt bài toán

| Thành phần | Nội dung |
|---|---|
| **Vấn đề** | Ở chặng cuối, đơn có trễ hay không phụ thuộc nhiều vào cách điều phối shipper: khu giao của mỗi shipper rộng hẹp không đều, shipper quá tải, đơn sắp hết hạn không được ưu tiên |
| **Bài toán A** | **Phân vùng giao hàng và phân bổ shipper:** chia vùng phục vụ của một trạm giao hàng thành các khu cân bằng tải, quyết định mỗi khu cần bao nhiêu shipper (theo tháng) |
| **Bài toán B** | **Ghép chuyến và chia đơn cho shipper:** mỗi đợt giao trong ngày, trong từng khu, ghép các điểm dừng cần giao thành các chuyến, mỗi chuyến giao cho một shipper, ưu tiên đơn sắp hết hạn và đơn có nguy cơ trễ cao |
| **Thành phần dự báo** | Mô hình học máy ước lượng **xác suất trễ `p_o`** của mỗi đơn ngay khi trạm nhận đơn, trước khi điều phối. `p_o` dùng để xếp ưu tiên trong bài toán B |
| **Phạm vi** | Quận Tân Bình, TP.HCM (`vn_lastmile_tanbinh`), **1 trạm thật duy nhất** (hub Tân Bình). Nhóm đóng vai bộ phận điều phối của trạm giao hàng |
| **Đầu ra** | A: bản đồ các khu và số shipper mỗi khu. B: danh sách đơn và thứ tự giao của từng shipper trong mỗi đợt, các đơn dời sang đợt sau |
| **Cách giải** | A: K-means có trọng số nhu cầu kết hợp bài toán gán cân bằng tải (MIP); số shipper mỗi khu chọn bằng **vét cạn** mọi cách chia (đếm bằng công thức chia kẹo Euler). B: gộp đơn cùng địa chỉ thành điểm dừng, xếp ưu tiên theo hạn giao và `p_o`, ghép chuyến bằng **thuật toán tiết kiệm Clarke–Wright** có ràng buộc sức chứa, thời lượng chuyến và hạn giao (số chuyến còn lại = số shipper điều trong đợt), rồi xếp thứ tự giao của từng chuyến (TSP) bằng OR-Tools; so sánh với cách phân cụm trước bằng GMM hoặc K-means. Dự báo: phân loại nhị phân bằng LightGBM, chọn tham số bằng K-fold theo thời gian (mục 6.4). Bản đồ giả lập: mạng đường OSM, khoảng cách bằng Dijkstra và A* (mục 6.8). Tóm tắt các bài toán tối ưu: mục 6.1 |
| **Đối chứng** | **Cách làm thật** ghi trong dữ liệu: khu giao thật của từng shipper (A) và cách chia đơn, thứ tự giao thật (B). Thêm đối chứng theo quy tắc: chia xoay vòng; và phương pháp định tuyến kinh điển: Clarke–Wright nguyên bản, không xét độ gấp (B) |
| **Chỉ số chính** | Tỷ lệ đơn giao trễ; chỉ số phụ: tổng km, độ lệch tải giữa các shipper, số đơn tồn |
| **Dữ liệu** | `vn_lastmile_tanbinh` (Giao Hàng Nhanh, quận Tân Bình, TP.HCM), 9 tháng (03/2026–11/2026), dữ liệu thật đã ẩn danh. File `data/vn_lastmile_tanbinh/vn_lastmile_tanbinh/orders_delivery.csv` |

---

## 2. Bối cảnh nghiệp vụ

### 2.1. Hiện trạng thực tế: trạm Tân Bình

Trạm Tân Bình (hub Giao Hàng Nhanh, toạ độ 10,808°N – 106,659°E) phục vụ 8 khu vực địa lý (`khu_goc` R01–R08), cách hub 1,4–6,2 km, chia thành khoảng 450 **AOI** (khu nhà, toà văn phòng, trường học...). Mỗi shipper nhận hàng tại trạm (`accept_time`) rồi đi giao (`delivery_time`); hiện trạng được đo trực tiếp từ dữ liệu.

**Quy mô (tập train 01/06–31/08, 92 ngày):**

| Chỉ số | Giá trị |
|---|---|
| Tổng đơn | 29.746 |
| Đơn mỗi ngày (trung bình) | 323 (ít nhất 220, nhiều nhất 620) |
| Shipper mỗi ngày (trung bình) | 12,6 (8–17) |
| Số AOI | 450 |
| Tỷ lệ trễ (hạn 4 giờ) | 20,7% ≈ **67 đơn trễ mỗi ngày** |

**Quy trình điều phối hiện tại:**

| Bước | Ai thực hiện | Cách làm hiện tại (đo từ dữ liệu) | Hạn chế |
|---|---|---|---|
| 1. Hàng về trạm | Trạm | Hàng vào theo nhiều lô (đợt 1–6), shipper nhận tại trạm (`accept_time`) | Lượng đơn dao động mạnh theo giờ và ngày |
| 2. Chia khu | Quản lý trạm | Mỗi AOI có một shipper quen; các shipper quen này giao 64% tổng số đơn (suy ra từ đơn thật). Ranh giới khu không chặt: mỗi shipper đi trung bình 3 trong 8 khu vực mỗi ngày | Tải giữa các shipper lệch nhau; khu rộng làm shipper chạy xa |
| 3. Chia đơn | Quản lý trạm | Đơn của một AOI phần lớn giao cho shipper quen của AOI đó; số đơn mỗi shipper trong ngày rất lệch nhau (hệ số biến thiên khoảng 0,5, notebook 06) | Shipper quá tải thì đơn phải chờ |
| 4. Giao hàng | Shipper | Giao theo thứ tự thuận tiện, không tối ưu lộ trình | Đơn cuối chuyến giao muộn, dễ trễ |
| 5. Ghi nhận | Hệ thống | `delivery_time` so với hạn giao (mục 4.3) | Chỉ biết trễ **sau khi** đã trễ, không cảnh báo trước |

### 2.2. Vấn đề hiện tại

Phân tích tập train (`notebooks/04_phan_tich_tre.ipynb`) cho thấy ba vấn đề, xếp theo mức tác động:

**(1) Tỷ lệ trễ cao và lệch mạnh giữa các khu.** Tỷ lệ trễ chung 20,7% (hạn 4 giờ), nhưng khu R04 (gần trạm) chỉ 12,5% còn khu R06 tới 34,7%, **chênh gần 2,8 lần**. Khu cao thứ hai là R02 (24,9%).

**(2) Nguyên nhân chính là thứ tự giao dồn trong chuyến, không phải "nhiều đơn".** Cần phân biệt rõ: **một shipper giao nhiều đơn không có nghĩa là họ giao trễ.** Ở hai đợt đầu ngày, khu R04 có 21,7% đơn thuộc shipper "quá tải" (nhận hơn 14 đơn/đợt, tức quá số đơn giao kịp trong 4 giờ) nhưng chỉ trễ 13,0%, ngang đơn không quá tải (13,3%), vì các đơn ở gần nhau và gần trạm. Yếu tố quyết định là **đơn đứng thứ mấy trong chuyến**:

   | Thứ tự giao trong chuyến (chuyến ≥ 6 đơn) | Tỷ lệ trễ |
   |---|---|
   | Đơn thứ 1–3 | 3,8% |
   | Đơn thứ 4–6 | 5,3% |
   | Đơn thứ 7–10 | 12,7% |
   | Đơn thứ 11–15 | 33,1% |
   | Đơn thứ 16 trở đi | 75,5% |

   Một shipper chỉ giao kịp khoảng **14 đơn trong 4 giờ** (mỗi điểm ~9,6 phút dừng giao + ~4,1 phút di chuyển ~1 km, trừ ~37 phút chờ trước khi xuất phát). Chuyến quá dài thì các đơn cuối chắc chắn vượt hạn. Đây chính là phần **bài toán B** (chia đơn + xếp lộ trình) tác động được.

   **Tải phải tính theo điểm dừng, không theo số đơn.** Nếu nhiều đơn giao cùng một địa chỉ (cùng nhà, cùng toà nhà) thì shipper chỉ dừng **một lần**, nên tải thật của shipper là số **điểm dừng** cộng quãng đường giữa các điểm, chứ không phải số đơn. Vì vậy mọi phép đo tải (độ lệch tải, "quá tải") và thời gian giao trong đề tài đều tính theo điểm dừng (định nghĩa ở mục 4.4). Trên dữ liệu này hai cách tính gần bằng nhau: chỉ 1,9% đơn của tập train trùng điểm dừng với đơn khác, nên số điểm dừng chỉ ít hơn số đơn 1,0% (`notebooks/07_diem_dung.ipynb`).

**(3) Dồn đơn cho một số shipper.** Ở hai đợt đầu ngày, khu R06 có 21,7% đơn rơi vào shipper quá tải (trễ 45,5% so với 34,4% ở đơn không quá tải); khu R02 là 11,2% (trễ 36,4% so với 25,1%). Đây là phần **bài toán A** (phân vùng cân tải) tác động được.

**Khoảng cách tới trạm chỉ là yếu tố phụ:** tỷ lệ trễ tăng từ 10,4% (dưới 1 km) lên 26,8% (trên 6 km), tăng chậm. Khoảng cách và khu vực cùng nhau chỉ giải thích khoảng 4% biến thiên của trễ (pseudo R² ≈ 0,04); phần lớn còn lại đến từ **cách điều phối**, tức phần đề tài cải thiện được. Phân bố giờ giao và tỷ lệ trễ theo giờ: [phan_bo_gio_giao.png](../figures/phan_bo_gio_giao.png).

### 2.3. Chi phí của hiện trạng

Dữ liệu không ghi chi phí. Nhóm chỉ lượng hoá các khoản **thay đổi được nhờ giải pháp**, trên quy mô tập train (trung bình 12,6 shipper và 67 đơn trễ mỗi ngày). Hai khoản **không đổi giữa các phương án** nên không đưa vào:

- **Thu nhập shipper theo đơn:** GHN trả theo sản lượng, tức (số đơn giao thành công + số điểm lấy/trả hàng) × đơn giá phụ cấp của vùng (Glints, 2026). Cùng một lượng đơn thì tổng tiền trả gần như không đổi, dù chia đơn hay xếp lộ trình thế nào.
- **Nhiên liệu:** shipper tự trả, khoản này đã nằm trong thu nhập. Xe máy tiêu thụ khoảng 2 L/100 km, giá xăng E10 khoảng 20.340 ₫/L (kỳ điều hành 21/12/2026), tức khoảng 400 ₫/km. Quãng đường giảm được báo cáo qua chỉ số tổng km (mục 7.1), không quy ra chi phí của trạm.

**(1) Chi phí trễ quy đổi (giả định)**

| | Cách tính | Giá trị |
|---|---|---|
| Mỗi ngày | 67 đơn trễ × 21.000 ₫ | ≈ **1,41 triệu ₫** |
| Mỗi tháng (30 ngày) | | ≈ **42,2 triệu ₫** |
| Mỗi năm (365 ngày) | | ≈ **514 triệu ₫** |

- **Căn cứ đơn giá:** 21.000 ₫ là cước nội thành TP.HCM cho đơn 0–3 kg của GHN. Theo chính sách bồi thường của GHN (áp dụng cho đơn trước 20/05/2026), đơn phát cho người nhận trễ so với thời gian toàn trình thì GHN **không thu cước** đơn đó.
- **Hạn chế:** GHN tính trễ theo thời gian toàn trình (khoảng 1 ngày với đơn nội thành), còn đề tài dùng mốc 4 giờ (mục 4.3), chặt hơn nhiều. Bản chính sách bồi thường mới (từ 20/05/2026) cũng không ghi rõ điều khoản cho đơn giao trễ. Vì vậy đây là **ước lượng minh hoạ bậc độ lớn**, không phải chi phí GHN thực chịu.
- **Cách dùng khi có kết quả:** tiền tiết kiệm = số đơn trễ giảm được × 21.000 ₫.

**(2) Uy tín và mất khách (định tính)**

Chuỗi tác động: đơn trễ → người nhận phàn nàn, huỷ hoặc từ chối nhận → shop mất đơn, bị đánh giá xấu → **shop đổi hãng vận chuyển**. Khách hàng trực tiếp của GHN là shop, nên đây mới là thiệt hại thật của GHN. Chưa tìm được khảo sát định lượng riêng cho Việt Nam; các nghiên cứu trong nước chỉ kết luận rằng dịch vụ giao hàng chặng cuối ảnh hưởng tới sự hài lòng của khách. Số liệu quốc tế:

| Nguồn | Kết quả |
|---|---|
| project44 (2024) | 58% người Mỹ và 76% người Anh khó quay lại mua nếu từng bị giao trễ so với ngày hứa |
| Voxware (2014) | 14% bỏ hẳn nhà bán sau **chỉ một lần** giao trễ |
| Sendcloud (2025) | Giao trễ làm giảm lòng tin ở 31,9% khách |
| Bringg (2026) | Giao trễ là nguyên nhân số 1 khiến khách rời bỏ |

**Minh hoạ:** 67 đơn trễ/ngày ≈ 2.010 người nhận gặp đơn trễ mỗi tháng. Nếu 14% bỏ đi như khảo sát Voxware, khoảng **281 người/tháng** có nguy cơ mất. Các khảo sát làm ở Mỹ và Anh, tính trễ theo **ngày** so với ngày hứa, nên chỉ dùng để minh hoạ xu hướng, không quy ra tiền.

**(3) Số shipper cần thiết**

Mỗi shipper có những khoản chi **cố định theo đầu người**, không phụ thuộc số đơn: tuyển dụng và đào tạo, trang bị (đồng phục, thùng hàng, tài khoản), công quản lý trạm, tuyển bù người nghỉ việc, và lương cứng nếu có. Nếu cùng lượng đơn mà cần ít shipper hơn, trạm **không phải tuyển thêm người**, kể cả khi nhu cầu tăng (tập test đã đông hơn tập train: trung bình 337 so với 323 đơn mỗi ngày).

*Ước lượng thô:* mỗi đơn tốn khoảng 13,7 phút, gồm 9,6 phút dừng giao và 4,1 phút di chuyển (mục 2.2). Giải pháp không rút ngắn được phần dừng giao, chỉ rút ngắn phần di chuyển nhờ khu gọn hơn và lộ trình tối ưu hơn:

| Giả sử giảm được quãng đường | Thời gian mỗi đơn | Số shipper cần (hiện 12,6) |
|---|---|---|
| 20% | 12,9 phút | ≈ 11,8 |
| 30% | 12,5 phút | ≈ 11,5 |
| 40% | 12,1 phút | ≈ 11,1 |

Tức bớt được khoảng **1 shipper mỗi ngày**. Con số không lớn vì khoảng 70% thời gian là dừng giao. Ước lượng này chỉ tính khối lượng công việc, **chưa** tính lợi ích từ việc ưu tiên đơn gấp và cân tải (phần giảm trễ chính), nên số thật có thể tốt hơn. **Số chính thức lấy từ KB4 (mục 7.2).** Nếu cần quy ra tiền: số shipper không cần tuyển × chi phí cố định mỗi shipper, chạy độ nhạy với vài mức chi phí, vì chưa có số thật của doanh nghiệp.

*Nguồn mục 2.3:* GHN – Chính sách bồi thường cho đơn trước 20/05/2026 (ghn.vn/pages/chinh-sach-boi-thuong-cua-ghn); GHN – Bảng giá dịch vụ giao hàng (ghn.vn/pages/dich-vu-giao-hang); Glints – Mức lương shipper (glints.com/vn/blog/muc-luong-shipper); Báo Văn Hóa – Giá xăng dầu 21/12/2026; Znews và Spritmonitor – mức tiêu hao xăng xe máy Honda; project44 qua Retail Brew (2024); Voxware qua SupplyChainBrain (2014); Sendcloud (2025); Bringg (2026). *L2 kiểm tra lại các báo cáo gốc trước khi trích dẫn chính thức.*

### 2.4. Quy trình đề xuất (TO-BE)

```
                  Dữ liệu lịch sử (nhu cầu theo AOI)
                                 │
                                 ▼
          [Bài toán A] Phân vùng + phân bổ shipper    (đầu mỗi tháng,
                                 │                     hoặc khi nhu cầu lệch nhiều)
                                 ▼
                   Bản đồ khu + số shipper mỗi khu
                                 │
   Đơn về trạm (accept_time) ─► [Dự báo] p_o ─────►│
   Đơn tồn từ đợt trước ──────────────────────────►│
   Shipper có mặt hôm nay ────────────────────────►│
                                 ▼
          [Bài toán B] Ghép chuyến + giao cho shipper    (mỗi đợt giao)
                                 │
                                 ▼
       Lộ trình từng shipper; đơn không kịp → dời đợt sau, ưu tiên đợt sau
                                 │
                                 ▼
               Quản lý trạm duyệt ─► Shipper giao ─► Ghi nhật ký
```

**Các bên tham gia:**

| Vai trò | Trong hệ thống |
|---|---|
| Khách | Người nhận hàng (vị trí AOI trong dữ liệu) |
| Quản lý trạm | Duyệt bản đồ khu (A) và phương án chia đơn (B); xử lý ngoại lệ |
| Shipper | Nhận danh sách đơn, giao theo thứ tự đề xuất |
| Hệ thống điều phối | Tính phương án A, B; lập lại phương án khi có biến động; ghi nhật ký |

Hệ thống **đề xuất phương án**, quản lý trạm là người duyệt.

### 2.5. Quan hệ giữa các thành phần

| | Bài toán A | Bài toán B |
|---|---|---|
| Tầng quyết định | Chiến thuật | Vận hành |
| Tần suất | Đầu tháng, hoặc khi nhu cầu lệch quá ngưỡng | Mỗi đợt giao trong ngày |
| Dữ liệu dùng | Nhu cầu **lịch sử** theo AOI | Đơn **trong đợt** và đơn tồn |
| Đầu ra cho bên kia | Ranh giới khu, tỷ lệ shipper mỗi khu → đầu vào của B | Số đơn tồn, tải thực tế từng khu → tín hiệu để A lập lại vùng |

Thành phần dự báo chạy ngay khi trạm nhận đơn và trả `p_o` cho B. Mỗi thành phần có đối chứng và chỉ số riêng, chạy và đánh giá độc lập được. Đóng góp của dự báo được đo bằng cách chạy B **có** và **không có** `p_o` (mục 6.5).

---

## 3. Phát biểu bài toán

### 3.1. Bài toán A: Phân vùng giao hàng và phân bổ shipper

**Phát biểu hình thức** (cho một trạm)

- **Đơn vị không gian** `u ∈ U`: các AOI thuộc vùng phục vụ của trạm, có tọa độ tâm `(lat_u, lng_u)` (trung bình tọa độ các đơn thật của AOI) và nhu cầu `d_u` (số đơn thật trung bình mỗi ngày trên tập train).
- **Biến quyết định:** `x_uz = 1` nếu AOI `u` thuộc khu `z`, với `z = 1..Z`; `n_z` là số shipper của khu `z`.
- **Mục tiêu:** khu gọn, tức tổng khoảng cách có trọng số nhu cầu tới tâm khu nhỏ nhất:
  `min Σ_u Σ_z d_u · dist(u, c_z) · x_uz`
- **Ràng buộc:**
  - Mỗi AOI thuộc đúng một khu: `Σ_z x_uz = 1`. **Không tách AOI** (một AOI là một khu nhà hoặc tòa nhà).
  - Cân bằng tải: `(1 − β) · D/Z ≤ Σ_u d_u · x_uz ≤ (1 + β) · D/Z`, với `D = Σ d_u`, `β` là độ lệch cho phép (mặc định 0,15).
  - Phân bổ shipper: `n_z ≥ 1` nguyên, `Σ_z n_z = K`. Chọn `n_z` sao cho **tải mỗi shipper lớn nhất là nhỏ nhất**: `min max_z (tải_z / n_z)`; nếu hoà, chọn cách gần tỷ lệ tải nhất. `K` là **số shipper thật** của trạm (mục 4.4). Cách giải ở mục 6.3, bước 4.
- **Điều kiện lập lại vùng:** đầu mỗi tháng, hoặc khi tải thực tế của một khu lệch quá `γ` (mặc định 30%) so với tải thiết kế trong 7 ngày liên tiếp. Đây là quy tắc cho lúc vận hành lâu dài; phần thực nghiệm chỉ có một tháng test nên dùng một bản đồ khu cố định (mục 10).

**Bảng đặc tả**

| Thành phần | Nội dung |
|---|---|
| **Đầu vào** | Danh sách AOI có tọa độ và nhu cầu; số khu `Z`; số shipper `K`; tham số `β`. Hợp lệ khi mọi AOI có tọa độ và `d_u ≥ 0` |
| **Trạng thái** | Bản đồ khu đang dùng, tải thiết kế và tải thực tế 7 ngày gần nhất của mỗi khu |
| **Điều kiện kích hoạt** | Đầu tháng; hoặc tải lệch quá `γ`; hoặc `K` thay đổi |
| **Đầu ra** | Khu của từng AOI, tâm khu, tải thiết kế, số shipper mỗi khu, chỉ số chất lượng phân vùng |
| **Mục tiêu** | Khu gọn và cân bằng tải |
| **Ràng buộc** | Như trên; cân bằng tải là **bắt buộc**, độ gọn là **tiêu chí chọn** giữa các phương án khả thi |
| **Ngoại lệ** | AOI thiếu tọa độ; AOI mới chưa có trong train; không cân bằng được với `β` hiện tại; `K < Z` |

### 3.2. Bài toán B: Ghép chuyến và chia đơn cho shipper

**Phát biểu hình thức** (cho một khu `z`, đợt giao `w` bắt đầu lúc `t_w`)

- **Đợt giao:** shipper xuất phát từ trạm theo các đợt trong ngày. Đợt gốc được **đọc từ dữ liệu** (mục 4.4): các phân vị của giờ xuất phát chuyến thật trên tập train, tính ở mức trạm, hiện là 08:00, 09:15 và 14:45. Đợt gốc dài hơn 1 giờ có thêm đợt phụ mỗi giờ, để shipper đã quay về trạm được điều lại ngay.
- **Đơn cần giao** `o ∈ O_zw`: đơn có `accept_time ≤ t_w` chưa giao, gồm cả đơn tồn. Mỗi đơn có tọa độ, hạn giao `h_o` (mục 4.3), **độ gấp** `s_o = h_o − t_w` (số giờ còn lại; âm là đã trễ) và **nguy cơ trễ** `p_o` do thành phần dự báo trả về.
- **Điểm dừng** `i ∈ I_zw`: các đơn cần giao cùng địa chỉ được gộp thành một điểm dừng (định nghĩa ở mục 4.4); địa chỉ có nhiều hơn `Q` đơn thì tách trước thành nhiều điểm dừng, mỗi điểm tối đa `Q` đơn. Ghép chuyến, xếp lộ trình và tính thời gian đều làm trên điểm dừng; một điểm dừng không bị tách cho hai shipper.
- **Shipper** `k ∈ S_zw`: shipper có mặt trong ngày (theo dữ liệu thật) và đang ở trạm lúc bắt đầu đợt. Mỗi chuyến chở tối đa `Q` đơn, dài tối đa `H` phút tính từ lúc xuất phát đến lúc quay về trạm.
- **Biến quyết định:** `y_ok = 1` nếu đơn `o` giao cho shipper `k` trong đợt `w` (các đơn cùng điểm dừng luôn cùng shipper); đơn không được gán thì dời sang đợt sau.
- **Nhóm M:** các đơn có `h_o < t_{w+1}`, tức dời sang đợt sau là chắc chắn trễ.
- **Mức ưu tiên** của đơn: `P(s_o, p_o) = M` (rất lớn) nếu đơn thuộc nhóm M; `P = p_o / s_o` trong các trường hợp còn lại (đơn còn ít giờ và có nguy cơ cao thì ưu tiên hơn). `P` quyết định đơn nào được chọn khi thiếu năng lực, và chuyến nào được giữ khi số chuyến nhiều hơn số shipper. Phương án không dùng dự báo thay `p_o` bằng một hằng số, để so sánh.
- **Mục tiêu** (theo thứ tự ưu tiên):
  1. Ít đơn trễ nhất, trước hết là không dời đơn nhóm M.
  2. Tổng quãng đường nhỏ nhất.

  Bước ghép chuyến giữ đúng thứ tự này: hạn giao là điều kiện bắt buộc khi ghép, quãng đường tiết kiệm được là tiêu chí chọn cặp để ghép trước. Vì vậy không cần hệ số quy đổi giữa km và đơn trễ. Tải giữa các shipper không nằm trong mục tiêu; nhóm chỉ đo để báo cáo (mục 7).
- **Số shipper điều trong đợt** `k_w` (*số chuyến = số shipper điều đi*): là số chuyến còn lại khi không ghép thêm được nữa (mục 6.5), không phải chọn trước. Nếu nhiều hơn số shipper đang ở trạm thì giữ các chuyến có tổng `P` lớn nhất, điểm dừng của các chuyến còn lại dời đợt.
- **Ràng buộc:**
  - Mỗi đơn giao cho nhiều nhất một shipper: `Σ_k y_ok ≤ 1`.
  - Sức chứa: mỗi chuyến tối đa `Q` đơn.
  - Thời lượng chuyến: `T_k = L_k / v + t_dv · (số điểm dừng của shipper k) ≤ H`, với `L_k` gồm cả đường về trạm. Thời gian dừng tính **mỗi điểm dừng một lần**, dù điểm đó có nhiều đơn. `t_cho` không tính vào `T_k`: nó chỉ làm lùi giờ xuất phát (mục 6.5, bước 6).
  - Hạn giao: khi ghép hai chuyến, không được làm trễ điểm dừng nào vốn kịp hạn nếu shipper đi thẳng từ trạm tới điểm đó.
- **Đơn trễ:** đơn có thời điểm giao (tính theo mục 6.5) sau `h_o`.

**Bảng đặc tả**

| Thành phần | Nội dung |
|---|---|
| **Đầu vào** | Đơn cần giao của khu; shipper đang ở trạm; tham số `Q, v, t_dv, t_cho` (ước lượng từ dữ liệu) và `H` (chọn trên validation). Đơn hợp lệ khi có `order_id`, tọa độ, `accept_time` |
| **Trạng thái** | Danh sách đơn tồn và số lần đã bị dời của mỗi đơn; shipper có mặt hôm nay |
| **Điều kiện kích hoạt** | Đầu mỗi đợt; hoặc có sự kiện giữa đợt: shipper nghỉ đột xuất |
| **Đầu ra** | Danh sách đơn và thứ tự giao của từng shipper; đơn bị dời và lý do; chỉ số của đợt |
| **Mục tiêu** | Như trên |
| **Ràng buộc** | Sức chứa, thời lượng chuyến và không ghép làm trễ điểm dừng vốn kịp hạn là **bắt buộc**; số đơn trễ và quãng đường là **tiêu chí chọn**; cân bằng tải chỉ đo để báo cáo |
| **Ngoại lệ** | Đơn thiếu tọa độ; đơn thuộc AOI ngoài các khu; tổng nhu cầu vượt năng lực khu; bộ giải quá thời gian; thiếu `p_o` (mục 6.6) |

---

## 4. Đầu vào

### 4.1. Dữ liệu nguồn: `vn_lastmile_tanbinh`

- **File:** `data/vn_lastmile_tanbinh/vn_lastmile_tanbinh/orders_delivery.csv` (đơn giao hàng, ~97.6 nghìn dòng sau khi bỏ dòng trùng) và `trajectory_2026-10.csv` (quỹ đạo GPS shipper tháng 10, chưa dùng).
- **Phát hiện quan trọng (notebook 02, mục 0):** `accept_gps_lat/lng` trùng nhau giữa mọi `region_id` (cùng một điểm nhận hàng vật lý) và phần lớn shipper giao ở nhiều `region_id` khác nhau (tính cả 9 tháng, 27/43 shipper giao đủ cả 8 `region_id`) → **chỉ có 1 trạm thật** (hub Tân Bình). `region_id` ở đây chỉ là nhãn khu vực địa lý (phường), đổi tên thành `khu_goc` trong dữ liệu đã xử lý, dùng để xem độ lệch theo khu vực chứ không phải để chọn trạm.
- **Chất lượng dữ liệu thô:** có ô trống ở `courier_id` (1.122 dòng), `aoi_id` (4.897 dòng), `accept_time`/`delivery_time`, một số toạ độ `lat`/`lng` bị hoán đổi hoặc bằng 0, và 54 dòng trùng hoàn toàn — đều được loại ở bước làm sạch (notebook 02).
- **Nguồn:** dữ liệu `vn_lastmile_tanbinh` trên Hugging Face.

| Trường | Ý nghĩa | Dùng để |
|---|---|---|
| `order_id` | Mã đơn (ẩn danh) | Định danh đơn |
| `courier_id` | Mã shipper (ẩn danh) | Khu giao thật, cách chia đơn thật, số shipper thật mỗi ngày |
| `region_id` (→ `khu_goc`) | Mã khu vực địa lý (phường) | Xem độ lệch theo khu vực; **không phải trạm** (mục trên) |
| `aoi_id`, `aoi_type` | Mã và loại khu (khu dân cư, văn phòng, trường học...) | Đơn vị không gian của bài toán A; đặc trưng dự báo |
| `lng`, `lat` | Tọa độ điểm giao | Vị trí đơn, tâm AOI |
| `accept_time`, `accept_gps_lng/lat` | Thời điểm và vị trí shipper nhận hàng tại trạm | Thời điểm đơn về trạm; vị trí trạm |
| `delivery_time`, `delivery_gps_lng/lat` | Thời điểm và vị trí giao thật | Nhãn trễ; thứ tự giao thật; ước lượng tốc độ |
| `ds` | Ngày, dạng `MMDD` | Chia dữ liệu theo thời gian |

Thời gian có dạng `MM-DD HH:MM:SS`, **không ghi năm**. Bộ dữ liệu là của năm 2026, còn khi đọc nhóm gán năm giả định 2000 cho gọn. Vì vậy đặc trưng "thứ trong tuần" của mô hình dự báo lệch đều 3 ngày so với lịch thật (thứ Hai thật được ghi là thứ Năm). Mỗi nhãn vẫn ứng với đúng một thứ, nên chu kỳ tuần không mất; thử tính lại theo lịch 2026 thì PR-AUC trên test gần như không đổi (0,513 so với 0,515).

**Làm sạch** (notebook 02): bỏ dòng trùng hoàn toàn; bỏ đơn thiếu `courier_id`, `aoi_id`, `accept_time` hoặc `delivery_time`; bỏ đơn có `delivery_time < accept_time`; bỏ tọa độ cách tâm quá 100 km (bắt được cả toạ độ hoán đổi và toạ độ bằng 0).

### 4.2. Dữ liệu dùng cho từng thành phần

| Thành phần | Dữ liệu thật dùng | Lấy từ | Phần không lấy trực tiếp từ dữ liệu |
|---|---|---|---|
| **Dự báo** | Mọi đơn của trạm trong 3 tháng train (29.746 đơn) để huấn luyện; tháng 9 và tháng 10 để kiểm tra | Nhãn: `delivery_time` so với `h_o`. Đặc trưng: `aoi_id`, `aoi_type`, `region_id`, `accept_time`, tọa độ, tải của trạm | **Quy tắc hạn giao** `h_o` (mục 4.3) |
| **Bài toán A** | AOI và số đơn thật mỗi AOI mỗi ngày; khu giao thật của từng shipper làm đối chứng | `aoi_id`, `lng`, `lat`, `ds`, `courier_id` | **Không có** |
| **Bài toán B** | Đơn thật trong tập test: vị trí, thời điểm về trạm, `p_o`; shipper có mặt thật mỗi ngày | `order_id`, `lng`, `lat`, `accept_time`, `courier_id`, `ds` | **Không có tham số tự đặt**; `v`, `t_dv`, `Q`, `t_cho` ước lượng từ dữ liệu (mục 4.4); `H` chọn trên validation (mục 6.1) |

**Đánh giá:**
- Chất lượng dự báo (PR-AUC, Brier) so với nhãn trễ thật.
- Độ cân bằng tải và độ gọn của khu đề xuất so với **khu giao thật** (đo từ dữ liệu).
- Kết quả thật của cách làm AS-IS: tỷ lệ trễ, số đơn mỗi shipper, thứ tự giao.

**Tính lại thời điểm giao:** khi áp dụng cách điều phối mới, thời điểm giao của từng đơn chưa từng xảy ra, nên nhóm **tính lại** bằng mô hình thời gian di chuyển ước lượng từ dữ liệu (mục 4.4). Để công bằng, **cách làm hiện tại cũng được tính lại bằng đúng mô hình đó** rồi so với kết quả ghi trong dữ liệu, nhằm đo sai số của bộ đánh giá (mục 6.5).

### 4.3. Hạn giao và định nghĩa đơn trễ

Dữ liệu **không có trường hạn giao**. Nhóm tự đặt một quy tắc nghiệp vụ (notebook 02):

- **Quy tắc: giao trong 4 giờ kể từ lúc trạm nhận đơn**, tức `h_o = accept_time + 4 giờ`.
- **Đơn trễ:** `delivery_time > h_o`.
- **Lý do chọn mốc 4 giờ** (số liệu từ `notebooks/02_lam_sach.ipynb`, `notebooks/05_do_nhay_han_giao.ipynb`): thời gian giao thực tế có trung vị 2,3 giờ nhưng đuôi dài tới hơn 1 ngày (P90 khoảng 6,3 giờ trên cả 9 tháng, 7,0 giờ trên các tháng 6–10 mà đề tài dùng). Mốc 3 giờ cho tỷ lệ trễ 34,4%, vượt ngưỡng hợp lý 30%; mốc 4 giờ cho tỷ lệ trễ trong khoảng hợp lý:

  | Quy tắc | Tỷ lệ trễ (tập train) |
  |---|---|
  | Giao trong 2 giờ | 57,3% |
  | Giao trong 3 giờ | 34,4% |
  | **Giao trong 4 giờ (chọn)** | **20,7%** |
  | Giao trong 5 giờ | 14,8% |

  Với 4 giờ, tỷ lệ trễ chung (22% trên toàn bộ dữ liệu sạch, notebook 02) nằm trong khoảng hợp lý (5–30%) và khác biệt rõ giữa các `khu_goc` (R04 khoảng 12,5%, R06 khoảng 34,7%, tập train).
- L2 tìm căn cứ cho quy tắc (cam kết giao nhanh trong vài giờ của các hãng giao hàng đô thị, các bài báo về giao hàng trong ngày) và đưa vào mục 1.5.
- **Phân tích độ nhạy:** tính lại tỷ lệ trễ của hiện trạng với 2, 3 và 5 giờ quanh mốc 4 giờ đã chọn (`notebooks/05_do_nhay_han_giao.ipynb`) và chạy lại bài toán B với 3 và 5 giờ (`notebooks/10_kich_ban.ipynb`, mục 4); thứ hạng các `khu_goc` **không hoàn toàn ổn định** giữa các mốc: khu R04 luôn trễ ít nhất, R06 trễ nhiều nhất (ở mốc 2 giờ thì ngang R02, cùng 73,4%), các khu còn lại đổi chỗ tuỳ mốc.

### 4.4. Tham số vận hành: ước lượng từ dữ liệu

| Tham số | Ký hiệu | Cách ước lượng |
|---|---|---|
| Vị trí trạm | hub | Trung vị tọa độ `accept_gps_lng/lat` của các đơn thuộc trạm (shipper nhận hàng tại trạm) |
| Số shipper mỗi ngày | `K_D` | Số `courier_id` khác nhau có giao đơn trong ngày `D` ở trạm |
| Số shipper thường trực | `K` | Trung vị của `K_D` trên tập train, dùng cho bài toán A |
| Điểm dừng | `i` | Các đơn cần giao của khu trong cùng đợt có **toạ độ GPS giao trùng nhau** (làm tròn 4 chữ số thập phân, khoảng 11 m) gộp thành một điểm dừng; khi tính lại cách làm thật thì gộp trong từng chuyến của từng shipper. Không dùng `aoi_id` để gộp vì một AOI có nhiều nhà. Chỗ có nhiều hơn `Q` đơn được tách thành nhiều điểm dừng, mỗi điểm tối đa `Q` đơn; dữ liệu chưa gặp trường hợp này (tập test nhiều nhất 7 đơn một điểm). Trên tập train, 1,9% đơn trùng điểm dừng với đơn khác (notebook 07) |
| Tốc độ di chuyển | `v` | Hồi quy trên các cặp **điểm dừng** liên tiếp của cùng shipper: `Δt = t_dv + ρ · khoảng_cách / v` |
| Thời gian giao mỗi điểm dừng | `t_dv` | Hệ số chặn của hồi quy trên (tính trên điểm dừng, không trên đơn, để đơn cùng địa chỉ không bị tính thời gian dừng hai lần) |
| Hệ số đường vòng | `ρ` | Trung vị của (khoảng cách theo mạng đường ÷ khoảng cách chim bay) trên các cặp đơn giao liên tiếp thật, khoảng cách mạng đường tính bằng Dijkstra trên bản đồ OSM (mục 6.8). Khi chưa dựng xong bản đồ thì gộp vào `v` |
| Đợt gốc | `t_w` | Các phân vị của giờ xuất phát chuyến thật trên tập train, tính ở mức trạm (chuyến: chuỗi lần nhận hàng của một shipper cách nhau không quá 30 phút); hiện là 08:00, 09:15, 14:45. Đợt gốc dài hơn 1 giờ có thêm đợt phụ mỗi giờ |
| Sức chứa mỗi chuyến | `Q` | Phân vị 95 số đơn thật của một chuyến (tập train, mức trạm); hiện `Q = 22` |
| Thời lượng tối đa một chuyến | `H` | Chọn trên validation trong lưới {240, 300, 360} phút (mục 6.1), dựa trên phân phối thời lượng chuyến thật tính bằng bộ đánh giá (trung vị khoảng 170 phút, P90 khoảng 330 phút); hiện `H = 360` phút. Không lấy khoảng cách giữa hai đợt làm giới hạn, vì các đợt buổi sáng quá sát nhau. Trong `tham_so` của hàm `chia_don`, `H` là khóa `H_w`, đơn vị giờ |
| Khoảng chờ trước khi xuất phát | `t_cho(trạm, w)` | Theo từng trạm và từng đợt, trên tập train: trung vị của (giờ giao đơn đầu tiên của chuyến − giờ nhận muộn nhất của chuyến − thời gian chặng đầu theo mô hình `khoảng_cách / v + t_dv`). Thay cho `t_cb` chung (thời gian chuẩn bị đầu chuyến), không giới hạn trên |

**Vì sao cần `t_cho`:** shipper không đi giao ngay sau khi nhận hàng xong, và khoảng chờ khác nhau theo khu vực và theo giờ. Trên tập train (`notebooks/03_tham_so.ipynb` mục 6b, `notebooks/04_phan_tich_tre.ipynb` mục 6), `t_cho` đợt 1 dao động rất mạnh theo `khu_goc`: từ khoảng 6 phút (R08) và 9 phút (R04, đông đơn nhất, gần trạm) đến khoảng 124 phút (R02); các đợt chiều muộn (5–6) phần lớn dưới 20 phút, trừ đợt 6 của R06 (49 phút) và R02 (21 phút). Dữ liệu không cho biết shipper làm gì trong khoảng này. Nếu bộ đánh giá cho shipper xuất phát ngay đầu đợt với một thời gian chuẩn bị chung, các phương án mới sẽ giảm trễ buổi sáng **chỉ nhờ giả định**. Kiểm chứng trên val: dùng `t_cho` thay `t_cb` chung làm sai số trung vị giờ giao giảm từ +14,2 xuống +0,8 phút, và lệch tỷ lệ trễ theo khu giảm từ 4,9 xuống 4,4 điểm %. Vì vậy `t_cho` được giữ nguyên như thực tế và **áp dụng như nhau cho mọi phương án**, kể cả cách làm thật khi tính lại; đề tài chỉ cải thiện phần chia đơn và xếp lộ trình. Các đợt 1–6 ở đoạn này tính riêng cho từng khu (`notebooks/03_tham_so.ipynb`, lưu trong `tham_so.json`). Bộ chạy lại của bài toán B dùng ba đợt gốc ở mức trạm, nên `t_cho` cũng lấy ở mức trạm: 9,9, 13,0 và 9,1 phút.

Mọi kết luận kèm **phân tích độ nhạy**: thay `v`, `t_dv`, `Q`, `t_cho` ±20%, kiểm tra thứ hạng giữa các phương án có đổi không.

### 4.5. Quy mô

**Đơn vị nghiên cứu là một trạm duy nhất.** `vn_lastmile_tanbinh` chỉ có **1 trạm thật** (hub Tân Bình, xem mục 4.1); nhóm dùng **toàn bộ dữ liệu** của trạm này, không chọn trạm con nào. Không nhân đơn, không bớt đơn.

| | Tập train (01/06–31/08) |
|---|---|
| Số đơn | 29.746 |
| Số shipper (`K`, trung vị `K_D`) | 13 |
| Số AOI | 450 |
| Tỷ lệ trễ 4 giờ | 20,7% |

Theo `khu_goc` (8 khu vực địa lý trong vùng phục vụ của trạm, không phải trạm riêng — dùng để xem độ lệch không gian, không dùng để chọn phạm vi):

| `khu_goc` | Số đơn (train) | Tỷ lệ trễ 4 giờ (train) |
|---|---|---|
| R04 (đông nhất) | 8.206 | 12,5% |
| R02 | 4.651 | 24,9% |
| R05 | 4.019 | 24,0% |
| R06 | 3.810 | 34,7% |
| R07 | 2.492 | 17,6% |
| R03 | 2.419 | 23,5% |
| R08 | 2.222 | 14,9% |
| R01 | 1.927 | 18,4% |

Các khu có mức trễ trải đều từ khoảng 12% đến khoảng 35%, đủ để xem phương pháp có tác dụng ở cả khu đang làm tốt (R04) lẫn khu đang trễ nhiều (R06, R02). Phần lớn shipper (27/43, tính cả 9 tháng) giao ở **tất cả 8 khu**, không gắn cố định với một khu, nên mỗi `region_id` chỉ là một khu vực địa lý, không phải một trạm riêng.

### 4.6. Ví dụ đầu vào

Bài toán A, một AOI:

```json
{ "aoi_id": "aoi_1532", "aoi_type": 1, "lat": 10.8012, "lng": 106.6523, "nhu_cau_ngay": 6.2 }
```

Bài toán B, một đơn cần giao:

```json
{
  "order_id": "8812031",
  "tram": "TB",
  "khu": 1,
  "aoi_id": "aoi_1532",
  "accept_time": "06-14 08:12",
  "han_giao": "06-14 12:12",
  "do_gap_gio": 2.95,
  "nguy_co_tre": 0.27,
  "lat": 10.8019, "lng": 106.6531,
  "so_lan_bi_doi": 0
}
```

*Giá trị minh họa; định dạng thời gian thật theo dữ liệu. Khu đánh số từ 0, hiện có hai khu (0 và 1). Ở đợt 09:15, đơn này còn 2,95 giờ đến hạn.*

---

## 5. Đầu ra

### 5.1. Bài toán A

```json
{
  "tram": "TB",
  "phien_ban_vung": "train_06_08",
  "trang_thai": "OK",
  "so_khu": 2,
  "tong_shipper": 13,
  "khu": [
    { "khu": 0, "tam": [10.7966, 106.6897], "so_aoi": 265,
      "tai_thiet_ke": 165.0, "so_shipper": 7 },
    { "khu": 1, "tam": [10.7986, 106.6419], "so_aoi": 185,
      "tai_thiet_ke": 158.4, "so_shipper": 6 }
  ],
  "chi_so": { "do_lech_tai_CV": 0.02, "khoang_cach_tb_toi_tam_km": 2.73 }
}
```

*Số của bản đồ khu đang dùng (notebook 06).*

### 5.2. Bài toán B

```json
{
  "tram": "TB",
  "ngay": "06-14",
  "dot": 1,
  "khu": 1,
  "trang_thai": "THIEU_NANG_LUC",
  "phuong_an": [
    { "shipper": "c_1043", "don": ["p12", "p5", "p33"], "km": 6.4,
      "gio_lam": 0.91, "so_don": 3 }
  ],
  "don_doi_dot": [
    { "order_id": "91", "do_gap_gio": 2.5, "ly_do": "Vượt năng lực hoặc thời lượng đợt, còn 2,5 giờ đến hạn" }
  ],
  "chi_so": { "so_don_tre": 0, "tong_km": 6.4, "do_lech_tai_CV": 0.0 },
  "canh_bao": []
}
```

*Số liệu trong ví dụ này là minh họa, chưa phải kết quả chạy.*

### 5.3. Ý nghĩa các trường chính

| Trường | Ý nghĩa | Ai dùng |
|---|---|---|
| `tai_thiet_ke` | Số đơn trung bình mỗi ngày dự kiến của khu | Quản lý trạm |
| `so_shipper` | Số shipper phân cho khu | Quản lý trạm |
| `do_lech_tai_CV` | Hệ số biến thiên của tải giữa các khu (A) hoặc giữa các shipper (B); càng nhỏ càng đều | Quản lý trạm, báo cáo |
| `phuong_an` | Danh sách đơn theo thứ tự giao của từng shipper | Shipper |
| `don_doi_dot` | Đơn dời sang đợt sau, kèm lý do; được ưu tiên ở đợt kế tiếp | Quản lý trạm |
| `trang_thai` | `OK`, `THIEU_TOA_DO`, `NGOAI_KHU`, `THIEU_NANG_LUC`, `PHUONG_AN_DU_PHONG` (mục 6.6) | Hệ thống, nhật ký |
| `canh_bao` | Giải thích bằng lời khi phải xử lý khác thường: đơn bị loại, thiếu `p_o`, dùng phương án dự phòng | Quản lý trạm, nhật ký |

Mỗi kết quả được ghi vào nhật ký (`outputs/logs/`) để truy vết.

---

## 6. Cách giải

### 6.1. Luồng xử lý tổng thể

```
 vn_lastmile_tanbinh ─► Làm sạch ─► Hạn giao, nhãn trễ ─► Ước lượng v, t_dv, Q, đợt, vị trí trạm
                                                                   │
             ┌─────────────────────────────────────────────────────┘
             ▼
   Nhu cầu AOI (train) ─► [A] Phân vùng + phân bổ shipper ─► Bản đồ khu
   Đơn train ─► [Dự báo] huấn luyện, chọn tham số (K-fold) ─► p_o cho mỗi đơn
                                                                   │
             ┌─────────────────────────────────────────────────────┘
             ▼
   Chạy lại từng đợt (test): đơn về trạm (kèm p_o) + đơn tồn ─► [B] Chia đơn, xếp thứ tự giao
             │                                                   │
             │◄─────────── đơn dời đợt, tải thực tế ◄─────────────┘
             ▼
   Chỉ số (tỷ lệ trễ, km, độ lệch tải) ─► So sánh với cách làm thật ─► Web demo
```

**Các bài toán tối ưu trong đề tài**

| Bài toán | Biến quyết định | Mục tiêu | Ràng buộc chính | Cách giải | Lời giải |
|---|---|---|---|---|---|
| A1. Gán AOI vào khu | `x_uz ∈ {0,1}` | Khu gọn: `min Σ d_u · dist(u, c_z) · x_uz` | Mỗi AOI đúng một khu; tải mỗi khu trong `(1 ± β) · D/Z` | K-means có trọng số tìm tâm, MIP (HiGHS qua `scipy.optimize.milp`) gán cân bằng tải, lặp | Gần tối ưu (lặp giữa tâm và gán) |
| A2. Chia shipper cho khu | `n_z` nguyên | `min max_z (tải_z / n_z)` | `n_z ≥ 1`, `Σ n_z = K` | **Vét cạn** `C(K−1, Z−1)` cách chia (chia kẹo Euler) | **Tối ưu chắc chắn** |
| B1. Ghép chuyến, chốt số shipper | `y_ok ∈ {0,1}`; `k_w` nguyên | Ít đơn trễ nhất, rồi ít km nhất | Mỗi điểm dừng tối đa một shipper; `≤ Q` đơn; `T_k ≤ H`; không làm trễ điểm dừng vốn kịp hạn; `k_w` ≤ số shipper đang ở trạm | **Clarke–Wright** (phương pháp chính): mỗi điểm dừng bắt đầu là một chuyến, ghép dần hai chuyến tiết kiệm nhiều km nhất mà vẫn thoả ràng buộc. Số chuyến còn lại là `k_w`; nhiều hơn số shipper thì giữ các chuyến có tổng `P(s_o, p_o)` lớn nhất | Heuristic |
| B2. Thứ tự giao | thứ tự các đơn của mỗi shipper | Quãng đường ngắn nhất (TSP) | Xuất phát và về trạm | OR-Tools Routing có giới hạn thời gian; dự phòng láng giềng gần nhất + 2-opt | Gần tối ưu |
| So sánh cho B1: phân cụm trước | số cụm `k` và cụm của từng điểm dừng | Nhỏ nhất: số đơn trễ + số đơn nhóm M bị dời + `λ` · km | Như B1 | Với mỗi `k`, phân cụm bằng GMM hoặc K-means có trọng số, rồi chèn từng điểm dừng theo mức ưu tiên (mục 6.5) | Heuristic |
| Khoảng cách hai điểm trên bản đồ | đường đi trên mạng đường OSM | Đường ngắn nhất | | Dijkstra, A* trên bản đồ OSM (mục 6.8) | Tối ưu chắc chắn (cả hai) |
| Dự báo `p_o` | tham số mô hình | Phân loại trễ tốt nhất | Không dùng thông tin tương lai | LightGBM, chọn tham số bằng Optuna và K-fold theo thời gian (mục 6.4) | Tốt nhất trong các cấu hình thử |
| Chọn phương pháp ghép chuyến và tham số `H` | phương pháp, giá trị tham số | Ít đơn trễ nhất trên validation (bằng nhau thì ít km hơn) | `β` giữ 0,15; `Z` lấy từ bài toán A | Tìm kiếm lưới riêng cho từng phương pháp: `H ∈ {240, 300, 360}` phút; GMM và K-means thêm `λ ∈ {0,03; 0,1; 0,3}` (notebook 09). Hiện chọn Clarke–Wright, `H = 360`; `Z = 2` (mục 6.3) | Tốt nhất trong lưới thử |

**Vì sao không giải một bài toán lớn duy nhất:** gộp A, B1, B2 cho mọi đợt thành một mô hình thì quá lớn để giải. Đề tài tách theo tầng quyết định (A theo tháng, B theo đợt) và theo bước (ghép chuyến bằng Clarke–Wright, rồi xếp lại thứ tự giao trong từng chuyến). Mỗi đợt chỉ biết các đơn đã về trạm, đúng với thực tế vận hành. Vì vậy lời giải là gần tối ưu, không chứng minh được là tốt nhất; nhóm đánh giá bằng cách so với cách làm thật và các phương án khác (mục 6.5).

**Độ lớn không gian tìm kiếm** (giải thích vì sao mỗi bài dùng cách giải khác nhau), ví dụ trạm Tân Bình (`K = 13`, 450 AOI, `Z = 2`):

| Việc cần chia | Thứ được chia | Số cách | Hệ quả |
|---|---|---|---|
| Shipper vào khu | Giống nhau, chỉ đếm số lượng | `C(12, 1) = 12` | Thử hết được ngay (với `Z = 5` cũng chỉ có `C(12, 4) = 495` cách) |
| AOI vào khu | Khác nhau | khoảng `2^450` | Không thử hết được, dùng MIP |
| Thứ tự giao 13 đơn | Khác nhau | `13! ≈ 6,2 tỷ` | Dùng OR-Tools và heuristic |

### 6.2. Chia dữ liệu theo thời gian

`vn_lastmile_tanbinh` kéo dài từ 01/03 đến 30/11 (273 ngày), lượng đơn khá ổn định theo tháng (khoảng 9.900–12.100 đơn/tháng). Nhóm dùng tháng 6–10 theo các khoảng bên dưới; tháng 3–5 và 11 chưa dùng đến.

| Tập | Khoảng thời gian | Dùng để |
|---|---|---|
| Train | 01/06 – 31/08 | Nhu cầu AOI cho bài toán A; ước lượng tham số vận hành; huấn luyện dự báo |
| Validation | 01/09 – 30/09 | Chọn phương pháp ghép chuyến và `H`; kiểm tra xác suất của mô hình dự báo; đo sai số bộ đánh giá |
| Test | 01/10 – 31/10 | Đánh giá cuối, không dùng để chọn |

Số đơn mỗi ngày tăng nhẹ từ tháng 6 (317) đến tháng 10 (337), nên nhu cầu ở tập test cao hơn tập train; khi báo kết quả cần ghi rõ điều này.

**Ghi chú về tập test:** bài toán B đã chạy trên test một lần ngày 01/01/2027, khi GMM còn là phương pháp chính. Kết quả đó cho thấy Clarke–Wright tốt hơn, nên nhóm xem lại lựa chọn. Phương pháp chính hiện tại được chọn trên validation (mục 6.5), rồi chạy lại trên test ngày 02/01/2027 (notebook 09).

Bài toán A chỉ dùng nhu cầu quá khứ; bài toán B mỗi đợt chỉ biết các đơn đã về trạm đến lúc đó.

### 6.3. Phương pháp cho bài toán A

| Bước | Cách làm |
|---|---|
| 1. Khởi tạo | K-means có trọng số nhu cầu (k-means++) trên tọa độ AOI, `Z` cụm |
| 2. Cân bằng | Cố định tâm, giải **bài toán gán có ràng buộc cân bằng tải** (MIP, bộ giải HiGHS qua `scipy.optimize.milp`) |
| 3. Lặp | Cập nhật tâm theo trọng số, lặp bước 2 đến khi gán không đổi hoặc đủ số vòng |
| 4. Phân bổ shipper | Liệt kê **mọi** cách chia `K` shipper cho `Z` khu với `n_z ≥ 1`. Theo công thức chia kẹo Euler (*stars and bars*) có `C(K−1, Z−1)` cách, ví dụ trạm Tân Bình với `K = 13`, `Z = 2` có 12 cách. Chọn cách có `max_z (tải_z / n_z)` nhỏ nhất, hoà thì chọn cách gần tỷ lệ tải nhất (tổng `\|n_z − K · tỷ lệ tải_z\|` nhỏ nhất); cài đặt ở `src/zoning.py` (`phan_bo_vet_can`). Kết quả là **tối ưu chắc chắn** theo tiêu chí này. *(Ghi chú: "Euler" ở đây là công thức chia kẹo để đếm số cách chia. Đường đi Euler, tức đi qua mọi cạnh đúng một lần, hợp với bài toán phải đi hết mọi con đường như thu gom rác hay quét đường; giao hàng chỉ cần ghé từng điểm dừng nên tìm đường dùng Dijkstra/A* và TSP.)* Phương pháp phần dư lớn nhất (làm tròn theo tỷ lệ tải) giữ làm phương án so sánh và dự phòng khi `C(K−1, Z−1)` quá lớn (trên 10^6). Mỗi ngày, `K_D` shipper thật được chia theo cùng cách tính |
| 5. Kiểm tra | Độ lệch tải, độ gọn; báo các khu không liền mạch để quản lý xem xét |
| Chọn `Z` | Lấy `Z` có CV tải shipper thấp nhất trên validation (notebook 06), hiện `Z = 2`; bài toán B dùng lại `Z` này. Chia khu có cái giá của nó: trên validation, đề xuất trễ 5,5% khi không chia khu (`Z = 1`), 6,7% khi `Z = 2` và 8,4% khi `Z = 3`. Đổi lại, `Z = 2` cho tải giữa các shipper đều hơn (CV 0,229 so với 0,272 khi không chia). Trên test, chia khu làm trễ thêm 1,2 điểm % (khoảng 95% theo ngày: 0,6–2,0; notebook 10, mục 5). Kết quả báo cáo kèm cả phương án không chia khu |

| Phương án so sánh | Vai trò |
|---|---|
| **Đối chứng: khu giao thật** (mỗi shipper giữ tập AOI mà họ giao nhiều nhất trên train) | Cách làm hiện tại, đo từ dữ liệu |
| K-means có trọng số, không ràng buộc cân bằng | Đo đóng góp của ràng buộc cân bằng |
| K-means + gán cân bằng tải (đề xuất) | Phương án chính |

Với `Z = 2` và `Z = 3`, hai cách cho cùng một bản đồ khu: K-means có trọng số đã đủ cân bằng (CV giữa hai khu là 0,02 khi `Z = 2`), nên ràng buộc không phải sửa gì. Ràng buộc chỉ có tác dụng từ `Z = 4` trở lên, ví dụ `Z = 4` giảm CV giữa các khu từ 0,35 xuống 0,15 (notebook 06).

### 6.4. Thành phần dự báo nguy cơ trễ

| Mục | Nội dung |
|---|---|
| Biến đích | `y_o = 1` nếu `delivery_time > h_o` (mục 4.3) |
| Thời điểm dự báo | Lúc trạm nhận đơn (`accept_time`), chỉ dùng thông tin có đến lúc đó (chống rò rỉ) |
| Đặc trưng (16) | **Vị trí:** `khu_goc`, `aoi_type`, khoảng cách từ trạm đến điểm giao. **Thời gian:** giờ nhận, số giờ còn lại đến 21:00, thứ trong tuần (mục 4.1). **Tải lúc nhận đơn:** số đơn đã nhận trong ngày và số đơn đang tồn (của trạm, của khu), số shipper có mặt, số đơn đã nhận trên mỗi shipper. **Lịch sử, chỉ tính các ngày trước:** tỷ lệ trễ và số đơn của AOI, tỷ lệ trễ của khu, tỷ lệ trễ của trạm trong 7 ngày. Không đưa thẳng mã `aoi_id` vào mô hình, chỉ dùng qua tỷ lệ trễ lịch sử của AOI |
| Không dùng | Đặc trưng của shipper (`courier_id`): bài toán B mới quyết định shipper nào giao, nên dự báo không được biết trước điều này |
| Mô hình | Đối chứng theo AOI (tỷ lệ trễ lịch sử của AOI), Logistic Regression có trọng số lớp, và **LightGBM** (mô hình chọn). Tham số LightGBM chọn bằng Optuna trên K-fold của tập train; Optuna chọn không dùng trọng số lớp |
| Hiệu chỉnh xác suất | Đã thử Isotonic và Platt trên validation (học ở nửa đầu, đo ở nửa sau). Cả hai không làm Brier tốt hơn (0,179 và 0,178, so với 0,175 khi giữ nguyên), nên `p_o` là xác suất gốc của LightGBM |
| Đánh giá chéo | **K-fold theo thời gian** (rolling-origin, ví dụ `TimeSeriesSplit` với K = 5) trên tập train: mỗi fold huấn luyện trên các ngày trước và kiểm tra trên khoảng 15 ngày ngay sau (4.957 đơn). **Không xáo trộn** như K-fold thường, vì như vậy mô hình được dùng dữ liệu tương lai để đoán quá khứ (rò rỉ). Báo cáo trung bình và độ lệch chuẩn PR-AUC, Brier qua các fold; tập test tháng 10 chỉ chạy một lần |
| Dữ liệu | Toàn bộ 29.746 đơn của trạm Tân Bình trong 3 tháng train (01/06–31/08) |
| Đầu ra | `p_o` cho mỗi đơn |
| Dùng ở đâu | Mức ưu tiên `P(s_o, p_o)` của bài toán B |

### 6.5. Phương pháp cho bài toán B và cách đánh giá

| Bước | Cách làm |
|---|---|
| 0. Gộp điểm dừng | Gộp các đơn cần giao cùng địa chỉ thành điểm dừng (mục 4.4); phạt của điểm dừng là tổng phạt các đơn trong đó. Địa chỉ có nhiều hơn `Q` đơn thì tách thành nhiều điểm dừng tối đa `Q` đơn, đơn đến hạn sớm nhất vào điểm đầu |
| 1. Chọn đơn trong đợt | Sắp điểm dừng theo thứ tự: nhóm M còn cứu được (`s_o ≥ 0`), rồi nhóm M đã quá hạn, rồi các điểm còn lại theo phạt `P(s_o, p_o)` giảm dần và số lần bị dời giảm dần. Chỉ lấy phần đầu danh sách vừa `(số shipper đang ở trạm) × Q` đơn; phần còn lại dời đợt |
| 2. Ghép chuyến (Clarke–Wright) | Mỗi điểm dừng bắt đầu là một chuyến riêng: trạm → điểm dừng → trạm. Tính mức tiết kiệm khi ghép hai điểm `i`, `j` vào cùng chuyến: `tk(i, j) = d(trạm, i) + d(trạm, j) − d(i, j)`, sắp các cặp theo `tk` giảm dần. Lần lượt ghép hai chuyến có `i`, `j` ở đầu hoặc cuối chuyến, nếu chuyến mới thoả cả ba điều kiện: không vượt `Q` đơn, không vượt `H` phút, không làm trễ điểm dừng nào vốn kịp hạn nếu đi thẳng từ trạm |
| 3. Chốt số shipper `k_w` | Số chuyến còn lại là số shipper cần điều. Nếu nhiều hơn số shipper đang ở trạm thì giữ các chuyến có tổng `P(s_o, p_o)` lớn nhất, điểm dừng của các chuyến còn lại dời đợt. Mỗi chuyến giao cho một shipper |
| 4. Xếp thứ tự giao | Mỗi chuyến là một bài toán người du lịch (TSP) từ trạm trên các điểm dừng, khoảng cách chim bay, độ vòng của đường đã nằm trong `v` (bản dùng đường thật là phép kiểm tra ở mục 6.8): OR-Tools (`PATH_CHEAPEST_ARC` + tìm kiếm cục bộ), giới hạn 1 giây; nếu thứ tự lúc ghép ở bước 2 cho ít đơn trễ hơn thì giữ thứ tự đó. OR-Tools lỗi hoặc hết giờ thì dùng láng giềng gần nhất + 2-opt và ghi cảnh báo |
| 5. Kiểm tra thời lượng | Nếu `T_k > H`, bỏ dần điểm dừng có độ gấp lớn nhất (`s_o` lớn nhất) của shipper đó sang danh sách dời, tính lại lộ trình |
| 6. Tính thời điểm giao | Shipper xuất phát lúc `t_w + t_cho(trạm, w)` (mục 4.4); đi theo lộ trình, mỗi điểm dừng cộng thời gian di chuyển (theo `v`) và `t_dv` **một lần**; mọi đơn của điểm dừng có cùng giờ giao; so với `h_o` để biết trễ |
| 7. Cập nhật, trạng thái | Đơn dời: tăng `so_lan_bi_doi`, đưa vào đơn tồn đợt sau. Trạng thái: có đơn phải dời, dù ở bước 1, 3 hay 5, thì `THIEU_NANG_LUC`; không dời đơn nào nhưng bước 4 phải dùng dự phòng thì `PHUONG_AN_DU_PHONG`; còn lại `OK` |
| Biến động trong đợt | Shipper nghỉ đột xuất: đơn chưa giao của shipper đó quay về hàng chờ của khu và được chia lại ở đợt kế tiếp cho các shipper còn lại trong khu (KB3) |

**Kiểm định bộ đánh giá (làm trên validation, trước mọi so sánh):** lấy cách chia đơn và thứ tự giao đo từ dữ liệu, tính lại thời điểm giao bằng bước 6 (có `t_cho`), rồi so với `delivery_time` ghi trong dữ liệu: sai số tuyệt đối trung bình (phút) và chênh lệch tỷ lệ trễ. Sai số này được báo cáo cùng mọi kết quả.

Kết quả kiểm định (validation, notebook 09): tỷ lệ trễ tính lại là 16,4%, thật là 22,7%; nhãn trễ khớp ở 87,2% số đơn; sai số tuyệt đối trung vị của giờ giao là 24 phút. MAE là 141 phút, chủ yếu do 9,4% đơn thật giao sang ngày sau; bỏ các đơn này thì còn 33,5 phút. Bộ đánh giá cho tỷ lệ trễ **thấp hơn thật 6–8 điểm %** (trên test: 17,6% so với 25,2%). Vì vậy mọi phương án mới phải so với đối chứng 2, không so với đối chứng 1.

| Phương án so sánh | Vai trò |
|---|---|
| **Đối chứng 1: cách làm thật** (kết quả thật trong dữ liệu) | Mốc thực tế |
| **Đối chứng 2: cách làm thật, tính lại bằng bộ đánh giá** | So sánh công bằng với các phương án mới |
| Đối chứng 2b: giữ cách chia đơn thật, chỉ xếp lại thứ tự giao của từng chuyến bằng TSP | Tách phần giảm trễ nhờ xếp thứ tự khỏi phần nhờ chia lại đơn (notebook 10, mục 5) |
| Đối chứng 3: chia xoay vòng theo thứ tự về trạm, không xét độ gấp | Đối chứng theo quy tắc đơn giản |
| Đối chứng 4: Clarke–Wright nguyên bản (Clarke & Wright, 1964), chỉ có ràng buộc `Q` và `H`, không xét mức ưu tiên và hạn giao | Phương pháp định tuyến xe kinh điển; đo đóng góp của ưu tiên độ gấp |
| Phân cụm bằng GMM rồi chèn theo độ gấp | So sánh với cách phân cụm trước, tìm đường sau |
| Phân cụm bằng K-means có trọng số rồi chèn theo độ gấp | Như trên, với cách phân cụm đơn giản hơn |
| Đề xuất, không chia khu (`Z = 1`) | Đo ảnh hưởng của bài toán A lên bài toán B |
| Đề xuất, **không** dùng `p_o` | Đo đóng góp của dự báo |
| **Clarke–Wright + độ gấp + `p_o` (đề xuất)** | Phương án chính |
| Như trên nhưng dùng nhãn trễ thật thay cho `p_o` (notebook 09 gọi là "mức trần") | Kiểm tra dự báo chính xác hơn có giúp thêm không. Thực tế không phải mức trần: trên test trễ 6,9%, không tốt hơn khi dùng `p_o` |

Mọi phương án dùng cùng đơn, cùng shipper có mặt, cùng bộ đánh giá và cùng bước xếp thứ tự giao, để chênh lệch chỉ đến từ cách phân vùng và chia đơn.

**Clarke–Wright trong đề tài khác bản gốc ở đâu.** Thuật toán gốc (Clarke & Wright, 1964) giải bài toán định tuyến xe có sức chứa (CVRP) và chỉ nhắm tới quãng đường. Nhóm thêm ba điểm để giảm đơn trễ: (1) chọn điểm dừng theo mức ưu tiên trước khi ghép (bước 1); (2) không ghép nếu làm trễ điểm dừng vốn kịp hạn (bước 2), tức đưa hạn giao vào như trong bài toán có khung thời gian (VRPTW); (3) khi thiếu shipper, giữ chuyến theo tổng mức ưu tiên (bước 3). Đối chứng 4 bỏ cả ba điểm này.

**Vì sao chọn Clarke–Wright làm phương pháp chính.** Trên validation, mỗi cách ở cấu hình tốt nhất của riêng nó (notebook 09, mục 2):

| Cách ghép chuyến | Cấu hình | Tỷ lệ trễ | km/đơn | CV tải shipper |
|---|---|---|---|---|
| **Clarke–Wright có xét độ gấp (đề xuất)** | `H = 360` | **6,7%** | 1,48 | 0,23 |
| K-means rồi chèn | `H = 360`, `λ = 0,03` | 9,3% | 1,69 | 0,30 |
| GMM rồi chèn | `H = 360`, `λ = 0,03` | 9,6% | 1,72 | 0,26 |
| Clarke–Wright nguyên bản | `H = 240` | 13,5% | 1,44 | 0,28 |

**Hai phương án so sánh GMM và K-means** (phân cụm trước, tìm đường sau: *cluster-first, route-second*, Fisher & Jaikumar, 1981). Giữ nguyên bước 0, 1 và 4–7, chỉ thay bước 2–3:

1. Thử số cụm `k` tăng dần từ cận dưới `max(⌈Σ đơn / Q⌉, ⌈số điểm dừng · t_dv / H⌉)` đến số shipper đang ở trạm.
2. Với mỗi `k`, phân các điểm dừng thành `k` cụm, trọng số theo số đơn. GMM: hiệp phương sai đầy đủ, khởi tạo k-means++, chi phí gán là `−log` mật độ của cụm tại điểm dừng. K-means: chi phí gán là bình phương khoảng cách tới tâm cụm.
3. Chèn lần lượt từng điểm dừng theo thứ tự ở bước 1 vào vị trí làm tăng km ít nhất của chuyến thuộc cụm có chi phí thấp nhất, miễn là không vượt `Q`, `H` và không làm trễ đơn đang kịp hạn; điểm dừng không thuộc nhóm M còn phải tự kịp hạn. Cụm đó không còn chỗ hợp lệ thì thử cụm khác, vẫn không được thì dời đợt.
4. Giữ `k` có `số đơn trễ + số đơn nhóm M bị dời + λ · tổng km` nhỏ nhất; dừng khi tăng `k` hai lần liền mà không giảm.

### 6.6. Ngoại lệ

| Tình huống | Cách xử lý | Trạng thái |
|---|---|---|
| Đơn thiếu `p_o` (mô hình lỗi, thiếu đặc trưng) | Dùng một hằng số bằng tỷ lệ trễ chung của train (0,2) thay cho `p_o`, ghi cảnh báo | `OK`, kèm cảnh báo |
| Đơn thiếu tọa độ | Dùng tâm AOI của đơn, bật cờ; nếu AOI cũng thiếu thì loại và ghi nhật ký | `THIEU_TOA_DO` |
| Đơn thuộc AOI mới, chưa có trong bản đồ khu | Gán vào khu có tâm gần nhất, bật cờ để lần lập vùng sau xử lý | `NGOAI_KHU` |
| Tổng nhu cầu vượt năng lực khu: quá sức chứa, không đủ shipper, hoặc chuyến vượt `H` | Giao đơn gấp trước, phần còn lại dời đợt; báo quản lý trạm | `THIEU_NANG_LUC` |
| Bộ giải MIP hoặc TSP lỗi hay quá thời gian | Dùng phương án tham lam đã tính sẵn, ghi cảnh báo | `PHUONG_AN_DU_PHONG` |
| Bài toán A không cân bằng được với `β` | Nới `β` từng bước 0,05, ghi lại giá trị dùng | `OK`, kèm cảnh báo |
| `K < Z` | Từ chối, yêu cầu giảm `Z` | `THIEU_NANG_LUC` |

Mỗi kết quả chỉ mang một trạng thái. Gặp nhiều tình huống cùng lúc thì lấy trạng thái đứng trước theo thứ tự `THIEU_TOA_DO`, `THIEU_NANG_LUC`, `PHUONG_AN_DU_PHONG`; các tình huống còn lại vẫn thấy được ở danh sách đơn dời và cảnh báo.

**Tình trạng hiện thực (02/01/2027):** các dòng trên đã có trong `src/interfaces.py` và đã thử ở notebook 09 (KB5), trừ `NGOAI_KHU`: hàm gán khu gần nhất đã có (`gan_khu_gan_nhat` trong `src/zoning.py`), còn bước gọi hàm này và ghi trạng thái nằm ở `main.py`, W2 làm cùng phần ghép hệ thống. Tập test không có AOI lạ nên kết quả không bị ảnh hưởng.

### 6.7. Mã giả

```
HÀM phan_vung(aoi, Z, K, beta):
    NẾU K < Z: TRẢ VỀ {trang_thai: THIEU_NANG_LUC}
    loại AOI thiếu tọa độ, ghi THIEU_TOA_DO
    tam ← kmeans_trong_so(aoi, Z)
    LẶP đến khi gán không đổi HOẶC đủ số vòng:
        gan ← gan_can_bang_tai(aoi, tam, beta)          # MIP
        NẾU không khả thi: beta ← beta + 0.05, ghi cảnh báo, TIẾP TỤC
        tam ← tam_trong_so(aoi, gan)
    ty_le ← tai_moi_khu(gan) / tong_tai
    n_z ← vet_can_chia_shipper(tai_moi_khu(gan), K)   # C(K−1, Z−1) cách, min max tải/shipper
    ghi_nhat_ky(gan, ty_le, chi_so_phan_vung(gan))
    TRẢ VỀ {trang_thai: OK, gan, tam, ty_le, n_z}


HÀM dieu_phoi_dot(khu, w, don_moi, don_ton, shipper):
    don ← don_moi ∪ don_ton;  trang_thai ← OK
    điền tọa độ thiếu bằng tâm AOI (THIEU_TOA_DO); AOI lạ → khu gần nhất (NGOAI_KHU)
    VỚI MỖI đơn o thiếu p_o: o.p ← 0,2 (tỷ lệ trễ chung của train), ghi cảnh báo
    VỚI MỖI đơn o:
        o.phat ← M NẾU o.han_giao < bat_dau(w + 1), NGƯỢC LẠI o.p / o.do_gap
    diem ← gop_diem_dung(don, Q)                        # đơn cùng địa chỉ → 1 điểm dừng, phat = tổng phat; quá Q đơn thì tách
    sắp diem theo (nhóm M còn cứu được, nhóm M đã quá hạn, phat giảm dần, so_lan_bi_doi giảm dần)
    chon ← phần đầu của diem vừa |shipper| × Q;  doi ← phần còn lại    # shipper: đang ở trạm

    # Ghép chuyến bằng Clarke–Wright
    chuyen ← mỗi điểm dừng của chon là một chuyến riêng
    cap ← mọi cặp (i, j) của chon, sắp theo d(tram, i) + d(tram, j) − d(i, j) giảm dần
    VỚI MỖI (i, j) trong cap:
        a ← chuyến chứa i;  b ← chuyến chứa j
        NẾU a = b HOẶC i, j không nằm ở đầu/cuối chuyến: BỎ QUA cặp này
        c ← nối a với b tại i, j
        NẾU so_don(c) ≤ Q VÀ thoi_luong(c) ≤ H VÀ không điểm nào vốn kịp hạn bị trễ trong c:
            thay a, b trong chuyen bằng c
    NẾU |chuyen| > |shipper|:                           # số chuyến còn lại = số shipper cần điều
        giữ |shipper| chuyến có tổng phat lớn nhất;  doi ← doi ∪ điểm dừng của các chuyến còn lại
    VỚI MỖI chuyến c trong chuyen:
        THỬ:      lo_trinh[c] ← tsp_ortools(tram, c, gioi_han_thoi_gian)
        NẾU LỖI:  lo_trinh[c] ← lang_gieng_gan_nhat_2opt(tram, c);  ghi cảnh báo
        NẾU thứ tự lúc ghép ít đơn trễ hơn: lo_trinh[c] ← thứ tự lúc ghép
        TRONG KHI thoi_luong(lo_trinh[c]) > H:
            bỏ điểm dừng có do_gap lớn nhất khỏi lo_trinh[c], thêm vào doi
            tính lại lo_trinh[c]
    NẾU trang_thai = OK:                                # chỉ biết chắc sau khi đã chốt mọi chuyến
        NẾU doi khác rỗng: trang_thai ← THIEU_NANG_LUC
        NGƯỢC LẠI NẾU có chuyến dùng dự phòng: trang_thai ← PHUONG_AN_DU_PHONG

    VỚI MỖI đơn o đã xếp: o.gio_giao ← tinh_gio_giao(lo_trinh, bat_dau(w) + t_cho(tram, w), v, t_dv)
                          o.tre ← (o.gio_giao > o.han_giao)
    VỚI MỖI đơn o trong doi: o.so_lan_bi_doi += 1
    luu_don_ton(khu, w + 1, doi)
    ghi_nhat_ky(khu, w, lo_trinh, doi, chi_so)
    TRẢ VỀ {trang_thai, phuong_an: lo_trinh, don_doi_dot: doi, chi_so}


HÀM chay_lai(tap_ngay, phuong_an_A, phuong_an_B):
    vung ← phuong_an_A(nhu_cau_train)
    VỚI MỖI ngày D trong tap_ngay:
        NẾU đầu tháng HOẶC tải lệch > gamma trong 7 ngày: vung ← phuong_an_A(nhu_cau_gan_nhat)
            # thiết kế cho vận hành lâu dài; thực nghiệm chỉ có một tháng test nên giữ nguyên vung
        shipper_D ← shipper thật có mặt ngày D
        n_z ← vet_can_chia_shipper(vung.ty_le, |shipper_D|)   # cùng cách tính với bài toán A
        VỚI MỖI đợt w (đợt gốc và đợt phụ), MỖI khu: phuong_an_B(khu, w, shipper của khu đã về trạm, ...)
    TRẢ VỀ tổng hợp chỉ số
```

---

### 6.8. Bản đồ giả lập và khoảng cách theo mạng đường (OSM, Dijkstra, A*)

Bản đồ OSM dùng cho **hai** việc: (1) kiểm tra độ nhạy, tức chạy lại các phương án với khoảng cách theo đường thật, (2) vẽ lộ trình và mô phỏng shipper di chuyển trên bản đồ ở web demo. Các bảng kết quả chính (notebook 09, 10) dùng đường chim bay với `v` ước lượng trên đường chim bay, nên độ vòng trung bình của đường đã nằm trong `v`.

Bản đồ giả lập là mạng đường thật của vùng trạm Tân Bình phục vụ (rộng hơn quận Tân Bình), tải từ **OpenStreetMap (OSM)** qua thư viện `osmnx`, lấy trạm làm gốc:

| Bước | Cách làm |
|---|---|
| 1. Dựng đồ thị | Tải mạng đường từ OSM (`osmnx`); nút là giao lộ (93.584), cạnh là đoạn đường có hướng (214.336), trọng số là chiều dài (mét); xử lý bằng `networkx` |
| 2. Gắn điểm | Mỗi đơn và trạm gắn vào nút gần nhất |
| 3. Đường ngắn nhất | **Dijkstra** và **A*** (heuristic là khoảng cách chim bay đến đích, không bao giờ lớn hơn khoảng cách thật, nên A* cho cùng kết quả với Dijkstra) |
| 4. Ma trận khoảng cách | Cho mỗi đợt của mỗi khu (trạm và các điểm dừng), tính bằng Dijkstra một nguồn, lưu đệm để không tính lại |
| 5. Tính khoảng cách | Ước lượng `ρ` (mục 4.4); chạy lại việc chia đơn, TSP và bộ đánh giá bằng khoảng cách đường thật |
| 6. Mô phỏng di chuyển | Trên web demo, mỗi shipper chạy theo lộ trình đường phố (chuỗi nút OSM) từ trạm qua các điểm dừng; vị trí tại thời điểm `t` nội suy theo tốc độ `v` và thời gian dừng `t_dv`; điểm dừng đổi màu khi giao xong, đỏ nếu quá hạn. Dùng cùng số liệu với bộ đánh giá, nên mô phỏng khớp kết quả báo cáo |

**So sánh Dijkstra và A*** (so sánh kỹ thuật, không phải so sánh phương án điều phối, vì hai thuật toán cho cùng độ dài):

| Chỉ số | Ý nghĩa |
|---|---|
| Độ dài đường A* so với Dijkstra | Phải bằng nhau; dùng để kiểm tra code |
| Số nút phải xét, thời gian cho **một cặp** điểm | A* thường nhanh hơn nhờ heuristic |
| Thời gian cho **cả ma trận** `n × n` | Dijkstra chạy `n` lần (một nguồn, mọi đích), A* chạy `n(n−1)` lần (từng cặp); với ma trận, Dijkstra có thể nhanh hơn |
| `ρ` = đường thật ÷ chim bay | Hệ số đường vòng thật, theo trạm |

Kết quả (notebook 11): hai thuật toán cho cùng độ dài. Với một cặp điểm, A* chỉ phải xét 15,7% số nút so với Dijkstra. Với cả ma trận thì ngược lại, Dijkstra một nguồn nhanh hơn khoảng 2,5 lần (7,6 giây so với 19,5 giây khi `n = 19`; số giây tuỳ máy). `ρ` có trung vị 1,415.

**Kiểm tra độ nhạy** (notebook 11, mục 5): chạy lại cả 31 ngày test với khoảng cách đường thật. Tốc độ đổi thành `v · ρ` để thời gian di chuyển trung bình không đổi, `t_dv` giữ nguyên.

| Phương án | Trễ (chim bay) | Trễ (đường thật) | km/đơn (chim bay) | km/đơn (đường thật) |
|---|---|---|---|---|
| Đối chứng 2: cách làm thật, tính lại | 17,6% | 18,7% | 2,27 | 3,21 |
| **Đề xuất** | **6,7%** | **7,6%** | 1,46 | 2,21 |
| K-means rồi chèn | 8,4% | 9,7% | 1,64 | 2,45 |
| GMM rồi chèn | 9,1% | 9,8% | 1,67 | 2,48 |
| Clarke–Wright nguyên bản | 11,8% | 12,7% | 1,45 | 2,17 |

Tỷ lệ trễ của mọi phương án tăng 0,7–1,3 điểm % nhưng **thứ hạng không đổi**, nên các bảng chính dùng đường chim bay vẫn dùng được.

## 7. Đánh giá

### 7.1. Chỉ số

| Loại | Chỉ số | Công thức, ý nghĩa | Chiều tốt |
|---|---|---|---|
| Vận hành (chính) | **Tỷ lệ đơn trễ** | Số đơn giao sau hạn / tổng đơn | Thấp hơn |
| Vận hành | Tổng giờ trễ | Tổng `(giờ giao − h_o)` của các đơn trễ | Thấp hơn |
| Vận hành | Số đơn tồn cuối ngày | Đơn đã về trạm mà chưa được điều đi khi hết đợt cuối (20:45), gồm cả đơn về sau đợt đó (trung bình 4,2 đơn mỗi ngày trên tập test, như nhau ở mọi phương án) | Thấp hơn |
| Chi phí | Tổng km, km mỗi đơn | Quãng đường của toàn đội (đường chim bay ở các bảng chính; đường thật trên bản đồ OSM ở phép kiểm tra mục 6.8) | Thấp hơn |
| Năng lực | **Số shipper cần thiết** | Số shipper `k_w` điều trong mỗi đợt; số shipper tối thiểu để giữ tỷ lệ trễ hiện tại (KB4) | Thấp hơn |
| Cân bằng | Hệ số biến thiên tải | Tải tính theo **số điểm dừng** (và giờ làm), giữa các khu (A), giữa các shipper (B) | Thấp hơn |
| Năng lực | Mức sử dụng thời lượng chuyến | Giờ làm / `H` | Gần 1 nhưng không vượt |
| Phân vùng | Độ gọn | Khoảng cách trung bình có trọng số từ đơn tới tâm khu | Thấp hơn |
| Ổn định | Mức xáo trộn khi lập lại | Tỷ lệ đơn phải chia lại khi có shipper nghỉ giữa ngày (B, KB3). Tỷ lệ AOI đổi khu (A) không đo, vì thực nghiệm không lập lại vùng | Thấp hơn |
| Kỹ thuật | Thời gian giải | Giây cho mỗi lần chạy A và mỗi đợt của B | Thấp hơn |
| Kỹ thuật | Sai số bộ đánh giá | MAE (phút) giữa giờ giao tính lại và giờ giao thật của cách làm thật | Thấp hơn |
| Dự báo | PR-AUC, Recall, Brier score | Chất lượng `p_o` so với đối chứng theo AOI, trên tập test | PR-AUC cao hơn, Brier thấp hơn |
| Dự báo → vận hành | Tỷ lệ trễ giảm thêm nhờ `p_o` | Chênh lệch giữa B có và không có `p_o`; thêm trường hợp dùng nhãn trễ thật thay cho `p_o` | Cao hơn |

### 7.2. Kịch bản thực nghiệm (trên tập test)

| Kịch bản | Điều kiện | Kiểm chứng |
|---|---|---|
| KB1. Vận hành bình thường | Toàn bộ đơn và shipper thật của tập test | So sánh đề xuất với cách làm thật và các đối chứng, trên mọi chỉ số |
| KB2. Cao điểm | Các ngày có lượng đơn thật cao nhất (10% ngày đông nhất); thêm trường hợp bớt 20% và 40% shipper | Phương án có giữ tỷ lệ trễ thấp khi năng lực căng không |
| KB3. Biến động | 10% và 20% shipper nghỉ giữa ngày, chọn ngẫu nhiên trong số shipper thật | Lập lại phương án trong ngày, đo tỷ lệ trễ và mức xáo trộn |
| KB4. Năng lực | Đặt số shipper **tối đa** mỗi ngày `K = 13, 12, 11, 10, 9, 8`, bớt ngẫu nhiên trong số shipper thật có mặt hôm đó; ngày có ít hơn `K` người thì giữ nguyên. Chạy cho phương án đề xuất và GMM. Cách làm thật không chạy lại được với ít người hơn, vì cách chia đơn thật gắn với từng shipper; nó chỉ có một điểm để so: đối chứng 2, trễ 17,6% với trung bình 11,9 shipper/ngày | Đường cong tỷ lệ trễ theo số shipper. **Số shipper cần thiết** `X` = `K` nhỏ nhất mà phương án đề xuất trễ không nhiều hơn đối chứng 2 (17,6%); xem thêm mốc 20,7% của tập train. Chạy ở ba mức giờ làm của shipper |
| KB5. Ngoại lệ | Đơn thiếu tọa độ, thiếu `p_o`, quá sức chứa, thiếu shipper, AOI mới, `K < Z`, giới hạn thời gian giải rất nhỏ | Trả đúng trạng thái ngoại lệ, không dừng hệ thống |
| KB6. Khái quát | Dữ liệu chỉ có 1 trạm, nên so sánh kết quả giữa các `khu_goc` (mục 4.5) | Kết luận có giữ ở khu vực địa lý khác trong cùng trạm không |

KB3 và KB4 chọn ngẫu nhiên nên chạy 5 seed, báo cáo trung bình và độ lệch chuẩn. Mọi phương án dùng cùng seed và cùng dữ liệu.

**Cách báo cáo KB4 (trả lời RQ3):**
1. Vẽ biểu đồ: trục ngang là số shipper tối đa `K`, trục dọc là tỷ lệ trễ; mỗi mức giờ làm của shipper một đường; một đường ngang ở mức trễ của đối chứng 2 (17,6%).
2. Đọc ra `X` cho từng mức giờ làm. Dữ liệu không ghi giờ làm của shipper, nên `X` là một **khoảng**, không phải một số (notebook 10, mục 3 và 6):

   | Giờ làm của shipper | Trễ khi `K` = 13 | 12 | 11 | 10 | `X` |
   |---|---|---|---|---|---|
   | Có mặt từ đợt đầu đến đợt cuối | 7,3% | 8,4% | 10,4% | 15,8% | **10** |
   | Vào ca theo nhật ký, ở lại đến đợt cuối | 11,7% | 13,7% | 17,0% | 23,9% | **11** |
   | Vào và ra ca theo nhật ký (mức chặt nhất) | 17,2% | 21,0% | 26,1% | 39,0% | **13** |

3. Kết luận mẫu: "Nếu shipper có mặt cả ngày, đề xuất giữ được mức trễ hiện nay với tối đa **10 shipper/ngày** (trung bình 9,8), thay cho trung bình 11,9 người hiện nay. Nếu chỉ điều được họ trong giờ làm như nhật ký thì cần tối đa 11 đến 13 người (trung bình 10,6 đến 11,5), tức chỉ bớt được khoảng 0,4–1,3 người mỗi ngày. Muốn bớt nhiều hơn, trạm phải sắp lại ca làm cho phủ cả ngày."
4. Nếu quy ra tiền: số người bớt được × chi phí cố định mỗi shipper (mục 2.3, phần 3). Nêu rõ điều kiện giờ làm đi kèm và độ nhạy, vì đơn giá là giả định.

---

## 8. Câu hỏi nghiên cứu

| RQ | Câu hỏi |
|---|---|
| RQ1 | Phân vùng cân bằng tải giảm độ lệch tải và tỷ lệ trễ bao nhiêu so với khu giao thật (đo từ dữ liệu)? |
| RQ2 | Ghép chuyến bằng Clarke–Wright có ưu tiên độ gấp giảm tỷ lệ trễ bao nhiêu so với cách chia đơn thật? Phải đánh đổi bao nhiêu km? |
| RQ3 | Cần bao nhiêu shipper để giữ tỷ lệ trễ dưới mục tiêu? Phương án đề xuất tiết kiệm được bao nhiêu shipper so với cách làm thật ở cùng tỷ lệ trễ? |
| RQ4 | Khi cao điểm hoặc shipper nghỉ giữa ngày, lập lại phương án giữ chất lượng ra sao và gây xáo trộn bao nhiêu? |
| RQ5 | Dự báo nguy cơ trễ tốt hơn đối chứng theo AOI bao nhiêu, và khi đưa vào điều phối thì giảm thêm bao nhiêu đơn trễ so với chỉ dùng hạn giao? |

---

## 9. Điểm mới so với các nghiên cứu trước

| Nghiên cứu trước | Hạn chế | Đề tài bổ sung |
|---|---|---|
| Các bài toán chuẩn đi kèm LaDe (Wu et al., 2023): dự đoán lộ trình, dự đoán thời gian giao, dự báo số đơn | Dự đoán hành vi của cách làm hiện tại, không đề xuất cách điều phối mới | Dùng dữ liệu thật để **ra quyết định** phân vùng và chia đơn, đo tác động lên tỷ lệ trễ |
| Salari, Liu & Shen (2022), *M&SOM* | Dự báo thời gian giao để hứa với khách, không gắn với điều phối chặng cuối | Đưa xác suất trễ vào quyết định chia đơn và đo giá trị vận hành của dự báo |
| Bài toán phân vùng (districting) kinh điển | Thường tách rời khỏi việc chia đơn hằng ngày, đánh giá trên dữ liệu giả lập | Phân vùng (A) và chia đơn (B) đánh giá chung, đối chứng với **khu giao và cách chia đơn thật** |
| Thuật toán tiết kiệm (Clarke & Wright, 1964); cluster-first, route-second (Fisher & Jaikumar, 1981) | Mục tiêu chính là quãng đường | Đưa mức ưu tiên và hạn giao vào bước ghép chuyến để giảm giao trễ; so sánh hai cách trên cùng dữ liệu thật |
| Bộ dữ liệu Amazon Last Mile (Merchán et al., 2024) | Mỗi tuyến chỉ một tài xế, không có bài toán chia đơn cho nhiều shipper | Chia đơn cho nhiều shipper trong cùng khu, với shipper có mặt thật mỗi ngày |

*Nhóm (LT1, L1) kiểm tra lại các nghiên cứu liên quan trước khi khẳng định điểm mới.*

---

## 10. Giả định và giới hạn

- **Hạn giao là quy tắc nghiệp vụ**, không có trong dữ liệu (mục 4.3); nhóm phân tích độ nhạy theo quy tắc: tỷ lệ trễ của hiện trạng với 2, 3, 4, 5 giờ (notebook 05), bài toán B với 3, 4, 5 giờ (notebook 10).
- **Chi phí (mục 2.3) là ước lượng minh hoạ**, không có trong dữ liệu:
  - **Chi phí trễ quy đổi** 21.000 ₫/đơn lấy theo cước nội thành TP.HCM và chính sách không thu cước khi giao trễ của GHN (bản cho đơn trước 20/05/2026). GHN tính trễ theo thời gian toàn trình (khoảng 1 ngày), còn đề tài dùng mốc 4 giờ, nên con số **không phải** chi phí GHN thực chịu.
  - **Thu nhập shipper và nhiên liệu không được tính** vì không đổi giữa các phương án: shipper được trả theo sản lượng và tự trả tiền xăng. Nếu doanh nghiệp có trả lương cứng hoặc phụ cấp xăng thì cần xem lại.
  - **Tác động tới uy tín và mất khách** chỉ phân tích định tính, dựa trên khảo sát ở Mỹ và Anh (tính trễ theo ngày); chưa có số liệu riêng cho Việt Nam và không quy ra tiền.
  - **Số shipper tiết kiệm được:** ước lượng thô (bớt khoảng 1 người mỗi ngày) chỉ tính khối lượng công việc; số chính thức lấy từ KB4. Chi phí cố định mỗi shipper (tuyển dụng, đào tạo, trang bị, quản lý) chưa có số thật, nên chạy độ nhạy.
  - Khi triển khai cần thay bằng số thật của doanh nghiệp.
- **Kết quả của cách điều phối mới được tính lại** bằng mô hình thời gian di chuyển ước lượng từ dữ liệu, không quan sát được ngoài thực tế. Sai số của mô hình được đo bằng cách tính lại cách làm thật và so với kết quả thật (mục 6.5). Với cách làm thật, mô hình cho tỷ lệ trễ thấp hơn thật 6–8 điểm %. Các phương án mới có thể cũng bị lệch như vậy, nên 6,7% là số để so sánh với đối chứng 2, **không** phải tỷ lệ trễ sẽ thấy ngoài thực tế.
- **Dự báo chưa giúp giảm đơn trễ trong bài toán B.** Khi đã xét hạn giao, thêm `p_o` vào mức ưu tiên không làm giảm tỷ lệ trễ: 6,7% có `p_o` và 6,2% không có `p_o` trên validation; 6,7% và 6,3% trên test. Tính theo từng ngày của test, chênh lệch là 0,3 điểm % (khoảng 95%: −0,04 đến 0,69), nên chưa đủ chắc để nói `p_o` làm kết quả tệ đi, nhưng cũng không có dấu hiệu giúp ích (notebook 10, mục 5). Dùng nhãn trễ thật thay cho `p_o` cũng không tốt hơn. Lý do có thể là `p_o` dao động mạnh hơn số giờ còn lại `s_o`, nên `p_o / s_o` có lúc đưa đơn ít gấp lên trước đơn gấp hơn.
- **Chia khu làm tăng tỷ lệ trễ của bài toán B** khoảng 1,2 điểm % so với để cả trạm một khu (mục 6.3), vì shipper của khu này không giúp được khu kia. Khi shipper chỉ có mặt trong giờ làm như nhật ký, cái giá còn lớn hơn: trễ 13,4% khi chia khu, 8,2% khi không chia, vì về cuối ngày có lúc một khu không còn ai trong ca. Cho shipper giúp chéo khu khi khu mình hết việc là một hướng phát triển.
- **Tổng giờ trễ của đề xuất không so trực tiếp được với cách làm thật được tính lại (đối chứng 2).** Trên test, đề xuất có 2.661 giờ trễ, đối chứng 2 có 2.186 giờ, còn dữ liệu thật là 21.353 giờ. Trong bộ chạy lại, đơn nhận sau đợt cuối (20:45) phải đợi đến 08:00 hôm sau, gần như thực tế (119 đơn nhận sau 20:45 thật sự được giao sang ngày sau). Còn đối chứng 2 cho mỗi chuyến xuất phát ngay sau lần nhận hàng cuối, kể cả buổi tối, nên chỉ còn 50 đơn giao sang ngày sau, trong khi thật là 981 đơn. Chỉ tính đơn giao trong ngày thì đề xuất trễ 1.267 giờ, đối chứng 2 trễ 2.077 giờ (notebook 09, mục 3).
- **Khoảng chờ trước khi xuất phát** (mục 4.4) là đặc điểm vận hành của trạm mà dữ liệu không giải thích được (có thể shipper đi lấy hàng hoặc làm việc khác ở trạm). Đề tài giữ nguyên khoảng chờ như thực tế cho mọi phương án và **không** tính phần giảm trễ nhờ rút ngắn khoảng chờ. Phần đơn trễ do khoảng chờ nằm ngoài tầm của điều phối; báo cáo tách riêng phần này khi phân tích kết quả.
- Tọa độ giao hàng đã được **ẩn danh** để bảo mật; đủ cho phân vùng theo AOI và ước lượng quãng đường.
- **Điểm dừng được suy ra** từ toạ độ GPS trùng nhau (mục 4.4), vì dữ liệu không có địa chỉ đầy đủ. Ngưỡng làm tròn (khoảng 11 m) là lựa chọn của nhóm. Tỷ lệ đơn trùng điểm dừng (1,9%) có thể thấp hơn thực tế, vì toạ độ đã ẩn danh nên hai đơn cùng nhà có thể cách nhau hơn 11 m. Nếu gộp thô hơn (khoảng 110 m), đề xuất trễ 3,9% thay vì 6,7% (notebook 10, mục 4).
- Dữ liệu **không có cân nặng, kích thước** kiện hàng, nên sức chứa chỉ tính theo số đơn.
- Shipper thường **vừa giao vừa lấy hàng**; dữ liệu chỉ có phần giao. Thời gian lấy hàng nằm ẩn trong khoảng cách giữa các lần giao thật, nên đã được tính gộp vào `t_dv`, `v` và `t_cho` ước lượng.
- Giả thuyết **mỗi `region_id` là vùng phục vụ của một trạm** đã được kiểm tra và **không đúng** trên dữ liệu VN (mục 4.1): `accept_gps` của mọi `region_id` trùng nhau, nên nhóm định nghĩa trạm theo cụm vị trí `accept_gps` (ra đúng 1 trạm) thay vì theo `region_id`, và đổi `region_id` thành `khu_goc` (nhãn tham khảo).
- Bối cảnh là Việt Nam (quận Tân Bình, TP.HCM); kết luận chỉ có giá trị cho 1 trạm này — chưa kiểm tra khái quát sang trạm hay thành phố khác (KB6 chỉ so sánh giữa các khu, mục 7.2).
- **Giờ làm của shipper không có trong dữ liệu.** Các kết quả chính cho mọi shipper của ngày có mặt từ đợt đầu đến đợt cuối, tức có lợi cho phương án đề xuất. Theo nhật ký, 14,9% lượt shipper-ngày nhận hàng lần đầu sau 09:15 và 46,3% giao xong đơn cuối trước 18:00. Chạy lại với giờ làm này (notebook 10, mục 6):
  - Chỉ giữ giờ vào ca: đề xuất trễ 9,3%. Giữ cả giờ ra ca, mức chặt nhất: 13,4%. Cả hai vẫn thấp hơn đối chứng 2 (17,6%), lần lượt 8,2 điểm % (khoảng 95% theo ngày: 5,6–10,4) và 4,1 điểm % (1,4–6,5). Ở mức chặt nhất, K-means trễ 15,9%, Clarke–Wright nguyên bản 16,8%, GMM 16,9%, đều cao hơn đề xuất.
  - Ở mức chặt nhất, đề xuất **không còn hơn** đối chứng 2b (12,2%): chênh lệch có khoảng 95% từ −1,3 đến 4,1 điểm %. Khi đó phần giảm trễ so với cách làm thật đến từ việc xếp lại thứ tự giao, không phải từ việc chia lại đơn. Riêng bản không chia khu (8,2%) vẫn thấp hơn đối chứng 2b.
  - Ngược lại, đối chứng 2 và 2b cũng được lợi một phần, vì hai chuyến của cùng một shipper có thể chồng giờ nhau. Nếu buộc chuyến sau chờ chuyến trước về trạm, đối chứng 2 trễ 22,2% và đối chứng 2b trễ 12,7%.
- **KB3 (shipper nghỉ giữa ngày) là kết quả lạc quan:** bộ chạy lại coi đơn chưa giao của người nghỉ quay về trạm ngay. Ngoài thực tế hàng đang ở trên xe, phải mang về hoặc bàn giao cho người khác nên mất thêm thời gian.
- **Phần có trong thiết kế nhưng chưa làm trong thực nghiệm:** lập lại vùng khi tải lệch quá `γ` (mục 3.1), và dùng `p_o` để đoán trước số đơn nguy cơ cao của đợt sau rồi điều shipper giữa các khu. Hai phần này là hướng phát triển.
- Dữ liệu `vn_lastmile_tanbinh` trên Hugging Face.

---

## 11. Sản phẩm đầu ra

1. Tiểu luận 4 chương theo khung của thầy, **40–80 trang, mục tiêu khoảng 70 trang** (từ bìa đến hết tài liệu tham khảo, không tính phụ lục, tính cả hình và bảng):

   | Phần | Mục tiêu (trang) | Tối đa (trang) |
   |---|---|---|
   | Phần đầu (bìa, mục lục, danh mục) | 6 | 6 |
   | Chương 1. Tổng quan và phân tích nghiệp vụ | 13 | 14 |
   | Chương 2. Thiết kế giải thuật và dữ liệu | 23 | 26 |
   | Chương 3. Lập trình và thực thi | 13,5 | 15 |
   | Chương 4. Chạy mô phỏng và đánh giá | 13,5 | 15 |
   | Kết luận, tài liệu tham khảo | 3,5 | 4 |
   | **Tổng** | **72,5** | **80** |

   Phụ lục gồm từ điển dữ liệu đầy đủ, bảng ca thử đầy đủ, code dài, bảng độ nhạy chi tiết, link repo và ảnh demo. Số trang từng mục con, người viết và phần cần cắt: [Phan_cong_nhom.md](Phan_cong_nhom.md), mục 4.
2. Mã nguồn có điểm vào `main.py`, chạy lại được toàn bộ theo README.
3. Bộ chạy lại theo từng đợt, chạy được cả phương án đề xuất, cách làm thật và đối chứng.
4. Mô hình dự báo nguy cơ trễ (LightGBM), kèm kiểm tra hiệu chỉnh xác suất.
5. Bộ ca kiểm thử và kết quả.
6. Web demo:
   - Bản đồ trạm với khu đề xuất và khu giao thật, tải và số shipper mỗi khu.
   - Chọn một ngày, một đợt, một khu: xem đơn cần giao (tô màu theo nguy cơ trễ), cách chia cho từng shipper, lộ trình trên bản đồ, đơn bị dời và lý do; đặt cạnh lộ trình thật của shipper.
   - Trình diễn một biến động (shipper nghỉ) và một ngoại lệ, kèm trạng thái hệ thống trả về.
7. Slide thuyết trình.

---

## 12. Phân công tóm tắt

**Thành viên nhóm**

| STT | Mã | Họ tên | Ngành |
|---|---|---|---|
| 1 | **TN** (nhóm trưởng) | Nguyễn Hoàng Anh | Smart Logistics |
| 2 | **W1** | Nguyễn Quách Nguyên Khang | Smart Logistics |
| 3 | **W2** | Nguyễn Quang Trung Kiên | Smart Logistics |
| 4 | **LT1** | Huỳnh Nguyễn Mỹ Huyền | Công nghệ thông tin (Smart Logistics) |
| 5 | **LT2** | Đỗ Hữu Huân | Smart Logistics |
| 6 | **LT3** | Đinh Hồ Thống Nhất | Smart Logistics |
| 7 | **L1** | Châu Trung Hiếu | Logistics và quản lý chuỗi cung ứng |
| 8 | **L2** | Huỳnh Phạm Thảo Ngọc | Logistics và quản lý chuỗi cung ứng |

MSSV và email: xem file `Thanh_vien_nhom.md` ở thư mục gốc (chỉ lưu trên máy, không đẩy lên GitHub).

**Vai trò**

| Thành viên | Phụ trách chính |
|---|---|
| TN (nhóm trưởng, IT) | Dữ liệu `vn_lastmile_tanbinh`, hạn giao, ước lượng tham số vận hành, điểm dừng, bản đồ OSM; mô hình dự báo; bộ chạy lại và bộ đánh giá; bài toán A, B và toàn bộ thực nghiệm (RQ1–RQ5) |
| W1, W2 (IT) | Web demo bản đồ khu, lộ trình và mô phỏng shipper trên OSM; khung chạy lại, `main.py`, xử lý ngoại lệ, tích hợp, kiểm thử, README |
| LT1, LT2, LT3 (IT) | Cơ sở lý thuyết (phân vùng, K-means và bài toán gán có ràng buộc; định tuyến xe và Clarke–Wright; GMM làm phương án so sánh; TSP, OR-Tools; Dijkstra, A*; công thức chia kẹo Euler; dự báo, hiệu chỉnh xác suất, K-fold theo thời gian; đánh giá phản thực tế, chỉ số), đặc tả, mã giả, hình minh họa |
| L1 (Logistics) | Hiện trạng Việt Nam và trạm Tân Bình, chi phí của hiện trạng; nghiệp vụ trạm giao hàng chặng cuối (mô hình trạm, AOI, shipper), quy trình AS-IS, sơ đồ AS-IS và TO-BE, tổng quan tài liệu, ghép báo cáo |
| L2 (Logistics) | Chọn giải pháp; mục tiêu và chỉ số; căn cứ cho quy tắc hạn giao và chi phí trễ; đối chiếu tham số ước lượng với tài liệu; phân tích kết quả; slide |

Chi tiết phân công và tiến độ: xem [Phan_cong_nhom.md](Phan_cong_nhom.md).

---

## 13. Tài liệu tham khảo

- `vn_lastmile_tanbinh`: dữ liệu giao hàng chặng cuối của Giao Hàng Nhanh tại quận Tân Bình, TP.HCM, 01/03–30/11/2026 (đã ẩn danh). Hugging Face. *(TN bổ sung đường dẫn và ngày truy cập khi đưa vào báo cáo.)*
- Wu, L., Wen, H., Hu, H., et al. (2023). LaDe: The First Comprehensive Last-mile Delivery Dataset from Industry. arXiv:2306.10675. Dữ liệu: https://huggingface.co/datasets/Cainiao-AI/LaDe
- Dijkstra, E. W. (1959). A note on two problems in connexion with graphs. *Numerische Mathematik*, 1, 269–271.
- Hart, P. E., Nilsson, N. J., & Raphael, B. (1968). A formal basis for the heuristic determination of minimum cost paths. *IEEE Transactions on Systems Science and Cybernetics*, 4(2), 100–107.
- Clarke, G., & Wright, J. W. (1964). Scheduling of vehicles from a central depot to a number of delivery points. *Operations Research*, 12(4), 568–581.
- Fisher, M. L., & Jaikumar, R. (1981). A generalized assignment heuristic for vehicle routing. *Networks*, 11(2), 109–124.
- Kalcsics, J., & Ríos-Mercado, R. Z. (2019). Districting Problems. In G. Laporte, S. Nickel, & F. Saldanha da Gama (Eds.), *Location Science* (2nd ed.). Springer.
- Merchán, D., Arora, J., Pachon, J., Konduri, K., Winkenbach, M., Parks, S., & Noszek, J. (2024). 2021 Amazon Last Mile Routing Research Challenge: Data Set. *Transportation Science*, 58(1).
- Salari, N., Liu, S., & Shen, Z.-J. M. (2022). Real-Time Delivery Time Forecasting and Promising in Online Retailing: When Will Your Package Arrive? *Manufacturing & Service Operations Management*, 24(3), 1421–1436.
- Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q., & Liu, T.-Y. (2017). LightGBM: A Highly Efficient Gradient Boosting Decision Tree. *Advances in Neural Information Processing Systems*, 30.
- Akiba, T., Sano, S., Yanase, T., Ohta, T., & Koyama, M. (2019). Optuna: A Next-generation Hyperparameter Optimization Framework. *Proceedings of the 25th ACM SIGKDD International Conference on Knowledge Discovery & Data Mining*, 2623–2631.
- Boeing, G. (2017). OSMnx: New methods for acquiring, constructing, analyzing, and visualizing complex street networks. *Computers, Environment and Urban Systems*, 65, 126–139.
- Google OR-Tools. https://developers.google.com/optimization

*Nhóm kiểm tra lại thông tin trích dẫn (tác giả, tập, số, trang; nơi công bố chính thức của LaDe) trước khi đưa vào báo cáo.*
