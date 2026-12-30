# [AI] Code do AI sinh (Claude Code, mô hình Claude Opus 5.5, 17/12/2026, người yêu cầu: TN).
# [AI] Prompt: "Viết bản nháp giao diện 4 hàm cốt lõi phan_vung, du_bao, chia_don, tinh_gio_giao theo mục 5 của đặc
#              tả: khai báo kiểu kết quả bằng TypedDict, mỗi hàm chỉ có docstring mô tả đầu vào, đầu ra và raise
#              NotImplementedError. Kết quả luôn có khóa trang_thai thuộc OK, THIEU_TOA_DO, NGOAI_KHU,
#              THIEU_NANG_LUC, PHUONG_AN_DU_PHONG."
"""BẢN NHÁP giao diện 4 hàm cốt lõi. TN và W2 chốt trong ngày 17/12, sau đó không đổi tên, tham số, khóa trả về.

Định dạng đầu ra bám mục 5 của Thông tin đề tài/De_tai_Smart_Logistics.md.
Mọi hàm trả về dict có khóa "trang_thai" thuộc:
    OK, THIEU_TOA_DO, NGOAI_KHU, THIEU_NANG_LUC, PHUONG_AN_DU_PHONG
"""
from __future__ import annotations

from typing import TypedDict

import pandas as pd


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


def phan_vung(aoi: pd.DataFrame, Z: int, K: int, beta: float = 0.15) -> KetQuaPhanVung:
    """Bài toán A (TN). aoi: cột aoi_id, lat, lng, nhu_cau_ngay (một trạm)."""
    raise NotImplementedError


def du_bao(don: pd.DataFrame) -> pd.Series:
    """Dự báo (TN). don: đơn tại thời điểm accept_time. Trả p_o (0..1) theo order_id; NaN nếu không tính được."""
    raise NotImplementedError


def chia_don(khu: int, dot: int, don: pd.DataFrame, shipper: list[str], tham_so: dict) -> KetQuaDot:
    """Bài toán B (TN). don: order_id, lat, lng, han_giao, do_gap_gio, nguy_co_tre, so_lan_bi_doi.
    tham_so: Q, H_w, v, t_dv, tram_lat, tram_lng, bat_dau_dot_sau, phuong_an ('de_xuat', 'xoay_vong', ...)."""
    raise NotImplementedError


def tinh_gio_giao(lo_trinh: list[str], bat_dau: pd.Timestamp, toa_do: pd.DataFrame, tham_so: dict) -> pd.Series:
    """Bộ đánh giá (TN). Đi theo lộ trình từ trạm lúc bat_dau, trả giờ giao từng order_id (dùng v, t_dv, rho)."""
    raise NotImplementedError
