# [AI] Code do AI sinh (Claude Code, mô hình Claude Sonnet 5.5, 19/12/2026, người yêu cầu: TN).
# [AI] Prompt: "Viết hàm phan_vung cho bài toán A theo mục 3.1, 6.3 và 6.7 của đặc tả, đúng chữ ký trong
#              src/interfaces.py: K-means có trọng số nhu cầu, gán AOI vào khu bằng MIP có ràng buộc cân bằng tải
#              ±beta (không tách AOI), lặp cập nhật tâm, nới beta thêm 0,05 khi không khả thi, phân bổ shipper theo
#              phần dư lớn nhất. Thêm hàm K-means không cân bằng để so sánh và hàm gán AOI lạ vào khu gần nhất."
"""Bài toán A: phân vùng AOI thành Z khu cân bằng tải và phân bổ shipper cho từng khu (mục 3.1, 6.3 của đặc tả).

Bộ giải MIP là HiGHS của scipy.optimize.milp, nên không cần cài thêm thư viện ngoài requirements.txt.
Khoảng cách tính trên mặt phẳng địa phương (km); sai khác so với Haversine không đáng kể trong phạm vi một trạm.
"""
from __future__ import annotations

from itertools import combinations
from math import comb

import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csr_matrix, lil_matrix
from sklearn.cluster import KMeans

from src.interfaces import KetQuaPhanVung

BETA_TOI_DA = 0.60      # nới beta tới mức này mà vẫn không khả thi thì dùng phương án dự phòng
BUOC_BETA = 0.05        # mục 6.7: nới beta từng bước 0,05
SO_VONG_TOI_DA = 15
THOI_GIAN_MIP_GIAY = 30


def _sang_km(lat: np.ndarray, lng: np.ndarray, lat0: float, lng0: float) -> np.ndarray:
    """Đổi (lat, lng) sang tọa độ phẳng (km) quanh điểm gốc."""
    y = (lat - lat0) * 110.57
    x = (lng - lng0) * 111.32 * np.cos(np.radians(lat0))
    return np.column_stack([x, y])


def _trong_so(nhu_cau: np.ndarray) -> np.ndarray:
    """Trọng số dùng cho mục tiêu: AOI gần như không có đơn vẫn có một lượng nhỏ để không bị gán tùy ý."""
    return nhu_cau + 0.05 * float(nhu_cau.mean())


def _tam_theo_trong_so(xy: np.ndarray, w: np.ndarray, gan: np.ndarray, Z: int) -> np.ndarray:
    tam = np.zeros((Z, 2))
    for z in range(Z):
        m = gan == z
        tam[z] = np.average(xy[m], axis=0, weights=w[m]) if m.any() else xy[np.argmax(w)]
    return tam


def _gan_can_bang(xy: np.ndarray, w: np.ndarray, d: np.ndarray, tam: np.ndarray, beta: float) -> np.ndarray | None:
    """Bước MIP: mỗi AOI đúng một khu, tải mỗi khu trong [(1-beta)D/Z, (1+beta)D/Z]. None nếu không khả thi."""
    n, Z = len(xy), len(tam)
    dist = np.linalg.norm(xy[:, None, :] - tam[None, :, :], axis=2)      # n x Z
    c = (w[:, None] * dist).ravel()                                      # chỉ số u*Z + z
    A1 = lil_matrix((n, n * Z))
    for u in range(n):
        A1[u, u * Z:(u + 1) * Z] = 1
    A2 = lil_matrix((Z, n * Z))
    for z in range(Z):
        A2[z, z::Z] = d
    D = d.sum()
    cons = [LinearConstraint(csr_matrix(A1), 1, 1),
            LinearConstraint(csr_matrix(A2), (1 - beta) * D / Z, (1 + beta) * D / Z)]
    res = milp(c, constraints=cons, integrality=np.ones(n * Z), bounds=Bounds(0, 1),
               options={"time_limit": THOI_GIAN_MIP_GIAY, "presolve": True})
    if res.x is None:
        return None
    return res.x.reshape(n, Z).argmax(axis=1)


def phan_bo_phan_du_lon_nhat(ty_le: dict[int, float] | np.ndarray, K: int) -> dict[int, int]:
    """Chia K shipper theo tỷ lệ tải, phần dư lớn nhất, mỗi khu ít nhất 1 (cần K >= số khu).
    Phương án so sánh, và dự phòng khi số cách chia quá lớn để vét cạn."""
    ty_le = dict(enumerate(ty_le)) if not isinstance(ty_le, dict) else ty_le
    khu = list(ty_le)
    if K < len(khu):
        raise ValueError("K nhỏ hơn số khu")
    q = {z: ty_le[z] * K for z in khu}
    n = {z: max(1, int(np.floor(q[z]))) for z in khu}
    while sum(n.values()) < K:
        z = max(khu, key=lambda t: q[t] - n[t])
        n[z] += 1
    while sum(n.values()) > K:
        z = min((t for t in khu if n[t] > 1), key=lambda t: q[t] - n[t])
        n[z] -= 1
    return n


# [AI] Prompt: "Thêm vét cạn phân bổ shipper theo mục 6.3 bước 4 của đặc tả: liệt kê mọi cách chia K shipper cho Z khu
#              (n_z ≥ 1, tổng bằng K; có C(K−1, Z−1) cách theo công thức chia kẹo Euler), chọn cách có max(tải_z / n_z)
#              nhỏ nhất, hoà thì chọn cách gần tỷ lệ tải nhất (tổng |n_z − K·tỷ_lệ_z| nhỏ nhất). Quá 10^6 cách thì dùng
#              phần dư lớn nhất. phan_bo_shipper mặc định gọi vét cạn, giữ nguyên chữ ký cũ."
GIOI_HAN_VET_CAN = 10 ** 6   # mục 6.3 bước 4: trên mức này thì dùng phần dư lớn nhất


def _cac_cach_chia(K: int, Z: int):
    """Mọi bộ (n_1..n_Z) nguyên, n_z ≥ 1, tổng K: chọn Z−1 vách ngăn trong K−1 khe (chia kẹo Euler)."""
    for vach in combinations(range(1, K), Z - 1):
        moc = (0, *vach, K)
        yield tuple(moc[i + 1] - moc[i] for i in range(Z))


def phan_bo_vet_can(ty_le: dict[int, float] | np.ndarray, K: int) -> dict[int, int]:
    """Vét cạn C(K−1, Z−1) cách chia K shipper cho Z khu, mỗi khu ít nhất 1. Chọn cách có tải lớn nhất trên mỗi
    shipper nhỏ nhất: min max_z (tỷ_lệ_z / n_z); hoà thì chọn cách có tổng |n_z − K·tỷ_lệ_z| nhỏ nhất."""
    ty_le = dict(enumerate(ty_le)) if not isinstance(ty_le, dict) else ty_le
    khu = list(ty_le)
    Z = len(khu)
    if K < Z:
        raise ValueError("K nhỏ hơn số khu")
    if comb(K - 1, Z - 1) > GIOI_HAN_VET_CAN:
        return phan_bo_phan_du_lon_nhat(ty_le, K)
    r = np.array([float(ty_le[z]) for z in khu])
    tong = r.sum()
    q = r / tong * K if tong > 0 else np.full(Z, K / Z)
    tot_key, tot_n = None, None
    for n in _cac_cach_chia(K, Z):
        na = np.array(n)
        key = (round(float((r / na).max()), 12), float(np.abs(na - q).sum()))
        if tot_key is None or key < tot_key:
            tot_key, tot_n = key, n
    return {z: int(v) for z, v in zip(khu, tot_n)}


def phan_bo_shipper(ty_le: dict[int, float] | np.ndarray, K: int, cach: str = "vet_can") -> dict[int, int]:
    """Phân bổ K shipper cho các khu (mục 6.3 bước 4). cach: 'vet_can' (mặc định) hoặc 'phan_du_lon_nhat'."""
    if cach == "phan_du_lon_nhat":
        return phan_bo_phan_du_lon_nhat(ty_le, K)
    return phan_bo_vet_can(ty_le, K)


def kmeans_khong_can_bang(aoi: pd.DataFrame, Z: int, seed: int = 0) -> np.ndarray:
    """Phương án so sánh: K-means có trọng số nhu cầu, không ràng buộc cân bằng. Trả nhãn khu theo thứ tự hàng của aoi."""
    lat0, lng0 = aoi["lat"].mean(), aoi["lng"].mean()
    xy = _sang_km(aoi["lat"].to_numpy(), aoi["lng"].to_numpy(), lat0, lng0)
    w = _trong_so(aoi["nhu_cau_ngay"].to_numpy(float))
    return KMeans(n_clusters=Z, n_init=10, random_state=seed).fit(xy, sample_weight=w).labels_


def chi_so_phan_vung(aoi: pd.DataFrame, nhan: np.ndarray, Z: int) -> dict[str, float]:
    """Độ lệch tải giữa các khu (CV) và khoảng cách trung bình (trọng số nhu cầu) từ AOI tới tâm khu (km)."""
    lat0, lng0 = aoi["lat"].mean(), aoi["lng"].mean()
    xy = _sang_km(aoi["lat"].to_numpy(), aoi["lng"].to_numpy(), lat0, lng0)
    d = aoi["nhu_cau_ngay"].to_numpy(float)
    tai = np.array([d[nhan == z].sum() for z in range(Z)])
    tam = _tam_theo_trong_so(xy, _trong_so(d), nhan, Z)
    kc = np.linalg.norm(xy - tam[nhan], axis=1)
    return {"do_lech_tai_CV": float(tai.std() / tai.mean()) if tai.mean() > 0 else float("nan"),
            "khoang_cach_tb_toi_tam_km": float(np.average(kc, weights=d)) if d.sum() > 0 else float(kc.mean()),
            "tai_khu_lon_nhat_tren_trung_binh": float(tai.max() / tai.mean())}


def phan_vung(aoi: pd.DataFrame, Z: int, K: int, beta: float = 0.15) -> KetQuaPhanVung:
    """Bài toán A cho một trạm. aoi: cột aoi_id, lat, lng, nhu_cau_ngay.

    Trả về dict theo KetQuaPhanVung. trang_thai: THIEU_NANG_LUC nếu K < Z, PHUONG_AN_DU_PHONG nếu MIP không khả thi
    ngay cả khi nới beta tới BETA_TOI_DA (khi đó dùng K-means không cân bằng), còn lại là OK.
    AOI thiếu tọa độ bị loại và ghi vào canh_bao (THIEU_TOA_DO).
    """
    tram = str(aoi.attrs.get("tram", ""))
    canh_bao: list[str] = []
    if K < Z:
        return {"trang_thai": "THIEU_NANG_LUC", "tram": tram, "gan": {}, "tam": {}, "ty_le_shipper": {},
                "chi_so": {}, "canh_bao": [f"K={K} nhỏ hơn Z={Z}: giảm Z"]}

    hop_le = aoi[["lat", "lng", "nhu_cau_ngay"]].notna().all(axis=1) & (aoi["nhu_cau_ngay"] >= 0)
    if (~hop_le).any():
        canh_bao.append(f"THIEU_TOA_DO: loại {int((~hop_le).sum())} AOI thiếu tọa độ hoặc nhu cầu")
    aoi = aoi[hop_le].reset_index(drop=True)
    lat0, lng0 = aoi["lat"].mean(), aoi["lng"].mean()
    xy = _sang_km(aoi["lat"].to_numpy(), aoi["lng"].to_numpy(), lat0, lng0)
    d = aoi["nhu_cau_ngay"].to_numpy(float)
    w = _trong_so(d)

    nhan = KMeans(n_clusters=Z, n_init=10, random_state=0).fit(xy, sample_weight=w).labels_
    tam = _tam_theo_trong_so(xy, w, nhan, Z)
    trang_thai = "OK"
    b = beta
    for _ in range(SO_VONG_TOI_DA):
        moi = _gan_can_bang(xy, w, d, tam, b)
        while moi is None and b < BETA_TOI_DA - 1e-9:
            b = round(b + BUOC_BETA, 2)
            canh_bao.append(f"Không cân bằng được với beta cũ, nới beta lên {b:.2f}")
            moi = _gan_can_bang(xy, w, d, tam, b)
        if moi is None:
            canh_bao.append("MIP không khả thi: dùng K-means không cân bằng")
            trang_thai = "PHUONG_AN_DU_PHONG"
            break
        doi = not np.array_equal(moi, nhan)
        nhan = moi
        tam = _tam_theo_trong_so(xy, w, nhan, Z)
        if not doi:
            break

    tai = np.array([d[nhan == z].sum() for z in range(Z)])
    ty_le = tai / tai.sum()
    n_z = phan_bo_shipper(ty_le, K)
    tam_latlng = {z: (float(lat0 + tam[z, 1] / 110.57),
                      float(lng0 + tam[z, 0] / (111.32 * np.cos(np.radians(lat0))))) for z in range(Z)}
    chi_so = chi_so_phan_vung(aoi, nhan, Z)
    chi_so["beta_da_dung"] = float(b)
    return {"trang_thai": trang_thai, "tram": tram,
            "gan": {str(a): int(z) for a, z in zip(aoi["aoi_id"], nhan)},
            "tam": tam_latlng,
            "ty_le_shipper": {z: float(ty_le[z]) for z in range(Z)},
            "chi_so": chi_so, "canh_bao": canh_bao,
            "so_shipper_khu": n_z}      # bổ sung ngoài interfaces.py: n_z theo vét cạn (mục 6.3 bước 4)


def gan_khu_gan_nhat(aoi_lat: np.ndarray, aoi_lng: np.ndarray, tam: dict[int, tuple[float, float]]) -> np.ndarray:
    """AOI chưa có trong bản đồ khu (NGOAI_KHU, mục 6.6): gán vào khu có tâm gần nhất."""
    khu = sorted(tam)
    lat0 = float(np.mean([tam[z][0] for z in khu]))
    lng0 = float(np.mean([tam[z][1] for z in khu]))
    p = _sang_km(np.asarray(aoi_lat, float), np.asarray(aoi_lng, float), lat0, lng0)
    t = _sang_km(np.array([tam[z][0] for z in khu]), np.array([tam[z][1] for z in khu]), lat0, lng0)
    return np.array(khu)[np.linalg.norm(p[:, None, :] - t[None, :, :], axis=2).argmin(axis=1)]
