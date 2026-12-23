import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta
import requests
import warnings

warnings.filterwarnings("ignore")

st.set_page_config(
    page_title="IchiSmart Pro & Bollinger MTF",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Force Light Theme & Clean Vietnamese UI CSS
st.markdown("""
<style>
    :root {
        color-scheme: light !important;
    }
    html, body, [data-testid="stAppViewContainer"], [data-testid="stHeader"], .stApp {
        background-color: #f4f7fb !important;
        color: #1e293b !important;
    }
    .block-container {
        padding-top: 2.2rem !important;
        padding-bottom: 2rem !important;
        padding-left: 1.5rem !important;
        padding-right: 1.5rem !important;
        max-width: 100% !important;
    }
    div[data-baseweb="select"] > div,
    div[data-baseweb="input"] > div,
    input, textarea, select {
        background-color: #ffffff !important;
        color: #0f172a !important;
        border-color: #cbd5e1 !important;
    }
    div[data-baseweb="popover"] ul,
    div[data-baseweb="menu"] {
        background-color: #ffffff !important;
        color: #0f172a !important;
    }
    .main-header {
        background: linear-gradient(135deg, #0ea5e9 0%, #2563eb 100%);
        padding: 16px 22px;
        border-radius: 12px;
        color: #ffffff !important;
        margin-bottom: 14px;
        box-shadow: 0 4px 12px rgba(37, 99, 235, 0.15);
    }
    .main-header h2 {
        margin: 0;
        font-size: 1.45rem;
        font-weight: 700;
        color: #ffffff !important;
    }
    .main-header p {
        margin: 4px 0 0 0;
        font-size: 0.9rem;
        color: #e0f2fe !important;
    }
    .vnindex-card {
        background: #ffffff;
        border: 1px solid #dbeafe;
        border-left: 5px solid #0284c7;
        border-radius: 10px;
        padding: 12px 18px;
        margin-bottom: 12px;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
    }
    .downtrend-banner {
        background: #fffbeb;
        border: 1px solid #fcd34d;
        border-left: 5px solid #d97706;
        border-radius: 10px;
        padding: 12px 18px;
        margin-bottom: 14px;
        color: #92400e !important;
        font-size: 0.92rem;
    }
    .uptrend-banner {
        background: #ecfdf5;
        border: 1px solid #6ee7b7;
        border-left: 5px solid #059669;
        border-radius: 10px;
        padding: 10px 18px;
        margin-bottom: 14px;
        color: #065f46 !important;
        font-size: 0.92rem;
    }
    .filter-box {
        background: #ffffff;
        border: 1px solid #cbd5e1;
        border-left: 4px solid #d97706;
        border-radius: 10px;
        padding: 12px 16px;
        margin-bottom: 12px;
    }
    div.stButton > button {
        width: 100%;
        border-radius: 8px;
        font-weight: 600;
        border: 1px solid #cbd5e1;
        background-color: #ffffff !important;
        color: #1e293b !important;
        padding: 0.5rem 0.4rem;
        transition: all 0.15s ease;
    }
    div.stButton > button:hover {
        border-color: #0284c7;
        color: #0284c7 !important;
        background-color: #f0f9ff !important;
    }
    .section-title {
        font-size: 1.08rem;
        font-weight: 700;
        color: #0369a1;
        background: #e0f2fe;
        padding: 8px 14px;
        border-radius: 8px;
        border-left: 4px solid #0284c7;
        margin: 12px 0 10px 0;
    }
    .stat-table {
        width: 100%;
        border-collapse: collapse;
        background: #ffffff;
        border-radius: 8px;
        overflow: hidden;
        font-size: 0.88rem;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.05);
    }
    .stat-table th {
        background: #0284c7;
        color: #ffffff;
        padding: 9px 10px;
        text-align: left;
        font-weight: 600;
    }
    .stat-table td {
        padding: 7px 10px;
        border-bottom: 1px solid #e2e8f0;
        color: #1e293b;
    }
    .stat-table tr:nth-child(even) {
        background-color: #f8fafc;
    }
    .badge-green {
        background-color: #dcfce7;
        color: #15803d;
        padding: 2px 8px;
        border-radius: 6px;
        font-weight: 600;
        font-size: 0.82rem;
    }
    .badge-red {
        background-color: #fee2e2;
        color: #b91c1c;
        padding: 2px 8px;
        border-radius: 6px;
        font-weight: 600;
        font-size: 0.82rem;
    }
    .badge-amber {
        background-color: #fef3c7;
        color: #b45309;
        padding: 2px 8px;
        border-radius: 6px;
        font-weight: 600;
        font-size: 0.82rem;
    }
    .badge-blue {
        background-color: #e0f2fe;
        color: #0369a1;
        padding: 2px 8px;
        border-radius: 6px;
        font-weight: 600;
        font-size: 0.82rem;
    }
</style>
""", unsafe_allow_html=True)

DEFAULT_WATCHLIST = [
    "HPG", "SSI", "VND", "VIX", "SHS", "HCM", "VCI", "DIG", "DXG", "CEO",
    "NVL", "PDR", "KBC", "SZC", "IDC", "VCG", "HHV", "LCG", "FCN", "CII",
    "MWG", "DGW", "FRT", "MSN", "VNM", "FPT", "CMG", "CTR", "DGC", "DCM",
    "DPM", "CSV", "PVD", "PVS", "BSR", "GAS", "PLX", "TCB", "MBB", "STB",
    "VPB", "ACB", "CTG", "BID", "VCB", "LPB", "HDB", "TPB", "GEX", "HSG", "NKG"
]

def fmt_vn(val, decimals=2):
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return "—"
    s = f"{val:,.{decimals}f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")

@st.cache_data(ttl=300)
def fetch_vndirect_ohlcv(symbol: str, days: int = 800) -> pd.DataFrame:
    end_dt = datetime.now()
    start_dt = end_dt - timedelta(days=days)
    url = (
        f"https://dchart-api.vndirect.com.vn/dchart/history"
        f"?resolution=D&symbol={symbol}&from={int(start_dt.timestamp())}&to={int(end_dt.timestamp())}"
    )
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        resp = requests.get(url, headers=headers, timeout=10)
        data = resp.json()
        if data.get("s") != "ok" or not data.get("t"):
            return pd.DataFrame()
        df = pd.DataFrame({
            "Date": pd.to_datetime(data["t"], unit="s") + timedelta(hours=7),
            "Open": np.array(data["o"], dtype=float),
            "High": np.array(data["h"], dtype=float),
            "Low": np.array(data["l"], dtype=float),
            "Close": np.array(data["c"], dtype=float),
            "Volume": np.array(data["v"], dtype=float),
        })
        df["Date"] = df["Date"].dt.normalize()
        df = df.drop_duplicates(subset=["Date"]).sort_values("Date").reset_index(drop=True)
        return df
    except Exception:
        return pd.DataFrame()

def compute_rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1/period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1/period, min_periods=period, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))

def compute_macd(series: pd.Series):
    ema12 = series.ewm(span=12, adjust=False).mean()
    ema26 = series.ewm(span=26, adjust=False).mean()
    macd = ema12 - ema26
    signal = macd.ewm(span=9, adjust=False).mean()
    hist = macd - signal
    return macd, signal, hist

def compute_bb(series: pd.Series, period: int = 20, mult: float = 2.0):
    mid = series.rolling(period).mean()
    std = series.rolling(period).std(ddof=0)
    upper = mid + mult * std
    lower = mid - mult * std
    return lower, mid, upper

def detect_bullish_rsi_divergence(df: pd.DataFrame, lookback: int = 35) -> bool:
    if len(df) < lookback + 5:
        return False
    sub = df.iloc[-lookback:].copy().reset_index(drop=True)
    lows = sub["Low"].values
    rsis = sub["RSI"].values
    c_low = lows[-1]
    c_rsi = rsis[-1]
    if np.isnan(c_rsi) or c_rsi > 45:
        return False
    pivot_indices = []
    for i in range(2, len(sub) - 4):
        if lows[i] <= lows[i-1] and lows[i] <= lows[i-2] and lows[i] <= lows[i+1] and lows[i] <= lows[i+2]:
            pivot_indices.append(i)
    for idx in reversed(pivot_indices):
        if c_low < lows[idx] * 0.995 and c_rsi > rsis[idx] + 2.0:
            return True
    return False

def forecast_cross_sessions(s1: pd.Series, s2: pd.Series, name1: str, name2: str, lookback: int = 5):
    v1 = s1.dropna()
    v2 = s2.dropna()
    if len(v1) < lookback + 1 or len(v2) < lookback + 1:
        return f"{name1} vs {name2}: Chưa đủ dữ liệu"
    curr_diff = v1.iloc[-1] - v2.iloc[-1]
    slope1 = (v1.iloc[-1] - v1.iloc[-lookback]) / (lookback - 1)
    slope2 = (v2.iloc[-1] - v2.iloc[-lookback]) / (lookback - 1)
    rel_slope = slope1 - slope2

    if abs(curr_diff) < 1e-6:
        return f"{name1} đang giao cắt {name2}"

    if curr_diff < 0:
        if rel_slope > 0:
            sessions = int(np.ceil(abs(curr_diff) / rel_slope))
            if sessions <= 60:
                return f"{name1} dưới {name2} • Dự kiến cắt LÊN sau ~{sessions} phiên (Tín hiệu TĂNG)"
            return f"{name1} dưới {name2} • Đang thu hẹp chậm (>60 phiên)"
        else:
            return f"{name1} dưới {name2} • Tiếp tục phân kỳ GIẢM"
    else:
        if rel_slope < 0:
            sessions = int(np.ceil(abs(curr_diff) / abs(rel_slope)))
            if sessions <= 60:
                return f"{name1} trên {name2} • Dự kiến cắt XUỐNG sau ~{sessions} phiên (Cảnh báo GIẢM)"
            return f"{name1} trên {name2} • Đang duy trì trên (chưa cắt trong 60 phiên)"
        else:
            return f"{name1} trên {name2} • Tiếp tục mở rộng đà TĂNG"

def analyze_symbol(
    symbol: str,
    df_raw: pd.DataFrame,
    dt_rsi_max: float = 35.0,
    dt_vol_min_ratio: float = 1.1,
    require_vol_gt_prev: bool = True
):
    if df_raw is None or len(df_raw) < 250:
        return None
    df = df_raw.copy()

    # Ichimoku & Extended Lines (65, 129, 234)
    df["Tenkan"] = (df["High"].rolling(9).max() + df["Low"].rolling(9).min()) / 2
    df["Kijun"] = (df["High"].rolling(26).max() + df["Low"].rolling(26).min()) / 2
    df["SpanA"] = ((df["Tenkan"] + df["Kijun"]) / 2).shift(26)
    df["SpanB"] = ((df["High"].rolling(52).max() + df["Low"].rolling(52).min()) / 2).shift(26)

    df["Line65"] = (df["High"].rolling(65).max() + df["Low"].rolling(65).min()) / 2
    df["Line129"] = (df["High"].rolling(129).max() + df["Low"].rolling(129).min()) / 2
    df["Line234"] = (df["High"].rolling(234).max() + df["Low"].rolling(234).min()) / 2

    df["MA20"] = df["Close"].rolling(20).mean()
    df["MA50"] = df["Close"].rolling(50).mean()
    df["MA200"] = df["Close"].rolling(200).mean()
    df["VolMA20"] = df["Volume"].rolling(20).mean()

    df["RSI"] = compute_rsi(df["Close"], 14)
    df["MACD"], df["MACD_Sig"], df["MACD_Hist"] = compute_macd(df["Close"])
    df["BB_L"], df["BB_M"], df["BB_U"] = compute_bb(df["Close"], 20, 2.0)

    # Weekly & Monthly Resampling for MTF Bollinger & MACD
    df_idx = df.set_index("Date")
    df_w = df_idx.resample("W-FRI").agg({
        "Open": "first", "High": "max", "Low": "min", "Close": "last", "Volume": "sum"
    }).dropna()
    df_m = df_idx.resample("ME").agg({
        "Open": "first", "High": "max", "Low": "min", "Close": "last", "Volume": "sum"
    }).dropna()

    w_bb_l, w_bb_m, w_bb_u = compute_bb(df_w["Close"], 20, 2.0)
    m_bb_l, m_bb_m, m_bb_u = compute_bb(df_m["Close"], 20, 2.0)

    w_macd, w_sig, _ = compute_macd(df_w["Close"])
    m_macd, m_sig, _ = compute_macd(df_m["Close"])

    last = df.iloc[-1]
    prev = df.iloc[-2]
    c = last["Close"]
    o = last["Open"]
    h = last["High"]
    l = last["Low"]
    pct_chg = (c - prev["Close"]) / prev["Close"] * 100 if prev["Close"] > 0 else 0

    # Bollinger D/W/M values & touch status
    d_l, d_u = last["BB_L"], last["BB_U"]
    wl = w_bb_l.iloc[-1] if len(w_bb_l.dropna()) > 0 else np.nan
    wu = w_bb_u.iloc[-1] if len(w_bb_u.dropna()) > 0 else np.nan
    ml = m_bb_l.iloc[-1] if len(m_bb_l.dropna()) > 0 else np.nan
    mu = m_bb_u.iloc[-1] if len(m_bb_u.dropna()) > 0 else np.nan

    def check_bb_touch(low_v, high_v, close_v, bb_low, bb_up):
        if np.isnan(bb_low) or np.isnan(bb_up):
            return "—"
        if low_v <= bb_low * 1.005 or close_v <= bb_low * 1.005:
            return "Chạm Dưới"
        if high_v >= bb_up * 0.995 or close_v >= bb_up * 0.995:
            return "Chạm Trên"
        return "Trong dải"

    touch_d = check_bb_touch(l, h, c, d_l, d_u)
    touch_w = check_bb_touch(df_w["Low"].iloc[-1], df_w["High"].iloc[-1], df_w["Close"].iloc[-1], wl, wu) if len(df_w) > 0 else "—"
    touch_m = check_bb_touch(df_m["Low"].iloc[-1], df_m["High"].iloc[-1], df_m["Close"].iloc[-1], ml, mu) if len(df_m) > 0 else "—"

    bb_touch_summary = f"D: {touch_d} | W: {touch_w} | M: {touch_m}"
    bb_range_mtf = f"D-{fmt_vn(d_l)}/{fmt_vn(d_u)}; W-{fmt_vn(wl)}/{fmt_vn(wu)}; M-{fmt_vn(ml)}/{fmt_vn(mu)}"

    # MACD D/W/M Trend
    macd_d_trend = "Uptrend" if last["MACD"] > last["MACD_Sig"] else "Downtrend"
    macd_w_trend = "Uptrend" if (len(w_macd) > 0 and w_macd.iloc[-1] > w_sig.iloc[-1]) else "Downtrend"
    macd_m_trend = "Uptrend" if (len(m_macd) > 0 and m_macd.iloc[-1] > m_sig.iloc[-1]) else "Downtrend"
    macd_mtf_str = f"D: {macd_d_trend} | W: {macd_w_trend} | M: {macd_m_trend}"

    # Bullish RSI Divergence
    pk_duong = detect_bullish_rsi_divergence(df)

    # 20-bar base accumulation check
    recent20 = df.iloc[-20:]
    amp20 = (recent20["High"].max() - recent20["Low"].min()) / recent20["Low"].min() * 100
    base_status = "Đủ nền 20/20p • Sẵn sàng nổ" if amp20 <= 12.0 else f"Biên độ nền 20p: {fmt_vn(amp20, 1)}%"

    # T+ Win Probability (5 sessions)
    future_ret = df["Close"].shift(-5) / df["Close"] - 1
    valid_ret = future_ret.dropna()
    prob_t_plus = (valid_ret > 0).mean() * 100 if len(valid_ret) > 20 else 50.0

    # Volume Metrics
    vol_ratio = last["Volume"] / last["VolMA20"] if last["VolMA20"] > 0 else 1.0
    vol_vs_prev = last["Volume"] / prev["Volume"] if prev["Volume"] > 0 else 1.0
    vol_surge_bottom = (vol_ratio >= dt_vol_min_ratio) and (not require_vol_gt_prev or last["Volume"] > prev["Volume"])

    above_kijun = c > last["Kijun"]
    above_cloud = c > max(last["SpanA"], last["SpanB"]) if not np.isnan(last["SpanA"]) else above_kijun

    # Mode 1: Lướt T+
    cond_t_plus = above_kijun and (45 <= last["RSI"] <= 68) and (vol_ratio >= 1.1) and (pct_chg > 0)
    # Mode 2: Săn Điểm Nổ
    cond_breakout = (amp20 <= 12.5) and above_kijun and (vol_ratio >= 1.2)
    # Mode 3: Cơ Sở VIP
    cond_vip = above_cloud and (c > last["MA200"]) and (macd_d_trend == "Uptrend") and (macd_w_trend == "Uptrend")
    # Mode 4: Phái Sinh (Biến động mạnh + xu hướng rõ)
    cond_deriv = (abs(pct_chg) >= 1.5) and (vol_ratio >= 1.2)
    # Mode 5: Bắt Đáy Hồi T+ (Downtrend Bounce + RSI + Khối lượng bắt đáy)
    touch_lower_bb = (l <= d_l * 1.005) or (c <= d_l * 1.005)
    oversold_or_div = (last["RSI"] <= dt_rsi_max) or pk_duong
    bullish_reversal_candle = (c >= o) or ((c - l) > (h - l) * 0.55)
    cond_downtrend_bounce = touch_lower_bb and oversold_or_div and bullish_reversal_candle and vol_surge_bottom

    # Volume status label
    if vol_ratio >= 1.3 and last["Volume"] > prev["Volume"]:
        vol_status = f"Bùng nổ ({fmt_vn(vol_ratio, 2)}x TB20)"
    elif vol_ratio >= 1.0:
        vol_status = f"Cải thiện ({fmt_vn(vol_ratio, 2)}x TB20)"
    else:
        vol_status = f"Thấp ({fmt_vn(vol_ratio, 2)}x TB20)"

    # Trade Plan Calculation (Mode-aware)
    if cond_downtrend_bounce and not above_kijun:
        buy_zone = f"{fmt_vn(l)} – {fmt_vn(c)}"
        tp_price = min(last["BB_M"], c * 1.06) if not np.isnan(last["BB_M"]) else c * 1.06
        sl_price = min(l * 0.985, c * 0.965)
        tp_pct = (tp_price - c) / c * 100
        sl_pct = (sl_price - c) / c * 100
        signal_label = "MUA BẮT ĐÁY (RSI+VOL)"
    elif above_kijun and (cond_t_plus or cond_breakout or cond_vip):
        buy_zone = f"{fmt_vn(last['Kijun'])} – {fmt_vn(c)}"
        tp_price = c * 1.08
        sl_price = c * 0.945
        tp_pct = 8.0
        sl_pct = -5.5
        signal_label = "MUA THEO XU HƯỚNG"
    else:
        buy_zone = f"{fmt_vn(d_l)} – {fmt_vn(last['Kijun'])}"
        tp_price = c * 1.06
        sl_price = c * 0.95
        tp_pct = 6.0
        sl_pct = -5.0
        signal_label = "THEO DÕI / CHỜ ĐIỂM VÀO"

    # Line Cross Forecasts (65, 129, 234)
    cross_65_129 = forecast_cross_sessions(df["Line65"], df["Line129"], "Đường 65", "Đường 129")
    cross_129_234 = forecast_cross_sessions(df["Line129"], df["Line234"], "Đường 129", "Đường 234")
    cross_65_234 = forecast_cross_sessions(df["Line65"], df["Line234"], "Đường 65", "Đường 234")

    return {
        "symbol": symbol,
        "df": df,
        "close": c,
        "pct_chg": pct_chg,
        "volume": last["Volume"],
        "prev_volume": prev["Volume"],
        "vol_ma20": last["VolMA20"],
        "vol_ratio": vol_ratio,
        "vol_vs_prev": vol_vs_prev,
        "vol_status": vol_status,
        "rsi": last["RSI"],
        "kijun": last["Kijun"],
        "tenkan": last["Tenkan"],
        "ma20": last["MA20"],
        "ma200": last["MA200"],
        "line65": last["Line65"],
        "line129": last["Line129"],
        "line234": last["Line234"],
        "bb_touch_summary": bb_touch_summary,
        "bb_range_mtf": bb_range_mtf,
        "macd_mtf_str": macd_mtf_str,
        "pk_duong": pk_duong,
        "base_status": base_status,
        "prob_t_plus": prob_t_plus,
        "cond_t_plus": cond_t_plus,
        "cond_breakout": cond_breakout,
        "cond_vip": cond_vip,
        "cond_deriv": cond_deriv,
        "cond_downtrend_bounce": cond_downtrend_bounce,
        "signal_label": signal_label,
        "buy_zone": buy_zone,
        "tp_price": tp_price,
        "sl_price": sl_price,
        "tp_pct": tp_pct,
        "sl_pct": sl_pct,
        "cross_65_129": cross_65_129,
        "cross_129_234": cross_129_234,
        "cross_65_234": cross_65_234,
    }

# --- HEADER ---
st.markdown("""
<div class="main-header">
    <h2>📈 IchiSmart Pro & Bollinger MTF — Robot Tín Hiệu Chứng Khoán</h2>
    <p>Hệ thống lọc đa khung thời gian (D/W/M) • Ichimoku Mở Rộng (65 – 129 – 234) • Bộ Lọc Bắt Đáy RSI & Khối Lượng</p>
</div>
""", unsafe_allow_html=True)

# --- VN-INDEX MARKET STATUS & DOWNTREND WARNING BANNER ---
df_vni = fetch_vndirect_ohlcv("VNINDEX", days=400)
vni_is_downtrend = False
if not df_vni.empty and len(df_vni) >= 200:
    df_vni["MA20"] = df_vni["Close"].rolling(20).mean()
    df_vni["MA200"] = df_vni["Close"].rolling(200).mean()
    vni_last = df_vni.iloc[-1]
    vni_prev = df_vni.iloc[-2]
    vni_c = vni_last["Close"]
    vni_chg = vni_c - vni_prev["Close"]
    vni_pct = vni_chg / vni_prev["Close"] * 100
    vni_ma20 = vni_last["MA20"]
    vni_ma200 = vni_last["MA200"]
    vni_liq_nghin_ty = (vni_last["Volume"] * vni_c * 1000) / 1e12 if vni_last["Volume"] < 5e6 else (vni_last["Volume"] * 22000) / 1e12
    if vni_liq_nghin_ty < 1 or vni_liq_nghin_ty > 100:
        vni_liq_nghin_ty = vni_last["Volume"] / 45_000_000

    vni_is_downtrend = (vni_c < vni_ma20) or (vni_c < vni_ma200)
    trend_tag = "⚠️ XU HƯỚNG GIẢM / ĐIỀU CHỈNH" if vni_is_downtrend else "✅ XU HƯỚNG TĂNG ỔN ĐỊNH"

    st.markdown(f"""
    <div class="vnindex-card">
        <b>📊 VN-INDEX: {fmt_vn(vni_c)} điểm</b>
        ({'+' if vni_chg >= 0 else ''}{fmt_vn(vni_chg)} | {'+' if vni_pct >= 0 else ''}{fmt_vn(vni_pct)}%)
        &nbsp;•&nbsp; <b>MA20:</b> {fmt_vn(vni_ma20)} &nbsp;•&nbsp; <b>MA200:</b> {fmt_vn(vni_ma200)}
        &nbsp;•&nbsp; <b>Thanh khoản:</b> ~{fmt_vn(vni_liq_nghin_ty, 1)} Nghìn Tỷ
        &nbsp;•&nbsp; <b>Trạng thái:</b> {trend_tag}
    </div>
    """, unsafe_allow_html=True)

    if vni_is_downtrend:
        st.markdown("""
        <div class="downtrend-banner">
            <b>🛡️ CẢNH BÁO THỊ TRƯỜNG CHUNG (VN-INDEX DƯỚI MA20 / MA200):</b>
            Thị trường đang trong pha giảm hoặc suy yếu ngắn hạn, các lệnh mua breakout dễ gặp bẫy bull-trap.
            Khuyến nghị ưu tiên chế độ <b>🛡️ Bắt Đáy Hồi T+</b> (kết hợp RSI quá bán + Khối lượng bắt đáy cải thiện),
            giới hạn giải ngân tối đa <b>20% – 30% NAV</b>, chốt lời chủ động khi hồi chạm <b>MA20 (+4% đến +6%)</b> và cắt lỗ tại <b>-3,5%</b>.
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div class="uptrend-banner">
            <b>🚀 THỊ TRƯỜNG THUẬN LỢI (VN-INDEX TRÊN MA20 & MA200):</b>
            Dòng tiền ủng hộ xu hướng tăng. Bạn có thể tự tin sử dụng các bộ lọc <b>⚡ Lướt T+</b>, <b>🎯 Săn Điểm Nổ</b> và <b>📈 Cơ Sở VIP</b>.
        </div>
        """, unsafe_allow_html=True)

# --- MODE SELECTION BUTTONS (5 MODES INCLUDING DOWNTREND BOUNCE) ---
if "selected_mode" not in st.session_state:
    st.session_state.selected_mode = "downtrend" if vni_is_downtrend else "t_plus"

col_m1, col_m2, col_m3, col_m4, col_m5 = st.columns(5)
with col_m1:
    if st.button("⚡ Lướt T+", use_container_width=True):
        st.session_state.selected_mode = "t_plus"
with col_m2:
    if st.button("🎯 Săn Điểm Nổ", use_container_width=True):
        st.session_state.selected_mode = "breakout"
with col_m3:
    if st.button("📈 Cơ Sở VIP", use_container_width=True):
        st.session_state.selected_mode = "vip"
with col_m4:
    if st.button("🔥 Phái Sinh", use_container_width=True):
        st.session_state.selected_mode = "deriv"
with col_m5:
    if st.button("🛡️ Bắt Đáy Hồi T+", use_container_width=True):
        st.session_state.selected_mode = "downtrend"

mode_descriptions = {
    "t_plus": "⚡ Chế độ Lướt T+: Lọc cổ phiếu vượt Kijun, RSI 45–68, thanh khoản tăng >1,1x trung bình 20 phiên.",
    "breakout": "🎯 Chế độ Săn Điểm Nổ: Lọc cổ phiếu tích lũy nền chặt 20 phiên (biên độ <= 12,5%) chuẩn bị bứt phá.",
    "vip": "📈 Chế độ Cơ Sở VIP: Lọc cổ phiếu xu hướng tăng bền vững trên mây Ichimoku, trên MA200 và MACD Ngày/Tuần đồng pha tăng.",
    "deriv": "🔥 Chế độ Phái Sinh / Biến Động Mạnh: Lọc mã có biên độ dao động lớn (>= 1,5%) kèm dòng tiền đột biến.",
    "downtrend": "🛡️ Chế độ Bắt Đáy Hồi T+ (Downtrend): Chạm biên dưới Bollinger Ngày + RSI quá bán (hoặc Phân kỳ dương) + Khối lượng bắt đáy cải thiện + Nến rút chân."
}
st.info(mode_descriptions[st.session_state.selected_mode])

# --- DYNAMIC RSI & VOLUME FILTER CONTROLS FOR DOWNTREND BOUNCE ---
dt_rsi_max = 35
dt_vol_min_ratio = 1.10
require_vol_gt_prev = True

if st.session_state.selected_mode == "downtrend":
    st.markdown('<div class="filter-box"><b>⚙️ Tinh Chỉnh Bộ Lọc RSI & Khối Lượng Bắt Đáy (Chế Độ Downtrend)</b></div>', unsafe_allow_html=True)
    col_f1, col_f2, col_f3 = st.columns([1.2, 1.2, 1.2])
    with col_f1:
        dt_rsi_max = st.slider(
            "Ngưỡng RSI (14) tối đa (Quá bán):",
            min_value=20, max_value=45, value=35, step=1,
            help="Hạ xuống 30 để bắt đáy cực đoan an toàn hơn, hoặc nâng lên 38–40 để lọc nhiều mã hơn."
        )
    with col_f2:
        dt_vol_min_ratio = st.slider(
            "Tỷ lệ Khối lượng tối thiểu so với TB 20 phiên:",
            min_value=0.8, max_value=2.5, value=1.1, step=0.1,
            help="Ví dụ 1,1x nghĩa là khối lượng phiên bắt đáy phải cao hơn ít nhất 10% so với trung bình 20 phiên."
        )
    with col_f3:
        require_vol_gt_prev = st.checkbox(
            "Yêu cầu KL phiên nay > KL phiên liền trước",
            value=True,
            help="Xác nhận dòng tiền bắt đáy chủ động nhập cuộc mạnh hơn phiên giảm trước đó."
        )

# --- WATCHLIST INPUT & SCANNING ---
col_wl, col_custom = st.columns([3, 1])
with col_wl:
    custom_tickers = st.text_input(
        "Danh sách mã theo dõi (cách nhau bởi dấu phẩy):",
        value=", ".join(DEFAULT_WATCHLIST[:25])
    )
with col_custom:
    show_all = st.checkbox("Hiển thị toàn bộ danh sách (bỏ qua lọc)", value=False)

tickers = [t.strip().upper() for t in custom_tickers.split(",") if t.strip()]

results = []
with st.spinner("Đang quét dữ liệu, tính RSI và khối lượng đa khung thời gian..."):
    for sym in tickers:
        df_sym = fetch_vndirect_ohlcv(sym, days=800)
        res = analyze_symbol(
            sym,
            df_sym,
            dt_rsi_max=float(dt_rsi_max),
            dt_vol_min_ratio=float(dt_vol_min_ratio),
            require_vol_gt_prev=require_vol_gt_prev
        )
        if res:
            results.append(res)

# Filter according to active mode
mode = st.session_state.selected_mode
if show_all:
    filtered = results
else:
    if mode == "t_plus":
        filtered = [r for r in results if r["cond_t_plus"]]
    elif mode == "breakout":
        filtered = [r for r in results if r["cond_breakout"]]
    elif mode == "vip":
        filtered = [r for r in results if r["cond_vip"]]
    elif mode == "deriv":
        filtered = [r for r in results if r["cond_deriv"]]
    else:
        filtered = [r for r in results if r["cond_downtrend_bounce"]]

if not filtered and results:
    st.warning("Chưa có mã nào đạt đủ 100% điều kiện RSI & Khối lượng khắt khe hiện tại. Hệ thống hiển thị top cổ phiếu có RSI thấp nhất kèm dòng tiền cải thiện để bạn theo dõi:")
    if mode == "downtrend":
        filtered = sorted(results, key=lambda x: (x["rsi"], -x["vol_ratio"]))[:10]
    else:
        filtered = sorted(results, key=lambda x: x["prob_t_plus"], reverse=True)[:10]

# --- TABLE 1: SCREENER RESULTS TABLE ---
st.markdown('<div class="section-title">1. Bảng Lọc Tín Hiệu • RSI • Khối Lượng & Bollinger Đa Khung (D / W / M)</div>', unsafe_allow_html=True)

if filtered:
    table_rows = []
    for r in filtered:
        pk_text = "PK Dương ▲" if r["pk_duong"] else "Không"
        t_plus_tag = f"TĂNG T+ ({fmt_vn(r['prob_t_plus'], 1)}%)" if r["prob_t_plus"] >= 50 else f"GIẢM T+ ({fmt_vn(r['prob_t_plus'], 1)}%)"
        table_rows.append({
            "Mã CP": r["symbol"],
            "Giá Đóng": fmt_vn(r["close"]),
            "% Thay Đổi": f"{'+' if r['pct_chg'] >= 0 else ''}{fmt_vn(r['pct_chg'])}%",
            "RSI (14)": fmt_vn(r["rsi"], 1),
            "Phân Kỳ RSI": pk_text,
            "KL Phiên (CP)": fmt_vn(r["volume"], 0),
            "KL / TB20p": f"{fmt_vn(r['vol_ratio'], 2)}x ({fmt_vn(r['vol_vs_prev'], 2)}x hôm qua)",
            "Trạng Thái Bollinger (D/W/M)": r["bb_touch_summary"],
            "Trạng Thái Nền 20p": r["base_status"],
            "Xác Suất T+5": t_plus_tag,
            "Khuyến Nghị": r["signal_label"],
            "Vùng Mua": r["buy_zone"],
            "Chốt Lời": f"{fmt_vn(r['tp_price'])} (+{fmt_vn(r['tp_pct'], 1)}%)",
            "Cắt Lỗ": f"{fmt_vn(r['sl_price'])} ({fmt_vn(r['sl_pct'], 1)}%)",
        })
    df_display = pd.DataFrame(table_rows)
    st.dataframe(df_display, use_container_width=True, hide_index=True)

    # --- SYMBOL DETAIL & CHART SECTION ---
    st.markdown('<div class="section-title">2. Biểu Đồ Kỹ Thuật Ichimoku Mở Rộng (65 – 129 – 234) & Thống Kê Chi Tiết</div>', unsafe_allow_html=True)

    avail_syms = [r["symbol"] for r in filtered]
    selected_sym = st.selectbox("Chọn mã cổ phiếu để phân tích chuyên sâu:", avail_syms, index=0)
    sel = next(r for r in filtered if r["symbol"] == selected_sym)
    df_plot = sel["df"].iloc[-160:].copy()

    col_chart, col_stats = st.columns([1.85, 1.15])

    with col_chart:
        fig = make_subplots(
            rows=3, cols=1, shared_xaxes=True,
            vertical_spacing=0.04,
            row_heights=[0.60, 0.20, 0.20]
        )

        # Candlestick
        fig.add_trace(go.Candlestick(
            x=df_plot["Date"], open=df_plot["Open"], high=df_plot["High"],
            low=df_plot["Low"], close=df_plot["Close"], name="Giá",
            increasing_line_color="#16a34a", decreasing_line_color="#dc2626"
        ), row=1, col=1)

        # Bollinger Bands
        fig.add_trace(go.Scatter(
            x=df_plot["Date"], y=df_plot["BB_U"], name="BB Trên (20)",
            line=dict(color="rgba(14, 165, 233, 0.55)", width=1, dash="dot")
        ), row=1, col=1)
        fig.add_trace(go.Scatter(
            x=df_plot["Date"], y=df_plot["BB_L"], name="BB Dưới (20)",
            line=dict(color="rgba(14, 165, 233, 0.55)", width=1, dash="dot"),
            fill="tonexty", fillcolor="rgba(14, 165, 233, 0.06)"
        ), row=1, col=1)

        # Ichimoku Tenkan & Kijun
        fig.add_trace(go.Scatter(
            x=df_plot["Date"], y=df_plot["Tenkan"], name="Tenkan (9)",
            line=dict(color="#0284c7", width=1.2)
        ), row=1, col=1)
        fig.add_trace(go.Scatter(
            x=df_plot["Date"], y=df_plot["Kijun"], name="Kijun (26)",
            line=dict(color="#ea580c", width=1.5)
        ), row=1, col=1)

        # Extended Lines 65, 129, 234 (234 darkest, then 129, then 65)
        fig.add_trace(go.Scatter(
            x=df_plot["Date"], y=df_plot["Line65"], name="Đường 65",
            line=dict(color="#7c3aed", width=1.8)
        ), row=1, col=1)
        fig.add_trace(go.Scatter(
            x=df_plot["Date"], y=df_plot["Line129"], name="Đường 129",
            line=dict(color="#1d4ed8", width=2.2)
        ), row=1, col=1)
        fig.add_trace(go.Scatter(
            x=df_plot["Date"], y=df_plot["Line234"], name="Đường 234 (Dài hạn)",
            line=dict(color="#0f172a", width=2.7)
        ), row=1, col=1)

        # Volume + VolMA20 line
        vol_colors = ["#16a34a" if c >= o else "#dc2626" for c, o in zip(df_plot["Close"], df_plot["Open"])]
        fig.add_trace(go.Bar(
            x=df_plot["Date"], y=df_plot["Volume"], name="Khối lượng",
            marker_color=vol_colors, opacity=0.75
        ), row=2, col=1)
        fig.add_trace(go.Scatter(
            x=df_plot["Date"], y=df_plot["VolMA20"], name="TB KL 20p",
            line=dict(color="#0284c7", width=1.5)
        ), row=2, col=1)

        # RSI + Dynamic Threshold Line
        fig.add_trace(go.Scatter(
            x=df_plot["Date"], y=df_plot["RSI"], name="RSI (14)",
            line=dict(color="#9333ea", width=1.6)
        ), row=3, col=1)
        fig.add_hline(y=70, line_dash="dash", line_color="#dc2626", row=3, col=1)
        fig.add_hline(y=dt_rsi_max, line_dash="dash", line_color="#059669", row=3, col=1)
        fig.add_hline(y=30, line_dash="dot", line_color="#0284c7", row=3, col=1)

        fig.update_layout(
            template="plotly_white",
            paper_bgcolor="#ffffff",
            plot_bgcolor="#ffffff",
            font=dict(color="#1e293b", size=11),
            height=660,
            margin=dict(l=10, r=10, t=35, b=10),
            title=f"Biểu đồ kỹ thuật {sel['symbol']} — Giá: {fmt_vn(sel['close'])} | RSI: {fmt_vn(sel['rsi'], 1)} | KL: {fmt_vn(sel['vol_ratio'], 2)}x TB20",
            xaxis_rangeslider_visible=False,
            legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="left", x=0)
        )
        fig.update_xaxes(showgrid=True, gridcolor="#f1f5f9")
        fig.update_yaxes(showgrid=True, gridcolor="#f1f5f9")
        st.plotly_chart(fig, use_container_width=True)

    with col_stats:
        pk_badge = '<span class="badge-green">PK Dương ▲</span>' if sel["pk_duong"] else '<span class="badge-blue">Không</span>'
        t_badge = (
            f'<span class="badge-green">TĂNG T+ ({fmt_vn(sel["prob_t_plus"], 1)}%)</span>'
            if sel["prob_t_plus"] >= 50 else
            f'<span class="badge-red">GIẢM T+ ({fmt_vn(sel["prob_t_plus"], 1)}%)</span>'
        )
        sig_badge = (
            f'<span class="badge-amber">{sel["signal_label"]}</span>'
            if "BẮT ĐÁY" in sel["signal_label"] else
            f'<span class="badge-green">{sel["signal_label"]}</span>'
        )
        rsi_badge = (
            f'<span class="badge-green">{fmt_vn(sel["rsi"], 1)} (Quá bán)</span>'
            if sel["rsi"] <= dt_rsi_max else
            f'<span class="badge-blue">{fmt_vn(sel["rsi"], 1)}</span>'
        )
        vol_badge = (
            f'<span class="badge-green">{sel["vol_status"]}</span>'
            if sel["vol_ratio"] >= dt_vol_min_ratio else
            f'<span class="badge-amber">{sel["vol_status"]}</span>'
        )

        stats_html = f"""
        <table class="stat-table">
            <thead>
                <tr>
                    <th colspan="2">📋 Bảng Thống Kê & Dự Báo — {sel['symbol']}</th>
                </tr>
            </thead>
            <tbody>
                <tr><td><b>Tín hiệu hiện tại</b></td><td>{sig_badge}</td></tr>
                <tr><td><b>Giá đóng cửa / Biến động</b></td><td><b>{fmt_vn(sel['close'])}</b> ({'+' if sel['pct_chg']>=0 else ''}{fmt_vn(sel['pct_chg'])}%)</td></tr>
                <tr><td><b>RSI (14) / Phân kỳ</b></td><td>{rsi_badge} &nbsp;|&nbsp; {pk_badge}</td></tr>
                <tr><td><b>Trạng thái Khối lượng</b></td><td>{vol_badge}</td></tr>
                <tr><td><b>KL phiên / TB 20p / Hôm qua</b></td><td>{fmt_vn(sel['volume'], 0)} / {fmt_vn(sel['vol_ma20'], 0)} / {fmt_vn(sel['prev_volume'], 0)}</td></tr>
                <tr><td><b>Biên Bollinger (D / W / M)</b></td><td>{sel['bb_range_mtf']}</td></tr>
                <tr><td><b>Chạm biên BB (D / W / M)</b></td><td>{sel['bb_touch_summary']}</td></tr>
                <tr><td><b>Xu hướng MACD (D / W / M)</b></td><td>{sel['macd_mtf_str']}</td></tr>
                <tr><td><b>Tenkan (9) / Kijun (26)</b></td><td>{fmt_vn(sel['tenkan'])} / {fmt_vn(sel['kijun'])}</td></tr>
                <tr><td><b>MA20 / MA200</b></td><td>{fmt_vn(sel['ma20'])} / {fmt_vn(sel['ma200'])}</td></tr>
                <tr><td><b>Đường 65 / 129 / 234</b></td><td>{fmt_vn(sel['line65'])} / {fmt_vn(sel['line129'])} / {fmt_vn(sel['line234'])}</td></tr>
                <tr><td><b>Dự báo giao cắt 65 & 129</b></td><td>{sel['cross_65_129']}</td></tr>
                <tr><td><b>Dự báo giao cắt 129 & 234</b></td><td>{sel['cross_129_234']}</td></tr>
                <tr><td><b>Dự báo giao cắt 65 & 234</b></td><td>{sel['cross_65_234']}</td></tr>
                <tr><td><b>Trạng thái tích lũy nền</b></td><td>{sel['base_status']}</td></tr>
                <tr><td><b>Xác suất T+5 lịch sử</b></td><td>{t_badge}</td></tr>
                <tr><td><b>Vùng mua tối ưu</b></td><td><b>{sel['buy_zone']}</b></td></tr>
                <tr><td><b>Mục tiêu Chốt lời / Cắt lỗ</b></td><td><span class="badge-green">{fmt_vn(sel['tp_price'])} (+{fmt_vn(sel['tp_pct'], 1)}%)</span> &nbsp;/&nbsp; <span class="badge-red">{fmt_vn(sel['sl_price'])} ({fmt_vn(sel['sl_pct'], 1)}%)</span></td></tr>
            </tbody>
        </table>
        """
        st.markdown(stats_html, unsafe_allow_html=True)
else:
    st.error("Không tải được dữ liệu cổ phiếu. Vui lòng kiểm tra kết nối mạng hoặc danh sách mã.")
