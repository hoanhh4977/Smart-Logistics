# [AI] Code do AI sinh (Claude Code, mô hình Claude Opus 5.5, 17/12/2026, người yêu cầu: TN).
# [AI] Prompt: "Viết script Python tải file LaDe-D (thư mục delivery/) từ Hugging Face Cainiao-AI/LaDe về data/raw/
#              bằng huggingface_hub. Có tham số --city để chọn thành phố (sh, hz, cq, jl, yt) và --list để liệt kê
#              các file trong bộ dữ liệu."
"""Tải file LaDe-D (giao hàng) từ Hugging Face về data/raw/.

    python -m src.download --list
    python -m src.download --city sh
"""
import argparse
from pathlib import Path

from huggingface_hub import hf_hub_download, list_repo_files

REPO = "Cainiao-AI/LaDe"
RAW = Path(__file__).resolve().parents[1] / "data" / "raw"


def files_for(city: str) -> list[str]:
    files = list_repo_files(REPO, repo_type="dataset")
    return [f for f in files if f.startswith("delivery/") and city.lower() in Path(f).stem.lower()]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--city", help="mã thành phố trong tên file, ví dụ sh (Thượng Hải), hz (Hàng Châu)")
    ap.add_argument("--list", action="store_true", help="liệt kê mọi file trong bộ dữ liệu")
    args = ap.parse_args()

    if args.list or not args.city:
        for f in list_repo_files(REPO, repo_type="dataset"):
            print(f)
        return

    targets = files_for(args.city)
    if not targets:
        raise SystemExit(f"Không thấy file delivery cho '{args.city}'. Chạy --list để xem tên file.")
    RAW.mkdir(parents=True, exist_ok=True)
    for f in targets:
        path = hf_hub_download(REPO, f, repo_type="dataset", local_dir=RAW)
        print("Đã tải:", path)


if __name__ == "__main__":
    main()
