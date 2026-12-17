# [AI] ChatGPT, 18/12/2026, người yêu cầu: W2 (Nguyễn Quang Trung Kiên).
# [AI] Prompt: "làm xong hết tất cả thì mình bắt đầu làm xử lý ngoại lệ cho kịp deadline hôm nay nhé"
# Cùng một yêu cầu cho toàn bộ mô-đun. Căn cứ mục 6.6–6.7 và data/README.md.
"""Các bước xử lý ngoại lệ độc lập để W2 ghép vào replay.py."""
from __future__ import annotations

import json
import math
from pathlib import Path

import pandas as pd

OK = "OK"
THIEU_TOA_DO = "THIEU_TOA_DO"
NGOAI_KHU = "NGOAI_KHU"
THIEU_NANG_LUC = "THIEU_NANG_LUC"
PHUONG_AN_DU_PHONG = "PHUONG_AN_DU_PHONG"


def _so(x):
    try:
        x = float(x)
        return x if math.isfinite(x) else None
    except (TypeError, ValueError):
        return None


def _toa_do(cap):
    if cap is None:
        return None
    lat, lng = map(_so, cap)
    if lat is not None and lng is not None and abs(lat) <= 90 and abs(lng) <= 180:
        return lat, lng
    return None


def khoang_cach_km(a, b):
    """Haversine, hai cặp theo thứ tự (lat, lng)."""
    y, x = map(math.radians, a)
    v, u = map(math.radians, b)
    h = math.sin((v-y)/2)**2 + math.cos(y)*math.cos(v)*math.sin((u-x)/2)**2
    return 12742 * math.asin(math.sqrt(min(1, max(0, h))))


def chuan_bi_don(don, gan, tam, tam_aoi, lich_su, *, tam_tp=None, ban_kinh=100):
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

    def hop_le(cap):
        xy = _toa_do(cap)
        if xy and (tam_tp is None or khoang_cach_km(xy, tam_tp) <= float(ban_kinh)):
            return xy
        return None

    cac_tam = {k: hop_le(v) for k, v in tam.items() if hop_le(v)}
    dung, loai, log = [], [], []
    for d in don.to_dict("records"):
        oid = str(d["order_id"])
        aoi = str(d["aoi_id"])
        co = []

        def ghi(ma, ly_do):
            co.append(ly_do)
            log.append(dict(order_id=oid, aoi_id=aoi, trang_thai=ma, ly_do=ly_do))

        xy = hop_le((d.get("lat"), d.get("lng")))
        if xy is None:
            xy = hop_le(tam_aoi.get(aoi))
            if xy is None:
                ghi(THIEU_TOA_DO, "LOAI_KHONG_CO_TAM_AOI_HOP_LE")
                loai.append(dict(d, ly_do=co[-1]))
                continue
            ghi(THIEU_TOA_DO, "DUNG_TAM_AOI")
        khu = gan.get(aoi)
        if khu is None or pd.isna(khu):
            if not cac_tam:
                ghi(NGOAI_KHU, "CHO_QUAN_LY_KHONG_CO_TAM_KHU")
                loai.append(dict(d, ly_do=co[-1]))
                continue
            khu = min(cac_tam, key=lambda k: (khoang_cach_km(xy, cac_tam[k]), k))
            ghi(NGOAI_KHU, "GAN_KHU_GAN_NHAT")
        p = _so(d.get("nguy_co_tre"))
        if p is None or not 0 <= p <= 1:
            p = _so(lich_su.get(aoi))
            if p is None or not 0 <= p <= 1:
                # Chưa có quy tắc nhóm cho trường hợp mất cả hai nguồn.
                ghi(OK, "THIEU_CA_LICH_SU_CHO_XAC_MINH")
                loai.append(dict(d, ly_do=co[-1]))
                continue
            ghi(OK, "DUNG_TY_LE_LICH_SU_AOI")
        d.update(lat=xy[0], lng=xy[1], khu=khu, nguy_co_tre=p, co_ngoai_le=co)
        dung.append(d)

    cot = list(dict.fromkeys([*don.columns, "lat", "lng", "khu", "nguy_co_tre", "co_ngoai_le"]))
    return pd.DataFrame(dung, columns=cot), pd.DataFrame(
        loai, columns=list(dict.fromkeys([*don.columns, "ly_do"]))), log


def chon_theo_suc_chua(don, shipper, Q, bat_dau_dot_sau):
    """Một khu, một đợt, phương án đề xuất. Chưa xét thời lượng tuyến H_w."""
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
    def thu_tu(i):
        d = don.iloc[i]
        han = pd.Timestamp(d.han_giao)
        gap, p = _so(d.do_gap_gio), _so(d.nguy_co_tre)
        if pd.isna(han) or gap is None or p is None or not 0 <= p <= 1:
            raise ValueError("Kiểm tra hạn giao, độ gấp và nguy cơ trễ")
        gap_truoc = han < moc
        if not gap_truoc and gap <= 0:
            raise ValueError("Độ gấp không phù hợp hạn giao")
        # Hai nhóm thay cho hằng phạt M, tránh chia cho 0 khi đã quá hạn.
        return (not gap_truoc, 0 if gap_truoc else -p/gap,
                -int(d.get("so_lan_bi_doi", 0)), gap, str(d.order_id))

    vi_tri = sorted(range(len(don)), key=thu_tu)
    suc_chua = len(shipper) * Q
    chon = don.iloc[vi_tri[:suc_chua]].copy()
    doi = [dict(order_id=str(don.iloc[i].order_id),
                do_gap_gio=float(don.iloc[i].do_gap_gio), ly_do=THIEU_NANG_LUC)
           for i in vi_tri[suc_chua:]]
    if doi:
        return THIEU_NANG_LUC, chon, doi, [
            dict(trang_thai=THIEU_NANG_LUC, ly_do="BAO_QUAN_LY_TRAM",
                 so_don_doi=len(doi), suc_chua=suc_chua)]
    return OK, chon, doi, []


def giai_co_du_phong(giai, tham_lam):
    """giai() trả KetQuaDot hoặc báo TimeoutError. tham_lam là kết quả tính sẵn."""
    try:
        return giai()
    except TimeoutError:
        return dict(tham_lam, trang_thai=PHUONG_AN_DU_PHONG)


def thu_phan_vung(K, Z, thu_gan, beta=0.15, so_lan_noi=10):
    """Bộ điều hợp cho TN. thu_gan(beta) trả None nếu không khả thi.
    Trả (trạng thái, phương án, beta đã dùng, danh sách cảnh báo).
    """
    if K < 0 or Z <= 0 or so_lan_noi < 0 or not 0 <= beta <= 1:
        raise ValueError("Tham số phân vùng không hợp lệ")
    if K < Z:
        return THIEU_NANG_LUC, None, beta, ["K < Z, yêu cầu giảm Z"]
    canh_bao = []
    for i in range(so_lan_noi + 1):
        kq = thu_gan(beta)
        if kq is not None:
            return OK, kq, beta, canh_bao
        if i == so_lan_noi or beta >= 1:
            break
        beta = min(1.0, round(beta + 0.05, 10))
        canh_bao.append(f"Nới beta lên {beta:.2f}")
    return THIEU_NANG_LUC, None, beta, canh_bao + ["Chưa tìm được phương án khả thi"]


def ghi_nhat_ky(su_kien, *, tram, ngay, dot, tep="outputs/logs/ngoai_le.jsonl"):
    """Thêm một dòng JSON cho mỗi sự kiện, không ghi đè đợt trước."""
    path = Path(tep)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        for e in su_kien:
            dong = dict(e, tram=str(tram), ngay=str(ngay), dot=int(dot))
            f.write(json.dumps(dong, ensure_ascii=False, allow_nan=False) + "\n")


def kiem_tra_mau():
    """Chạy riêng ca lỗi GPS trên mẫu thật, chưa có tâm AOI để thay thế."""
    goc = Path(__file__).resolve().parents[1]
    df = pd.read_csv(goc / "data/sample/delivery_sh_toa_do_loi.csv", dtype=str)
    tep = goc / "outputs/logs/kiem_tra_toa_do.jsonl"
    dem = 0
    for (tram, ngay), nhom in df.groupby(["region_id", df.accept_time.str[:5]]):
        _, _, log = chuan_bi_don(nhom, {}, {}, {}, {}, tam_tp=(31.2304, 121.4737))
        loi = [e for e in log if e["trang_thai"] == THIEU_TOA_DO]
        # Đợt 0 dành riêng cho kiểm tra đầu vào, chưa mô phỏng điều phối.
        ghi_nhat_ky(loi, tram=tram, ngay=ngay, dot=0, tep=tep)
        dem += len(loi)
    print(f"THIEU_TOA_DO: {dem}/{len(df)}")
    print(tep)


if __name__ == "__main__":
    kiem_tra_mau()
