# ChatGPT, 02/01/2027, người yêu cầu: W2 – Nguyễn Quang Trung Kiên.
# [AI] Prompt (diễn giải): "Gộp điểm dừng, ghép tuyến Clarke–Wright và kiểm tra sức chứa cùng thời lượng cả lượt về."
"""Clarke–Wright song song cho một khu trong một đợt."""

import random
from datetime import timedelta
from itertools import combinations, pairwise
from statistics import mean, pstdev

from .interfaces import KetQuaDot
from .ngoai_le import OK, THIEU_NANG_LUC, khoang_cach_km


# [AI] Prompt: "Ghép hai đầu tuyến theo mức tiết kiệm giảm dần, giới hạn Q và thời gian về trạm."
def ghep_tuyen(diem, hub, Q, v, t_dv, H, tai, khoang_cach_km=khoang_cach_km):
    """Trả các tuyến theo chỉ số điểm. Đơn không thể đi riêng sẽ được dời."""
    ban_kinh = [khoang_cach_km(hub, toa_do) for toa_do in diem]
    # [AI] Prompt: "Tách hàm khoảng cách để đổi sang OSM, tính riêng chiều về."
    ve = [khoang_cach_km(x, hub) for x in diem]
    tuyen = {
        i: [i]
        for i, km in enumerate(ban_kinh)
        if (km + ve[i]) / v + t_dv <= H and tai[i] <= Q
    }
    chu = {i: i for i in tuyen}
    do_dai = {i: ban_kinh[i] + ve[i] for i in tuyen}
    cap = []
    for i, j in combinations(tuyen, 2):
        loi = ve[i] + ban_kinh[j] - khoang_cach_km(diem[i], diem[j])
        if loi > 0:
            cap.append((-loi, i, j))
    for _, i, j in sorted(cap):
        trai, phai = chu[i], chu[j]
        if trai == phai:
            continue
        dau, cuoi = tuyen[trai], tuyen[phai]
        if i not in (dau[0], dau[-1]) or j not in (cuoi[0], cuoi[-1]):
            continue
        so_diem = len(dau) + len(cuoi)
        if sum(tai[k] for k in dau + cuoi) > Q:
            continue
        ung_vien = (dau if dau[-1] == i else dau[::-1]) + (
            cuoi if cuoi[0] == j else cuoi[::-1]
        )
        duong = [hub] + [diem[k] for k in ung_vien] + [hub]
        km = sum(khoang_cach_km(a, b) for a, b in pairwise(duong))
        if km >= do_dai[trai] + do_dai[phai] or km / v + so_diem * t_dv > H:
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


# [AI] Prompt: "Gộp tọa độ 4 chữ số, giữ hạn riêng và ưu tiên điểm có đơn gần hết hạn."
def nhom_diem(don, p):
    nhom = {}
    for row in don:
        xy = (round(row["lat"], 4), round(row["lng"], 4))
        nhom.setdefault(xy, []).append(row)

    # [AI] Prompt: "Ưu tiên điểm có đơn chắc chắn trễ nếu dời, sau đó xét phạt và số lần dời."
    def uu_tien(xy):
        ds = nhom[xy]
        han = min(r["han_giao"] for r in ds)
        phat = sum(r["nguy_co_tre"] / max(r["do_gap_gio"], 1 / 3600) for r in ds)
        return (
            han >= p["bat_dau_dot_sau"],
            -phat,
            -max(r["so_lan_bi_doi"] for r in ds),
            han,
            xy,
        )

    diem = []
    ds_don = []
    con = p["Q"] * len(p["nguoi"])
    for xy in sorted(nhom, key=uu_tien):
        if len(nhom[xy]) <= min(p["Q"], con):
            diem.append(xy)
            ds_don.append(nhom[xy])
            con -= len(nhom[xy])
    return diem, ds_don


# [AI] Prompt: "Bộ chia tạm xáo trộn theo seed hoặc tham lam khi cần dự phòng, có tính lượt về."
def chia_tam(diem, tai, hub, p):
    do_km = p.get("khoang_cach_km", khoang_cach_km)
    rng = random.Random(p["seed"])
    ds = [[] for _ in p["nguoi"]]
    for i, xy in enumerate(diem):
        thu = list(range(len(ds)))
        rng.shuffle(thu)
        if p["phuong_an"] == "du_phong":
            thu.sort(key=lambda j: do_km(diem[ds[j][-1]] if ds[j] else hub, xy))
        for j in thu:
            thu_tuyen = ds[j] + [i]
            if sum(tai[k] for k in thu_tuyen) > p["Q"]:
                continue
            duong = [hub] + [diem[k] for k in thu_tuyen] + [hub]
            km = sum(do_km(a, b) for a, b in pairwise(duong))
            if km / p["v"] + len(thu_tuyen) * p["t_dv"] <= p["H"]:
                ds[j].append(i)
                break
    return ds


# [AI] Prompt: "Đánh giá tuyến thử, ghi giờ giao từng đơn và trả đúng cấu trúc KetQuaDot."
def chia_don(khu, dot, don, shipper, tham_so) -> KetQuaDot:
    p = dict(tham_so, nguoi=shipper)
    do_km = p.get("khoang_cach_km", khoang_cach_km)
    hub = p["hub"]
    diem, ds = nhom_diem(don, p)
    tai = list(map(len, ds))
    if p["phuong_an"] == "tiet_kiem":
        tuyen = ghep_tuyen(diem, hub, p["Q"], p["v"], p["t_dv"], p["H"], tai, do_km)
    else:
        tuyen = chia_tam(diem, tai, hub, p)
    ke_hoach = []
    giao = set()
    tre = 0
    for ma, lo_trinh in zip(shipper, tuyen):
        if not lo_trinh:
            continue
        truoc = hub
        km = 0.0
        gio_giao = {}
        for buoc, i in enumerate(lo_trinh, 1):
            km += do_km(truoc, diem[i])
            gio = km / p["v"] + buoc * p["t_dv"]
            moc = p["bat_dau"] + timedelta(seconds=round(gio * 3600, 6))
            for r in ds[i]:
                gio_giao[r["order_id"]] = moc.isoformat()
                tre += int(moc > r["han_giao"])
            truoc = diem[i]
        km += do_km(truoc, hub)
        giao.update(gio_giao)
        ke_hoach.append(
            {
                "shipper": ma,
                "don": list(gio_giao),
                "km": km,
                "gio_lam": km / p["v"] + len(lo_trinh) * p["t_dv"],
                "so_don": len(gio_giao),
                "so_diem": len(lo_trinh),
                "gio_giao": gio_giao,
            }
        )
    doi = [
        {
            "order_id": r["order_id"],
            "do_gap_gio": r["do_gap_gio"],
            "ly_do": THIEU_NANG_LUC,
        }
        for r in don
        if r["order_id"] not in giao
    ]
    tai_nguoi = [t["so_don"] for t in ke_hoach] + [0] * (len(shipper) - len(ke_hoach))
    return {
        "tram": p["tram"],
        "ngay": p["ngay"],
        "dot": dot,
        "khu": khu,
        "trang_thai": THIEU_NANG_LUC if doi else OK,
        "phuong_an": ke_hoach,
        "don_doi_dot": doi,
        "chi_so": {
            "so_don_tre": tre,
            "tong_km": sum(t["km"] for t in ke_hoach),
            "do_lech_tai_CV": pstdev(tai_nguoi) / mean(tai_nguoi) if giao else 0.0,
        },
    }
