# [AI] Code do AI sinh (Claude Code, mô hình Claude Opus 5.6, 02/01/2027, người yêu cầu: TN).
# [AI] Prompt: "Viết ca kiểm thử cho bài toán A (src/zoning.py) để đưa vào mục 3.5: liệt kê đủ các cách chia shipper, cách chia
#              được chọn là tốt nhất, K bằng hoặc nhỏ hơn số khu, mỗi AOI đúng một khu và tải trong ±beta, nới beta, phương án
#              dự phòng, AOI thiếu toạ độ, AOI lạ. Dữ liệu tự tạo trong file; mỗi ca có mã trong tên hàm và in kết quả thực tế."
"""Ca kiểm thử bài toán A: chia khu và phân bổ shipper (mục 6.3, 6.6 của đặc tả)."""
import numpy as np
import pandas as pd
import pytest

from src.zoning import _cac_cach_chia, gan_khu_gan_nhat, phan_bo_vet_can, phan_vung


def bang_aoi(ds):
    """ds: (km về phía đông, km về phía bắc, số đơn mỗi ngày) của từng AOI."""
    return pd.DataFrame([dict(aoi_id=f"A{i}", lat=10.80 + y / 110.57, lng=106.65 + x / 109.35, nhu_cau_ngay=q)
                         for i, (x, y, q) in enumerate(ds)])


def test_A01_liet_ke_du_moi_cach_chia():
    """Chia K shipper cho Z khu: đủ C(K-1, Z-1) cách, không trùng, mỗi khu ít nhất 1 người, tổng đúng K."""
    so_cach = {}
    for K, Z in [(13, 2), (6, 3), (13, 5)]:
        cach = list(_cac_cach_chia(K, Z))
        assert len(set(cach)) == len(cach)
        assert all(sum(n) == K and min(n) >= 1 for n in cach)
        so_cach[K, Z] = len(cach)
    print("Thực tế:", so_cach)
    assert so_cach == {(13, 2): 12, (6, 3): 10, (13, 5): 495}


def test_A02_cach_chia_duoc_chon_la_tot_nhat():
    """Tải lớn nhất trên mỗi shipper phải bằng giá trị nhỏ nhất tìm được khi thử hết bằng hai vòng lặp."""
    n = phan_bo_vet_can([0.5, 0.3, 0.2], 6)
    assert n == {0: 3, 1: 2, 2: 1}
    rng = np.random.default_rng(0)
    for _ in range(30):
        tai, K = rng.dirichlet([1, 1, 1]), int(rng.integers(3, 12))
        chon = phan_bo_vet_can(tai, K)
        tot_nhat = min(max(tai[0] / a, tai[1] / b, tai[2] / (K - a - b)) for a in range(1, K - 1) for b in range(1, K - a))
        assert max(tai[z] / chon[z] for z in range(3)) == pytest.approx(tot_nhat)
    print("Thực tế: tải 50/30/20 với 6 shipper chia", tuple(n.values()), "; 30/30 bộ tải ngẫu nhiên đạt giá trị tốt nhất")


def test_A03_so_shipper_bang_hoac_it_hon_so_khu():
    """K = Z: mỗi khu đúng 1 shipper. K < Z: trả THIEU_NANG_LUC, không gán AOI nào."""
    assert phan_bo_vet_can([0.7, 0.2, 0.1], 3) == {0: 1, 1: 1, 2: 1}
    kq = phan_vung(bang_aoi([(0, 0, 10), (1, 0, 10), (5, 0, 10)]), Z=3, K=2)
    print("Thực tế:", kq["trang_thai"], kq["canh_bao"])
    assert kq["trang_thai"] == "THIEU_NANG_LUC" and kq["gan"] == {}


def test_A04_moi_aoi_mot_khu_va_tai_can_bang():
    """Luồng thường, chia 3 khu cho 10 shipper: mỗi AOI đúng một khu, tải mỗi khu trong ±15% trung bình, chia hết shipper, chạy
    lại ra cùng kết quả. Bộ 1: 40 AOI ngẫu nhiên. Bộ 2: ba cụm 23, 23, 14 đơn, cụm nhỏ phải nhận thêm AOI mới đủ tải."""
    rng = np.random.default_rng(1)
    ngau_nhien = bang_aoi(np.c_[rng.uniform(-5, 5, (40, 2)), rng.integers(1, 20, 40)])
    ba_cum = bang_aoi([(x + a, y + b, 1) for x, y, n in [(0, 0, 23), (8, 0, 23), (4, 7, 14)]
                       for a, b in rng.uniform(-1, 1, (n, 2))])
    for aoi in (ngau_nhien, ba_cum):
        kq = phan_vung(aoi, Z=3, K=10)
        tai = aoi.groupby(aoi["aoi_id"].map(kq["gan"]))["nhu_cau_ngay"].sum()
        lech = (tai / tai.mean() - 1).abs().max()
        print(f"Thực tế: {kq['trang_thai']}, {len(kq['gan'])} AOI, tải {[int(t) for t in tai]}, lệch lớn nhất {lech:.1%}, shipper "
              f"{list(kq['so_shipper_khu'].values())}")
        assert kq["trang_thai"] == "OK" and set(kq["gan"]) == set(aoi["aoi_id"])
        assert len(tai) == 3 and lech <= 0.15 + 1e-6
        assert sum(kq["so_shipper_khu"].values()) == 10
        assert phan_vung(aoi, Z=3, K=10)["gan"] == kq["gan"]


def test_A05_noi_beta_khi_khong_can_bang_duoc():
    """3 AOI bằng nhau chia 2 khu thì lệch ít nhất 33%: nới beta từng bước 0,05 đến 0,35, ghi cảnh báo, trạng thái vẫn OK."""
    kq = phan_vung(bang_aoi([(0, 0, 10), (1, 0, 10), (5, 0, 10)]), Z=2, K=3, beta=0.15)
    print("Thực tế:", kq["trang_thai"], "beta", kq["chi_so"]["beta_da_dung"], "-", len(kq["canh_bao"]), "cảnh báo")
    assert kq["trang_thai"] == "OK" and kq["chi_so"]["beta_da_dung"] == 0.35
    assert len(kq["canh_bao"]) == 4
    assert kq["gan"]["A0"] == kq["gan"]["A1"] != kq["gan"]["A2"]


def test_A06_khong_kha_thi_thi_dung_phuong_an_du_phong():
    """Một AOI chiếm 99% số đơn, nới beta đến 0,60 vẫn không cân bằng được: trả PHUONG_AN_DU_PHONG kèm kết quả K-means."""
    kq = phan_vung(bang_aoi([(0, 0, 100), (5, 0, 1)]), Z=2, K=3)
    print("Thực tế:", kq["trang_thai"], "beta", kq["chi_so"]["beta_da_dung"], "-", kq["canh_bao"][-1])
    assert kq["trang_thai"] == "PHUONG_AN_DU_PHONG" and kq["chi_so"]["beta_da_dung"] == 0.60
    assert set(kq["gan"]) == {"A0", "A1"} and sum(kq["so_shipper_khu"].values()) == 3


def test_A07_aoi_thieu_toa_do_bi_loai():
    """AOI thiếu toạ độ bị loại và ghi cảnh báo THIEU_TOA_DO, các AOI còn lại vẫn được chia."""
    aoi = bang_aoi([(0, 0, 10), (1, 0, 10), (5, 0, 10), (6, 0, 10), (9, 9, 10)])
    aoi.loc[4, ["lat", "lng"]] = np.nan
    kq = phan_vung(aoi, Z=2, K=4)
    print("Thực tế:", kq["trang_thai"], sorted(kq["gan"]), kq["canh_bao"])
    assert kq["trang_thai"] == "OK" and sorted(kq["gan"]) == ["A0", "A1", "A2", "A3"]
    assert kq["canh_bao"][0].startswith("THIEU_TOA_DO: loại 1 AOI")


def test_A08_aoi_la_gan_vao_khu_gan_nhat():
    """AOI chưa có trong bản đồ khu (NGOAI_KHU) được gán vào khu có tâm gần nhất."""
    tam = {0: (10.80, 106.61), 1: (10.88, 106.74)}
    khu = gan_khu_gan_nhat([10.80, 10.90], [106.60, 106.75], tam)
    print("Thực tế: khu", khu.tolist())
    assert khu.tolist() == [0, 1]
