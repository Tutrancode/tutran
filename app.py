import streamlit as st
import pandas as pd
import numpy as np
import requests
from datetime import datetime, timedelta

# ==========================================
# CẤU HÌNH TRANG WEB & CHẶN LỖI DỊCH TRÌNH DUYỆT
# ==========================================
st.set_page_config(page_title="Robot Tín Hiệu - Bộ Lọc Cổ Phiếu", layout="wide")

st.markdown("""
    <meta name="google" content="notranslate">
    <style>
    .stButton>button {
        width: 100%;
        border-radius: 8px;
        height: 3em;
        font-weight: bold;
    }
    </style>
""", unsafe_allow_html=True)

# ==========================================
# DANH SÁCH MÃ CỔ PHIẾU QUÉT (HOSE / HNX / UPCOM)
# ==========================================
DEFAULT_TICKERS = [
    'ACB', 'BID', 'CTG', 'MBB', 'TCB', 'VCB', 'VPB', 'STB', 'VIB', 'TPB', 'SSB', 'HDB', 'LPB', 'SHB', 'EIB', 'OCB', 'MSB',
    'SSI', 'VND', 'VCI', 'HCM', 'VIX', 'SHS', 'MBS', 'FTS', 'BSI', 'CTS', 'AGR', 'ORS',
    'HPG', 'HSG', 'NKG', 'VGC', 'KBC', 'SZC', 'IDC', 'DIG', 'DXG', 'PDR', 'NVL', 'NLG', 'KDH', 'TCH', 'CEO', 'HDC',
    'PVS', 'PVD', 'BSR', 'OIL', 'GAS', 'PLX', 'PVT', 'POS', 'PVC',
    'VNM', 'VJC', 'MWG', 'FPT', 'DGW', 'FRT', 'PNJ', 'MSN', 'DGC', 'DCM', 'DPM', 'KSB', 'HHV', 'VCG', 'LCG', 'FCN', 'CTR', 'GEX', 'PC1', 'REE', 'DBC', 'HAG', 'ANV', 'VHC'
]

# ==========================================
# LẤY DỮ LIỆU GIÁ LỊCH SỬ TRỰC TIẾP TỪ API VNDIRECT
# ==========================================
@st.cache_data(ttl=900) # Cache 15 phút giúp tải cực nhanh
def fetch_and_analyze(ticker):
    try:
        to_ts = int(datetime.now().timestamp())
        from_ts = int((datetime.now() - timedelta(days=420)).timestamp())
        
        url = f"https://vndirect.com.vn{ticker}&from={from_ts}&to={to_ts}"
        headers = {"User-Agent": "Mozilla/5.0"}
        resp = requests.get(url, headers=headers, timeout=8)
        data = resp.json()
        
        if data.get("s") != "ok" or len(data.get("c", [])) < 200:
            return None

        df = pd.DataFrame({
            "time": pd.to_datetime(data["t"], unit="s"),
            "open": np.array(data["o"], dtype=float),
            "high": np.array(data["h"], dtype=float),
            "low": np.array(data["l"], dtype=float),
            "close": np.array(data["c"], dtype=float),
            "volume": np.array(data["v"], dtype=float)
        })

        close = df["close"]
        high = df["high"]
        low = df["low"]
        volume = df["volume"]

        # 1. Tính thanh khoản (Tỷ VNĐ) - Giá API VNDirect đơn vị nghìn đồng (VD: 25.5)
        df["gtgd_ty"] = (close * volume) / 1e6
        df["gtgd_tb20"] = df["gtgd_ty"].rolling(20).mean()

        # 2. Các đường trung bình & Đỉnh 52 tuần
        df["ema10"] = close.ewm(span=10, adjust=False).mean()
        df["ema20"] = close.ewm(span=20, adjust=False).mean()
        df["ma100"] = close.rolling(100).mean()
        df["ma200"] = close.rolling(200).mean()
        df["high_52w"] = high.rolling(250, min_periods=100).max()

        # 3. RSI(14) & MACD
        delta = close.diff()
        gain = (delta.where(delta > 0, 0)).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / loss.replace(0, np.nan)
        df["rsi"] = 100 - (100 / (1 + rs))

        ema12 = close.ewm(span=12, adjust=False).mean()
        ema26 = close.ewm(span=26, adjust=False).mean()
        df["macd"] = ema12 - ema26
        df["signal"] = df["macd"].ewm(span=9, adjust=False).mean()
        df["hist"] = df["macd"] - df["signal"]

        # 4. Ichimoku cho VIP Trend
        tenkan = (high.rolling(9).max() + low.rolling(9).min()) / 2
        kijun = (high.rolling(26).max() + low.rolling(26).min()) / 2
        senkou_a = ((tenkan + kijun) / 2).shift(26)
        senkou_b = ((high.rolling(52).max() + low.rolling(52).min()) / 2).shift(26)
        df["cloud_top"] = np.maximum(senkou_a, senkou_b)

        # 5. Tín hiệu ROBOT LƯỚT SÓNG T+
        cond_vol_t = volume > volume.rolling(20).mean() * 1.2
        cond_trend_t = (close > df["ema20"]) & (df["ema10"] > df["ema20"]) & (close > df["open"])
        cond_mom_t = (df["rsi"] >= 50) & (df["rsi"] <= 72) & (df["hist"] > 0) & (df["hist"] > df["hist"].shift(1))
        raw_buy_t = cond_vol_t & cond_trend_t & cond_mom_t
        df["buy_t"] = raw_buy_t & (~raw_buy_t.shift(1).fillna(False))

        # 6. Tín hiệu ROBOT VIP TREND (ICHISMART)
        cond_ichi = (close > df["cloud_top"]) & (tenkan > kijun) & (close > df["ma200"])
        cond_vol_vip = volume > volume.rolling(20).mean() * 1.1
        raw_buy_vip = cond_ichi & cond_vol_vip & (df["rsi"] > 52)
        df["buy_vip"] = raw_buy_vip & (~raw_buy_vip.shift(1).fillna(False))

        return df
    except Exception:
        return None

def evaluate_ticker(ticker, df, robot_type):
    sig_col = "buy_t" if robot_type == "Lướt sóng T+" else "buy_vip"
    
    buy_indices = df.index[df[sig_col]].tolist()
    if not buy_indices:
        return None

    last_idx = len(df) - 1
    latest_buy_idx = buy_indices[-1]
    bars_since = last_idx - latest_buy_idx

    curr = df.iloc[last_idx]
    entry = df.iloc[latest_buy_idx]

    curr_price = curr["close"]
    prev_price = df.iloc[last_idx - 1]["close"]
    pct_change = ((curr_price - prev_price) / prev_price) * 100

    sig_price = entry["close"]
    pnl_pct = ((curr_price - sig_price) / sig_price) * 100

    # Tính điểm Chốt lời / Cắt lỗ
    if robot_type == "Lướt sóng T+":
        tp_price = round(sig_price * 1.08, 2)
        sl_price = round(max(sig_price * 0.95, entry["ema20"] * 0.99), 2)
    else:
        tp_price = round(sig_price * 1.15, 2)
        sl_price = round(max(sig_price * 0.93, entry["cloud_top"] * 0.98), 2)

    # Tính tỉ lệ thắng quá khứ
    wins = 0
    total = 0
    for b_idx in buy_indices[:-1]:
        if b_idx + 10 < last_idx:
            total += 1
            future_max = df.iloc[b_idx+1 : b_idx+11]["high"].max()
            if (future_max - df.iloc[b_idx]["close"]) / df.iloc[b_idx]["close"] >= 0.05:
                wins += 1
    winrate = int((wins / total) * 100) if total > 0 else 65

    status = "MUA MỚI" if bars_since == 0 else "MUA"
    if curr_price <= sl_price:
        status = "CẮT LỖ"
    elif curr_price >= tp_price:
        status = "CHỐT LỜI"

    return {
        "Mã": ticker,
        "Giá": round(curr_price, 2),
        "% Tăng": round(pct_change, 2),
        "Trạng thái": status,
        "Cách (phiên)": bars_since,
        "Giá tín hiệu": round(sig_price, 2),
        "Chốt lời (TP)": tp_price,
        "Cắt lỗ (SL)": sl_price,
        "Lãi/Lỗ %": round(pnl_pct, 2),
        "GTGD (tỷ)": round(curr["gtgd_ty"], 2),
        "GTGD TB20 (tỷ)": round(curr["gtgd_tb20"], 2),
        "Đỉnh 52T": round(curr["high_52w"], 2),
        "% so đỉnh 52T": round(((curr_price - curr["high_52w"]) / curr["high_52w"]) * 100, 2),
        "% MA100": round(((curr_price - curr["ma100"]) / curr["ma100"]) * 100, 2),
        "% MA200": round(((curr_price - curr["ma200"]) / curr["ma200"]) * 100, 2),
        "Tỉ lệ thắng": f"{winrate}%"
    }

# ==========================================
# GIAO DIỆN CHÍNH
# ==========================================
col_nav1, col_nav2, col_nav3 = st.columns(3)
with col_nav1:
    st.button("📈 Đánh theo Trend")
with col_nav2:
    st.button("⚡ Lướt sóng T+")
with col_nav3:
    st.button("🔍 Bộ lọc cổ phiếu", type="primary")

st.title("Bộ lọc cổ phiếu")

robot_choice = st.radio(
    "Chọn robot:",
    ["Lướt sóng T+", "Cơ sở • VIP Trend (IchiSmart)"],
    horizontal=True
)

c1, c2 = st.columns([2, 1])
with c1:
    sig_filter = st.selectbox(
        "Tín hiệu:",
        ["Tất cả lệnh MUA", "Chỉ tín hiệu MUA MỚI (0 phiên)", "Cảnh báo CHỐT LỜI / CẮT LỖ"]
    )
with c2:
    within_bars = st.number_input("Trong (phiên):", min_value=0, max_value=15, value=3, step=1)

only_liquid = st.checkbox("Đủ thanh khoản (>2 tỷ)", value=True)
search_ticker = st.text_input("Tìm mã...", placeholder="Ví dụ: ACB, PVS, HPG...").strip().upper()

if st.button("🔄 Cập nhật", type="primary"):
    st.cache_data.clear()

# ==========================================
# CHẠY QUÉT VÀ HIỂN THỊ BẢNG KẾT QUẢ
# ==========================================
tickers_to_scan = [search_ticker] if search_ticker else DEFAULT_TICKERS
results = []

with st.spinner("Đang quét dữ liệu thị trường..."):
    for t in tickers_to_scan:
        df_stock = fetch_and_analyze(t)
        if df_stock is not None:
            res = evaluate_ticker(t, df_stock, robot_choice)
            if res:
                if only_liquid and res["GTGD (tỷ)"] < 2.0:
                    continue
                if res["Cách (phiên)"] > within_bars and not search_ticker:
                    continue
                if sig_filter == "Chỉ tín hiệu MUA MỚI (0 phiên)" and res["Cách (phiên)"] != 0:
                    continue
                if sig_filter == "Cảnh báo CHỐT LỜI / CẮT LỖ" and res["Trạng thái"] not in ["CHỐT LỜI", "CẮT LỖ"]:
                    continue
                results.append(res)

if results:
    df_res = pd.DataFrame(results).sort_values(by=["Cách (phiên)", "GTGD (tỷ)"], ascending=[True, False])
    st.caption(f"Quét {len(tickers_to_scan)} mã, tìm thấy **{len(df_res)}** mã khớp điều kiện | Cập nhật lúc {datetime.now().strftime('%H:%M')}")
    
    def color_pnl(val):
        if isinstance(val, (int, float)):
            color = '#00E676' if val > 0 else ('#FF5252' if val < 0 else 'white')
            return f'color: {color}; font-weight: bold'
        return ''

    st.dataframe(
        df_res.style.map(color_pnl, subset=['% Tăng', 'Lãi/Lỗ %', '% MA100', '% MA200']),
        use_container_width=True,
        hide_index=True
    )
else:
    st.warning("Không tìm thấy mã nào khớp điều kiện lọc hiện tại. Hãy thử tăng số phiên hoặc bỏ tích lọc thanh khoản.")

