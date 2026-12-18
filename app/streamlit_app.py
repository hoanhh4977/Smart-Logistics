# [AI] Công cụ: ChatGPT GPT-6; ngày: 18/12/2026; người yêu cầu: Nguyễn Quách Nguyên Khang (W1).
# [AI] Prompt: "Xây dựng web demo Streamlit cho Smart-Logistics theo README và phân công W1:
#              đọc dữ liệu mẫu LaDe từ data/sample, cho chọn ngày/đợt/khu, hiển thị bản đồ AOI/đơn
#              và bảng đơn. Không sửa dữ liệu gốc, không giả lập kết quả thuật toán A/B; nếu chưa có
#              ranh giới khu đề xuất thì ghi rõ đang hiển thị khu thực tế suy ra từ courier_id.
#              Tính nhãn trễ theo quy tắc nhóm accept_time + 3 giờ, ghi rõ đây là nhãn quan sát chứ
#              không phải xác suất dự báo. Giao diện có kiểm tra thiếu file/cột/toạ độ và dùng Folium." 
"""Web demo bản đồ Smart Logistics (W1).

Chạy từ thư mục gốc: streamlit run app/streamlit_app.py
Dữ liệu demo: data/sample/delivery_sh_tram42_0701_0703.csv
"""
from __future__ import annotations

from pathlib import Path
from datetime import datetime

import pandas as pd
import streamlit as st
import folium
from streamlit_folium import st_folium

ROOT = Path(__file__).resolve().parents[1]
SAMPLE_PATH = ROOT / "data" / "sample" / "delivery_sh_tram42_0701_0703.csv"
REQUIRED_COLUMNS = {
    "order_id", "region_id", "courier_id", "lng", "lat", "aoi_id",
    "accept_time", "delivery_time", "ds",
}

st.set_page_config(page_title="Smart Logistics – Demo", page_icon="🚚", layout="wide")
st.title("🚚 Smart Logistics – Bản đồ điều phối giao hàng chặng cuối")
st.caption("Demo W1 · Dữ liệu mẫu LaDe-D thật · Trạm 42, Thượng Hải")


def parse_month_day(value: object, year: int = 2026) -> pd.Timestamp:
    """Đọc thời gian LaDe dạng MM-DD HH:MM:SS (không có năm)."""
    return pd.to_datetime(f"{year}-{str(value)}", format="%Y-%m-%d %H:%M:%S", errors="coerce")


@st.cache_data(show_spinner="Đang đọc dữ liệu mẫu…")
def load_data(path: str) -> pd.DataFrame:
    frame = pd.read_csv(path)
    missing = REQUIRED_COLUMNS - set(frame.columns)
    if missing:
        raise ValueError("Thiếu cột bắt buộc: " + ", ".join(sorted(missing)))
    frame = frame.copy()
    frame["accept_dt"] = frame["accept_time"].map(parse_month_day)
    frame["delivery_dt"] = frame["delivery_time"].map(parse_month_day)
    frame["han_giao"] = frame["accept_dt"] + pd.Timedelta(hours=3)
    frame["tre_thuc_te"] = frame["delivery_dt"] > frame["han_giao"]
    frame["wave"] = frame["accept_dt"].dt.hour.map(
        lambda hour: "Đợt 1 (06:00–11:59)" if 6 <= hour < 12
        else ("Đợt 2 (12:00–17:59)" if 12 <= hour < 18 else "Ngoài khung 06:00–17:59")
    )
    frame["zone"] = frame["courier_id"].astype("Int64").astype(str)
    frame.loc[frame["courier_id"].isna(), "zone"] = "Chưa xác định"
    return frame


if not SAMPLE_PATH.exists():
    st.error(f"Không tìm thấy dữ liệu mẫu: `{SAMPLE_PATH.relative_to(ROOT)}`")
    st.info("Hãy chạy ứng dụng từ bản clone đầy đủ của repository Smart-Logistics.")
    st.stop()

try:
    data = load_data(str(SAMPLE_PATH))
except Exception as exc:
    st.error(f"Không thể đọc dữ liệu: {exc}")
    st.stop()

valid_coords = data["lat"].between(-90, 90) & data["lng"].between(-180, 180)
valid_coords &= data["lat"].notna() & data["lng"].notna()
data["toa_do_hop_le"] = valid_coords

# Bộ lọc
st.sidebar.header("Bộ lọc dữ liệu")
days = sorted(data["ds"].dropna().unique().tolist())
day_labels = {int(day): pd.to_datetime(str(int(day)), format="%m%d", errors="coerce").strftime("%d/%m") for day in days}
selected_day = st.sidebar.selectbox("Ngày giao", days, format_func=lambda x: day_labels.get(int(x), str(x)))
day_data = data[data["ds"] == selected_day].copy()
waves = [w for w in day_data["wave"].dropna().unique().tolist()]
waves = sorted(waves, key=lambda w: ("Đợt 1" not in w, "Đợt 2" not in w, w))
selected_wave = st.sidebar.selectbox("Đợt giao (theo giờ nhận đơn)", waves)
wave_data = day_data[day_data["wave"] == selected_wave].copy()
zones = sorted(wave_data["zone"].unique().tolist(), key=lambda x: (not x.isdigit(), int(x) if x.isdigit() else x))
selected_zone = st.sidebar.selectbox("Khu thực tế (shipper)", zones)
filtered = wave_data[wave_data["zone"] == selected_zone].copy()

st.sidebar.caption("Khu thực tế được đại diện bằng courier_id trong dữ liệu Cainiao. Đây chưa phải ranh giới khu đề xuất của bài toán A.")

# Tổng quan
c1, c2, c3, c4 = st.columns(4)
c1.metric("Đơn trong lựa chọn", f"{len(filtered):,}")
c2.metric("Shipper / khu", str(filtered["courier_id"].nunique()))
c3.metric("AOI", f"{filtered['aoi_id'].nunique():,}")
late_count = int(filtered["tre_thuc_te"].fillna(False).sum())
c4.metric("Đơn trễ quan sát", f"{late_count:,}", f"{late_count / len(filtered):.1%}" if len(filtered) else "—")

st.warning("Nhãn trễ được tính từ delivery_time so với accept_time + 3 giờ theo quy tắc nhóm. Đây là kết quả quan sát để minh họa, không phải xác suất dự báo p_o.")

left, right = st.columns([1.35, 1])
with left:
    st.subheader("Bản đồ đơn hàng và AOI")
    map_rows = filtered[filtered["toa_do_hop_le"]]
    if map_rows.empty:
        st.warning("Không có đơn nào có tọa độ hợp lệ trong lựa chọn này.")
    else:
        center = [float(map_rows["lat"].mean()), float(map_rows["lng"].mean())]
        m = folium.Map(location=center, zoom_start=13, control_scale=True)
        # Hiển thị tâm AOI, kích thước theo số đơn trong AOI; màu theo nhãn trễ quan sát.
        aoi_summary = map_rows.groupby("aoi_id").agg(
            lat=("lat", "mean"), lng=("lng", "mean"), so_don=("order_id", "count"),
            so_don_tre=("tre_thuc_te", "sum"),
        ).reset_index()
        for row in aoi_summary.itertuples(index=False):
            color = "red" if row.so_don_tre else "blue"
            folium.CircleMarker(
                location=[row.lat, row.lng], radius=min(4 + row.so_don * 0.35, 12),
                color=color, fill=True, fill_opacity=0.65,
                tooltip=f"AOI {row.aoi_id} · {row.so_don} đơn · {row.so_don_tre} đơn trễ",
            ).add_to(m)
        folium.LayerControl().add_to(m)
        st_folium(m, use_container_width=True, height=520, returned_objects=[])
        st.caption("Chấm xanh: AOI không có đơn trễ quan sát; chấm đỏ: AOI có ít nhất một đơn trễ. Vị trí là tọa độ đơn trung bình theo AOI.")

with right:
    st.subheader("Đơn cần giao trong lựa chọn")
    display = filtered[["order_id", "aoi_id", "courier_id", "accept_time", "delivery_time", "tre_thuc_te"]].copy()
    display["Trạng thái"] = display["tre_thuc_te"].map({True: "Trễ", False: "Đúng hạn"})
    display = display.rename(columns={
        "order_id": "Mã đơn", "aoi_id": "AOI", "courier_id": "Shipper",
        "accept_time": "Nhận lúc", "delivery_time": "Giao lúc",
    }).drop(columns=["tre_thuc_te"])
    st.dataframe(display, use_container_width=True, height=460, hide_index=True)

st.subheader("Thông tin dữ liệu")
info1, info2, info3 = st.columns(3)
info1.write(f"**Trạm:** {int(data['region_id'].mode().iloc[0])}")
info2.write(f"**Toàn bộ mẫu:** {len(data):,} đơn · {data['courier_id'].nunique()} shipper · {data['aoi_id'].nunique()} AOI")
info3.write(f"**Tọa độ không hợp lệ:** {int((~data['toa_do_hop_le']).sum())} đơn")
st.caption("Lưu ý: bộ lọc đợt được chia theo giờ accept_time để phục vụ demo giao diện; mốc đợt vận hành chính thức sẽ lấy theo tham số/hàm tích hợp của nhóm.")
