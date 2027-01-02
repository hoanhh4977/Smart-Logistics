# ChatGPT, 31/12/2026, người yêu cầu: W2 – Nguyễn Quang Trung Kiên.
# Code do AI sinh (ChatGPT, 18/12/2026, người yêu cầu: W2 – Nguyễn Quang Trung Kiên).
# [AI] Prompt: "Kiểm tra tọa độ, thay thế xác suất thiếu, xử lý quá tải, dự phòng và ghi nhật ký ngoại lệ."
"""Các bước xử lý ngoại lệ độc lập để W2 ghép vào replay.py."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pandas as pd

GOC = Path(__file__).resolve().parents[1]
OK = "OK"
THIEU_TOA_DO = "THIEU_TOA_DO"
NGOAI_KHU = "NGOAI_KHU"
THIEU_NANG_LUC = "THIEU_NANG_LUC"
PHUONG_AN_DU_PHONG = "PHUONG_AN_DU_PHONG"


# [AI] Prompt: "Chuẩn hóa đầu vào số và loại các giá trị thiếu hoặc vô hạn."
def _so(x):
    """Đổi sang số hữu hạn, trả None nếu thiếu hoặc sai định dạng."""
    try:
        x = float(x)
        return x if math.isfinite(x) else None
    except (TypeError, ValueError):
        return None


# [AI] Prompt: "Xác thực vĩ độ và kinh độ của một điểm."
def _toa_do(cap_toa_do):
    """Kiểm tra phạm vi vĩ độ và kinh độ."""
    if cap_toa_do is None:
        return None
    lat, lng = map(_so, cap_toa_do)
    if lat is not None and lng is not None and abs(lat) <= 90 and abs(lng) <= 180:
        return lat, lng
    return None


# [AI] Prompt: "Tính khoảng cách Haversine theo km giữa hai cặp tọa độ."
def khoang_cach_km(a, b):
    """Haversine, hai cặp theo thứ tự (lat, lng)."""
    y, x = map(math.radians, a)
    toa_do, u = map(math.radians, b)
    h = (
        math.sin((toa_do - y) / 2) ** 2
        + math.cos(y) * math.cos(toa_do) * math.sin((u - x) / 2) ** 2
    )
    return 12742 * math.asin(math.sqrt(min(1, max(0, h))))


# [AI] Prompt: "Xử lý điểm lỗi và AOI mới. Khi thiếu dự báo, ưu tiên lịch sử AOI rồi đến tỷ lệ của trạm."
def chuan_bi_don(
    don, gan, tam, tam_aoi, lich_su, *, tam_tp=None, ban_kinh=100, ty_le_tram=None
):
    """Đầu vào một trạm. gan, tam_aoi, lich_su dùng mã AOI dạng chuỗi.
    Trả bản sao đơn hợp lệ, đơn cách ly và sự kiện. Không sửa dữ liệu nguồn.
    Chỉ dùng tâm AOI và tỷ lệ lịch sử đã biết trước thời điểm dự báo.
    """
    if tam_tp is not None and _toa_do(tam_tp) is None:
        raise ValueError("Tâm thành phố không hợp lệ")
    if _so(ban_kinh) is None or float(ban_kinh) <= 0:
        raise ValueError("Bán kính phải dương")
    if don.order_id.isna().any() or don.order_id.astype(str).duplicated().any():
        raise ValueError("order_id bị thiếu hoặc trùng")

    # [AI] Prompt: "Lọc tọa độ ngoài bán kính thành phố nếu có tâm tham chiếu."
    def hop_le(cap_toa_do):
        """Loại điểm ngoài phạm vi thành phố nếu đã có tâm tham chiếu."""
        vi_tri = _toa_do(cap_toa_do)
        if vi_tri and (
            tam_tp is None or khoang_cach_km(vi_tri, tam_tp) <= float(ban_kinh)
        ):
            return vi_tri
        return None

    cac_tam = {
        ma_khu: hop_le(toa_do) for ma_khu, toa_do in tam.items() if hop_le(toa_do)
    }
    dung, loai, log = [], [], []
    for ban_ghi in don.to_dict("records"):
        ma_don = str(ban_ghi["order_id"])
        aoi = str(ban_ghi["aoi_id"])
        co = []

        # [AI] Prompt: "Ghi cờ và lý do vào nhật ký theo mã đơn và AOI."
        def ghi(ma, ly_do, co=co, ma_don=ma_don, aoi=aoi):
            """Gắn cùng lý do vào đơn và nhật ký truy vết."""
            co.append(ly_do)
            log.append(
                {"order_id": ma_don, "aoi_id": aoi, "trang_thai": ma, "ly_do": ly_do}
            )

        vi_tri = hop_le((ban_ghi.get("lat"), ban_ghi.get("lng")))
        if vi_tri is None:
            vi_tri = hop_le(tam_aoi.get(aoi))
            if vi_tri is None:
                ghi(THIEU_TOA_DO, "LOAI_KHONG_CO_TAM_AOI_HOP_LE")
                loai.append(dict(ban_ghi, ly_do=co[-1]))
                continue
            ghi(THIEU_TOA_DO, "DUNG_TAM_AOI")
        khu = gan.get(aoi)
        if khu is None or pd.isna(khu):
            if not cac_tam:
                ghi(NGOAI_KHU, "CHO_QUAN_LY_KHONG_CO_TAM_KHU")
                loai.append(dict(ban_ghi, ly_do=co[-1]))
                continue
            khu = min(
                cac_tam,
                key=lambda ma_khu: (khoang_cach_km(vi_tri, cac_tam[ma_khu]), ma_khu),
            )
            ghi(NGOAI_KHU, "GAN_KHU_GAN_NHAT")
        xac_suat = _so(ban_ghi.get("nguy_co_tre"))
        if xac_suat is None or not 0 <= xac_suat <= 1:
            xac_suat = _so(lich_su.get(aoi))
            if xac_suat is None or not 0 <= xac_suat <= 1:
                xac_suat = _so(ty_le_tram)
                if xac_suat is None or not 0 <= xac_suat <= 1:
                    ghi(OK, "THIEU_CA_LICH_SU_CHO_XAC_MINH")
                    loai.append(dict(ban_ghi, ly_do=co[-1]))
                    continue
                ghi(OK, "DUNG_TY_LE_TRAM")
            else:
                ghi(OK, "DUNG_TY_LE_LICH_SU_AOI")
        ban_ghi.update(
            lat=vi_tri[0], lng=vi_tri[1], khu=khu, nguy_co_tre=xac_suat, co_ngoai_le=co
        )
        dung.append(ban_ghi)

    cot = list(
        dict.fromkeys([*don.columns, "lat", "lng", "khu", "nguy_co_tre", "co_ngoai_le"])
    )
    return (
        pd.DataFrame(dung, columns=cot),
        pd.DataFrame(loai, columns=list(dict.fromkeys([*don.columns, "ly_do"]))),
        log,
    )


# [AI] Prompt: "Chọn đơn trong một khu theo số shipper và Q, ghi lý do dời khi quá tải."
def chon_theo_suc_chua(don, shipper, Q, bat_dau_dot_sau):
    """Một khu, một đợt, phương án đề xuất. Chưa xét thời lượng chuyến H."""
    if not isinstance(Q, int) or isinstance(Q, bool) or Q < 0:
        raise ValueError("Q phải là số nguyên không âm")
    if len(set(shipper)) != len(shipper):
        raise ValueError("Trùng shipper")
    if don.empty:
        return OK, don.copy(), [], []
    if don.khu.nunique(dropna=False) != 1 or don.khu.isna().any():
        raise ValueError("Chỉ truyền các đơn của một khu")
    if don.order_id.astype(str).duplicated().any():
        raise ValueError("Đơn trùng giữa đơn mới và đơn tồn")
    moc = pd.Timestamp(bat_dau_dot_sau)
    if pd.isna(moc):
        raise ValueError("Thiếu giờ bắt đầu đợt sau")

    # [AI] Prompt: "Xếp theo hạn, nguy cơ trên độ gấp và số lần bị dời, tránh chia cho 0."
    def thu_tu(chi_so):
        """Ưu tiên đơn sắp quá hạn, mức phạt cao và đã dời nhiều lần."""
        ban_ghi = don.iloc[chi_so]
        han = pd.Timestamp(ban_ghi.han_giao)
        gap, xac_suat = _so(ban_ghi.do_gap_gio), _so(ban_ghi.nguy_co_tre)
        if pd.isna(han) or gap is None or xac_suat is None or not 0 <= xac_suat <= 1:
            raise ValueError("Kiểm tra hạn giao, độ gấp và nguy cơ trễ")
        gap_truoc = han < moc
        if not gap_truoc and gap <= 0:
            raise ValueError("Độ gấp không phù hợp hạn giao")
        # Hai nhóm thay cho hằng phạt M, tránh chia cho 0 khi đã quá hạn.
        return (
            not gap_truoc,
            0 if gap_truoc else -xac_suat / gap,
            -int(ban_ghi.get("so_lan_bi_doi", 0)),
            gap,
            str(ban_ghi.order_id),
        )

    vi_tri = sorted(range(len(don)), key=thu_tu)
    suc_chua = len(shipper) * Q
    chon = don.iloc[vi_tri[:suc_chua]].copy()
    doi = [
        {
            "order_id": str(don.iloc[chi_so].order_id),
            "do_gap_gio": float(don.iloc[chi_so].do_gap_gio),
            "ly_do": THIEU_NANG_LUC,
        }
        for chi_so in vi_tri[suc_chua:]
    ]
    if doi:
        return (
            THIEU_NANG_LUC,
            chon,
            doi,
            [
                {
                    "trang_thai": THIEU_NANG_LUC,
                    "ly_do": "BAO_QUAN_LY_TRAM",
                    "so_don_doi": len(doi),
                    "suc_chua": suc_chua,
                }
            ],
        )
    return OK, chon, doi, []


# [AI] Prompt: "Trả phương án tham lam khi bộ giải hết giờ, để lỗi lập trình nổi lên."
def giai_co_du_phong(giai, tham_lam):
    """giai() trả KetQuaDot hoặc báo TimeoutError. tham_lam là kết quả tính sẵn."""
    try:
        return giai()
    except TimeoutError:
        return dict(tham_lam, trang_thai=PHUONG_AN_DU_PHONG)


# [AI] Prompt: "Từ chối K nhỏ hơn Z, nếu không khả thi thì nới beta từng bước 0,05 và ghi cảnh báo."
def thu_phan_vung(K, Z, thu_gan, beta=0.15, so_lan_noi=10):
    """Bộ điều hợp cho TN. thu_gan(beta) trả None nếu không khả thi.
    Trả (trạng thái, phương án, beta đã dùng, danh sách cảnh báo).
    """
    if K < 0 or Z <= 0 or so_lan_noi < 0 or not 0 <= beta <= 1:
        raise ValueError("Tham số phân vùng không hợp lệ")
    if K < Z:
        return THIEU_NANG_LUC, None, beta, ["K < Z, yêu cầu giảm Z"]
    canh_bao = []
    for chi_so in range(so_lan_noi + 1):
        ket_qua = thu_gan(beta)
        if ket_qua is not None:
            return OK, ket_qua, beta, canh_bao
        if chi_so == so_lan_noi or beta >= 1:
            break
        beta = min(1.0, round(beta + 0.05, 10))
        canh_bao.append(f"Nới beta lên {beta:.2f}")
    return THIEU_NANG_LUC, None, beta, canh_bao + ["Chưa tìm được phương án khả thi"]


# [AI] Prompt: "Neo tệp mặc định vào thư mục gốc repo và vẫn cho phép chỉ định tệp khác."
def ghi_nhat_ky(su_kien, *, tram, ngay, dot, tep=None):
    """Thêm một dòng JSON cho mỗi sự kiện, không ghi đè đợt trước."""
    path = GOC / "outputs/logs/ngoai_le.jsonl" if tep is None else Path(tep)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        for su_kien_log in su_kien:
            dong = dict(su_kien_log, tram=str(tram), ngay=str(ngay), dot=int(dot))
            f.write(json.dumps(dong, ensure_ascii=False, allow_nan=False) + "\n")


# [AI] Prompt: "Kiểm tra tọa độ người nhận ở TB theo hub, trả số điểm lỗi theo tập."
def kiem_tra_mau():
    from .lich_dot import doc_du_lieu

    for tap in ("val",):
        df, cfg = doc_du_lieu(tap=tap)
        _, loai, log = chuan_bi_don(
            df,
            cfg["gan"],
            cfg["tam"],
            cfg["tam_aoi"],
            cfg["lich_su"],
            tam_tp=cfg["hub"],
            ty_le_tram=cfg["ty_le_tram"],
        )
        print(
            tap,
            len(df),
            "đơn, lỗi tọa độ",
            sum(m["trang_thai"] == THIEU_TOA_DO for m in log),
            "cách ly",
            len(loai),
        )


if __name__ == "__main__":
    kiem_tra_mau()
