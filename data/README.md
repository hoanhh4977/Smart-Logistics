# Dữ liệu

Dữ liệu **không** được đẩy lên GitHub (lớn và có giấy phép phi thương mại). Mỗi người tự tải về máy.

## Tải LaDe-D

```bash
pip install -r requirements.txt
python -m src.download --city sh        # Thượng Hải (bắt buộc)
python -m src.download --city hz        # Hàng Châu (dùng cho KB6)
python -m src.download --list           # xem danh sách file trong bộ dữ liệu
```

File tải về nằm ở `data/raw/`. Nguồn: https://huggingface.co/datasets/Cainiao-AI/LaDe

## Thư mục

| Thư mục | Nội dung | Ai ghi |
|---|---|---|
| `data/raw/` | File gốc tải từ Hugging Face, không sửa | Ai cũng tải được |
| `data/processed/` | Dữ liệu đã làm sạch, gắn nhãn trễ, chia train/validation/test | **Chỉ TN** |

`data/sample/` (có đẩy lên GitHub) chứa dữ liệu mẫu nhỏ để W1, W2 làm demo và khung chạy lại khi chưa có dữ liệu thật.
