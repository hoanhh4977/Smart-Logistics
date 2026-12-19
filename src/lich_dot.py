# [AI] Code do AI sinh (ChatGPT, 18/12/2026, người yêu cầu: W2 – Nguyễn Quang Trung Kiên).
# [AI] Prompt: "Giờ xuất phát mỗi đợt = bat_dau + t_cho_phut của đợt đó. Không dùng t_cb_phut nữa.
#              Thêm lựa chọn --phuong-an tiet_kiem (Clarke–Wright)."

import json
from datetime import datetime
from pathlib import Path


# [AI] Prompt: "Đổi giờ HH:MM thành số giây tính từ đầu ngày."
def giay(gio):
    """Đọc mốc đồng hồ trong cấu hình."""
    moc = datetime.strptime(gio, "%H:%M")
    return moc.hour * 3600 + moc.minute * 60


# [AI] Prompt: "Tính giờ xuất phát từ giờ bắt đầu và số phút chờ có dấu của từng đợt."
def doc_lich(tep, tram):
    """Đọc một trạm, giới hạn giờ về trước khi shipper đi đợt sau."""
    try:
        cac_tram = json.loads(Path(tep).read_text(encoding="utf-8-sig"))["tram"]
        if str(tram) not in cac_tram:
            raise ValueError(f"Không có trạm {tram}")
        cau_hinh = cac_tram[str(tram)]
        lich = []
        for stt, muc in enumerate(cau_hinh["dot"], 1):
            if muc["dot"] != stt:
                raise ValueError("Đợt phải đánh số liên tục từ 1")
            dau = giay(muc["bat_dau"])
            di = dau + round(float(muc["t_cho_phut"]) * 60)
            ve = giay(muc["ket_thuc"])
            if not (0 <= di < ve and dau < ve) or (lich and di <= lich[-1][1]):
                raise ValueError(f"Lịch đợt {stt} không hợp lệ")
            if lich:
                lich[-1][2] = min(lich[-1][2], di)
            lich.append([dau, di, ve])
        if not lich:
            raise ValueError("Thiếu lịch đợt")
        lat, lng = float(cau_hinh["hub_lat"]), float(cau_hinh["hub_lng"])
        if not (-90 <= lat <= 90 and -180 <= lng <= 180):
            raise ValueError("Sai tọa độ trạm")
        return {
            "lich": lich,
            "gio": tuple(m[1] / 3600 for m in lich),
            "tram_lat": lat,
            "tram_lng": lng,
            "v": float(cau_hinh["v_kmh"]),
            "t_dv": float(cau_hinh["t_dv_phut"]) / 60,
            "Q": cau_hinh["Q"],
        }
    except (KeyError, TypeError, OverflowError, ValueError) as exc:
        raise ValueError(f"Lỗi cấu hình {tep}, trạm {tram}: {exc}") from exc
