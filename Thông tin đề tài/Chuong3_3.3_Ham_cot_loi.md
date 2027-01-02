# 3.3. Các hàm cốt lõi

*Người viết: TN. Phần khung chạy lại theo đợt và xử lý ngoại lệ do W2 bổ sung khi ghép Chương 3.*

Chương trình có bốn hàm cốt lõi, khai báo trong `src/interfaces.py`. Tên, tham số và khoá trả về đã thống nhất với W2 từ ngày 17/12. Phần tính toán nằm trong các mô-đun riêng:

| Hàm | Việc | Được gọi khi nào | Mô-đun | Notebook |
|---|---|---|---|---|
| `phan_vung` | Bài toán A: chia AOI thành `Z` khu cân bằng tải, chia shipper cho từng khu | Mỗi lần lập lại bản đồ khu (theo tháng) | `src/zoning.py` | 06 |
| `du_bao` | Nguy cơ trễ `p_o` của từng đơn | Khi trạm nhận đơn | `src/forecast.py` | 08 |
| `chia_don` | Bài toán B: chia đơn của một khu trong một đợt | Đầu mỗi đợt, mỗi khu một lần | `src/dispatch.py` | 09 |
| `tinh_gio_giao` | Bộ đánh giá: giờ giao từng đơn theo một lộ trình | Khi đã có lộ trình | `src/interfaces.py`, `src/replay.py` | 09 |

`phan_vung` và `chia_don` trả một `dict` có khoá `trang_thai` (`OK`, `THIEU_TOA_DO`, `NGOAI_KHU`, `THIEU_NANG_LUC`, `PHUONG_AN_DU_PHONG`) và `canh_bao` giải thích bằng lời. Hai hàm còn lại trả một dãy giá trị theo mã đơn. Cả bốn hàm chỉ nhận dữ liệu và trả kết quả, không tự sửa trạng thái. Trạng thái giữa các đợt do bộ chạy lại giữ (mục 3.3.5).

## 3.3.1. `phan_vung`: phân vùng AOI và chia shipper (bài toán A)

- **Đầu vào:** bảng AOI của trạm (toạ độ và số đơn trung bình mỗi ngày trên train), số khu `Z`, số shipper `K`, độ lệch tải cho phép `β`. Hợp lệ khi `K ≥ Z`.
- **Đầu ra:** AOI nào thuộc khu nào, tâm khu, tỷ lệ tải, số shipper mỗi khu, độ lệch tải.
- **Khi không thực hiện được:** `K < Z` thì trả `THIEU_NANG_LUC`. AOI thiếu toạ độ bị loại kèm cảnh báo. Không có phép gán nào đạt `β` thì nới `β` từng bước 0,05; đến 0,60 vẫn không được thì dùng K-means không cân bằng và trả `PHUONG_AN_DU_PHONG`. AOI mới chưa có trong bản đồ khu được gán vào khu có tâm gần nhất (`gan_khu_gan_nhat`); trạng thái `NGOAI_KHU` do khung tích hợp trả về.

Hàm khởi tạo `Z` tâm bằng K-means có trọng số nhu cầu. Sau đó lặp hai bước cho đến khi phép gán không đổi: gán AOI vào khu bằng MIP (HiGHS) sao cho tổng khoảng cách có trọng số nhỏ nhất, mỗi AOI thuộc đúng một khu và tải mỗi khu lệch trung bình không quá `β`; rồi tính lại tâm. Cuối cùng chia `K` shipper cho các khu bằng cách thử mọi khả năng:

```python
# src/zoning.py, phan_bo_vet_can: r = tỷ lệ tải từng khu, q = K · r
for n in _cac_cach_chia(K, Z):                  # C(K−1, Z−1) cách, mỗi khu ít nhất một người
    na = np.array(n)
    key = (round(float((r / na).max()), 12),    # tải lớn nhất trên mỗi shipper: càng nhỏ càng tốt
           float(np.abs(na - q).sum()))         # hoà thì lấy cách gần tỷ lệ tải nhất
    if tot_key is None or key < tot_key:
        tot_key, tot_n = key, n
```

Số cách chia theo công thức chia kẹo Euler. Với `K = 13`, `Z = 2` chỉ có 12 cách, nên thử hết vẫn nhanh và chắc chắn tìm được cách tốt nhất. Khi số cách vượt 10^6, hàm chuyển sang phương pháp phần dư lớn nhất.

Với `Z = 2`, `β = 0,15`, hai khu có 265 và 185 AOI, tải 165 và 158 đơn mỗi ngày, được 7 và 6 shipper. Nếu đơn trong mỗi khu chia đều cho shipper thì CV tải giữa các shipper là 0,047. Khi chia từng đơn cụ thể ở bài toán B, CV là 0,23, so với 0,48 của cách làm thật.

## 3.3.2. `du_bao`: dự báo nguy cơ trễ

- **Đầu vào:** các đơn tại lúc trạm nhận (`order_id`). **Đầu ra:** `p_o` từ 0 đến 1 theo mã đơn.
- **Khi không tính được:** đơn không có trong bảng dự báo nhận `NaN`. `chia_don` thay bằng hằng số 0,2 (tỷ lệ trễ chung của train) và ghi cảnh báo.

Nhãn là `tre = 1` khi `delivery_time > accept_time + 4 giờ`. Mô hình dùng 16 đặc trưng (`tao_dac_trung`), không có mã shipper, vì lúc nhận đơn chưa biết ai sẽ giao:

| Nhóm | Đặc trưng |
|---|---|
| Vị trí | khoảng cách chim bay tới trạm, `khu_goc`, loại AOI |
| Thời gian | giờ nhận, số giờ còn lại đến 21:00, thứ trong tuần |
| Tải trong ngày | số đơn đã nhận từ đầu ngày; số đơn đã nhận mà chưa giao (tồn); mỗi số tính cho cả trạm và cho khu |
| Năng lực | số shipper đi làm hôm đó; số đơn đã nhận chia cho số shipper |
| Lịch sử | tỷ lệ trễ các ngày trước của AOI (làm mượt về tỷ lệ của khu), của khu, của trạm trong 7 ngày gần nhất; số đơn lịch sử của AOI |

Điểm dễ sai nhất là để lộ thông tin tương lai. Vì vậy các đặc trưng trong ngày chỉ đếm những gì đã xảy ra trước lúc nhận đơn đang xét:

```python
# src/forecast.py, _dem_truoc: tn = giờ nhận của các đơn cùng ngày (hoặc cùng ngày, cùng khu)
nhan[g.index] = np.searchsorted(np.sort(tn), tn, side="left")                  # số đơn đã nhận
giao[g.index] = np.searchsorted(np.sort(g["t_giao"].values), tn, side="left")  # số đơn đã giao
# số đơn tồn lúc đó = nhan − giao
```

Các đặc trưng lịch sử chỉ dùng những ngày trước ngày của đơn. Đặc trưng thứ trong tuần tính theo năm giả định 2000 nên nhãn lệch 3 ngày so với lịch thật, nhưng chu kỳ tuần vẫn đúng.

LightGBM được so với hồi quy logistic và tỷ lệ trễ lịch sử của AOI. Siêu tham số chọn bằng Optuna (40 lượt) theo PR-AUC trung bình của kiểm định chéo theo thời gian `TimeSeriesSplit` K = 5 trên train. Hiệu chỉnh xác suất (Isotonic, Platt hoặc giữ nguyên) chọn theo Brier trên nửa sau của val; LightGBM giữ nguyên xác suất. Trên test, LightGBM đạt PR-AUC 0,515, so với 0,433 của hồi quy logistic và 0,401 của tỷ lệ lịch sử AOI (bảng đầy đủ ở mục 4.3).

Kết quả dự báo lưu trong `nguy_co_tre.parquet`, hàm `du_bao` đọc từ bảng này. Với đơn của train, bảng giữ dự báo ngoài lát của kiểm định chéo, để không có đơn nào được dự báo bởi mô hình đã học chính đơn đó. Lát đầu tiên chưa có mô hình nên dùng tỷ lệ trễ lịch sử của AOI.

## 3.3.3. `chia_don`: chia đơn trong một đợt (bài toán B)

- **Đầu vào:** đơn cần giao của khu, gồm cả đơn tồn (toạ độ, hạn giao `h_o`, `p_o`, số lần đã bị dời); danh sách shipper đang ở trạm; `Q`, `H`, `v`, `t_dv`, `t_cho`, giờ bắt đầu đợt này `t_w` và đợt sau `t_{w+1}`.
- **Đầu ra:** danh sách đơn theo thứ tự giao của từng shipper kèm km, giờ làm; danh sách đơn dời đợt kèm độ gấp và lý do; số đơn trễ, tổng km, CV tải.
- **Khi đầu vào lỗi hoặc không đủ người:** đơn thiếu toạ độ dùng tâm AOI, không có tâm thì bị loại, trả `THIEU_TOA_DO`. Không có shipper, hoặc số đơn vượt (số shipper × `Q`), thì phần dư dời đợt và trả `THIEU_NANG_LUC`. OR-Tools lỗi hoặc hết giờ thì dùng láng giềng gần nhất + 2-opt và trả `PHUONG_AN_DU_PHONG`. Đơn dời vì lý do khác (bước 3, 5) cũng nằm trong danh sách dời đợt, nhưng trạng thái vẫn là `OK`. Tên phương án sai thì báo lỗi ngay.

**Bước 0–1. Gộp điểm dừng, xếp ưu tiên.** Đơn cùng toạ độ (làm tròn 4 chữ số) thành một điểm dừng. Mức phạt của một đơn cho biết dời nó sang đợt sau tệ đến đâu:

```python
# src/dispatch.py, tinh_phat: h = hạn giao, t_sau = giờ bắt đầu đợt sau
d["s"] = (d["h"] - t_w) / 60                    # độ gấp (giờ)
d["co_M"] = d["h"] < t_sau                      # chờ đến đợt sau thì chắc chắn trễ
d["phat"] = np.where(d["co_M"], M_LON, d[cot_p].clip(1e-3, 1) / d["s"].clip(lower=1e-3))
```

Đơn chắc chắn trễ nếu dời (`M_LON` = 10^6) luôn đứng trước, trong đó đơn còn cứu được xếp trước đơn đã quá hạn. Các đơn còn lại xếp theo `p_o / s_o`. Danh sách được cắt ở mức năng lực của số shipper đang có.

**Bước 2. Ghép chuyến bằng Clarke–Wright.** Ban đầu mỗi điểm dừng là một chuyến riêng. Các cặp điểm được xét theo mức tiết kiệm giảm dần:

```python
# src/dispatch.py, _clarke_wright: D = ma trận km (0 là trạm); kip = điểm kịp hạn nếu đi thẳng từ trạm
def hop_le(r):
    gio, km, ve = thoi_gian_lo_trinh(r, D, bat_dau, ts)
    if ve - bat_dau > ts.H:                                    # quá thời lượng H
        return False
    idx = np.array(r) - 1
    return bool(np.all(gio[kip[idx]] <= h[idx][kip[idx]]))     # không làm trễ điểm vốn kịp hạn

tk = D[0, ii + 1] + D[0, jj + 1] - D[ii + 1, jj + 1]           # mức tiết kiệm của từng cặp (i, j)
for t in np.argsort(-tk):
    ...                                                        # a, b: hai chuyến đang chứa i, j
    if a == b or tai[a] + tai[b] > ts.Q:                       # cùng chuyến, hoặc quá sức chứa Q
        continue
    ...                                                        # moi = nối a và b tại đầu mút i, j
    if moi is None or not hop_le(moi):
        continue
```

Điều kiện hạn giao là phần nhóm thêm vào thuật toán gốc. Nó chỉ bảo vệ những điểm còn kịp hạn khi đi thẳng từ trạm, vì điểm đã trễ sẵn thì không cách ghép nào cứu được. Bỏ điều kiện này và mức ưu tiên, tức trở về Clarke–Wright nguyên bản, thì tỷ lệ trễ trên test tăng từ 6,7% lên 11,9%.

**Bước 3. Số shipper.** Số chuyến còn lại là số shipper cần điều `k_w`. Nhiều hơn số người đang có thì giữ các chuyến có tổng phạt lớn nhất, các điểm còn lại dời đợt.

**Bước 4–6. Thứ tự giao, thời lượng, giờ giao.** Mỗi chuyến được xếp lại bằng OR-Tools (giới hạn 1 giây). Nếu thứ tự lúc ghép cho ít đơn trễ hơn thì giữ thứ tự đó. Chuyến vẫn quá `H` thì bỏ dần điểm ít gấp nhất. Giờ giao tính bằng công thức ở mục 3.3.4. Các phép thử phải chạy nhiều lần (notebook 10, 11) dùng 2-opt thay OR-Tools cho nhanh; tỷ lệ trễ gần như không đổi.

**Phương án đối chứng và so sánh** (mục 2.4) dùng chung hàm này, chỉ đổi tham số `phuong_an` hoặc cột `p`:

| Tham số | Khác với đề xuất ở đâu |
|---|---|
| `xoay_vong` | Chia điểm dừng theo thứ tự về trạm, lần lượt cho từng shipper, không xét vị trí và độ gấp |
| `khong_do_gap` | Clarke–Wright nguyên bản: chọn đơn theo thứ tự về trạm, khi ghép chỉ kiểm tra `Q`, `H`; thừa chuyến thì giữ các chuyến có đơn về trạm sớm nhất |
| `gmm`, `kmeans` | Bước 2–3 thay bằng phân cụm trước, tìm đường sau. Với mỗi số cụm `k`, phân cụm rồi chèn từng điểm dừng theo thứ tự ưu tiên vào vị trí tăng km ít nhất, giữ `Q`, `H`, hạn giao. Chọn `k` có *số đơn trễ + số đơn chắc chắn trễ bị dời + λ · km* nhỏ nhất |
| `de_xuat`, `p` = hằng số | Không dùng dự báo: `p_o` thay bằng tỷ lệ trễ trung bình của train |
| `de_xuat`, `p` = nhãn thật | Mức trần: `p_o` thay bằng nhãn trễ thật |

Các bước còn lại giống nhau ở mọi phương án, nên chênh lệch chỉ đến từ cách chọn và chia đơn. Riêng khi phải bỏ bớt điểm vì quá `H`, hai phương án không xét độ gấp bỏ điểm về trạm muộn nhất.

## 3.3.4. `tinh_gio_giao`: bộ đánh giá

- **Đầu vào:** lộ trình (mã đơn theo thứ tự giao), giờ xuất phát `t_w + t_cho(w)`, toạ độ các đơn, `v`, `t_dv`. Mọi đơn phải có toạ độ; đơn thiếu đã được xử lý ở `chia_don`.
- **Đầu ra:** giờ giao của từng đơn.

`chia_don` và bộ chạy lại dùng cùng công thức, viết theo ma trận khoảng cách:

```python
# src/dispatch.py, thoi_gian_lo_trinh: t bắt đầu từ giờ xuất phát, truoc = 0 là trạm
for i in thu_tu:
    km += D[truoc, i]
    t += D[truoc, i] * 60 / ts.v + ts.t_dv      # đi tới điểm dừng i, rồi phục vụ một lần cho cả điểm
    gio.append(t)
    truoc = i
km += D[truoc, 0]                               # đường về trạm
```

Khoảng cách mặc định là đường chim bay, vì `v` ước lượng trên đường chim bay nên đã gộp độ vòng của đường. Có thể thay bằng đường thật trên bản đồ OSM.

**Kiểm định trên val trước mọi so sánh:** giữ nguyên cách chia đơn và thứ tự giao thật, tính lại giờ giao rồi so với `delivery_time`. Nhãn trễ khớp ở 87,2% số đơn, sai số tuyệt đối trung vị 24 phút. Tỷ lệ trễ tính lại là 16,4%, thấp hơn mức thật 22,7% khoảng 6 điểm %, một phần vì 9,4% đơn thật giao sang ngày sau. Vì vậy các phương án mô phỏng chỉ được so với **cách làm thật đã tính lại** (ĐC2), không so thẳng với số liệu thật.

## 3.3.5. Bộ chạy lại và bản đồ

**`chay_lai`** (`src/replay.py`) mô phỏng từng ngày, từng đợt của val hoặc test. Đầu ngày, shipper có mặt được chia cho các khu bằng `phan_bo_vet_can`. Ở mỗi đợt, mỗi khu, hàm lấy đơn mới về trạm cộng đơn tồn rồi gọi `chia_mot_dot`, phần lõi của `chia_don`, với các shipper đã về trạm. Sau mỗi đợt, trạng thái được cập nhật gồm: giờ về trạm của từng shipper, đơn đã giao và giờ giao, hàng đơn tồn của khu, số lần bị dời của từng đơn. Đơn tồn cuối ngày chuyển sang ngày sau.

Tham số của `chay_lai` tạo ra các kịch bản: bớt shipper (KB2, KB4), shipper nghỉ giữa ngày (KB3), chỉ điều shipper trong giờ làm thấy được ở dữ liệu (`ca_lam_that`). Hàm `xep_lai_thuc_te` giữ cách chia đơn thật và chỉ xếp lại thứ tự giao, để tách riêng phần lợi của bước xếp lộ trình.

**Bản đồ OSM** (`src/osm.py`, notebook 11). Mạng đường tải bằng `osmnx`, mỗi đơn gắn vào nút gần nhất. Nhóm tự cài Dijkstra và A* (heuristic là khoảng cách chim bay, kết quả trùng nhau, A* chỉ xét 15,7% số nút). Ma trận khoảng cách đường thật dùng Dijkstra của SciPy, có lưu đệm. Hệ số đường vòng trung vị `ρ` = 1,415. Chạy lại cả tháng 10 với đường thật và tốc độ `v · ρ` thì thứ hạng các phương án không đổi: đề xuất trễ 7,6%, ĐC2 trễ 18,7%.
