# [AI] Code do AI sinh (Claude Code, mô hình Claude Opus 5.5, 17/12/2026, người yêu cầu: TN).
# [AI] Prompt: "Viết bản nháp giao diện 4 hàm cốt lõi phan_vung, du_bao, chia_don, tinh_gio_giao theo mục 5 của đặc
#              tả: khai báo kiểu kết quả bằng TypedDict, mỗi hàm chỉ có docstring mô tả đầu vào, đầu ra và raise
#              NotImplementedError. Kết quả luôn có khóa trang_thai thuộc OK, THIEU_TOA_DO, NGOAI_KHU,
#              THIEU_NANG_LUC, PHUONG_AN_DU_PHONG."
# [AI] Cập nhật 01/01/2027 (Claude Code, mô hình Claude Opus 5.5, người yêu cầu: TN).
# [AI] Prompt: "Cài đặt thật 4 hàm trong interfaces.py, giữ nguyên tên, tham số và khóa trả về: phan_vung gọi
#              src/zoning.py; du_bao đọc bảng p_o do notebook 08 lưu; chia_don gọi src/dispatch.chia_mot_dot, đổi
#              thời gian sang phút, xử lý ngoại lệ thiếu toạ độ, thiếu p_o, quá thời gian giải; tinh_gio_giao là bộ
#              đánh giá (t_dv tính một lần mỗi điểm dừng)."
# [AI] Cập nhật 02/01/2027 (Claude Code, mô hình Claude Opus 5.6, người yêu cầu: TN).
# [AI] Prompt: "Đổi phương pháp chính thành gộp điểm dừng + ưu tiên đơn gấp + Clarke–Wright." Ở file này chỉ sửa
#              docstring của chia_don: tên các phương án, và lam chỉ còn dùng cho 'gmm', 'kmeans'.
# [AI] Cập nhật 02/01/2027, sau khi kiểm thử (Claude Code, mô hình Claude Opus 5.6, người yêu cầu: TN).
# [AI] Prompt: "Báo thiếu năng lực khi thiếu shipper." Ở file này: chia_don ghi cảnh báo khi OR-Tools lỗi, vì trạng thái chỉ
#              có một giá trị và THIEU_NANG_LUC được ưu tiên; docstring nói rõ thứ tự ưu tiên của các trạng thái.
"""Giao diện 4 hàm cốt lõi (TN và W2 chốt ngày 17/12; tên, tham số, khóa trả về không đổi).

Định dạng đầu ra bám mục 5 của Thông tin đề tài/De_tai_Smart_Logistics.md.
phan_vung và chia_don trả về dict có khóa "trang_thai" thuộc:
    OK, THIEU_TOA_DO, NGOAI_KHU, THIEU_NANG_LUC, PHUONG_AN_DU_PHONG
"""
from __future__ import annotations

from pathlib import Path
from typing import TypedDict

import numpy as np
import pandas as pd

GOC = Path(__file__).resolve().parents[1]


class KetQuaPhanVung(TypedDict):
    trang_thai: str
    tram: str
    gan: dict[str, int]                 # aoi_id -> khu
    tam: dict[int, tuple[float, float]]  # khu -> (lat, lng)
    ty_le_shipper: dict[int, float]      # khu -> tỷ lệ shipper (tổng = 1)
    chi_so: dict[str, float]             # do_lech_tai_CV, khoang_cach_tb_toi_tam_km
    canh_bao: list[str]


class KetQuaDot(TypedDict):
    trang_thai: str
    tram: str
    ngay: str
    dot: int
    khu: int
    phuong_an: list[dict]   # {shipper, don: [order_id theo thứ tự giao], km, gio_lam, so_don}
    don_doi_dot: list[dict]  # {order_id, do_gap_gio, ly_do}
    chi_so: dict[str, float]  # so_don_tre, tong_km, do_lech_tai_CV
    canh_bao: list[str]


def phan_vung(aoi: pd.DataFrame, Z: int, K: int, beta: float = 0.15) -> KetQuaPhanVung:
    """Bài toán A (TN). aoi: cột aoi_id, lat, lng, nhu_cau_ngay (một trạm). Cài đặt trong src/zoning.py."""
    from .zoning import phan_vung as _phan_vung
    return _phan_vung(aoi, Z, K, beta)


def du_bao(don: pd.DataFrame) -> pd.Series:
    """Dự báo (TN). don: đơn tại thời điểm accept_time. Trả p_o (0..1) theo order_id; NaN nếu không tính được.

    Đọc bảng p_o mà notebook 08 đã tính cho mọi đơn của dữ liệu (data/processed/nguy_co_tre.parquet).
    Đơn không có trong bảng trả NaN; chia_don khi đó dùng hằng số p_mac_dinh = 0,2 (tỷ lệ trễ chung của train, mục 6.6)."""
    from .forecast import doc_nguy_co
    try:
        p = doc_nguy_co(str(GOC / "data/processed/nguy_co_tre.parquet"))
    except FileNotFoundError:
        return pd.Series(np.nan, index=don["order_id"].values, name="p_o")
    return pd.Series(don["order_id"].map(p).values, index=don["order_id"].values, name="p_o")


def chia_don(khu: int, dot: int, don: pd.DataFrame, shipper: list[str], tham_so: dict) -> KetQuaDot:
    """Bài toán B (TN). don: order_id, lat, lng, han_giao, do_gap_gio, nguy_co_tre, so_lan_bi_doi.
    tham_so: Q, H_w, v, t_dv, tram_lat, tram_lng, bat_dau_dot_sau, phuong_an.
    phuong_an: 'de_xuat' (Clarke–Wright có xét độ gấp, mặc định), 'khong_do_gap' (Clarke–Wright nguyên bản), 'gmm',
    'kmeans', 'xoay_vong'. Tên khác thì báo lỗi ValueError.

    Khóa tuỳ chọn của tham_so: bat_dau_dot (Timestamp t_w; mặc định = bat_dau_dot_sau − H_w), t_cho_phut (0),
    p_mac_dinh (p dùng khi thiếu nguy_co_tre, mặc định 0,2), gioi_han_giay (giới hạn thời gian TSP), tram ('TB'),
    lam (0,1; chỉ 'gmm' và 'kmeans' dùng). H_w tính bằng giờ. Cột tuỳ chọn của don: t_nhan, aoi_lat, aoi_lng (dùng khi
    thiếu toạ độ).

    trang_thai chỉ có một giá trị, xét theo thứ tự: THIEU_TOA_DO (có đơn thiếu toạ độ), THIEU_NANG_LUC (có đơn phải dời vì
    quá sức chứa, không đủ shipper hoặc vượt H_w), PHUONG_AN_DU_PHONG (OR-Tools lỗi hoặc hết giờ), OK. Đơn phải dời luôn nằm
    trong don_doi_dot; việc dùng dự phòng luôn có trong canh_bao."""
    from .dispatch import ThamSoB, chia_mot_dot
    tram = tham_so.get("tram", "TB")
    t_sau = pd.Timestamp(tham_so["bat_dau_dot_sau"])
    t_w = pd.Timestamp(tham_so.get("bat_dau_dot", t_sau - pd.Timedelta(hours=tham_so["H_w"])))
    goc = t_w.normalize()
    phut = lambda t: (pd.to_datetime(t) - goc).dt.total_seconds() / 60 if isinstance(t, pd.Series) \
        else (pd.Timestamp(t) - goc).total_seconds() / 60
    canh_bao, trang_thai = [], "OK"
    d = don.copy()
    thieu = d["lat"].isna() | d["lng"].isna()
    if thieu.any():
        trang_thai = "THIEU_TOA_DO"
        if {"aoi_lat", "aoi_lng"} <= set(d.columns):
            d.loc[thieu, "lat"] = d.loc[thieu, "aoi_lat"]
            d.loc[thieu, "lng"] = d.loc[thieu, "aoi_lng"]
        loai = d["lat"].isna() | d["lng"].isna()
        if loai.any():
            canh_bao.append(f"loại {int(loai.sum())} đơn thiếu toạ độ và thiếu tâm AOI")
        d = d[~loai]
    p_mac_dinh = tham_so.get("p_mac_dinh", 0.2)
    if d["nguy_co_tre"].isna().any():
        canh_bao.append(f"{int(d['nguy_co_tre'].isna().sum())} đơn thiếu p_o, dùng tỷ lệ trễ lịch sử {p_mac_dinh}")
    d = pd.DataFrame({"order_id": d["order_id"].values, "lat": d["lat"].values, "lng": d["lng"].values,
                      "h": phut(d["han_giao"]).values,
                      "t_nhan": phut(d["t_nhan"]).values if "t_nhan" in d else np.full(len(d), phut(t_w)),
                      "so_lan_bi_doi": d["so_lan_bi_doi"].fillna(0).astype(int).values,
                      "p_o": d["nguy_co_tre"].fillna(p_mac_dinh).values})
    ts = ThamSoB(Q=int(tham_so["Q"]), H=float(tham_so["H_w"]) * 60, v=float(tham_so["v"]), t_dv=float(tham_so["t_dv"]),
                 hub=(float(tham_so["tram_lat"]), float(tham_so["tram_lng"])), lam=float(tham_so.get("lam", 0.1)),
                 tsp_gioi_han_s=float(tham_so.get("gioi_han_giay", 1.0)))
    t0 = phut(t_w)
    kq = chia_mot_dot(d, list(shipper), t0, phut(t_sau), t0 + float(tham_so.get("t_cho_phut", 0)), ts,
                      tham_so.get("phuong_an", "de_xuat"))
    if kq["trang_thai"] != "OK" and trang_thai == "OK":
        trang_thai = kq["trang_thai"]
    if kq["du_phong"]:
        canh_bao.append("OR-Tools lỗi hoặc hết giờ, dùng 2-opt dự phòng")
    dd = kq["dd"]
    phuong_an, so_tre, tai = [], 0, []
    h = d.set_index("order_id")["h"]
    for c in kq["chuyen"]:
        ds = [o for i in c.diem for o in dd["don"].values[i - 1]]
        gio = [g for i, g in zip(c.diem, c.gio) for _ in dd["don"].values[i - 1]]
        so_tre += int(sum(g > h[o] for o, g in zip(ds, gio)))
        phuong_an.append({"shipper": c.shipper, "don": [str(o) for o in ds], "km": round(float(c.km), 2),
                          "gio_lam": round((c.ve_tram - t0) / 60, 2), "so_don": len(ds)})
        tai.append(len(c.diem))
    s_gio = ((h - t0) / 60).to_dict()
    don_doi = [{"order_id": str(o), "do_gap_gio": round(float(s_gio[o]), 2),
                "ly_do": f"Vượt năng lực hoặc thời lượng đợt, còn {s_gio[o]:.1f} giờ đến hạn".replace(".", ",")}
               for o in kq["doi"]]
    cv = float(np.std(tai) / np.mean(tai)) if len(tai) > 1 else 0.0
    return {"trang_thai": trang_thai, "tram": tram, "ngay": t_w.strftime("%m-%d"), "dot": int(dot), "khu": int(khu),
            "phuong_an": phuong_an, "don_doi_dot": don_doi,
            "chi_so": {"so_don_tre": so_tre, "tong_km": round(float(sum(p["km"] for p in phuong_an)), 2),
                       "do_lech_tai_CV": round(cv, 3)},
            "canh_bao": canh_bao}


def tinh_gio_giao(lo_trinh: list[str], bat_dau: pd.Timestamp, toa_do: pd.DataFrame, tham_so: dict) -> pd.Series:
    """Bộ đánh giá (TN). Đi theo lộ trình từ trạm lúc bat_dau, trả giờ giao từng order_id (dùng v, t_dv, rho).

    toa_do: index order_id, cột lat, lng. tham_so: v (km/h), t_dv (phút), tram_lat, tram_lng, rho (mặc định 1).
    bat_dau đã gồm t_cho. Các đơn liền nhau cùng điểm dừng (toạ độ làm tròn 4 chữ số) chỉ tính t_dv một lần."""
    from .dispatch import km_chim_bay
    v, t_dv, rho = float(tham_so["v"]), float(tham_so["t_dv"]), float(tham_so.get("rho", 1.0))
    lat0, lng0 = float(tham_so["tram_lat"]), float(tham_so["tram_lng"])
    t, ra, truoc_k = 0.0, {}, None
    for o in lo_trinh:
        lat, lng = float(toa_do.loc[o, "lat"]), float(toa_do.loc[o, "lng"])
        k = (round(lat, 4), round(lng, 4))
        if k != truoc_k:
            t += float(km_chim_bay(lat0, lng0, lat, lng)) * rho * 60 / v + t_dv
            lat0, lng0, truoc_k = lat, lng, k
        ra[o] = pd.Timestamp(bat_dau) + pd.Timedelta(minutes=t)
    return pd.Series(ra, name="gio_giao")
