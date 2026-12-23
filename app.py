import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta
import requests

st.set_page_config(
    page_title="IchiSmart Pro - Hệ Thống Lọc Cổ Phiếu",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ================= CSS GIAO DIỆN SÁNG RÕ & CHỐNG ĐÈ HEADER =================
st.markdown("""
<style>
    .block-container {
        padding-top: 2.2rem !important;
        padding-bottom: 1.5rem !important;
        max-width: 100% !important;
    }
    html, body, [class*="css"] {
        font-family: 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
    }
    /* Ép nền sáng cho ô nhập liệu và selectbox ngay cả khi bật Dark Mode */
    div[data-baseweb="input"] > div,
    div[data-baseweb="select"] > div {
        background-color: #ffffff !important;
        color: #1e293b !important;
        border: 1px solid #cbd5e1 !important;
        border-radius: 8px !important;
    }
    div[data-baseweb="input"] input,
    div[data-baseweb="select"] span {
        color: #1e293b !important;
        font-weight: 600 !important;
    }
    /* Banner Cảnh báo Thị trường */
    .market-banner {
        padding: 12px 18px;
        border-radius: 10px;
        margin-bottom: 14px;
        font-size: 14.5px;
        line-height: 1.5;
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 10px;
    }
    .banner-danger {
        background: linear-gradient(90deg, #fef2f2 0%, #fee2e2 100%);
        border-left: 6px solid #dc2626;
        color: #991b1b;
        box-shadow: 0 2px 6px rgba(220, 38, 38, 0.12);
    }
    .banner-warning {
        background: linear-gradient(90deg, #fffbeb 0%, #fef3c7 100%);
        border-left: 6px solid #d97706;
        color: #92400e;
        box-shadow: 0 2px 6px rgba(217, 119, 6, 0.12);
    }
    .banner-safe {
        background: linear-gradient(90deg, #ecfdf5 0%, #d1fae5 100%);
        border-left: 6px solid #059669;
        color: #065f46;
        box-shadow: 0 2px 6px rgba(5, 150, 105, 0.12);
    }
    /* Tiêu đề & Nút bấm */
    .main-title {
        font-size: 24px;
        font-weight: 800;
        color: #0284c7;
        margin-bottom: 4px;
    }
    .sub-title {
        font-size: 13.5px;
        color: #475569;
        margin-bottom: 14px;
    }
    div.stButton > button {
        width: 100%;
        border-radius: 8px;
        font-weight: 700;
        font-size: 13.5px;
        padding: 8px 6px;
        border: 1px solid #bae6fd;
        background-color: #f0f9ff;
        color: #0369a1;
        transition: all 0.2s ease;
    }
    div.stButton > button:hover {
        background-color: #e0f2fe;
        border-color: #0284c7;
        color: #0c4a6e;
    }
    /* Thẻ chỉ số & Bảng thống kê */
    .stat-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 13px;
        background-color: #ffffff;
        border-radius: 8px;
        overflow: hidden;
        box-shadow: 0 1px 4px rgba(0,0,0,0.06);
    }
    .stat-table th {
        background-color: #0284c7;
        color: #ffffff;
        padding: 8px 10px;
        text-align: left;
        font-weight: 700;
    }
    .stat-table td {
        padding: 7px 10px;
        border-bottom: 1px solid #f1f5f9;
        color: #1e293b;
    }
    .stat-table tr:nth-child(even) {
        background-color: #f8fafc;
    }
    .badge-buy {
        background-color: #dcfce7;
        color: #15803d;
        padding: 2px 8px;
        border-radius: 12px;
        font-weight: 700;
        font-size: 12px;
    }
    .badge-bounce {
        background-color: #e0e7ff;
        color: #3730a3;
        padding: 2px 8px;
        border-radius: 12px;
        font-weight: 700;
        font-size: 12px;
    }
    .badge-watch {
        background-color: #fef3c7;
        color: #b45309;
        padding: 2px 8px;
        border-radius: 12px;
        font-weight: 700;
        font-size: 12px;
    }
    .badge-sell {
        background-color: #fee2e2;
        color: #b91c1c;
        padding: 2px 8px;
        border-radius: 12px;
        font-weight: 700;
        font-size: 12px;
    }
</style>
""", unsafe_allow_html=True)

# ================= HÀM ĐỊNH DẠNG SỐ CHUẨN VIỆT NAM =================
def fmt_vn(val, decimals=2):
    if val is None or pd.isna(val):
        return "-"
    s = f"{val:,.{decimals}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")

# ================= TẢI DỮ LIỆU TỪ API VNDIRECT / DNSE =================
@st.cache_data(ttl=300)
def fetch_stock_data(symbol, resolution="D", days=650):
    end_ts = int(datetime.now().timestamp())
    start_ts = int((datetime.now() - timedelta(days=days)).timestamp())
    url = f"https://dchart-api.vndirect.com.vn/dchart/history?resolution={resolution}&symbol={symbol.upper()}&from={start_ts}&to={end_ts}"
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        res = requests.get(url, headers=headers, timeout=8)
        data = res.json()
        if data.get("s") == "ok" and len(data.get("t", [])) > 0:
            df = pd.DataFrame({
                "time": pd.to_datetime(data["t"], unit="s"),
                "open": [float(x) for x in data["o"]],
                "high": [float(x) for x in data["h"]],
                "low": [float(x) for x in data["l"]],
                "close": [float(x) for x in data["c"]],
                "volume": [float(x) for x in data["v"]]
            })
            df = df.sort_values("time").reset_index(drop=True)
            return df
    except Exception:
        pass
    return pd.DataFrame()

# ================= TÍNH TOÁN CHỈ BÁO ICHISMART & BOLLINGER MTF =================
def calc_indicators(df):
    if df.empty or len(df) < 30:
        return df
    df = df.copy()

    # Đường Ichimoku Smart Pro: 65, 129, 234 (trung bình đỉnh-đáy)
    df["ichi_65"] = (df["high"].rolling(65, min_periods=1).max() + df["low"].rolling(65, min_periods=1).min()) / 2
    df["ichi_129"] = (df["high"].rolling(129, min_periods=1).max() + df["low"].rolling(129, min_periods=1).min()) / 2
    df["ichi_234"] = (df["high"].rolling(234, min_periods=1).max() + df["low"].rolling(234, min_periods=1).min()) / 2

    # MA20 & MA200
    df["ma20"] = df["close"].rolling(20, min_periods=1).mean()
    df["ma200"] = df["close"].rolling(200, min_periods=1).mean()
    df["vol_ma20"] = df["volume"].rolling(20, min_periods=1).mean()

    # Bollinger Bands (20, 2)
    std20 = df["close"].rolling(20, min_periods=1).std().fillna(0)
    df["bb_m"] = df["ma20"]
    df["bb_u"] = df["bb_m"] + 2 * std20
    df["bb_l"] = df["bb_m"] - 2 * std20

    # RSI (14)
    delta = df["close"].diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1/14, min_periods=14, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1/14, min_periods=14, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    df["rsi"] = (100 - (100 / (1 + rs))).fillna(50)

    # MACD (12, 26, 9)
    ema12 = df["close"].ewm(span=12, adjust=False).mean()
    ema26 = df["close"].ewm(span=26, adjust=False).mean()
    df["macd"] = ema12 - ema26
    df["macd_signal"] = df["macd"].ewm(span=9, adjust=False).mean()
    df["macd_hist"] = df["macd"] - df["macd_signal"]

    # Phân kỳ dương RSI (PK Dương ▲): Giá tạo đáy thấp hơn nhưng RSI tạo đáy cao hơn trong 10-15 phiên
    df["pk_duong"] = False
    if len(df) >= 15:
        for i in range(12, len(df)):
            recent_low = df["low"].iloc[i-5:i+1].min()
            prev_low = df["low"].iloc[i-14:i-5].min()
            recent_rsi = df["rsi"].iloc[i-5:i+1].min()
            prev_rsi = df["rsi"].iloc[i-14:i-5].min()
            if recent_low <= prev_low * 1.005 and recent_rsi > prev_rsi + 2.5 and df["rsi"].iloc[i] < 45:
                df.loc[df.index[i], "pk_duong"] = True

    return df

def get_mtf_bollinger(symbol):
    df_d = calc_indicators(fetch_stock_data(symbol, "D", 500))
    df_w = calc_indicators(fetch_stock_data(symbol, "W", 1500))
    df_m = calc_indicators(fetch_stock_data(symbol, "M", 3500))

    res = {
        "d_l": None, "d_u": None, "d_m": None, "d_status": "Bình thường",
        "w_l": None, "w_u": None, "w_status": "Bình thường",
        "m_l": None, "m_u": None, "m_status": "Bình thường",
        "macd_d": "-", "macd_w": "-", "macd_m": "-"
    }

    if not df_d.empty:
        r = df_d.iloc[-1]
        res["d_l"], res["d_u"], res["d_m"] = r["bb_l"], r["bb_u"], r["bb_m"]
        if r["high"] >= r["bb_u"] * 0.995:
            res["d_status"] = "Chạm biên trên D"
        elif r["low"] <= r["bb_l"] * 1.008:
            res["d_status"] = "Chạm/Thủng biên dưới D"
        res["macd_d"] = "Tăng (Trên Signal)" if r["macd"] > r["macd_signal"] else "Giảm (Dưới Signal)"

    if not df_w.empty:
        r = df_w.iloc[-1]
        res["w_l"], res["w_u"] = r["bb_l"], r["bb_u"]
        if r["high"] >= r["bb_u"] * 0.995:
            res["w_status"] = "Chạm biên trên W"
        elif r["low"] <= r["bb_l"] * 1.008:
            res["w_status"] = "Chạm biên dưới W"
        res["macd_w"] = "Tăng (Trên Signal)" if r["macd"] > r["macd_signal"] else "Giảm (Dưới Signal)"

    if not df_m.empty:
        r = df_m.iloc[-1]
        res["m_l"], res["m_u"] = r["bb_l"], r["bb_u"]
        if r["high"] >= r["bb_u"] * 0.995:
            res["m_status"] = "Chạm biên trên M"
        elif r["low"] <= r["bb_l"] * 1.008:
            res["m_status"] = "Chạm biên dưới M"
        res["macd_m"] = "Tăng (Trên Signal)" if r["macd"] > r["macd_signal"] else "Giảm (Dưới Signal)"

    return df_d, res

def predict_crossover(df, col_fast, col_slow):
    if len(df) < 5:
        return "Chưa đủ dữ liệu"
    diff_now = df[col_fast].iloc[-1] - df[col_slow].iloc[-1]
    diff_prev = df[col_fast].iloc[-4] - df[col_slow].iloc[-4]
    slope = (diff_now - diff_prev) / 3.0
    if diff_now > 0:
        if slope >= 0:
            return "Xu hướng TĂNG mở rộng"
        bars = int(abs(diff_now / slope)) if abs(slope) > 1e-5 else 99
        return f"Đang TĂNG (Dự báo cắt xuống ~{min(bars, 60)}p)"
    else:
        if slope <= 0:
            return "Xu hướng GIẢM mở rộng"
        bars = int(abs(diff_now / slope)) if abs(slope) > 1e-5 else 99
        return f"Đang GIẢM (Dự báo cắt lên ~{min(bars, 60)}p)"

# ================= 1. BANNER CẢNH BÁO RỦI RO THỊ TRƯỜNG CHUNG (VN-INDEX) =================
def render_vnindex_banner():
    df_vni = calc_indicators(fetch_stock_data("VNINDEX", "D", 450))
    if df_vni.empty or len(df_vni) < 20:
        st.markdown("""
        <div class="market-banner banner-warning">
            <div><b>⚠️ THỊ TRƯỜNG CHUNG (VN-INDEX):</b> Không tải được dữ liệu VN-Index theo thời gian thực. Khuyến nghị quản trị rủi ro chặt chẽ, duy trì tỷ trọng an toàn.</div>
        </div>
        """, unsafe_allow_html=True)
        return "UNKNOWN"

    last = df_vni.iloc[-1]
    prev = df_vni.iloc[-2]
    vni_close = last["close"]
    vni_chg = vni_close - prev["close"]
    vni_pct = (vni_chg / prev["close"]) * 100
    ma20 = last["ma20"]
    ma200 = last["ma200"]
    # Tính thanh khoản VN-Index (Nghìn Tỷ)
    liq_ty = (last["volume"] * vni_close) / 1e9 if last["volume"] > 1e6 else last["volume"] / 1e3

    if vni_close < ma20 and vni_close < ma200:
        regime = "DOWNTREND"
        st.markdown(f"""
        <div class="market-banner banner-danger">
            <div>
                <b>🚨 CẢNH BÁO RỦI RO CAO (DOWNTREND):</b> VN-Index đạt <b>{fmt_vn(vni_close)}</b> ({fmt_vn(vni_chg)} điểm | {fmt_vn(vni_pct)}%) — Nằm dưới cả <b>MA20 ({fmt_vn(ma20)})</b> và <b>MA200 ({fmt_vn(ma200)})</b>.<br>
                👉 <b>Khuyến nghị hành động:</b> Hạ tỷ trọng cổ phiếu về mức phòng thủ <b>20% – 30% NAV</b>, ngưng mua đuổi breakout, ưu tiên chế độ <b>🛡️ Bắt Đáy Hồi T+</b> khi có tín hiệu quá bán.
            </div>
            <div style="text-align:right; font-weight:700;">Thanh khoản: {fmt_vn(liq_ty, 1)} Nghìn Tỷ</div>
        </div>
        """, unsafe_allow_html=True)
    elif vni_close < ma20:
        regime = "WEAK"
        st.markdown(f"""
        <div class="market-banner banner-warning">
            <div>
                <b>⚠️ THỊ TRƯỜNG SUY YẾU NGẮN HẠN:</b> VN-Index đạt <b>{fmt_vn(vni_close)}</b> ({fmt_vn(vni_chg)} điểm | {fmt_vn(vni_pct)}%) — Đã mất mốc <b>MA20 ({fmt_vn(ma20)})</b> (MA200: {fmt_vn(ma200)}).<br>
                👉 <b>Khuyến nghị hành động:</b> Hạ tỷ trọng xuống <b>20% – 30% NAV</b>, cơ cấu danh mục yếu và chỉ giải ngân thăm dò tại vùng hỗ trợ hoặc chế độ <b>🛡️ Bắt Đáy Hồi T+</b>.
            </div>
            <div style="text-align:right; font-weight:700;">Thanh khoản: {fmt_vn(liq_ty, 1)} Nghìn Tỷ</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        regime = "UPTREND"
        st.markdown(f"""
        <div class="market-banner banner-safe">
            <div>
                <b>✅ THỊ TRƯỜNG TÍCH CỰC (UPTREND):</b> VN-Index đạt <b>{fmt_vn(vni_close)}</b> (+{fmt_vn(vni_chg)} điểm | +{fmt_vn(vni_pct)}%) — Giữ vững trên <b>MA20 ({fmt_vn(ma20)})</b> và <b>MA200 ({fmt_vn(ma200)})</b>.<br>
                👉 <b>Khuyến nghị hành động:</b> Có thể duy trì tỷ trọng <b>60% – 80% NAV</b>, ưu tiên <b>⚡ Lướt T+</b>, <b>🎯 Săn Điểm Nổ</b> và <b>📈 Cơ Sở VIP</b>.
            </div>
            <div style="text-align:right; font-weight:700;">Thanh khoản: {fmt_vn(liq_ty, 1)} Nghìn Tỷ</div>
        </div>
        """, unsafe_allow_html=True)
    return regime

market_regime = render_vnindex_banner()

# ================= HEADER & THANH CHỌN 5 CHẾ ĐỘ =================
st.markdown('<div class="main-title">📊 ICHISMART PRO — HỆ THỐNG PHÂN TÍCH & LỌC CỔ PHIẾU ĐA KHUNG</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Kết hợp Ichimoku Smart (65 – 129 – 234), Bollinger Bands Đa Khung (D/W/M), RSI Phân Kỳ & Dòng Tiền</div>', unsafe_allow_html=True)

if "active_mode" not in st.session_state:
    st.session_state.active_mode = "🛡️ Bắt Đáy Hồi T+" if market_regime in ["DOWNTREND", "WEAK"] else "⚡ Lướt T+"

c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    if st.button("⚡ Lướt T+"):
        st.session_state.active_mode = "⚡ Lướt T+"
with c2:
    if st.button("🎯 Săn Điểm Nổ"):
        st.session_state.active_mode = "🎯 Săn Điểm Nổ"
with c3:
    if st.button("📈 Cơ Sở VIP"):
        st.session_state.active_mode = "📈 Cơ Sở VIP"
with c4:
    if st.button("🔥 Phái Sinh"):
        st.session_state.active_mode = "🔥 Phái Sinh"
with c5:
    if st.button("🛡️ Bắt Đáy Hồi T+"):
        st.session_state.active_mode = "🛡️ Bắt Đáy Hồi T+"

mode = st.session_state.active_mode

# Thông tin quy tắc chiến lược đang chọn
mode_descriptions = {
    "⚡ Lướt T+": "<b>Chế độ ⚡ Lướt T+:</b> Tìm cổ phiếu vượt MA20 & Ichi 65, RSI 50–70, thanh khoản bùng nổ > 120% MA20. Chốt lời +7% đến +10%, cắt lỗ -4%.",
    "🎯 Săn Điểm Nổ": "<b>Chế độ 🎯 Săn Điểm Nổ (Tại nền):</b> Lọc cổ phiếu tích lũy chặt biên độ hẹp (< 8%) đủ nền 20 phiên trên MA20, chờ phiên bùng nổ dòng tiền.",
    "📈 Cơ Sở VIP": "<b>Chế độ 📈 Cơ Sở VIP:</b> Cổ phiếu xu hướng trung-dài hạn mạnh, nằm trên cả 3 đường Ichi 65, 129, 234 và MACD Ngày/Tuần đồng thuận tăng.",
    "🔥 Phái Sinh": "<b>Chế độ 🔥 Phái Sinh (VN30F1M / VN30):</b> Theo dõi động lượng ngắn hạn so với Ichi 65, RSI và điểm đảo chiều biên Bollinger.",
    "🛡️ Bắt Đáy Hồi T+": "<b>Chế độ 🛡️ Bắt Đáy Hồi T+ (Chuyên trị Downtrend / Thị trường yếu):</b><br>• <b>Điều kiện MUA:</b> Giá nhúng chạm/thủng biên dưới BB Ngày (<code>Low ≤ BB_Lower_D × 1,008</code>), quá bán (<code>RSI &lt; 38</code>) hoặc có <b>Phân kỳ dương RSI (PK Dương ▲)</b>, kèm <b>nến xanh rút chân (Close &gt; Open)</b> và lực cầu bắt đáy (<code>Volume ≥ 85% MA20</code>).<br>• <b>Điều kiện BÁN tự động:</b> Chốt lời ngắn gọn khi giá hồi chạm đường giữa <b>BB20 (MA20 Ngày)</b> hoặc đạt <b>+6%</b>; cắt lỗ dứt khoát tại <b>-3,5%</b> nếu nhịp hồi thất bại."
}
st.info(mode_descriptions[mode], icon="📌")

# ================= THANH NHẬP MÃ & BỘ LỌC NHANH =================
DEFAULT_WATCHLIST = [
    "HPG", "SSI", "VND", "VCI", "HCM", "MBB", "TCB", "CTG", "STB", "VPB",
    "ACB", "MWG", "FPT", "DIG", "DXG", "PDR", "NVL", "HSG", "NKG", "PVD",
    "PVS", "GEX", "VIX", "DBC", "FRT", "KBC", "SZC", "VHM", "VIC", "MSN"
]

col_in1, col_in2, col_in3 = st.columns([2, 3, 2])
with col_in1:
    selected_symbol = st.text_input("🔍 Nhập mã cổ phiếu phân tích chi tiết:", value="HPG").strip().upper()
with col_in2:
    custom_list_str = st.text_input(
        "📋 Danh sách mã quét bộ lọc (cách nhau dấu phẩy):",
        value=", ".join(DEFAULT_WATCHLIST[:15])
    )
with col_in3:
    only_signal = st.selectbox("🎯 Lọc hiển thị bảng quét:", ["Tất cả mã trong danh sách", "Chỉ hiện mã ĐẠT ĐIỀU KIỆN MUA"])

# ================= HÀM ĐÁNH GIÁ TÍN HIỆU TỪNG MÃ =================
def evaluate_stock(symbol, active_mode):
    df_d, mtf = get_mtf_bollinger(symbol)
    if df_d.empty or len(df_d) < 25:
        return None

    last = df_d.iloc[-1]
    prev = df_d.iloc[-2]
    c = last["close"]
    o = last["open"]
    h = last["high"]
    l = last["low"]
    vol = last["volume"]
    vol_ma20 = last["vol_ma20"]
    rsi = last["rsi"]
    pk_duong = last["pk_duong"]
    bb_l_d = last["bb_l"]
    bb_m_d = last["bb_m"]
    bb_u_d = last["bb_u"]
    i65 = last["ichi_65"]
    i129 = last["ichi_129"]
    i234 = last["ichi_234"]

    chg_pct = ((c - prev["close"]) / prev["close"]) * 100
    vol_ratio = (vol / vol_ma20 * 100) if vol_ma20 > 0 else 0

    # Kiểm tra độ dài tích lũy nền 20 phiên
    recent20 = df_d.tail(20)
    range20_pct = ((recent20["high"].max() - recent20["low"].min()) / recent20["low"].min()) * 100
    base_status = "Đủ nền 20/20p • Sẵn sàng nổ" if range20_pct <= 9.5 else f"Biên độ 20p: {fmt_vn(range20_pct, 1)}%"

    # Điều kiện chế độ 5: 🛡️ Bắt Đáy Hồi T+
    cond_bb_touch = l <= bb_l_d * 1.008
    cond_rsi_oversold = (rsi < 38) or bool(pk_duong)
    cond_green_hammer = c > o
    cond_vol_dip = vol >= 0.85 * vol_ma20
    is_bounce_buy = cond_bb_touch and cond_rsi_oversold and cond_green_hammer and cond_vol_dip

    # Mức chốt lời & cắt lỗ tự động cho Bắt Đáy Hồi T+
    tp_bb_pct = ((bb_m_d - c) / c) * 100 if c > 0 else 0
    tp_price_6 = c * 1.06
    tp_target_price = min(bb_m_d, tp_price_6) if bb_m_d > c else tp_price_6
    tp_target_pct = ((tp_target_price - c) / c) * 100
    sl_price = c * (1 - 0.035)

    # Đánh giá tín hiệu theo chế độ đang chọn
    signal_label = "THEO DÕI"
    signal_reason = "Chưa đạt đủ tiêu chí"
    is_match = False

    if active_mode == "🛡️ Bắt Đáy Hồi T+":
        if is_bounce_buy:
            is_match = True
            signal_label = "MUA BẮT ĐÁY T+"
            pk_txt = " + PK Dương ▲" if pk_duong else ""
            signal_reason = f"Chạm biên dưới BB ({fmt_vn(bb_l_d)}), RSI={fmt_vn(rsi,1)}{pk_txt}, Nến xanh rút chân, Vol={fmt_vn(vol_ratio,0)}% MA20"
        elif cond_bb_touch and cond_rsi_oversold:
            signal_label = "CHỜ NẾN XANH/VOL"
            signal_reason = f"Đã quá bán (RSI {fmt_vn(rsi,1)}) tại biên dưới BB, chờ nến xanh Close>Open & Vol≥85%"
        else:
            signal_reason = f"RSI {fmt_vn(rsi,1)} | Cách biên dưới BB {fmt_vn((l - bb_l_d)/bb_l_d*100, 1)}%"

    elif active_mode == "⚡ Lướt T+":
        if c > bb_m_d and c > i65 and 48 <= rsi <= 72 and vol_ratio >= 115:
            is_match = True
            signal_label = "MUA LƯỚT T+"
            signal_reason = f"Vượt MA20 & Ichi 65, RSI={fmt_vn(rsi,1)}, Vol={fmt_vn(vol_ratio,0)}% MA20"
        else:
            signal_reason = f"Giá {'trên' if c > bb_m_d else 'dưới'} MA20, Vol={fmt_vn(vol_ratio,0)}%"

    elif active_mode == "🎯 Săn Điểm Nổ":
        if range20_pct <= 9.5 and c >= bb_m_d * 0.99:
            is_match = True
            signal_label = "SĂN ĐIỂM NỔ"
            signal_reason = f"{base_status}, RSI={fmt_vn(rsi,1)}"
        else:
            signal_reason = base_status

    elif active_mode == "📈 Cơ Sở VIP":
        if c > i65 and c > i129 and c > i234 and mtf["macd_d"].startswith("Tăng"):
            is_match = True
            signal_label = "MUA CƠ SỞ VIP"
            signal_reason = "Trên cả 3 đường Ichi 65/129/234 & MACD Ngày tăng"
        else:
            signal_reason = "Chưa đồng thuận trên 3 đường Ichi & MACD"

    elif active_mode == "🔥 Phái Sinh":
        if c > i65 and rsi > 52:
            is_match = True
            signal_label = "LONG / TÍCH CỰC"
            signal_reason = f"Trên Ichi 65 ({fmt_vn(i65)}), RSI={fmt_vn(rsi,1)}"
        elif c < i65 and rsi < 48:
            is_match = True
            signal_label = "SHORT / SUY YẾU"
            signal_reason = f"Dưới Ichi 65 ({fmt_vn(i65)}), RSI={fmt_vn(rsi,1)}"

    bb_mtf_str = (
        f"D-{fmt_vn(mtf['d_l'])}/{fmt_vn(mtf['d_u'])}; "
        f"W-{fmt_vn(mtf['w_l'])}/{fmt_vn(mtf['w_u'])}; "
        f"M-{fmt_vn(mtf['m_l'])}/{fmt_vn(mtf['m_u'])}"
    )
    bb_touch_summary = f"{mtf['d_status']} | {mtf['w_status']} | {mtf['m_status']}"

    return {
        "symbol": symbol,
        "df_d": df_d,
        "mtf": mtf,
        "close": c,
        "chg_pct": chg_pct,
        "rsi": rsi,
        "pk_duong": "PK Dương ▲" if pk_duong else "Không",
        "vol_ratio": vol_ratio,
        "bb_mtf_str": bb_mtf_str,
        "bb_touch_summary": bb_touch_summary,
        "signal_label": signal_label,
        "signal_reason": signal_reason,
        "is_match": is_match,
        "tp_target_price": tp_target_price,
        "tp_target_pct": tp_target_pct,
        "bb_m_d": bb_m_d,
        "sl_price": sl_price,
        "base_status": base_status
    }

# ================= BẢNG QUÉT DANH SÁCH CỔ PHIẾU =================
symbols_to_scan = [s.strip().upper() for s in custom_list_str.split(",") if s.strip()]
if selected_symbol and selected_symbol not in symbols_to_scan:
    symbols_to_scan.insert(0, selected_symbol)

scan_results = []
with st.spinner("Đang quét dữ liệu đa khung thời gian (D / W / M)..."):
    for sym in symbols_to_scan:
        item = evaluate_stock(sym, mode)
        if item:
            if only_signal == "Chỉ hiện mã ĐẠT ĐIỀU KIỆN MUA" and not item["is_match"]:
                continue
            scan_results.append(item)

st.markdown(f"### 📋 Bảng Lọc Tín Hiệu — Chế Độ: {mode}")
if scan_results:
    rows_html = ""
    for r in scan_results:
        badge_cls = "badge-buy"
        if "BẮT ĐÁY" in r["signal_label"]:
            badge_cls = "badge-bounce"
        elif "CHỜ" in r["signal_label"] or "THEO DÕI" in r["signal_label"]:
            badge_cls = "badge-watch"
        elif "SHORT" in r["signal_label"]:
            badge_cls = "badge-sell"

        chg_color = "#16a34a" if r["chg_pct"] >= 0 else "#dc2626"
        tp_sl_col = (
            f"TP: <b>{fmt_vn(r['tp_target_price'])}</b> (+{fmt_vn(r['tp_target_pct'],1)}% / BB20: {fmt_vn(r['bb_m_d'])}) | "
            f"SL: <b style='color:#dc2626'>{fmt_vn(r['sl_price'])}</b> (-3,5%)"
            if mode == "🛡️ Bắt Đáy Hồi T+" else r["base_status"]
        )
        rows_html += f"""
        <tr>
            <td><b>{r['symbol']}</b></td>
            <td style="color:{chg_color}; font-weight:700;">{fmt_vn(r['close'])} ({fmt_vn(r['chg_pct'])}%)</td>
            <td><span class="{badge_cls}">{r['signal_label']}</span></td>
            <td><b>{fmt_vn(r['rsi'], 1)}</b> ({r['pk_duong']})</td>
            <td>{fmt_vn(r['vol_ratio'], 0)}%</td>
            <td style="font-size:12px;">{r['bb_mtf_str']}<br><span style="color:#0369a1;">{r['bb_touch_summary']}</span></td>
            <td style="font-size:12px;">{r['signal_reason']}<br><span style="color:#475569;">{tp_sl_col}</span></td>
        </tr>
        """

    st.markdown(f"""
    <div style="overflow-x:auto; margin-bottom:18px;">
        <table class="stat-table">
            <thead>
                <tr>
                    <th>Mã CP</th>
                    <th>Giá / %</th>
                    <th>Tín Hiệu</th>
                    <th>RSI / Phân Kỳ</th>
                    <th>Vol / MA20</th>
                    <th>Bollinger (D / W / M) & Trạng Thái Chạm Biên</th>
                    <th>Chi Tiết Điều Kiện & Mục Tiêu Chốt Lời / Cắt Lỗ</th>
                </tr>
            </thead>
            <tbody>
                {rows_html}
            </tbody>
        </table>
    </div>
    """, unsafe_allow_html=True)
else:
    st.warning("Không có mã nào thỏa mãn bộ lọc hiện tại. Bạn có thể chuyển sang 'Tất cả mã trong danh sách' hoặc thêm mã mới.")

# ================= PHÂN TÍCH CHI TIẾT MÃ ĐƯỢC CHỌN (BIỂU ĐỒ + BẢNG 17 CHỈ SỐ) =================
detail = evaluate_stock(selected_symbol, mode)
if detail and not detail["df_d"].empty:
    df_plot = detail["df_d"].tail(140).copy()
    mtf = detail["mtf"]
    last = df_plot.iloc[-1]

    st.markdown(f"### 📈 Phân Tích Kỹ Thuật Chuyên Sâu: {selected_symbol}")
    col_chart, col_stats = st.columns([7, 3])

    with col_chart:
        fig = make_subplots(
            rows=3, cols=1,
            shared_xaxes=True,
            vertical_spacing=0.04,
            row_heights=[0.60, 0.20, 0.20]
        )

        # Nến giá
        fig.add_trace(go.Candlestick(
            x=df_plot["time"],
            open=df_plot["open"],
            high=df_plot["high"],
            low=df_plot["low"],
            close=df_plot["close"],
            name="Giá",
            increasing_line_color="#16a34a",
            decreasing_line_color="#dc2626"
        ), row=1, col=1)

        # Bollinger Bands Ngày
        fig.add_trace(go.Scatter(x=df_plot["time"], y=df_plot["bb_u"], name="BB Trên (D)", line=dict(color="#38bdf8", width=1, dash="dot")), row=1, col=1)
        fig.add_trace(go.Scatter(x=df_plot["time"], y=df_plot["bb_m"], name="BB Giữa / MA20", line=dict(color="#f59e0b", width=1.4)), row=1, col=1)
        fig.add_trace(go.Scatter(x=df_plot["time"], y=df_plot["bb_l"], name="BB Dưới (D)", line=dict(color="#38bdf8", width=1, dash="dot")), row=1, col=1)

        # Các đường Ichimoku Smart 65, 129, 234 (234 đậm nhất -> 129 -> 65)
        fig.add_trace(go.Scatter(x=df_plot["time"], y=df_plot["ichi_65"], name="Ichi 65", line=dict(color="#10b981", width=1.6)), row=1, col=1)
        fig.add_trace(go.Scatter(x=df_plot["time"], y=df_plot["ichi_129"], name="Ichi 129", line=dict(color="#7c3aed", width=2.2)), row=1, col=1)
        fig.add_trace(go.Scatter(x=df_plot["time"], y=df_plot["ichi_234"], name="Ichi 234", line=dict(color="#1e3a8a", width=3.0)), row=1, col=1)

        # Vẽ vùng Chốt lời & Cắt lỗ Bắt Đáy Hồi T+ trên biểu đồ
        if mode == "🛡️ Bắt Đáy Hồi T+":
            fig.add_hline(y=detail["tp_target_price"], line_dash="dash", line_color="#16a34a", annotation_text=f"TP Hồi: {fmt_vn(detail['tp_target_price'])}", row=1, col=1)
            fig.add_hline(y=detail["sl_price"], line_dash="dash", line_color="#dc2626", annotation_text=f"SL -3,5%: {fmt_vn(detail['sl_price'])}", row=1, col=1)

        # Khối lượng
        vol_colors = ["#16a34a" if c >= o else "#dc2626" for c, o in zip(df_plot["close"], df_plot["open"])]
        fig.add_trace(go.Bar(x=df_plot["time"], y=df_plot["volume"], name="Khối lượng", marker_color=vol_colors), row=2, col=1)
        fig.add_trace(go.Scatter(x=df_plot["time"], y=df_plot["vol_ma20"], name="Vol MA20", line=dict(color="#0284c7", width=1.5)), row=2, col=1)

        # RSI (14) + Vùng quá bán 38
        fig.add_trace(go.Scatter(x=df_plot["time"], y=df_plot["rsi"], name="RSI (14)", line=dict(color="#7c3aed", width=1.8)), row=3, col=1)
        fig.add_hline(y=70, line_dash="dot", line_color="#dc2626", row=3, col=1)
        fig.add_hline(y=38, line_dash="dash", line_color="#16a34a", annotation_text="Quá bán 38", row=3, col=1)

        fig.update_layout(
            height=680,
            margin=dict(l=10, r=10, t=25, b=10),
            plot_bgcolor="#ffffff",
            paper_bgcolor="#ffffff",
            font=dict(color="#1e293b", size=12),
            xaxis_rangeslider_visible=False,
            legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="left", x=0)
        )
        fig.update_xaxes(showgrid=True, gridcolor="#f1f5f9")
        fig.update_yaxes(showgrid=True, gridcolor="#f1f5f9")
        st.plotly_chart(fig, use_container_width=True)

    with col_stats:
        cross_65_129 = predict_crossover(detail["df_d"], "ichi_65", "ichi_129")
        cross_129_234 = predict_crossover(detail["df_d"], "ichi_129", "ichi_234")
        cross_65_234 = predict_crossover(detail["df_d"], "ichi_65", "ichi_234")
        avg_vol_1p = detail["df_d"]["volume"].tail(20).mean()

        stats_rows = [
            ("Giá hiện tại", f"{fmt_vn(last['close'])} ({fmt_vn(detail['chg_pct'])}%)"),
            ("Tín hiệu chế độ", detail["signal_label"]),
            ("Mục tiêu Chốt lời (TP)", f"{fmt_vn(detail['tp_target_price'])} (+{fmt_vn(detail['tp_target_pct'],1)}% / BB20: {fmt_vn(detail['bb_m_d'])})"),
            ("Điểm Cắt lỗ (SL -3,5%)", f"{fmt_vn(detail['sl_price'])}"),
            ("Ichi 65 / 129 / 234", f"{fmt_vn(last['ichi_65'])} / {fmt_vn(last['ichi_129'])} / {fmt_vn(last['ichi_234'])}"),
            ("Dự báo cắt 65 vs 129", cross_65_129),
            ("Dự báo cắt 129 vs 234", cross_129_234),
            ("Dự báo cắt 65 vs 234", cross_65_234),
            ("RSI (14) & Phân kỳ", f"{fmt_vn(last['rsi'], 1)} — {detail['pk_duong']}"),
            ("Khối lượng phiên", f"{fmt_vn(last['volume'], 0)} ({fmt_vn(detail['vol_ratio'], 0)}% MA20)"),
            ("KLGD TB 1 phiên (20p)", f"{fmt_vn(avg_vol_1p, 0)} CP"),
            ("Tích lũy nền 20 phiên", detail["base_status"]),
            ("BB Ngày (Dưới / Trên)", f"{fmt_vn(mtf['d_l'])} / {fmt_vn(mtf['d_u'])}"),
            ("BB Tuần (Dưới / Trên)", f"{fmt_vn(mtf['w_l'])} / {fmt_vn(mtf['w_u'])}"),
            ("BB Tháng (Dưới / Trên)", f"{fmt_vn(mtf['m_l'])} / {fmt_vn(mtf['m_u'])}"),
            ("MACD Ngày / Tuần", f"D: {mtf['macd_d']} | W: {mtf['macd_w']}"),
            ("MACD Tháng", mtf["macd_m"])
        ]

        st_html = "".join([f"<tr><td><b>{k}</b></td><td>{v}</td></tr>" for k, v in stats_rows])
        st.markdown(f"""
        <table class="stat-table">
            <thead>
                <tr><th colspan="2">📊 Bảng Thống Kê Kỹ Thuật ({selected_symbol})</th></tr>
            </thead>
            <tbody>{st_html}</tbody>
        </table>
        """, unsafe_allow_html=True)
else:
    st.error(f"Không tìm thấy dữ liệu cho mã {selected_symbol}. Vui lòng kiểm tra lại mã chứng khoán.")
