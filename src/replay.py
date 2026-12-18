# [AI] Prompt: "Giờ xuất phát mỗi đợt = bat_dau + t_cho_phut của đợt đó. Không dùng t_cb_phut nữa.
#              Thêm lựa chọn --phuong-an tiet_kiem (Clarke–Wright)."
# [AI] Code do AI sinh (Claude Code, mô hình Claude Opus 5.5, 17/12/2026, người yêu cầu: TN).
# [AI] Prompt: "Tạo file khung rỗng cho bộ chạy lại theo từng đợt giao, W2 sẽ viết tiếp."
"""Khung chạy lại theo từng đợt (W2)."""

import argparse
import json
import math
import random
from dataclasses import dataclass
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd

from .interfaces import KetQuaDot
from .lich_dot import doc_lich
from .ngoai_le import (
    OK,
    THIEU_NANG_LUC,
    chon_theo_suc_chua,
    chuan_bi_don,
    giai_co_du_phong,
    khoang_cach_km,
)
from .tiet_kiem import chia_tiet_kiem

GOC = Path(__file__).resolve().parents[1]
MAU = GOC / "data/sample/delivery_sh_tram42_0701_0703.csv"


# [AI] Prompt: "Viết cấu hình cho trạm, giờ xuất phát và tâm thành phố. Tạm dùng v=15 km/h, t_dv=0,05 giờ và Q=23."
@dataclass(frozen=True)
class CauHinh:
    """Giá trị cho kiểm thử độc lập khi chưa có tệp riêng."""

    tram: str = "42"
    gio: tuple[int, ...] = (9, 12, 17, 19)
    tam_tp: tuple[float, float] = (31.2304, 121.4737)
    v: float = 15.0
    t_dv: float = 0.05
    Q: int = 23

    # [AI] Prompt: "Kiểm tra mã trạm, thứ tự giờ xuất phát, phạm vi tọa độ và tham số giao hàng."
    def __post_init__(self):
        if (
            not self.tram
            or not self.gio
            or any(type(h) is not int or not 0 <= h < 21 for h in self.gio)
        ):
            raise ValueError("Cần mã trạm và giờ nguyên trong khoảng 0–20")
        if tuple(sorted(set(self.gio))) != tuple(self.gio):
            raise ValueError("Giờ xuất phát phải tăng dần và không trùng")
        lat, lng = self.tam_tp
        if not (-90 <= lat <= 90 and -180 <= lng <= 180):
            raise ValueError("Tâm thành phố không hợp lệ")
        kiem_tra_tham_so(self.v, self.t_dv, self.Q)


# [AI] Prompt: "Chặn tốc độ ngoài 5–40 km/h, thời gian phục vụ vô lý và sức chứa sai kiểu hoặc không dương."
def kiem_tra_tham_so(v, t_dv, Q):
    """Kiểm tra đơn vị km/h, giờ/điểm và đơn/shipper/đợt."""
    if not 5 <= v <= 40:
        raise ValueError("v phải từ 5 đến 40 km/h")
    if not 0 < t_dv <= 1:
        raise ValueError("t_dv phải dương và không quá 1 giờ/điểm")
    if type(Q) is not int or Q <= 0:
        raise ValueError("Q phải là số nguyên dương")


MAC_DINH = CauHinh()


# [AI] Prompt: "Đọc CSV LaDe theo trạm, giữ mã dạng chuỗi, chuẩn hóa thời gian và tính hạn giao sau 3 giờ."
def doc_mau(tep=MAU, *, tram=MAC_DINH.tram):
    """Chọn đúng trạm trong CSV LaDe, kiểm tra mã đơn và đặt hạn sau 3 giờ."""
    du_lieu = pd.read_csv(tep, dtype=str)
    du_lieu = du_lieu.loc[du_lieu.region_id == str(tram)].copy()
    if (
        du_lieu.empty
        or du_lieu.order_id.isna().any()
        or du_lieu.order_id.duplicated().any()
    ):
        raise ValueError("Cần dữ liệu đúng trạm, mã đơn đầy đủ và duy nhất")
    for c in ("accept_time", "delivery_time"):
        # Năm quy ước chỉ để tính khoảng cách thời gian trong cùng tháng.
        du_lieu[c] = pd.to_datetime("2000-" + du_lieu[c], format="%Y-%m-%d %H:%M:%S")
    if du_lieu.accept_time.isna().any():
        raise ValueError("Thiếu thời điểm nhận đơn")
    for c in ("lat", "lng", "accept_gps_lat", "accept_gps_lng"):
        du_lieu[c] = pd.to_numeric(du_lieu[c], errors="coerce")
    du_lieu["han_giao"] = du_lieu.accept_time + pd.Timedelta(hours=3)
    return du_lieu.sort_values(["accept_time", "order_id"]).reset_index(drop=True)


# [AI] Prompt: "Bỏ hồi quy và ước lượng Q. Dùng ngày 01/07 tính tâm và tỷ lệ trễ AOI, trạm cho ngày sau."
def tham_so_mau(du_lieu, cau_hinh=MAC_DINH):
    """Chỉ lấy đơn ngày 01/07 đã hoàn tất trước ngày chạy đầu tiên."""
    if set(du_lieu.region_id) != {str(cau_hinh.tram)}:
        raise ValueError("Mã trạm không khớp cấu hình")
    ban_ghi = du_lieu[
        (du_lieu.accept_time.dt.normalize() == pd.Timestamp("2000-07-01"))
        & (du_lieu.delivery_time < pd.Timestamp("2000-07-02"))
    ].copy()
    ban_ghi["tre"] = (ban_ghi.delivery_time > ban_ghi.han_giao).astype(float)
    if ban_ghi.empty:
        raise ValueError("Không có dữ liệu lịch sử ngày 01/07")
    return {
        "Q": cau_hinh.Q,
        "v": cau_hinh.v,
        "t_dv": cau_hinh.t_dv,
        "tram": str(cau_hinh.tram),
        "gio": cau_hinh.gio,
        "tam_tp": cau_hinh.tam_tp,
        "tram_lat": float(ban_ghi.accept_gps_lat.median()),
        "tram_lng": float(ban_ghi.accept_gps_lng.median()),
        "lich_su": ban_ghi.groupby("aoi_id").tre.mean().to_dict(),
        "ty_le_tram": float(ban_ghi.tre.mean()),
        "tam_aoi": {
            str(ma_aoi): tuple(toa_do)
            for ma_aoi, toa_do in ban_ghi.groupby("aoi_id")[["lat", "lng"]]
            .median()
            .iterrows()
        },
    }


# [AI] Prompt: "Chia tạm theo sức chứa và độ gấp, kiểm tra thời gian quay về trạm của từng tuyến."
def chia_tam(khu, dot, don, shipper, tham_so) -> KetQuaDot:
    """Cùng chữ ký chia_don. Chọn theo sức chứa, thử shipper theo thứ tự xáo trộn."""
    _, chon, doi, _ = chon_theo_suc_chua(
        don, shipper, tham_so["Q"], tham_so["bat_dau_dot_sau"]
    )
    bo_ngau_nhien = random.Random(tham_so["seed"])
    hub = (tham_so["tram_lat"], tham_so["tram_lng"])
    tuyen = {
        ma_shipper: {
            "shipper": ma_shipper,
            "don": [],
            "km": 0.0,
            "gio_lam": 0.0,
            "so_don": 0,
        }
        for ma_shipper in shipper
    }
    cuoi = {ma_shipper: (hub, 0.0) for ma_shipper in shipper}
    tre = 0
    for ban_ghi in chon.itertuples():
        diem = (ban_ghi.lat, ban_ghi.lng)
        ds_thu = bo_ngau_nhien.sample(shipper, len(shipper))
        if tham_so.get("tham_lam"):
            ds_thu.sort(
                key=lambda ma_shipper: khoang_cach_km(cuoi[ma_shipper][0], diem)
            )
        for ma_shipper in ds_thu:
            lo_trinh = tuyen[ma_shipper]
            if lo_trinh["so_don"] >= tham_so["Q"]:
                continue
            vi_tri, da_di = cuoi[ma_shipper]
            den = da_di + khoang_cach_km(vi_tri, diem)
            km = den + khoang_cach_km(diem, hub)
            phuc_vu = (lo_trinh["so_don"] + 1) * tham_so["t_dv"]
            gio = km / tham_so["v"] + phuc_vu
            if gio > tham_so["H_w"]:
                continue
            lo_trinh["don"].append(str(ban_ghi.order_id))
            lo_trinh.update(km=km, gio_lam=gio, so_don=len(lo_trinh["don"]))
            cuoi[ma_shipper] = (diem, den)
            tre += int(den / tham_so["v"] + phuc_vu > ban_ghi.do_gap_gio)
            break
        else:
            doi.append(
                {
                    "order_id": str(ban_ghi.order_id),
                    "do_gap_gio": ban_ghi.do_gap_gio,
                    "ly_do": "VUOT_THOI_LUONG_HOAC_SUC_CHUA",
                }
            )
    tai = [lo_trinh["so_don"] for lo_trinh in tuyen.values()]
    return {
        "tram": tham_so["tram"],
        "ngay": tham_so["ngay"],
        "dot": dot,
        "khu": khu,
        "trang_thai": THIEU_NANG_LUC if doi else OK,
        "phuong_an": list(tuyen.values()),
        "don_doi_dot": doi,
        "chi_so": {
            "so_don_tre": tre,
            "tong_km": sum(lo_trinh["km"] for lo_trinh in tuyen.values()),
            "do_lech_tai_CV": float(np.std(tai) / np.mean(tai)) if sum(tai) else 0.0,
        },
    }


# [AI] Prompt: "Kiểm tra shipper, sức chứa, giờ làm và bảo đảm mỗi mã đơn chỉ xuất hiện một lần."
def kiem_tra(ket_qua_dot, ma_don_dau_vao, shipper_trong_ngay, tham_so):
    """Mỗi đơn đúng một lần, hoặc vào tuyến hoặc vào danh sách dời."""
    giao = []
    da_dung = set()
    for lo_trinh in ket_qua_dot["phuong_an"]:
        ma_shipper = lo_trinh["shipper"]
        if ma_shipper not in shipper_trong_ngay or ma_shipper in da_dung:
            raise ValueError("Shipper vắng hoặc lặp tuyến")
        da_dung.add(ma_shipper)
        if not (
            len(lo_trinh["don"]) == lo_trinh["so_don"] <= tham_so["Q"]
            and 0 <= lo_trinh["gio_lam"] <= tham_so["H_w"]
            and 0 <= lo_trinh["km"] < math.inf
        ):
            raise ValueError("Tuyến vi phạm sức chứa, thời lượng hoặc khoảng cách")
        giao.extend(lo_trinh["don"])
    doi = [ban_ghi["order_id"] for ban_ghi in ket_qua_dot["don_doi_dot"]]
    if sorted(giao + doi) != sorted(ma_don_dau_vao):
        raise ValueError("Mất, trùng hoặc phát sinh đơn trong đợt")
    return giao, doi


# [AI] Prompt: "Chạy từng đợt với lịch cấu hình, chuyển đơn tồn, xử lý ngoại lệ và mô phỏng nghỉ KB3."
def chay_lai(du_lieu, tham_so, *, seed=0, nghi=0.0, bo_giai=None, phuong_an="de_xuat"):
    """Chạy hai ngày của trạm đã chọn, một khu. Trả các đợt, nhật ký ngoại lệ và tổng hợp."""
    if nghi not in (0, 0.1, 0.2):
        raise ValueError("Tỷ lệ nghỉ phải là 0, 0.1 hoặc 0.2")
    kiem_tra_tham_so(tham_so["v"], tham_so["t_dv"], tham_so["Q"])
    if set(du_lieu.region_id) != {tham_so["tram"]}:
        raise ValueError("Dữ liệu không cùng trạm với tham số")
    if phuong_an == "tiet_kiem":
        if bo_giai is not None:
            raise ValueError("Không dùng đồng thời hai bộ giải")
        bo_giai = chia_tiet_kiem
    elif phuong_an != "de_xuat":
        raise ValueError("Phương án chưa tích hợp vào W2")
    lich_gio = tham_so["gio"]
    lich = tham_so.get("lich")
    if lich is None:
        lich = [
            (h * 3600, h * 3600, ket * 3600)
            for h, ket in zip(lich_gio, (*lich_gio[1:], 21))
        ]
    ngay_dau = pd.Timestamp("2000-07-02")
    ngay_cuoi = pd.Timestamp("2000-07-03")
    nguon = du_lieu[
        du_lieu.accept_time.dt.normalize().between(ngay_dau, ngay_cuoi)
    ].copy()
    if nguon.order_id.duplicated().any():
        raise ValueError("Trùng đơn đầu vào")
    # Danh sách đi làm lấy theo ngày. Không đưa giờ giao thật vào bộ chia đơn.
    ton, da_giao, cach_ly, logs, ket_qua = {}, set(), set(), [], []
    moc_truoc = ngay_dau - pd.Timedelta(seconds=1)
    for ngay in pd.date_range(ngay_dau, ngay_cuoi):
        ngay_chay = ngay.strftime("%m-%d")
        shipper_trong_ngay = sorted(
            nguon.loc[nguon.accept_time.dt.normalize() == ngay, "courier_id"]
            .dropna()
            .unique()
        )
        bo_ngau_nhien = random.Random(seed + ngay.day)
        vang = sorted(
            bo_ngau_nhien.sample(
                shipper_trong_ngay, math.floor(len(shipper_trong_ngay) * nghi + 0.5)
            )
        )
        # [AI] Prompt: "Chốt đơn và tính độ gấp tại giờ xuất phát thực tế của từng đợt."
        for dot, (moc_goc, di, ve) in enumerate(lich, 1):
            gio = di / 3600
            bat_dau_dot = ngay + pd.Timedelta(seconds=di)
            ket_thuc_dot = ngay + pd.Timedelta(seconds=ve)
            bat_dau_dot_sau = ngay + pd.Timedelta(
                seconds=lich[dot][1] if dot < len(lich) else 86400 + lich[0][1]
            )
            nghi_dot = vang if gio >= 12 else []
            co_mat = [
                str(ma_shipper)
                for ma_shipper in shipper_trong_ngay
                if ma_shipper not in nghi_dot
            ]
            don_moi = nguon[
                (nguon.accept_time > moc_truoc) & (nguon.accept_time <= bat_dau_dot)
            ]
            moc_truoc = bat_dau_dot
            cot = ["order_id", "aoi_id", "lat", "lng", "accept_time", "han_giao"]
            dau_vao = don_moi[cot].copy()
            if "nguy_co_tre" in don_moi:
                dau_vao["nguy_co_tre"] = don_moi["nguy_co_tre"]
            hop_le, don_cach_ly, su_kien = chuan_bi_don(
                dau_vao,
                dict.fromkeys(tham_so["tam_aoi"], 1),
                {1: (tham_so["tram_lat"], tham_so["tram_lng"])},
                tham_so["tam_aoi"],
                tham_so["lich_su"],
                tam_tp=tham_so["tam_tp"],
                ty_le_tram=tham_so["ty_le_tram"],
            )
            cach_ly.update(don_cach_ly.order_id)
            ton_dau = len(ton)
            for ban_ghi in hop_le.to_dict("records"):
                ton[ban_ghi["order_id"]] = dict(ban_ghi, so_lan_bi_doi=0)
            don = pd.DataFrame(
                list(ton.values()), columns=[*hop_le.columns, "so_lan_bi_doi"]
            )
            don["do_gap_gio"] = (
                pd.to_datetime(don.han_giao) - bat_dau_dot
            ).dt.total_seconds() / 3600
            ngu_canh = {
                "tram": tham_so["tram"],
                "ngay": ngay_chay,
                "dot": dot,
                "khu": 1,
            }
            tham_so_dot = dict(
                tham_so,
                **ngu_canh,
                H_w=(ket_thuc_dot - bat_dau_dot).total_seconds() / 3600,
                bat_dau_dot_sau=bat_dau_dot_sau,
                bat_dau=bat_dau_dot,
                seed=seed + 100 * ngay.day + dot,
                phuong_an=phuong_an,
            )
            du_phong = chia_tam(
                1, dot, don, co_mat, dict(tham_so_dot, tham_lam=bool(bo_giai))
            )
            ket_qua_dot = du_phong
            if bo_giai and not don.empty and co_mat:
                ket_qua_dot = giai_co_du_phong(
                    partial(
                        bo_giai, 1, dot, don.copy(), co_mat.copy(), tham_so_dot.copy()
                    ),
                    du_phong,
                )
            giao, doi = kiem_tra(ket_qua_dot, ton, co_mat, tham_so_dot)
            if da_giao.intersection(giao):
                raise ValueError("Giao lại đơn đã hoàn tất")
            da_giao.update(giao)
            ton = {ma_don: ton[ma_don] for ma_don in doi}
            for ban_ghi in ton.values():
                ban_ghi["so_lan_bi_doi"] += 1
            if ket_qua_dot["trang_thai"] == "PHUONG_AN_DU_PHONG":
                su_kien.append(
                    {"trang_thai": ket_qua_dot["trang_thai"], "ly_do": "QUA_THOI_GIAN"}
                )
            if doi:
                su_kien.append(
                    {
                        "trang_thai": THIEU_NANG_LUC,
                        "ly_do": "BAO_QUAN_LY_TRAM",
                        "so_don_doi": len(doi),
                    }
                )
            logs.extend(dict(su_kien_log, **ngu_canh) for su_kien_log in su_kien)
            ket_qua.append(
                dict(
                    ket_qua_dot,
                    **ngu_canh,
                    gio=gio,
                    gio_bat_dau=(ngay + pd.Timedelta(seconds=moc_goc)).strftime(
                        "%H:%M:%S"
                    ),
                    gio_xuat_phat=bat_dau_dot.strftime("%H:%M:%S"),
                    gio_ve_muon_nhat=ket_thuc_dot.strftime("%H:%M:%S"),
                    t_cho_phut=(di - moc_goc) / 60,
                    H_w=tham_so_dot["H_w"],
                    so_moi=len(don_moi),
                    ton_dau=ton_dau,
                    so_giao=len(giao),
                    so_loai=len(don_cach_ly),
                    ton_cuoi=len(doi),
                    so_lan_bi_doi={
                        muc: ban_ghi["so_lan_bi_doi"] for muc, ban_ghi in ton.items()
                    },
                    shipper_nghi=nghi_dot,
                    so_shipper=len(co_mat),
                )
            )
    cho = set(nguon.loc[nguon.accept_time > moc_truoc, "order_id"])
    if sorted([*da_giao, *ton, *cach_ly, *cho]) != sorted(nguon.order_id):
        raise ValueError("Không bảo toàn đơn cuối kỳ")
    return {
        "cau_hinh": {
            "tram": tham_so["tram"],
            "gio": lich_gio,
            "phuong_an": phuong_an,
            "tam_tp": tham_so["tam_tp"],
            "Q": tham_so["Q"],
            "v": tham_so["v"],
            "t_dv": tham_so["t_dv"],
            "seed": seed,
            "nghi": nghi,
            "loai": "KIEM_THU_MAU_MOT_KHU",
        },
        "dot": ket_qua,
        "ngoai_le": logs,
        "ton": list(ton),
        "cho_dot_dau": sorted(cho),
        "cach_ly": sorted(cach_ly),
        "tong_hop": {
            "dau_vao": len(nguon),
            "da_giao": len(da_giao),
            "ton": len(ton),
            "cach_ly": len(cach_ly),
            "chua_den_dot": len(cho),
            "so_don_tre": sum(muc["chi_so"]["so_don_tre"] for muc in ket_qua),
            "tong_km": round(sum(muc["chi_so"]["tong_km"] for muc in ket_qua), 3),
        },
    }


# [AI] Prompt: "Trả đúng các khóa KetQuaDot cho W1 theo ngày, đợt và khu."
def lay_ket_qua(bao_cao, ngay, dot, khu=1) -> KetQuaDot:
    """W1 tra cứu sau khi chạy, ví dụ lay_ket_qua(bao_cao, '07-02', 1, 1)."""
    for muc in bao_cao["dot"]:
        if (muc["ngay"], muc["dot"], muc["khu"]) == (ngay, dot, khu):
            return {ten: muc[ten] for ten in KetQuaDot.__annotations__}
    raise KeyError((ngay, dot, khu))


# [AI] Prompt: "Ghi báo cáo JSON cùng nhật ký đợt và sự kiện JSONL theo cấu trúc repo."
def luu(bao_cao, thu_muc):
    """Ghi báo cáo JSON và hai nhật ký JSONL theo từng lần chạy."""
    thu_muc = Path(thu_muc)
    thu_muc.mkdir(parents=True, exist_ok=True)
    for ten in ("dot", "ngoai_le"):
        with (thu_muc / f"{ten}.jsonl").open("w", encoding="utf8") as f:
            for ban_ghi in bao_cao[ten]:
                f.write(json.dumps(ban_ghi, allow_nan=False, ensure_ascii=False) + "\n")
    (thu_muc / "bao_cao.json").write_text(
        json.dumps(bao_cao, ensure_ascii=False, allow_nan=False, indent=2),
        encoding="utf8",
    )


# [AI] Prompt: "Dùng chung tham số TN và tùy chọn tiet_kiem cho cả hai lệnh chạy."
def main():
    """Chạy mẫu theo lịch TN, hoặc chọn rõ chế độ kiểm thử tạm."""
    parser = argparse.ArgumentParser(description="W2 một trạm, một khu")
    parser.add_argument(
        "--phuong-an",
        default="de_xuat",
        choices=[
            "thuc_te",
            "xoay_vong",
            "khong_do_gap",
            "khong_p_o",
            "de_xuat",
            "muc_tran",
            "tiet_kiem",
        ],
    )
    parser.add_argument(
        "--kich-ban", choices=["KB1", "KB2", "KB3", "KB4", "KB5", "KB6"]
    )
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--nghi", type=float, choices=[0, 0.1, 0.2])
    parser.add_argument("--tram", default="42")
    parser.add_argument("--tep", type=Path, default=MAU)
    parser.add_argument("--tam-tp", type=float, nargs=2, default=MAC_DINH.tam_tp)
    nhom = parser.add_mutually_exclusive_group()
    nhom.add_argument("--tham-so", type=Path)
    nhom.add_argument("--mau-tam", action="store_true")
    parser.add_argument("--gio", type=int, nargs="+")
    parser.add_argument("--v", type=float)
    parser.add_argument("--t-dv", type=float)
    parser.add_argument("--q", type=int)
    args = parser.parse_args()
    kb = args.kich_ban or ("KB3" if args.nghi else "KB1")
    if kb not in ("KB1", "KB3") or args.phuong_an not in ("de_xuat", "tiet_kiem"):
        parser.error(
            "Bản W2 một khu chỉ hỗ trợ KB1, KB3 với de_xuat (chia tạm) hoặc tiet_kiem"
        )
    if kb == "KB1" and args.nghi:
        parser.error("Dùng KB3 khi có shipper nghỉ")
    nghi = args.nghi if args.nghi is not None else (0.1 if kb == "KB3" else 0.0)
    if kb == "KB3" and not nghi:
        parser.error("KB3 yêu cầu --nghi 0.1 hoặc 0.2")
    try:
        if args.mau_tam:
            cau_hinh = CauHinh(
                args.tram,
                tuple(args.gio or MAC_DINH.gio),
                tuple(args.tam_tp),
                MAC_DINH.v if args.v is None else args.v,
                MAC_DINH.t_dv if args.t_dv is None else args.t_dv,
                MAC_DINH.Q if args.q is None else args.q,
            )
            bo_sung = {}
        else:
            if any(x is not None for x in (args.gio, args.v, args.t_dv, args.q)):
                parser.error("Chỉ dùng --gio, --v, --t-dv, --q cùng --mau-tam")
            bo_sung = doc_lich(
                args.tham_so or GOC / "data/processed/tham_so.json", args.tram
            )
            cau_hinh = CauHinh(
                tram=args.tram,
                tam_tp=tuple(args.tam_tp),
                v=bo_sung["v"],
                t_dv=bo_sung["t_dv"],
                Q=bo_sung["Q"],
            )
        du_lieu = doc_mau(args.tep, tram=args.tram)
        tham_so = tham_so_mau(du_lieu, cau_hinh)
        tham_so.update(bo_sung)
        bao_cao = chay_lai(
            du_lieu, tham_so, seed=args.seed, nghi=nghi, phuong_an=args.phuong_an
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    nguon = "tam" if args.mau_tam else "json"
    bao_cao["cau_hinh"].update(kich_ban=kb, nguon=nguon)
    thu_muc = (
        GOC
        / "outputs/logs"
        / f"w2_{nguon}_{args.tram}_{args.phuong_an}_{kb}_{round(nghi * 100)}pct_seed{args.seed}"
    )
    luu(bao_cao, thu_muc)
    print(f"W2 | {nguon} | tram {args.tram} | {args.phuong_an} | {kb} | nghi {nghi}")
    for muc in bao_cao["dot"]:
        print(
            muc["ngay"],
            "dot",
            muc["dot"],
            muc["gio_xuat_phat"],
            "moi",
            muc["so_moi"],
            "ton dau",
            muc["ton_dau"],
            "giao",
            muc["so_giao"],
            "ton cuoi",
            muc["ton_cuoi"],
            "loai",
            muc["so_loai"],
        )
    print(bao_cao["tong_hop"])
    print(thu_muc)


if __name__ == "__main__":
    main()
