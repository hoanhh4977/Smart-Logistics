# Smart Logistics: Phân vùng và điều phối shipper chặng cuối kết hợp dự báo nguy cơ giao trễ

Đề tài: *Phân vùng và điều phối shipper chặng cuối kết hợp dự báo nguy cơ giao trễ trong thương mại điện tử*, dữ liệu giao hàng thật quận Tân Bình, TP.HCM (**`vn_lastmile_tanbinh`**, Giao Hàng Nhanh, 1 trạm Tân Bình, 8 khu R01–R08, hạn giao 4 giờ).

| Thành phần | Làm gì | Tần suất |
|---|---|---|
| **Bài toán A** | Chia vùng phục vụ của trạm thành các khu cân bằng tải (K-means có trọng số + MIP), phân số shipper cho từng khu (vét cạn, đếm bằng công thức chia kẹo Euler) | Theo tháng |
| **Dự báo** | Ước lượng xác suất trễ `p_o` của mỗi đơn ngay khi trạm nhận đơn (LightGBM, K-fold theo thời gian) | Mỗi đơn |
| **Bài toán B** | Mỗi đợt giao: gộp đơn trùng toạ độ GPS thành điểm dừng, xếp ưu tiên (đơn gấp, đơn nguy cơ cao), ghép chuyến bằng thuật toán tiết kiệm Clarke–Wright (số chuyến = số shipper cần điều), xếp thứ tự giao (TSP, OR-Tools). Kết quả chính tính bằng đường chim bay; khoảng cách đường thật trên bản đồ OSM (Dijkstra/A*) dùng để kiểm tra độ nhạy và vẽ lộ trình | Mỗi đợt giao |

Đối chứng là cách làm hiện tại ghi trong dữ liệu (khu giao, cách chia đơn).

**Tài liệu** (thư mục [Thông tin đề tài/](<Thông tin đề tài/>)):
- [Đặc tả bài toán](<Thông tin đề tài/De_tai_Smart_Logistics.md>)
- [Phân công nhóm](<Thông tin đề tài/Phan_cong_nhom.md>)
- [Từ điển dữ liệu](<Thông tin đề tài/Tu_dien_du_lieu.md>)
- [Deadline từng ngày](<Thông tin đề tài/Deadline.md>) · [File theo dõi Excel](<Thông tin đề tài/Theo_doi_deadline.xlsx>)
- [Sườn slide Chương 1](<Thông tin đề tài/Suon_slide_Chuong1.md>)
- [Yêu cầu của thầy](<Thông tin đề tài/Yeu_cau_cua_thay.md>)

---

## Cài đặt

Yêu cầu Python 3.10 trở lên. Muốn ra đúng số trong báo cáo thì dùng Python 3.10–3.12: notebook 08 cần `numpy` 1.26.4, bản này không có cho Python 3.13.

```bash
git clone https://github.com/hoanhh4977/Smart-Logistics.git
cd Smart-Logistics

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS, Linux
source .venv/bin/activate

pip install -r requirements.txt
```

## Dữ liệu

Dữ liệu `vn_lastmile_tanbinh` (tải từ Hugging Face) đặt tại
`data/vn_lastmile_tanbinh/vn_lastmile_tanbinh/orders_delivery.csv`. Chạy lần lượt các notebook 02 → 03 → 06 → 07 → 08 → 09 → 10 → 11 để sinh `data/processed/` và các hình: notebook 10 cần `tham_so_B.json`, notebook 11 cần thêm `lo_trinh_mau.json`, cả hai do notebook 09 lưu. Notebook 01, 04 và 05 chỉ phân tích, chạy lúc nào cũng được (04, 05 chạy sau 03).

Thời gian chạy trên máy của TN (16 luồng, 4 tiến trình song song): notebook 01–08 mỗi cái dưới 2 phút, notebook 09 khoảng 5 phút, notebook 10 khoảng 35 phút, notebook 11 khoảng 8 phút. Notebook 09, 10, 11 ghi tiến độ vào `outputs/tien_do_*.log`.

Bản đồ đường của vùng trạm Tân Bình phục vụ tải từ OpenStreetMap bằng `osmnx` (`src/osm.py: tai_do_thi`), lưu tại `data/raw/osm/`.

> **Dữ liệu không có trên repo.** Thành viên cần dữ liệu (W1, W2) nhận file `data/processed/` trực tiếp từ TN, đặt đúng thư mục `data/processed/` (đã bị `.gitignore` chặn). Không `git add -f`, không chụp dữ liệu vào PR/issue, không deploy web demo đọc dữ liệu thật lên mạng công khai. Test không được phụ thuộc file thật: dùng dữ liệu tự tạo trong test hoặc `pytest.mark.skipif` khi thiếu file.

## Chạy chương trình

> Đang xây dựng. Các lệnh dưới đây là đích cần đạt, W2 cập nhật khi hoàn thiện.

```bash
python main.py --phuong-an de_xuat --kich-ban KB1   # chạy lại một kịch bản
python main.py --phuong-an thuc_te --kich-ban KB1   # cách làm thật (đối chứng)
streamlit run app/streamlit_app.py                  # web demo (bản đồ OSM, mô phỏng shipper)
```

Phương án (`--phuong-an`): `de_xuat` (Clarke–Wright có xét độ gấp), `khong_do_gap` (Clarke–Wright nguyên bản), `gmm`, `kmeans` (phân cụm trước rồi chèn), `khong_p_o`, `muc_tran`, `xoay_vong`, `thuc_te`.
Kịch bản (`--kich-ban`): `KB1`–`KB6`, xem mục 7.2 của đặc tả.

## Kiểm thử

Chạy ở thư mục gốc, ngay sau khi cài đặt, không cần dữ liệu của trạm (dưới một phút):

```bash
pytest                  # tất cả các ca, kết quả đúng là "54 passed, 3 xfailed"
pytest -k B05 -rP       # một ca theo mã, in kết quả thực tế
```

`xfailed` là 3 giới hạn đã biết, không phải lỗi mới. Danh sách ca, kết quả và ảnh hưởng của từng giới hạn: [mục 3.5, phần thuật toán](<Thông tin đề tài/Chuong3_3.5_Ca_kiem_thu_thuat_toan.md>).

---

## Cấu trúc thư mục

```
Smart-Logistics/
├── main.py                  # W2   Điểm vào chạy toàn bộ
├── requirements.txt
├── pytest.ini               #      Cấu hình kiểm thử
├── Thông tin đề tài/        #      Tài liệu: đặc tả, phân công, deadline
├── data/
│   ├── vn_lastmile_tanbinh/ #      Dữ liệu gốc (tải từ Hugging Face, không đẩy lên git)
│   ├── raw/osm/             # TN   Đồ thị đường OSM vùng trạm phục vụ (.graphml, không đẩy lên git)
│   └── processed/           # TN   Dữ liệu sạch, nhãn trễ, tham số, kết quả (xem Từ điển dữ liệu)
├── src/
│   ├── interfaces.py        # TN, W2  Giao diện 4 hàm cốt lõi: phan_vung, du_bao, chia_don, tinh_gio_giao
│   ├── zoning.py            # TN   Bài toán A: chia khu, phân số shipper cho từng khu
│   ├── forecast.py          # TN   Dự báo nguy cơ trễ p_o: đặc trưng, LR, LightGBM, hiệu chỉnh, K-fold theo thời gian
│   ├── dispatch.py          # TN   Bài toán B: điểm dừng, ưu tiên, Clarke–Wright, TSP; các phương án so sánh
│   ├── replay.py            # TN   Bộ đánh giá và khung chạy lại theo đợt (đợt giao, đơn tồn, shipper nghỉ)
│   └── osm.py               # TN   Bản đồ OSM, Dijkstra/A*, khoảng cách theo đường thật
├── app/
│   └── streamlit_app.py     # W1   Web demo bản đồ, mô phỏng shipper trên OSM
├── tests/                   # TN, W2  Ca kiểm thử: thuật toán (TN); main.py, nhật ký, demo (W2)
├── notebooks/               # TN   01 EDA, 02 làm sạch, 03 tham số, 04 phân tích trễ, 05 độ nhạy hạn giao,
│                            #      06 bài toán A, 07 điểm dừng, 08 dự báo, 09 bài toán B, 10 kịch bản,
│                            #      11 bản đồ OSM
├── figures/                 # TN   Hình dùng cho báo cáo và slide
└── outputs/                 #      Nhật ký chạy (không đẩy lên git)
```

---

## Quy ước chung

### Giao diện hàm
Bốn hàm cốt lõi khai báo trong [src/interfaces.py](src/interfaces.py): `phan_vung`, `du_bao`, `chia_don`, `tinh_gio_giao`. Sau khi TN và W2 chốt, **không đổi tên, tham số hay khóa trả về** nếu chưa báo cả tổ IT. `phan_vung` và `chia_don` trả về `dict` có khóa `trang_thai` thuộc: `OK`, `THIEU_TOA_DO`, `NGOAI_KHU`, `THIEU_NANG_LUC`, `PHUONG_AN_DU_PHONG`; `du_bao` và `tinh_gio_giao` trả về một dãy giá trị theo mã đơn.

### Dữ liệu
- **Chỉ TN làm sạch, sửa dữ liệu và chạy thực nghiệm.** Cần số liệu thì nhắn TN.
- **Không đưa dữ liệu lên repo**; dữ liệu do TN gửi riêng (xem mục Dữ liệu).
- Tập test (tháng 10) **chỉ dùng cho đánh giá cuối**. Chọn tham số trên tập validation (tháng 9).
- Ghi rõ mỗi con số là **lấy thẳng từ dữ liệu**, **ước lượng từ dữ liệu**, hay **quy tắc nhóm đặt** (chỉ có hạn giao).

### Dùng AI viết code
Được dùng AI, nhưng **đoạn code nào do AI sinh thì ghi ngay phía trên nó prompt đã dùng**:

```python
# [AI] Prompt: "Viết hàm tính khoảng cách (km) giữa hai toạ độ theo công thức haversine.
#              Tính khoảng cách từ mỗi đơn đến trung vị toạ độ cả thành phố."
def km(lat1, lng1, lat2, lng2):
    ...
```

- Notebook: dòng `# [AI] Prompt:` ở đầu mỗi ô code.
- File `.py`: đầu file ghi công cụ, ngày, người yêu cầu và prompt; hàm nào sinh bằng prompt riêng thì ghi prompt ngay trên hàm đó.
- Code tự viết hoặc đã sửa nhiều thì không cần ghi; sửa một phần thì thêm `# Sửa tay: ...`.
- PR có code AI mà thiếu prompt thì TN không duyệt.

### Git
- Mỗi người làm trên **nhánh riêng**, đặt tên theo mã: `tn-du-lieu`, `w1-demo`, `w2-replay`, ...
- Mở **pull request** vào `main`; **TN duyệt** trước khi gộp. Không đẩy thẳng lên `main`.
- Không đẩy lên git: dữ liệu, mô hình đã train, `outputs/`, file `.env`.
- Commit nhỏ, thông điệp rõ, có mã người làm: `W2: thêm vòng lặp đợt giao`.

### Bàn giao và tiến độ
- Lịch từng ngày và hạn chót của từng người: [Deadline.md](<Thông tin đề tài/Deadline.md>), [Theo_doi_deadline.xlsx](<Thông tin đề tài/Theo_doi_deadline.xlsx>).
- Mỗi tuần 1 chương: **nộp thứ Sáu**, thứ Bảy và Chủ nhật sửa, **báo cáo thầy thứ Hai**.
- Xong việc thì đẩy lên repo và nhắn nhóm chat: đã xong gì, nằm ở đâu, lưu ý gì. Người nhận trả lời "đã nhận" trong ngày.

---

## Thành viên

| Mã | Vai trò |
|---|---|
| **TN** | Nhóm trưởng; dữ liệu, bài toán A và B, dự báo, bộ đánh giá, thực nghiệm |
| **W1** | Web demo bản đồ, mô phỏng shipper trên OSM; định dạng tiểu luận |
| **W2** | Khung chạy lại, ngoại lệ, tích hợp, kiểm thử, README |
| **LT1, LT2, LT3** | Cơ sở lý thuyết, đặc tả, mã giả, hình minh họa |
| **L1, L2** | Hiện trạng, chi phí, chọn giải pháp, quy tắc hạn giao, phân tích kết quả, ghép báo cáo, slide |

Họ tên từng người: xem [Phân công nhóm](<Thông tin đề tài/Phan_cong_nhom.md>).

