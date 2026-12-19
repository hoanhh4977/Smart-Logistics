# [AI] Code do AI sinh (ChatGPT, 18/12/2026, người yêu cầu: W2 – Nguyễn Quang Trung Kiên).# [AI] Prompt: "Giờ xuất phát mỗi đợt = bat_dau + t_cho_phut của đợt đó. Không dùng t_cb_phut nữa.
#              Thêm lựa chọn --phuong-an tiet_kiem (Clarke–Wright)."
"""Clarke–Wright song song cho một khu trong một đợt."""

from itertools import combinations
from statistics import mean, pstdev

from .interfaces import KetQuaDot
from .ngoai_le import OK, THIEU_NANG_LUC, chon_theo_suc_chua, khoang_cach_km


# [AI] Prompt: "Ghép hai đầu tuyến theo mức tiết kiệm giảm dần, giới hạn Q và thời gian về trạm."
def ghep_tuyen(diem, hub, Q, v, t_dv, H_w):
    """Trả các tuyến theo chỉ số đơn. Đơn không thể đi riêng sẽ được dời."""
    ban_kinh = [khoang_cach_km(hub, toa_do) for toa_do in diem]
    tuyen = {i: [i] for i, km in enumerate(ban_kinh) if 2 * km / v + t_dv <= H_w}
    chu = {i: i for i in tuyen}
    do_dai = {i: 2 * ban_kinh[i] for i in tuyen}
    cap = []
    for i, j in combinations(tuyen, 2):
        loi = ban_kinh[i] + ban_kinh[j] - khoang_cach_km(diem[i], diem[j])
        if loi > 0:
            cap.append((-loi, i, j))
    for am_loi, i, j in sorted(cap):
        trai, phai = chu[i], chu[j]
        if trai == phai:
            continue
        dau, cuoi = tuyen[trai], tuyen[phai]
        if i not in (dau[0], dau[-1]) or j not in (cuoi[0], cuoi[-1]):
            continue
        so_don = len(dau) + len(cuoi)
        km = do_dai[trai] + do_dai[phai] + am_loi
        if so_don > Q or km / v + so_don * t_dv > H_w:
            continue
        if dau[-1] != i:
            dau.reverse()
        if cuoi[0] != j:
            cuoi.reverse()
        dau.extend(cuoi)
        do_dai[trai] = km
        del tuyen[phai]
        for ma in cuoi:
            chu[ma] = trai
    return sorted(tuyen.values(), key=lambda ds: min(ds))


# [AI] Prompt: "Gán tuyến cho shipper, tính giao trễ khi phục vụ xong và chuyển đơn chưa giao sang đợt sau."
def chia_tiet_kiem(khu, dot, don, shipper, tham_so) -> KetQuaDot:
    """Dùng thứ tự ưu tiên W2 khi số tuyến vượt số shipper."""
    _, chon, doi, _ = chon_theo_suc_chua(
        don, shipper, tham_so["Q"], tham_so["bat_dau_dot_sau"]
    )
    hub = (tham_so["tram_lat"], tham_so["tram_lng"])
    v, t_dv = tham_so["v"], tham_so["t_dv"]
    ho_so = list(chon.itertuples())
    diem = [(hang.lat, hang.lng) for hang in ho_so]
    tuyen = ghep_tuyen(diem, hub, tham_so["Q"], v, t_dv, tham_so["H_w"])
    giao = set()
    ke_hoach = []
    tre = 0
    for stt, ma in enumerate(shipper):
        ds = tuyen[stt] if stt < len(tuyen) else []
        km = 0.0
        truoc = hub
        for buoc, i in enumerate(ds, 1):
            km += khoang_cach_km(truoc, diem[i])
            tre += int(km / v + buoc * t_dv > ho_so[i].do_gap_gio)
            truoc = diem[i]
        km += khoang_cach_km(truoc, hub)
        gio = km / v + len(ds) * t_dv
        # Làm tròn sai số dấu phẩy động tại biên giờ về trạm.
        if abs(gio - tham_so["H_w"]) < 1e-12:
            gio = tham_so["H_w"]
        giao.update(ds)
        ke_hoach.append(
            {
                "shipper": ma,
                "don": [str(ho_so[i].order_id) for i in ds],
                "km": km,
                "gio_lam": gio,
                "so_don": len(ds),
            }
        )
    for i, hang in enumerate(ho_so):
        if i not in giao:
            doi.append(
                {
                    "order_id": str(hang.order_id),
                    "do_gap_gio": hang.do_gap_gio,
                    "ly_do": "VUOT_THOI_LUONG_HOAC_SUC_CHUA",
                }
            )
    tai = [muc["so_don"] for muc in ke_hoach]
    return {
        "tram": tham_so["tram"],
        "ngay": tham_so["ngay"],
        "dot": dot,
        "khu": khu,
        "trang_thai": THIEU_NANG_LUC if doi else OK,
        "phuong_an": ke_hoach,
        "don_doi_dot": doi,
        "chi_so": {
            "so_don_tre": tre,
            "tong_km": sum(m["km"] for m in ke_hoach),
            "do_lech_tai_CV": pstdev(tai) / mean(tai) if sum(tai) else 0.0,
        },
    }
