# [AI] Code do AI sinh (Claude Code, mô hình Claude Opus 5.5, 17/12/2026, người yêu cầu: TN).
# [AI] Prompt: "Viết main.py dùng argparse với các tham số --tram (region_id), --phuong-an (thuc_te, xoay_vong,
#              khong_do_gap, khong_p_o, de_xuat, muc_tran), --kich-ban (KB1 đến KB6), --seed; tạm thời chỉ in cấu
#              hình đã chọn."
"""Điểm vào chạy toàn bộ (W2 hoàn thiện).

    python main.py --tram <region_id> --phuong-an de_xuat --kich-ban KB1
"""
import argparse


def main() -> None:
    ap = argparse.ArgumentParser(description="Phân vùng và điều phối shipper chặng cuối (LaDe)")
    ap.add_argument("--tram", required=False, help="region_id của trạm")
    ap.add_argument("--phuong-an", default="de_xuat",
                    choices=["thuc_te", "xoay_vong", "khong_do_gap", "khong_p_o", "de_xuat", "muc_tran"])
    ap.add_argument("--kich-ban", default="KB1", choices=["KB1", "KB2", "KB3", "KB4", "KB5", "KB6"])
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()
    raise SystemExit(f"Chưa hiện thực. Tham số nhận được: {vars(args)}")


if __name__ == "__main__":
    main()
