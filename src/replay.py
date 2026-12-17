# [AI] Code do AI sinh (Claude Code, mô hình Claude Opus 5.5, 17/12/2026, người yêu cầu: TN).
# [AI] Prompt: "Tạo file khung rỗng cho bộ chạy lại theo từng đợt giao, W2 sẽ viết tiếp."
"""Khung chạy lại theo từng đợt (W2)."""

# [AI] ChatGPT, 18/12/2026, người yêu cầu: W2 (Nguyễn Quang Trung Kiên).
# [AI] Prompt: "tiếp"
# Ngữ cảnh của yêu cầu trên cho toàn bộ phần dưới: nối vòng lặp đợt, đơn tồn,
# xử lý ngoại lệ và nhật ký W2. Mô phỏng tạm trước khi TN bàn giao thuật toán.
import argparse
import json
import math
import random
from pathlib import Path

import numpy as np
import pandas as pd

from .interfaces import KetQuaDot
from .ngoai_le import (OK, THIEU_NANG_LUC, chon_theo_suc_chua, chuan_bi_don,
                       giai_co_du_phong, khoang_cach_km)

GOC = Path(__file__).resolve().parents[1]
MAU = GOC / "data/sample/delivery_sh_tram42_0701_0703.csv"
GIO = (9, 12, 17, 19)  # Lịch thử, cần thay bằng lịch TN chốt.


def doc_mau(tep=MAU):
    df = pd.read_csv(tep, dtype=str)
    if set(df.region_id) != {"42"} or df.order_id.isna().any() or df.order_id.duplicated().any():
        raise ValueError("Cần dữ liệu trạm 42, mã đơn đầy đủ và duy nhất")
    for c in ("accept_time", "delivery_time"):
        # Năm quy ước chỉ để tính khoảng cách thời gian trong cùng tháng.
        df[c] = pd.to_datetime("2000-" + df[c], format="%Y-%m-%d %H:%M:%S")
    if df.accept_time.isna().any():
        raise ValueError("Thiếu thời điểm nhận đơn")
    for c in ("lat", "lng", "accept_gps_lat", "accept_gps_lng"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["han_giao"] = df.accept_time + pd.Timedelta(hours=3)
    return df.sort_values(["accept_time", "order_id"]).reset_index(drop=True)


def tham_so_mau(df):
    """Chỉ lấy đơn ngày 01/07 đã hoàn tất trước ngày chạy đầu tiên."""
    d = df[(df.accept_time.dt.day == 1) & (df.delivery_time < pd.Timestamp("2000-07-02"))].copy()
    d["tre"] = (d.delivery_time > d.han_giao).astype(float)
    d["dot"] = np.searchsorted(GIO, (d.accept_time - d.accept_time.dt.normalize()).dt.total_seconds()/3600)
    ds = d.sort_values("delivery_time").groupby(["courier_id", "dot"])
    q = math.ceil(ds.size().quantile(.95))
    mau = []
    for _, g in ds:
        xy = g[["lat", "lng"]].to_numpy()
        dt = g.delivery_time.diff().dt.total_seconds().to_numpy()[1:] / 3600
        mau.extend((khoang_cach_km(a, b), t) for a, b, t in zip(xy, xy[1:], dt) if t > 0)
    he_so, dich_vu = np.polyfit(*np.asarray(mau).T, 1)
    if not (he_so > 0 and dich_vu > 0):
        raise ValueError("Không ước lượng được tốc độ và thời gian phục vụ dương")
    return dict(Q=q, v=float(1/he_so), t_dv=float(dich_vu),
                tram_lat=float(d.accept_gps_lat.median()), tram_lng=float(d.accept_gps_lng.median()),
                lich_su=d.groupby("aoi_id").tre.mean().to_dict(), ty_le_tram=float(d.tre.mean()),
                tam_aoi={str(i): tuple(x) for i, x in d.groupby("aoi_id")[["lat","lng"]].median().iterrows()})


def chia_tam(khu, dot, don, shipper, tham_so) -> KetQuaDot:
    """Cùng chữ ký chia_don. Chọn theo sức chứa, thử shipper theo thứ tự xáo trộn."""
    p = tham_so
    _, chon, doi, _ = chon_theo_suc_chua(don, shipper, p["Q"], p["bat_dau_dot_sau"])
    rng = random.Random(p["seed"])
    hub = (p["tram_lat"], p["tram_lng"])
    tuyen = {s: dict(shipper=s, don=[], km=0., gio_lam=0., so_don=0) for s in shipper}
    cuoi = {s: (hub, 0.) for s in shipper}
    tre = 0
    for d in chon.itertuples():
        diem = (d.lat, d.lng)
        ds_thu = rng.sample(shipper, len(shipper))
        if p.get("tham_lam"):
            ds_thu.sort(key=lambda s: khoang_cach_km(cuoi[s][0], diem))
        for s in ds_thu:
            t = tuyen[s]
            if t["so_don"] >= p["Q"]:
                continue
            vi_tri, da_di = cuoi[s]
            den = da_di + khoang_cach_km(vi_tri, diem)
            km = den + khoang_cach_km(diem, hub)
            phuc_vu = (t["so_don"] + 1) * p["t_dv"]
            gio = km / p["v"] + phuc_vu
            if gio > p["H_w"]:
                continue
            t["don"].append(str(d.order_id))
            t.update(km=km, gio_lam=gio, so_don=len(t["don"]))
            cuoi[s] = (diem, den)
            tre += int(den / p["v"] + phuc_vu > d.do_gap_gio)
            break
        else:
            doi.append(dict(order_id=str(d.order_id), do_gap_gio=d.do_gap_gio,
                            ly_do="VUOT_THOI_LUONG_HOAC_SUC_CHUA"))
    tai = [t["so_don"] for t in tuyen.values()]
    return dict(tram=p["tram"], ngay=p["ngay"], dot=dot, khu=khu,
                trang_thai=THIEU_NANG_LUC if doi else OK,
                phuong_an=list(tuyen.values()), don_doi_dot=doi,
                chi_so=dict(so_don_tre=tre, tong_km=sum(t["km"] for t in tuyen.values()),
                            do_lech_tai_CV=float(np.std(tai)/np.mean(tai)) if sum(tai) else 0.))


def kiem_tra(kq, ids, ds, p):
    """Mỗi đơn đúng một lần, hoặc vào tuyến hoặc vào danh sách dời."""
    giao = []
    da_dung = set()
    for t in kq["phuong_an"]:
        s = t["shipper"]
        if s not in ds or s in da_dung:
            raise ValueError("Shipper vắng hoặc lặp tuyến")
        da_dung.add(s)
        if not (len(t["don"]) == t["so_don"] <= p["Q"] and
                0 <= t["gio_lam"] <= p["H_w"] and 0 <= t["km"] < math.inf):
            raise ValueError("Tuyến vi phạm sức chứa, thời lượng hoặc khoảng cách")
        giao.extend(t["don"])
    doi = [d["order_id"] for d in kq["don_doi_dot"]]
    if sorted(giao + doi) != sorted(ids):
        raise ValueError("Mất, trùng hoặc phát sinh đơn trong đợt")
    return giao, doi


def chay_lai(df, p, *, seed=0, nghi=0., bo_giai=None):
    """Thử trạm 42, một khu. Trả các đợt, nhật ký ngoại lệ và tổng hợp."""
    if nghi not in (0, .1, .2):
        raise ValueError("Tỷ lệ nghỉ phải là 0, 0.1 hoặc 0.2")
    ngay_dau = pd.Timestamp("2000-07-02")
    ngay_cuoi = pd.Timestamp("2000-07-03")
    nguon = df[df.accept_time.dt.normalize().between(ngay_dau, ngay_cuoi)].copy()
    if nguon.order_id.duplicated().any():
        raise ValueError("Trùng đơn đầu vào")
    # Danh sách đi làm lấy theo ngày. Không đưa giờ giao thật vào bộ chia đơn.
    ton, da_giao, cach_ly, logs, ket_qua = {}, set(), set(), [], []
    truoc = ngay_dau - pd.Timedelta(seconds=1)
    for ngay in pd.date_range(ngay_dau, ngay_cuoi):
        nhan = ngay.strftime("%m-%d")
        ds = sorted(nguon.loc[nguon.accept_time.dt.normalize() == ngay, "courier_id"].dropna().unique())
        rng = random.Random(seed + ngay.day)
        vang = sorted(rng.sample(ds, math.floor(len(ds)*nghi + .5)))
        for dot, gio in enumerate(GIO, 1):
            luc = ngay + pd.Timedelta(hours=gio)
            het = ngay + pd.Timedelta(hours=GIO[dot] if dot < len(GIO) else 21)
            sau = het if dot < len(GIO) else ngay + pd.Timedelta(days=1, hours=GIO[0])
            nghi_dot = vang if gio >= 12 else []
            co_mat = [str(s) for s in ds if s not in nghi_dot]
            moi = nguon[(nguon.accept_time > truoc) & (nguon.accept_time <= luc)]
            truoc = luc
            cot = ["order_id", "aoi_id", "lat", "lng", "accept_time", "han_giao"]
            vao = moi[cot].copy()
            # Tỷ lệ lịch sử của trạm chỉ là đầu vào tạm cho AOI chưa có lịch sử.
            vao["nguy_co_tre"] = vao.aoi_id.map(p["lich_su"]).fillna(p["ty_le_tram"])
            ok, loai, su_kien = chuan_bi_don(
                vao, dict.fromkeys(p["tam_aoi"], 1), {1: (p["tram_lat"], p["tram_lng"])},
                p["tam_aoi"], p["lich_su"], tam_tp=(31.2304, 121.4737))
            cach_ly.update(loai.order_id)
            cu = len(ton)
            for d in ok.to_dict("records"):
                ton[d["order_id"]] = dict(d, so_lan_bi_doi=0)
            don = pd.DataFrame(list(ton.values()), columns=[*ok.columns, "so_lan_bi_doi"])
            don["do_gap_gio"] = (pd.to_datetime(don.han_giao) - luc).dt.total_seconds()/3600
            ctx = dict(tram="42", ngay=nhan, dot=dot, khu=1)
            ts = dict(p, **ctx, H_w=(het-luc).total_seconds()/3600, bat_dau_dot_sau=sau,
                      bat_dau=luc, seed=seed+100*ngay.day+dot, phuong_an="de_xuat")
            du_phong = chia_tam(1, dot, don, co_mat, dict(ts, tham_lam=bool(bo_giai)))
            kq = du_phong
            if bo_giai and not don.empty and co_mat:
                kq = giai_co_du_phong(lambda: bo_giai(1, dot, don.copy(), co_mat.copy(), ts.copy()), du_phong)
            giao, doi = kiem_tra(kq, ton, co_mat, ts)
            if da_giao.intersection(giao):
                raise ValueError("Giao lại đơn đã hoàn tất")
            da_giao.update(giao)
            ton = {oid: ton[oid] for oid in doi}
            for d in ton.values():
                d["so_lan_bi_doi"] += 1
            if kq["trang_thai"] == "PHUONG_AN_DU_PHONG":
                su_kien.append(dict(trang_thai=kq["trang_thai"], ly_do="QUA_THOI_GIAN"))
            if doi:
                su_kien.append(dict(trang_thai=THIEU_NANG_LUC, ly_do="BAO_QUAN_LY_TRAM", so_don_doi=len(doi)))
            logs.extend(dict(e, **ctx) for e in su_kien)
            ket_qua.append(dict(kq, **ctx, gio=gio, H_w=ts["H_w"], so_moi=len(moi), ton_dau=cu,
                                 so_giao=len(giao), so_loai=len(loai), ton_cuoi=len(doi),
                                 so_lan_bi_doi={k:d["so_lan_bi_doi"] for k,d in ton.items()},
                                 shipper_nghi=nghi_dot, so_shipper=len(co_mat)))
    cho = set(nguon.loc[nguon.accept_time > truoc, "order_id"])
    if sorted([*da_giao, *ton, *cach_ly, *cho]) != sorted(nguon.order_id):
        raise ValueError("Không bảo toàn đơn cuối kỳ")
    return dict(cau_hinh=dict(tram="42", gio=GIO, Q=p["Q"], v=p["v"], t_dv=p["t_dv"],
                                seed=seed, nghi=nghi, loai="KIEM_THU_MAU_MOT_KHU"),
                dot=ket_qua, ngoai_le=logs, ton=list(ton), cho_dot_dau=sorted(cho),
                cach_ly=sorted(cach_ly), tong_hop=dict(
                    dau_vao=len(nguon), da_giao=len(da_giao), ton=len(ton), cach_ly=len(cach_ly),
                    chua_den_dot=len(cho), so_don_tre=sum(k["chi_so"]["so_don_tre"] for k in ket_qua),
                    tong_km=round(sum(k["chi_so"]["tong_km"] for k in ket_qua), 3)))


def lay_ket_qua(bao_cao, ngay, dot, khu=1) -> KetQuaDot:
    """W1 tra cứu sau khi chạy, ví dụ lay_ket_qua(bao_cao, '07-02', 1, 1)."""
    for k in bao_cao["dot"]:
        if (k["ngay"], k["dot"], k["khu"]) == (ngay, dot, khu):
            return {ten: k[ten] for ten in KetQuaDot.__annotations__}
    raise KeyError((ngay, dot, khu))


def luu(bao_cao, thu_muc):
    thu_muc = Path(thu_muc)
    thu_muc.mkdir(parents=True, exist_ok=True)
    for ten in ("dot", "ngoai_le"):
        with (thu_muc / f"{ten}.jsonl").open("w", encoding="utf8") as f:
            for d in bao_cao[ten]:
                f.write(json.dumps(d, allow_nan=False, ensure_ascii=False) + "\n")
    (thu_muc / "bao_cao.json").write_text(
        json.dumps(bao_cao, ensure_ascii=False, allow_nan=False, indent=2), encoding="utf8")


def main():
    ap = argparse.ArgumentParser(description="Kiểm thử W2 trạm 42, chưa phải đánh giá mô hình")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--nghi", type=float, choices=[0, .1, .2], default=0.)
    a = ap.parse_args()
    df = doc_mau()
    p = tham_so_mau(df)
    bc = chay_lai(df, p, seed=a.seed, nghi=a.nghi)
    folder = GOC / "outputs/logs" / f"w2_mau_{round(a.nghi*100)}pct_seed{a.seed}"
    luu(bc, folder)
    print("W2 | THU NGHIEM | tram 42 | 1 khu | 01/07 hieu chinh, 02-03/07 chay lai")
    for k in bc["dot"]:
        print(k["ngay"], "dot", k["dot"], "moi", k["so_moi"], "ton dau", k["ton_dau"],
              "giao", k["so_giao"], "ton cuoi", k["ton_cuoi"], "loai", k["so_loai"])
    print(bc["tong_hop"])
    print(folder)


if __name__ == "__main__":
    main()
