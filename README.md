# Smart Logistics: Phân vùng và điều phối shipper chặng cuối kết hợp dự báo nguy cơ giao trễ

Đề tài: *Phân vùng và điều phối shipper chặng cuối kết hợp dự báo nguy cơ giao trễ trong thương mại điện tử*, dữ liệu thật **LaDe** của Cainiao (Alibaba).

| Thành phần | Làm gì | Tần suất |
|---|---|---|
| **Bài toán A** | Chia vùng phục vụ của một trạm giao hàng thành các khu cân bằng tải, phân số shipper cho từng khu | Theo tháng |
| **Dự báo** | Ước lượng xác suất trễ `p_o` của mỗi đơn ngay khi trạm nhận đơn | Mỗi đơn |
| **Bài toán B** | Mỗi đợt giao, chia đơn trong khu cho shipper (ưu tiên đơn gấp, đơn nguy cơ cao), xếp thứ tự giao bằng OR-Tools | Mỗi đợt giao |

Đối chứng là **cách làm thật của Cainiao** ghi trong dữ liệu (khu giao thật, cách chia đơn thật). Nhóm không sinh dữ liệu giả.

**Tài liệu** (thư mục [Thông tin đề tài/](<Thông tin đề tài/>)):
- [Đặc tả bài toán](<Thông tin đề tài/De_tai_LaDe_Logistics.md>)
- [Phân công nhóm](<Thông tin đề tài/Phan_cong_nhom.md>)
- [Từ điển dữ liệu](<Thông tin đề tài/Tu_dien_du_lieu.md>)
- [Deadline từng ngày](<Thông tin đề tài/Deadline.md>) · [File theo dõi Excel](<Thông tin đề tài/Theo_doi_deadline.xlsx>)
- [Yêu cầu của thầy](<Thông tin đề tài/Yeu_cau_cua_thay.md>)

---

## Cài đặt

Yêu cầu Python 3.10 trở lên.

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

## Tải dữ liệu

Dữ liệu **không** nằm trên GitHub (khoảng 2,9 GB, giấy phép phi thương mại). Mỗi người tự tải:

```bash
python -m src.download --city sh     # Thượng Hải: delivery/delivery_sh.csv (bắt buộc)
python -m src.download --city hz     # Hàng Châu: dùng cho kịch bản KB6
python -m src.download --list        # xem mọi file trong bộ dữ liệu
```

File được lưu vào `data/raw/`. Chi tiết: [data/README.md](data/README.md). Nguồn: https://huggingface.co/datasets/Cainiao-AI/LaDe

## Chạy chương trình

> Đang xây dựng. Các lệnh dưới đây là đích cần đạt, W2 cập nhật khi hoàn thiện.

```bash
python main.py --tram <region_id> --phuong-an de_xuat --kich-ban KB1   # chạy lại một kịch bản
python main.py --tram <region_id> --phuong-an thuc_te --kich-ban KB1   # cách làm thật (đối chứng)
streamlit run app/streamlit_app.py                                     # web demo
pytest                                                                  # kiểm thử
```

Phương án (`--phuong-an`): `thuc_te`, `xoay_vong`, `tiet_kiem` (Clarke–Wright), `khong_do_gap`, `khong_p_o`, `de_xuat`, `muc_tran`.
Kịch bản (`--kich-ban`): `KB1`–`KB6`, xem mục 7.2 của đặc tả.

---

## Cấu trúc thư mục

```
Smart-Logistics/
├── main.py                  # W2   Điểm vào chạy toàn bộ
├── requirements.txt
├── Thông tin đề tài/        #      Tài liệu: đặc tả, phân công, deadline
├── data/
│   ├── raw/                 #      File gốc LaDe (tự tải, không đẩy lên git)
│   ├── processed/           # TN   Dữ liệu sạch, nhãn trễ, train/validation/test (không đẩy lên git)
│   └── sample/              # TN   Dữ liệu mẫu nhỏ cho W1, W2 (có trên git)
├── src/
│   ├── download.py          #      Tải LaDe-D từ Hugging Face
│   ├── interfaces.py        # TN, W2  Giao diện 4 hàm cốt lõi (chốt 17/12)
│   ├── data.py              # TN   Đọc, làm sạch, gắn nhãn trễ, ước lượng tham số
│   ├── zoning.py            # TN   Bài toán A: phan_vung
│   ├── forecast.py          # TN   Dự báo: du_bao
│   ├── dispatch.py          # TN   Bài toán B: chia_don
│   ├── evaluator.py         # TN   Bộ đánh giá: tinh_gio_giao
│   └── replay.py            # W2   Khung chạy lại theo đợt, ngoại lệ, nhật ký
├── app/
│   └── streamlit_app.py     # W1   Web demo bản đồ
├── tests/                   # W2   Ca kiểm thử (TN gửi ca cho phần thuật toán)
├── notebooks/               #      Notebook cá nhân, đặt tên <ma>_<noi_dung>.ipynb
└── outputs/                 #      Kết quả, biểu đồ, nhật ký (không đẩy lên git)
```

Các file `data.py`, `zoning.py`, `forecast.py`, `dispatch.py`, `evaluator.py` sẽ được tạo khi bắt đầu viết.

---

## Quy ước chung

### Giao diện hàm
Bốn hàm cốt lõi khai báo trong [src/interfaces.py](src/interfaces.py): `phan_vung`, `du_bao`, `chia_don`, `tinh_gio_giao`. Sau khi TN và W2 chốt, **không đổi tên, tham số hay khóa trả về** nếu chưa báo cả tổ IT. Mọi kết quả trả về có khóa `trang_thai` thuộc: `OK`, `THIEU_TOA_DO`, `NGOAI_KHU`, `THIEU_NANG_LUC`, `PHUONG_AN_DU_PHONG`.

### Dữ liệu
- **Chỉ TN làm sạch, sửa dữ liệu và chạy thực nghiệm.** Cần số liệu thì nhắn TN.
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
| **W1** | Web demo bản đồ; định dạng tiểu luận |
| **W2** | Khung chạy lại, ngoại lệ, tích hợp, kiểm thử, README |
| **LT1, LT2, LT3** | Cơ sở lý thuyết, đặc tả, mã giả, hình minh họa |
| **L1, L2** | Nghiệp vụ logistics, quy tắc hạn giao, phân tích kết quả, ghép báo cáo, slide |

Họ tên từng người: xem [Phân công nhóm](<Thông tin đề tài/Phan_cong_nhom.md>).

---

Dữ liệu: Wu, L., Wen, H., Hu, H., et al. (2023). *LaDe: The First Comprehensive Last-mile Delivery Dataset from Industry.* arXiv:2306.10675. Dùng theo giấy phép phi thương mại.
