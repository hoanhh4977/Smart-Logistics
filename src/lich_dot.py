# ChatGPT, 02/01/2027, người yêu cầu: W2 – Nguyễn Quang Trung Kiên.
# [AI] Prompt: "Đọc dữ liệu TB, tạo lịch theo khu và tách giờ xuất phát khỏi giới hạn chuyến."
"""Kiểm tra sáu tệp Tân Bình và sắp xếp lịch theo giờ đi thực tế."""

import json
import math
from datetime import datetime
from pathlib import Path

import pandas as pd

GOC = Path(__file__).resolve().parents[1]
DATA = GOC / "data/processed"
H_PHUT = 360


# [AI] Prompt: "Đổi mốc HH:MM sang giây từ đầu ngày."
def giay(moc):
    t = datetime.strptime(moc, "%H:%M")
    return 3600 * t.hour + 60 * t.minute


# [AI] Prompt: "Giữ lịch từng khu gốc. Dịch giờ đi, không đổi số đợt và ghi nhận mốc vượt khung."
def tao_lich(cac_khu):
    lich = []
    for goc, p in cac_khu.items():
        if (
            # [AI] Prompt (diễn giải): "Kiểm tra kiểu số trước khi so sánh tốc độ và thời gian phục vụ."
            type(p.get("v_kmh")) not in (int, float)
            or type(p.get("t_dv_phut")) not in (int, float)
            or not 5 <= p["v_kmh"] <= 40
            or not 0 < p["t_dv_phut"] <= 60
            or type(p.get("Q")) is not int
            or p["Q"] <= 0
        ):
            raise ValueError(f"Tham số không hợp lệ tại {goc}")
        if not p["dot"]:
            raise ValueError("Thiếu lịch")
        vung = []
        for i, d in enumerate(p["dot"], 1):
            dau, cuoi = giay(d["bat_dau"]), giay(d["ket_thuc"])
            # [AI] Prompt (diễn giải): "Báo khu và đợt có thời gian chờ sai trước khi đổi phút sang giây."
            cho = d.get("t_cho_phut")
            if type(cho) not in (int, float) or not 0 <= cho < 1440:
                raise ValueError(f"t_cho_phut không hợp lệ tại {goc} đợt {i}")
            di = dau + round(cho * 60)
            if (
                d["dot"] != i
                or not 0 <= di < 86400
                or cuoi <= dau
            ):
                raise ValueError(f"Lịch sai {goc} đợt {i}")
            vung.append(
                {
                    "goc": goc,
                    "dot": i,
                    "di": di,
                    "vuot": di >= cuoi,
                    "Q": p["Q"],
                    "v": p["v_kmh"],
                    "t_dv": p["t_dv_phut"] / 60,
                }
            )
        vung.sort(key=lambda x: x["di"])
        for i, d in enumerate(vung):
            d["sau"] = vung[i + 1]["di"] if i + 1 < len(vung) else 86400 + vung[0]["di"]
            if d["sau"] <= d["di"]:
                raise ValueError("Hai lượt trùng giờ trong cùng khu gốc")
        lich.extend(vung)
    return sorted(lich, key=lambda x: (x["di"], x["goc"]))


# [AI] Prompt: "Kiểm tra khóa trạm, AOI, hạn bốn giờ, số người từng ngày và tách lịch sử train."
def doc_du_lieu(thu_muc=DATA, tram="TB", tap="test"):
    """Chỉ dùng cột nhãn trễ của train. Danh sách đi làm lấy từ mã shipper theo ngày."""
    root = Path(thu_muc)
    cau_hinh = json.loads((root / "tham_so.json").read_text(encoding="utf-8-sig"))
    vung = json.loads((root / "phan_vung.json").read_text(encoding="utf-8-sig"))[tram]
    tb = cau_hinh["tram"][tram]
    tram_csv = pd.read_csv(root / "tram.csv").set_index("tram").loc[tram]
    if any(not math.isclose(tram_csv[k], tb[k]) for k in ["hub_lat", "hub_lng", "K"]):
        raise ValueError("tram.csv khác tham_so.json")
    ty_le = {int(k): v for k, v in vung["ty_le_shipper"].items()}
    tam = {int(k): tuple(v) for k, v in vung["tam"].items()}
    if (
        set(tam) != set(ty_le)
        or len(tam) != vung["Z"]
        or min(ty_le.values()) < 0
        or not math.isclose(sum(ty_le.values()), 1, abs_tol=1e-6)
    ):
        raise ValueError("Phân vùng không hợp lệ")
    khu = pd.read_csv(root / "khu_de_xuat.csv", dtype={"aoi_id": str})
    khu = khu.loc[khu.tram == tram]
    if khu.aoi_id.duplicated().any() or set(khu.khu) != set(tam):
        raise ValueError("Kiểm tra ánh xạ AOI")
    cot = [
        "order_id",
        "tram",
        "khu_goc",
        "courier_id",
        "aoi_id",
        "lat",
        "lng",
        "ngay",
        "t_nhan",
        "han_giao",
        "tre",
        "tap",
    ]
    df = pd.read_parquet(
        root / "don.parquet", columns=cot, filters=[("tap", "in", ["train", tap])]
    )
    df = df.loc[df.tram == tram].copy()
    df["ngay"] = df.ngay.astype("datetime64[ns]")
    if (
        df.empty
        or df.order_id.duplicated().any()
        or df[["ngay", "t_nhan", "order_id", "courier_id", "khu_goc"]]
        .isna()
        .any()
        .any()
    ):
        raise ValueError("Thiếu khóa hoặc trùng đơn")
    if (
        not (df.han_giao - df.t_nhan == pd.Timedelta(hours=4)).all()
        or not df.ngay.eq(df.t_nhan.dt.normalize()).all()
    ):
        raise ValueError("Sai ngày nhận hoặc hạn 4 giờ")
    for k in ["order_id", "courier_id", "aoi_id"]:
        df[k] = df[k].astype(str)
    ngay = pd.read_csv(root / "shipper_ngay.csv", parse_dates=["ngay"])
    ngay["ngay"] = ngay.ngay.astype("datetime64[ns]")
    ngay = ngay.loc[(ngay.tram == tram) & ngay.tap.isin(["train", tap])].set_index(
        "ngay"
    )
    tong = df.groupby("ngay").agg(
        K_D=("courier_id", "nunique"), so_don=("order_id", "size")
    )
    if (
        not ngay.index.is_unique
        or not tong.equals(ngay[["K_D", "so_don"]].sort_index())
        or not df.ngay.map(ngay.tap).eq(df.tap.astype(str)).all()
    ):
        raise ValueError("K_D, tập hoặc số đơn không khớp shipper_ngay.csv")
    train = df[df.tap == "train"]
    chay = df[df.tap == tap].drop(columns="tre").sort_values(["t_nhan", "order_id"])
    if (
        tap not in ("test", "val")
        or train.empty
        or chay.empty
        or train.ngay.max() >= chay.ngay.min()
    ):
        raise ValueError("Kiểm tra mốc train và tập chạy")
    if set(df.khu_goc) - set(cau_hinh["khu_goc"]):
        raise ValueError("Thiếu lịch khu gốc")
    return chay, {
        "tram": tram,
        "tap": tap,
        "k_theo_ngay": ngay.loc[ngay.tap == tap, "K_D"].to_dict(),
        "hub": (tb["hub_lat"], tb["hub_lng"]),
        "tam": tam,
        "ty_le": ty_le,
        "lich": tao_lich(cau_hinh["khu_goc"]),
        "gan": dict(zip(khu.aoi_id, khu.khu)),
        "tam_aoi": {
            str(k): tuple(v)
            for k, v in train.groupby("aoi_id")[["lat", "lng"]].median().iterrows()
        },
        "lich_su": train.groupby("aoi_id").tre.mean().to_dict(),
        "ty_le_tram": float(train.tre.mean()),
        "kiem_chung": {
            k: v
            for k, v in cau_hinh.items()
            if k.startswith("kiem_chung") or k == "bien_the"
        },
    }
