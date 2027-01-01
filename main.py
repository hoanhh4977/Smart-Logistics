# [AI] Code do AI sinh (Claude Code, mô hình Claude Opus 5.5, 17/12/2026, người yêu cầu: TN).
# [AI] Prompt: "Viết main.py dùng argparse với các tham số --tram (region_id), --phuong-an (thuc_te, xoay_vong,
#              khong_do_gap, khong_p_o, de_xuat, muc_tran), --kich-ban (KB1 đến KB6), --seed; tạm thời chỉ in cấu
#              hình đã chọn."
# [AI] Cập nhật 02/01/2027 (Claude Code, mô hình Claude Opus 5.6, người yêu cầu: TN).
# [AI] Prompt: "Đổi phương pháp chính thành gộp điểm dừng + ưu tiên đơn gấp + Clarke–Wright." Ở file này: bỏ lựa chọn
#              clarke_wright (nay là de_xuat), thêm gmm, ghi chú từng phương án gọi gì trong src/dispatch.py.
"""Điểm vào chạy toàn bộ (W2 hoàn thiện).

    python main.py --phuong-an de_xuat --kich-ban KB1
"""
import argparse


def main() -> None:
    # Sửa tay 02/01/2027: bỏ --tram (chỉ có 1 trạm Tân Bình).
    # de_xuat: Clarke–Wright có xét độ gấp và p_o; khong_do_gap: Clarke–Wright nguyên bản; gmm, kmeans: phân cụm rồi chèn.
    # khong_p_o và muc_tran chạy phương án de_xuat với cột p khác (p_hang, p_tran trong nap_du_lieu_B).
    ap = argparse.ArgumentParser(description="Phân vùng và điều phối shipper chặng cuối (GHN Tân Bình)")
    ap.add_argument("--phuong-an", default="de_xuat",
                    choices=["thuc_te", "xoay_vong", "khong_do_gap", "gmm", "kmeans", "khong_p_o", "de_xuat",
                             "muc_tran"])
    ap.add_argument("--kich-ban", default="KB1", choices=["KB1", "KB2", "KB3", "KB4", "KB5", "KB6"])
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()
    raise SystemExit(f"Chưa hiện thực. Tham số nhận được: {vars(args)}")


if __name__ == "__main__":
    main()
