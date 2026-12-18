# [AI] Code do AI sinh (ChatGPT, 18/12/2026, người yêu cầu: W2 – Nguyễn Quang Trung Kiên).
# [AI] Prompt: "đây là nhận xét mà nhóm trưởng tôi đưa ra hãy sửa theo yêu cầu"
# Nguồn: ảnh nhận xét PR #1 của TN. Các prompt theo hàm dưới đây diễn giải
# từng phần việc trong yêu cầu chung và đặc tả, không phải các lượt chat riêng.
import json
from pathlib import Path

import pandas as pd
import pytest

from src.ngoai_le import (
    chon_theo_suc_chua,
    chuan_bi_don,
    ghi_nhat_ky,
    giai_co_du_phong,
    thu_phan_vung,
)

DATA = Path(__file__).resolve().parents[1] / "data" / "sample"
TP = (31.2304, 121.4737)  # Mốc tham chiếu Thượng Hải để thử quy tắc 100 km.


# [AI] Prompt: "Tạo một đơn kiểm thử cho phép ghi đè từng trường."
def mau(**sua):
    du_lieu = {
        "order_id": "A",
        "aoi_id": "1",
        "lat": 31.2,
        "lng": 121.5,
        "nguy_co_tre": 0.2,
        "khu": 1,
        "han_giao": "2026-07-01 12:00",
        "do_gap_gio": 2,
        "so_lan_bi_doi": 0,
    }
    return dict(du_lieu, **sua)


# [AI] Prompt: "Kiểm tra dữ liệu nguồn được giữ nguyên và xác suất 0 hợp lệ."
def test_khong_sua_nguon_va_giu_xac_suat_0():
    du_lieu_mau = pd.DataFrame([mau(nguy_co_tre=0)])
    goc = du_lieu_mau.copy()
    hop_le, loai, log = chuan_bi_don(du_lieu_mau, {"1": 0}, {}, {}, {})
    assert hop_le.iloc[0].nguy_co_tre == 0 and hop_le.iloc[0].khu == 0
    assert loai.empty and not log
    pd.testing.assert_frame_equal(du_lieu_mau, goc)


# [AI] Prompt: "Thử đồng thời thiếu tọa độ và thiếu dự báo."
def test_thieu_toa_do_va_thieu_du_bao():
    hop_le, _, log = chuan_bi_don(
        pd.DataFrame([mau(lat=None, nguy_co_tre=float("nan"))]),
        {"1": 2},
        {},
        {"1": TP},
        {"1": 0.6},
    )
    assert (hop_le.iloc[0].lat, hop_le.iloc[0].lng) == TP
    assert hop_le.iloc[0].nguy_co_tre == 0.6
    assert [su_kien["trang_thai"] for su_kien in log] == ["THIEU_TOA_DO", "OK"]


# [AI] Prompt: "Chỉ cách ly đơn thiếu nguy cơ khi không có cả lịch sử AOI lẫn tỷ lệ trạm hợp lệ."
def test_thieu_lich_su():
    hop_le, loai, _ = chuan_bi_don(pd.DataFrame([mau(nguy_co_tre=None)]), {"1": 1}, {}, {}, {})
    assert hop_le.empty and loai.iloc[0].ly_do == "THIEU_CA_LICH_SU_CHO_XAC_MINH"


# [AI] Prompt: "Kiểm tra AOI mới được gán về khu gần nhất."
def test_aoi_moi():
    hop_le, _, log = chuan_bi_don(pd.DataFrame([mau()]), {}, {1: (32, 120), 2: TP}, {}, {})
    assert hop_le.iloc[0].khu == 2 and log[0]["trang_thai"] == "NGOAI_KHU"


# [AI] Prompt: "Kiểm tra cách ly khi không tìm được tâm khu."
def test_khong_co_tam():
    hop_le, loai, log = chuan_bi_don(pd.DataFrame([mau()]), {}, {1: (91, 2)}, {}, {})
    assert hop_le.empty and len(loai) == 1 and log[0]["trang_thai"] == "NGOAI_KHU"


# [AI] Prompt: "Xác minh 37 tọa độ bất thường trong CSV lỗi."
def test_37_don_loi_thuc_te():
    du_lieu_mau = pd.read_csv(DATA / "delivery_sh_toa_do_loi.csv")
    hop_le, loai, log = chuan_bi_don(du_lieu_mau, {}, {}, {}, {}, tam_tp=TP)
    assert len(du_lieu_mau) == len(loai) == len(log) == 37 and hop_le.empty
    assert all(su_kien["trang_thai"] == "THIEU_TOA_DO" for su_kien in log)


# [AI] Prompt: "Đảm bảo bộ lọc tọa độ không loại nhầm 1.163 đơn trạm 42."
def test_1163_don_tram42_kiem_tra_toa_do():
    du_lieu_mau = pd.read_csv(DATA / "delivery_sh_tram42_0701_0703.csv")
    # Chỉ kiểm tra tọa độ. Không nạp bản đồ khu, không tự tạo kết quả dự báo.
    _, _, log = chuan_bi_don(du_lieu_mau, {}, {}, {}, {}, tam_tp=TP)
    assert len(du_lieu_mau) == 1163 and all(
        su_kien["trang_thai"] != "THIEU_TOA_DO" for su_kien in log
    )


# [AI] Prompt: "Kiểm tra ưu tiên đơn quá hạn và cảnh báo dời đợt."
def test_uu_tien_va_doi_dot():
    du_lieu_mau = pd.DataFrame(
        [mau(), mau(order_id="B", han_giao="2026-07-01 09:00", do_gap_gio=-1)]
    )
    status, chon, doi, log = chon_theo_suc_chua(du_lieu_mau, ["S"], 1, "2026-07-01 11:00")
    assert status == "THIEU_NANG_LUC" and list(chon.order_id) == ["B"]
    assert doi[0]["order_id"] == "A" and log[0]["so_don_doi"] == 1


# [AI] Prompt: "Dời toàn bộ đơn khi không có shipper."
def test_khong_co_shipper():
    status, chon, doi, _ = chon_theo_suc_chua(pd.DataFrame([mau()]), [], 2, "2026-07-01 11:00")
    assert status == "THIEU_NANG_LUC" and chon.empty and len(doi) == 1


# [AI] Prompt: "Kiểm tra trường hợp vừa đủ chỗ và ưu tiên đơn đã dời."
def test_vua_du_va_uu_tien_don_ton():
    du_lieu_mau = pd.DataFrame([mau(), mau(order_id="B", so_lan_bi_doi=2)])
    status, chon, doi, _ = chon_theo_suc_chua(du_lieu_mau, ["S"], 2, "2026-07-01 11:00")
    assert status == "OK" and not doi and list(chon.order_id) == ["B", "A"]


# [AI] Prompt: "Kiểm tra phương án dự phòng và bảo toàn dữ liệu gốc."
def test_timeout():
    # [AI] Prompt: "Mô phỏng bộ giải phát sinh TimeoutError."
    def cham():
        raise TimeoutError

    du_phong = {"phuong_an": [{"shipper": "S", "don": ["A"]}], "trang_thai": "OK"}
    ket_qua = giai_co_du_phong(cham, du_phong)
    assert ket_qua["trang_thai"] == "PHUONG_AN_DU_PHONG"
    assert ket_qua["phuong_an"] == du_phong["phuong_an"] and du_phong["trang_thai"] == "OK"


# [AI] Prompt: "Kiểm tra ngoại lệ lập trình không bị che."
def test_khong_che_loi_lap_trinh():
    with pytest.raises(ZeroDivisionError):
        giai_co_du_phong(lambda: 1 / 0, {})


# [AI] Prompt: "Không gọi thuật toán phân vùng khi K nhỏ hơn Z."
def test_k_nho_hon_z():
    assert thu_phan_vung(2, 3, lambda b: pytest.fail())[0] == "THIEU_NANG_LUC"


# [AI] Prompt: "Kiểm tra nới beta từng bước."
def test_noi_beta():
    code, _, beta, log = thu_phan_vung(3, 2, lambda b: {"gan": {}} if b >= 0.25 else None)
    assert code == "OK" and beta == 0.25 and len(log) == 2


# [AI] Prompt: "Kiểm tra giới hạn số vòng khi phân vùng không khả thi."
def test_gioi_han_thu():
    code, _, beta, _ = thu_phan_vung(3, 2, lambda b: None, so_lan_noi=2)
    assert code == "THIEU_NANG_LUC" and beta == 0.25


# [AI] Prompt: "Kiểm tra nhật ký ghi nối cho hai đợt."
def test_nhat_ky(tmp_path):
    tep = tmp_path / "logs" / "events.jsonl"
    for dot in [1, 2]:
        ghi_nhat_ky([{"trang_thai": "NGOAI_KHU"}], tram=42, ngay="07-01", dot=dot, tep=tep)
    assert [json.loads(s)["dot"] for s in tep.read_text(encoding="utf8").splitlines()] == [1, 2]


# [AI] Prompt: "Kiểm tra dùng tỷ lệ trạm kể cả 0 và 1, không loại đơn thiếu lịch sử AOI."
@pytest.mark.parametrize("ty_le", [0.0, 0.13, 1.0])
def test_thieu_du_bao_dung_tram(ty_le):
    du_lieu_mau = pd.DataFrame([mau(nguy_co_tre=None)])
    hop_le, loai, log = chuan_bi_don(du_lieu_mau, {"1": 1}, {}, {}, {}, ty_le_tram=ty_le)
    assert loai.empty and hop_le.iloc[0].nguy_co_tre == ty_le
    assert log[0]["ly_do"] == "DUNG_TY_LE_TRAM"


# [AI] Prompt: "Khi có cả hai mức lịch sử, kiểm tra AOI được ưu tiên."
def test_uu_tien_aoi_hon_tram():
    du_lieu_mau = pd.DataFrame([mau(nguy_co_tre=None)])
    hop_le, _, _ = chuan_bi_don(du_lieu_mau, {"1": 1}, {}, {}, {"1": 0.2}, ty_le_tram=0.9)
    assert hop_le.iloc[0].nguy_co_tre == 0.2


# [AI] Prompt: "Đổi thư mục hiện hành và kiểm tra vị trí tệp mặc định dưới gốc repo."
def test_duong_dan_mac_dinh(tmp_path, monkeypatch):
    from src import ngoai_le

    monkeypatch.setattr(ngoai_le, "GOC", tmp_path / "repo")
    monkeypatch.chdir(tmp_path)
    ghi_nhat_ky([{"trang_thai": "OK"}], tram=42, ngay="07-02", dot=1)
    assert (ngoai_le.GOC / "outputs/logs/ngoai_le.jsonl").is_file()
    assert not (tmp_path / "outputs").exists()
