import streamlit as st
import pandas as pd
import numpy as np
import requests
import plotly.graph_objects as go
from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor

st.set_page_config(page_title="Robot Tín Hiệu - Bộ Lọc Cổ Phiếu", layout="wide")

st.markdown("""<meta name="google" content="notranslate"><style>
.stApp{background:#F8FAFC;color:#0F172A;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}
.block-container{padding-top:1.2rem;padding-bottom:2rem;max-width:1520px}
div[data-testid="stHorizontalBlock"] .stButton>button{border-radius:20px;font-weight:600;font-size:.86rem;border:1px solid #CBD5E1;background:#FFFFFF;color:#334155;box-shadow:0 1px 2px rgba(0,0,0,.04)}
div[data-testid="stHorizontalBlock"] .stButton>button[kind="primary"]{background:linear-gradient(135deg,#0F172A,#1E293B);color:#FFF;border-color:#0F172A}
.up-btn button{background:linear-gradient(135deg,#F59E0B,#D97706)!important;color:#FFF!important;border:none!important;border-radius:8px!important;font-weight:700!important}
.tbl-wrap{overflow-x:auto;background:#FFFFFF;border-radius:12px;border:1px solid #E2E8F0;box-shadow:0 1px 3px rgba(0,0,0,.04)}
.tbl{width:100%;border-collapse:collapse;font-size:.83rem}
.tbl th{background:#F1F5F9;color:#475569;padding:11px 8px;border-bottom:1px solid #CBD5E1;text-align:right;white-space:nowrap;font-weight:700}
.tbl td{padding:10px 8px;border-bottom:1px solid #F1F5F9;text-align:right;white-space:nowrap}
.tbl th:first-child,.tbl td:first-child{text-align:left;padding-left:14px;font-weight:700;color:#0F172A}
.tbl th:nth-child(4),.tbl td:nth-child(4),.tbl th:nth-child(5),.tbl td:nth-child(5){text-align:left}
.tbl tr:hover{background:#F8FAFC}
.b-buy{background:#10B981;color:#FFF;padding:3px 8px;border-radius:5px;font-size:.72rem;font-weight:700;display:inline-block}
.b-sell{background:#EF4444;color:#FFF;padding:3px 8px;border-radius:5px;font-size:.72rem;font-weight:700;display:inline-block}
.b-hunt{background:#6366F1;color:#FFF;padding:3px 8px;border-radius:5px;font-size:.72rem;font-weight:700;display:inline-block}
.b-new{color:#DC2626;font-size:.72rem;font-weight:800;margin-left:4px}
.act-new{background:#DCFCE7;color:#15803D;padding:3px 8px;border-radius:6px;font-weight:700;font-size:.73rem;display:inline-block}
.act-hold{background:#E0F2FE;color:#0369A1;padding:3px 8px;border-radius:6px;font-weight:700;font-size:.73rem;display:inline-block}
.act-exit{background:#FEE2E2;color:#B91C1C;padding:3px 8px;border-radius:6px;font-weight:700;font-size:.73rem;display:inline-block}
.act-wait{background:#F1F5F9;color:#64748B;padding:3px 8px;border-radius:6px;font-weight:600;font-size:.73rem;display:inline-block}
.retest-cell{background:#F0FDF4;color:#166534;font-weight:700}
.sl-cell{background:#FEF2F2;color:#B91C1C;font-weight:700}
.tp-cell{background:#EFF6FF;color:#1D4ED8;font-weight:700}
.g{color:#059669;font-weight:700}
.r{color:#DC2626;font-weight:700}
.warn{color:#D97706;font-weight:700}
.kpi{border:1px solid #E2E8F0;border-radius:12px;padding:13px 16px;background:#FFF;box-shadow:0 1px 2px rgba(0,0,0,.03)}
.kpi-t{color:#64748B;font-size:.78rem;margin-bottom:3px;font-weight:600}
.kpi-v{font-size:1.3rem;font-weight:800;color:#0F172A}
.kpi-s{font-size:.75rem;color:#64748B;margin-top:2px}
.sbox{background:linear-gradient(135deg,#059669,#10B981);color:#FFF;border-radius:12px;padding:14px 16px;margin-bottom:10px;box-shadow:0 2px 6px rgba(16,185,129,.25)}
.sbox-r{background:linear-gradient(135deg,#DC2626,#EF4444);color:#FFF;border-radius:12px;padding:14px 16px;margin-bottom:10px;box-shadow:0 2px 6px rgba(239,68,68,.25)}
.info-card{background:#FFF;border:1px solid #E2E8F0;border-radius:12px;padding:13px;font-size:.82rem;line-height:1.7;box-shadow:0 1px 2px rgba(0,0,0,.03);margin-bottom:10px}
</style>""", unsafe_allow_html=True)

TICKERS = [
    'ACB','BID','CTG','MBB','TCB','VCB','VPB','STB','VIB','TPB','SSB','HDB','LPB','SHB','EIB','OCB','MSB','NAB','VAB',
    'SSI','VND','VCI','HCM','VIX','SHS','MBS','FTS','BSI','CTS','AGR','ORS',
    'HPG','HSG','NKG','VGC','KBC','SZC','IDC','DIG','DXG','PDR','NVL','NLG','KDH','TCH','CEO','HDC','HDG','BCM',
    'PVS','PVD','BSR','OIL','GAS','PLX','PVT','POS','PVC',
    'VNM','VJC','HVN','MWG','FPT','DGW','FRT','PNJ','MSN','SAB','GVR','PHR',
    'DGC','DCM','DPM','CSV','KSB','HHV','VCG','LCG','FCN','CTD',
    'CTR','GEX','PC1','REE','POW','NT2','DBC','HAG','ANV','VHC','HAH','GMD','VOS','VSC','PCB','CTP'
]

def calc_rsi(c, n):
    d = c.diff()
    up = d.where(d > 0, 0.0).ewm(alpha=1/n, adjust=False).mean()
    dn = (-d.where(d < 0, 0.0)).ewm(alpha=1/n, adjust=False).mean()
    return 100 - (100 / (1 + up / dn.replace(0, np.nan)))

def calc_bb_mtf(df):
    c = df["c"]
    mb_d = c.rolling(20).mean()
    sd_d = c.rolling(20).std()
    df["bb_u_d"] = mb_d + 2 * sd_d
    df["bb_m_d"] = mb_d
    df["bb_l_d"] = mb_d - 2 * sd_d

    df_idx = df.set_index("t")
    c_w = df_idx["c"].resample("W-FRI").last().dropna()
    mb_w = c_w.rolling(20, min_periods=10).mean()
    sd_w = c_w.rolling(20, min_periods=10).std()
    bb_w = pd.DataFrame({
        "bb_u_w": mb_w + 2 * sd_w,
        "bb_m_w": mb_w,
        "bb_l_w": mb_w - 2 * sd_w
    })

    c_m = df_idx["c"].resample("ME").last().dropna()
    mb_m = c_m.rolling(20, min_periods=6).mean()
    sd_m = c_m.rolling(20, min_periods=6).std()
    bb_m = pd.DataFrame({
        "bb_u_m": mb_m + 2 * sd_m,
        "bb_m_m": mb_m,
        "bb_l_m": mb_m - 2 * sd_m
    })

    df_merged = pd.merge_asof(df.sort_values("t"), bb_w.sort_index(), left_on="t", right_index=True, direction="backward")
    df_merged = pd.merge_asof(df_merged, bb_m.sort_index(), left_on="t", right_index=True, direction="backward")
    return df_merged

def find_supply_zone(df, price):
    h, l, o, c = df["h"].values, df["l"].values, df["o"].values, df["c"].values
    n = len(df)
    peaks = []
    for i in range(max(5, n - 120), n - 1):
        if i >= 2 and i <= n - 3:
            if h[i] >= h[i-1] and h[i] >= h[i-2] and h[i] >= h[i+1] and h[i] >= h[i+2]:
                if h[i] > price * 1.008:
                    peaks.append(h[i])
        body = abs(c[i] - o[i])
        upper_wick = h[i] - max(o[i], c[i])
        if upper_wick > body * 1.2 and h[i] > price * 1.008:
            peaks.append(h[i])

    if peaks:
        tp_near = min(peaks)
        tp_lo = round(tp_near * 0.99, 2)
        tp_hi = round(tp_near, 2)
        return tp_lo, tp_hi, tp_near
    else:
        tp_near = round(price * 1.10, 2)
        return round(price * 1.08, 2), tp_near, tp_near

def fetch_one(tk):
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    to_t = int(datetime.now().timestamp())
    fr_t = int((datetime.now() - timedelta(days=600)).timestamp())

    # Nguồn 1: VNDirect dchart (ổn định nhất cho tất cả sàn HOSE, HNX, UPCoM như PCB, CTP)
    try:
        url_vnd = f"https://dchart-api.vndirect.com.vn/dchart/history?resolution=D&symbol={tk}&from={fr_t}&to={to_t}"
        r2 = requests.get(url_vnd, headers=headers, timeout=6).json()
        if r2.get("s") == "ok" and len(r2.get("c", [])) >= 60:
            df = pd.DataFrame({
                "t": pd.to_datetime(r2["t"], unit="s"),
                "o": np.array(r2["o"], float),
                "h": np.array(r2["h"], float),
                "l": np.array(r2["l"], float),
                "c": np.array(r2["c"], float),
                "v": np.array(r2["v"], float)
            })
            return tk, df
    except Exception:
        pass

    # Nguồn 2: TCBS dự phòng
    try:
        url_tcbs = f"https://apipubaws.tcbs.com.vn/stock-insight/v1/stock/bars-long-term?ticker={tk}&type=stock&resolution=D&from={fr_t}&to={to_t}"
        r = requests.get(url_tcbs, headers=headers, timeout=6)
        if r.status_code == 200:
            data = r.json().get("data", [])
            if len(data) >= 60:
                df = pd.DataFrame(data)
                df["t"] = pd.to_datetime(df["tradingDate"])
                df["o"] = pd.to_numeric(df["open"]) / 1000.0
                df["h"] = pd.to_numeric(df["high"]) / 1000.0
                df["l"] = pd.to_numeric(df["low"]) / 1000.0
                df["c"] = pd.to_numeric(df["close"]) / 1000.0
                df["v"] = pd.to_numeric(df["volume"])
                return tk, df[["t", "o", "h", "l", "c", "v"]].sort_values("t").reset_index(drop=True)
    except Exception:
        pass

    # Nguồn 3: SSI iBoard dự phòng
    try:
        from_str = (datetime.now() - timedelta(days=600)).strftime("%d/%m/%Y")
        to_str = datetime.now().strftime("%d/%m/%Y")
        url_ssi = f"https://iboard-api.ssi.com.vn/statistics/company/ssmi/stock-info?symbol={tk}&page=1&pageSize=450&fromDate={from_str}&toDate={to_str}"
        r3 = requests.get(url_ssi, headers=headers, timeout=6).json()
        items = r3.get("data", [])
        if len(items) >= 60:
            df = pd.DataFrame(items)
            df["t"] = pd.to_datetime(df["tradingDate"], format="%d/%m/%Y")
            df["o"] = pd.to_numeric(df["openPrice"]) / 1000.0
            df["h"] = pd.to_numeric(df["highestPrice"]) / 1000.0
            df["l"] = pd.to_numeric(df["lowestPrice"]) / 1000.0
            df["c"] = pd.to_numeric(df["closePrice"]) / 1000.0
            df["v"] = pd.to_numeric(df["totalMatchVol"])
            return tk, df[["t", "o", "h", "l", "c", "v"]].sort_values("t").reset_index(drop=True)
    except Exception:
        pass

    return tk, None

def compute_indicators(df):
    df = calc_bb_mtf(df)
    c, h, l, v = df["c"], df["h"], df["l"], df["v"]
    df["gtgd"] = (c * v) / 1e6
    df["gtgd20"] = df["gtgd"].rolling(20, min_periods=5).mean()
    df["ma100"] = c.rolling(100, min_periods=30).mean()
    df["ma200"] = c.rolling(200, min_periods=50).mean()
    df["h52"] = h.rolling(250, min_periods=30).max()

    dc = lambda n: (h.rolling(n, min_periods=min(n, 15)).max() + l.rolling(n, min_periods=min(n, 15)).min()) / 2
    df["l1"], df["l2"], df["l3"] = dc(65), dc(129), dc(234)
    df["tk"], df["kj"] = dc(9), dc(26)
    df["cloud"] = np.maximum(((df["tk"] + df["kj"]) / 2).shift(25), dc(52).shift(25))

    df["rsi"] = calc_rsi(c, 14)
    df["macd"] = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
    df["sig"] = df["macd"].ewm(span=9, adjust=False).mean()
    df["hist"] = df["macd"] - df["sig"]
    df["bnk"] = np.clip((calc_rsi(c, 50) - 50) * 2.5, 0, 100)
    df["hot"] = np.clip((df["rsi"] - 40) * 2.0, 0, 100)
    df["ret"] = np.maximum(100 - df["hot"], 0)
    v_ma = v.rolling(20, min_periods=5).mean()

    ab3 = (c > df["l1"]) & (c > df["l2"]) & (c > df["l3"])
    ab_c = c > df["cloud"]
    m_up = df["macd"] > df["sig"]
    x_l1 = (c > df["l1"]) & (c.shift(1) <= df["l1"].shift(1))
    x_mc = m_up & (~m_up.shift(1).fillna(False))
    x_kj = (c > df["kj"]) & (c.shift(1) <= df["kj"].shift(1))

    rb_vip = (x_l1 | (ab3 & x_mc)) & (ab_c | (df["bnk"] >= 20)) & (v >= v_ma * 1.1)
    rs_vip = (c < df["l1"]) & (c.shift(1) >= df["l1"].shift(1)) & (~m_up) & ((~ab_c) | (df["rsi"] < 45))

    rb_t = (x_kj | ((c > df["kj"]) & x_mc)) & (c > df["tk"]) & (df["rsi"].between(48, 74)) & (v >= v_ma * 1.15)
    rs_t = (c < df["kj"]) & (c.shift(1) >= df["kj"].shift(1)) & (df["hist"] < 0)

    rb_ps = (c > df["tk"]) & (df["tk"] > df["kj"]) & m_up & (df["hist"] > df["hist"].shift(1))
    rs_ps = (c < df["tk"]) & (~m_up)

    hi10, lo10 = h.rolling(10).max(), l.rolling(10).min()
    tight_base = ((hi10 - lo10) / lo10) <= 0.075
    near_sup = (c >= df["kj"] * 0.985) & (c <= df["kj"] * 1.035)
    pct_day = c.pct_change() * 100
    rb_hunt = tight_base & near_sup & (df["rsi"].between(45, 64)) & (pct_day.between(-1.5, 2.2)) & ((df["bnk"] > 0) | m_up)
    rs_hunt = (c < lo10 * 0.97) | ((c < df["l1"]) & (~m_up))

    for mode, rb, rs, sl_p in [
        ("vip", rb_vip, rs_vip, 0.06),
        ("t", rb_t, rs_t, 0.05),
        ("ps", rb_ps, rs_ps, 0.04),
        ("hunt", rb_hunt, rs_hunt, 0.05)
    ]:
        st_val, lb = 0, np.nan
        s_arr, r_arr, trs = [""] * len(df), [0] * len(df), []
        for i in range(len(df)):
            px = c.iloc[i]
            if rb.iloc[i] and st_val != 1:
                st_val, lb = 1, px
                s_arr[i] = "MUA"
            elif st_val == 1 and (rs.iloc[i] or px < lb * (1 - sl_p)):
                st_val = -1
                s_arr[i] = "BÁN"
                trs.append({"pnl": (px - lb) / lb * 100})
                lb = np.nan
            r_arr[i] = st_val
        df[f"sig_{mode}"] = s_arr
        df[f"reg_{mode}"] = r_arr
        df.attrs[f"tr_{mode}"] = trs
    return df

@st.cache_data(ttl=900, show_spinner=False)
def scan_all_parallel(ticker_tuple):
    results = {}
    with ThreadPoolExecutor(max_workers=12) as ex:
        for tk, df in ex.map(fetch_one, ticker_tuple):
            if df is not None:
                results[tk] = compute_indicators(df)
    return results

if "rb" not in st.session_state:
    st.session_state.rb = "Lướt sóng T+"

vn_tz = timezone(timedelta(hours=7))
now_vn = datetime.now(vn_tz).strftime("%H:%M")

st.markdown("""### Bộ lọc cổ phiếu • IchiSmart Pro & Bollinger MTF
<div style='color:#64748B;font-size:.88rem;margin-bottom:12px'>Tích hợp <b>Giá Cắt lỗ (SL)</b>, <b>Vùng Chốt lời đỉnh bị bán (TP)</b> và <b>Bollinger Ngày / Tuần / Tháng</b>.</div>""", unsafe_allow_html=True)

c1, c2, c3, c4, _ = st.columns([1.4, 1.7, 1.5, 1.6, 3.8])
buttons = [
    (c1, "Lướt sóng T+"),
    (c2, "🎯 Săn điểm nổ (Tại nền)"),
    (c3, "Cơ sở • VIP Trend"),
    (c4, "Phái sinh • VIP Trend")
]
for col, name in buttons:
    if col.button(name, type="primary" if st.session_state.rb == name else "secondary"):
        st.session_state.rb = name
        st.rerun()

f1, f2, f3, f4, f5, f6 = st.columns([2, 1, 1.5, 1.8, 1.5, 1.2])
sig_op = f1.selectbox("Tín hiệu", ["Tín hiệu MUA mới", "Tất cả tín hiệu", "Tín hiệu BÁN"], label_visibility="collapsed")
bars_max = f2.number_input("Phiên", 0, 20, 3, label_visibility="collapsed")
liq_ok = f3.checkbox("Đủ thanh khoản", True)
q_tk = f4.text_input("Tìm", placeholder="Tìm mã (VD: PCB, CTP)...", label_visibility="collapsed").strip().upper()
f5.markdown(f"<div style='padding-top:8px;color:#64748B;font-size:.82rem;text-align:right'>Dữ liệu lúc <b>{now_vn}</b></div>", unsafe_allow_html=True)
with f6:
    st.markdown('<div class="up-btn">', unsafe_allow_html=True)
    if st.button("↻ Cập nhật"):
        st.cache_data.clear()
        st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

mk = {
    "Lướt sóng T+": "t",
    "🎯 Săn điểm nổ (Tại nền)": "hunt",
    "Cơ sở • VIP Trend": "vip",
    "Phái sinh • VIP Trend": "ps"
}[st.session_state.rb]

scan_tuple = tuple([q_tk] if q_tk else TICKERS)

with st.spinner("Đang quét dữ liệu IchiSmart & Bollinger 3 khung..."):
    data_map = scan_all_parallel(scan_tuple)

def bb_touch_status(hi, lo, cl, u, l, label):
    if pd.isna(u) or pd.isna(l):
        return f"{label}: N/A"
    if hi >= u * 0.992:
        return f"🔴 Chạm BB trên {label} ({u:.2f})".replace(".", ",")
    elif lo <= l * 1.008:
        return f"🟢 Chạm BB dưới {label} ({l:.2f})".replace(".", ",")
    else:
        return f"⚪ Trong dải {label} ({l:.2f} - {u:.2f})".replace(".", ",")

rows = []
for tk, df in data_map.items():
    sigs = df[df[f"sig_{mk}"] != ""]
    last = len(df) - 1
    cur = df.iloc[last]

    if sigs.empty:
        # Nếu đang tìm trực tiếp 1 mã mà robot chưa từng phát tín hiệu ở chế độ đó, vẫn tạo bản ghi để xem biểu đồ & SL/TP/Bollinger
        if not q_tk:
            continue
        bs = 999
        ent = cur
        stype = "CHỜ"
    else:
        l_sig = sigs.index[-1]
        bs = last - l_sig
        ent = df.iloc[l_sig]
        stype = ent[f"sig_{mk}"]

    if not q_tk and liq_ok and cur["gtgd"] <= 2.0:
        continue
    if not q_tk:
        if bs > bars_max:
            continue
        if sig_op == "Tín hiệu MUA mới" and stype != "MUA":
            continue
        if sig_op == "Tín hiệu BÁN" and stype != "BÁN":
            continue

    trs = df.attrs.get(f"tr_{mk}", [])
    wr = int(round(sum(1 for x in trs if x["pnl"] > 0) / len(trs) * 100)) if trs else 45
    price = cur["c"]
    sig_p = ent["c"]
    pnl = ((price - sig_p) / sig_p * 100) if stype != "CHỜ" else 0.0

    sup_ref = max(cur["kj"], cur["l1"]) if pd.notna(cur["l1"]) and price >= max(cur["kj"], cur["l1"]) else cur["kj"]
    retest_lo = round(min(price * 0.985, max(sup_ref, price * 0.975)), 2)
    retest_hi = round(price * 0.995, 2)

    lo10_val = df["l"].tail(10).min()
    base_p = sig_p if stype == "MUA" else price
    sl_price = round(max(base_p * 0.945, lo10_val * 0.99), 2)
    if sl_price >= price:
        sl_price = round(price * 0.95, 2)
    sl_pct_now = ((sl_price - price) / price) * 100

    tp_lo, tp_hi, tp_peak = find_supply_zone(df, price)
    tp_pct_now = ((tp_peak - price) / price) * 100

    bb_tags = []
    if pd.notna(cur["bb_u_d"]) and cur["h"] >= cur["bb_u_d"] * 0.992:
        bb_tags.append("Chạm BB Trên Ngày")
    elif pd.notna(cur["bb_l_d"]) and cur["l"] <= cur["bb_l_d"] * 1.008:
        bb_tags.append("Chạm BB Dưới Ngày")
    if pd.notna(cur["bb_u_w"]) and cur["h"] >= cur["bb_u_w"] * 0.992:
        bb_tags.append("Chạm BB Trên Tuần")
    elif pd.notna(cur["bb_l_w"]) and cur["l"] <= cur["bb_l_w"] * 1.008:
        bb_tags.append("Chạm BB Dưới Tuần")
    if pd.notna(cur["bb_u_m"]) and cur["h"] >= cur["bb_u_m"] * 0.992:
        bb_tags.append("Chạm BB Trên Tháng")
    elif pd.notna(cur["bb_l_m"]) and cur["l"] <= cur["bb_l_m"] * 1.008:
        bb_tags.append("Chạm BB Dưới Tháng")
    bb_summary = " | ".join(bb_tags) if bb_tags else "Trong dải BB"

    if stype == "MUA":
        if bs == 0:
            act_code, act_label = "new", "MUA MỚI"
        elif price <= sl_price:
            act_code, act_label = "exit", "CẮT LỖ NGAY"
        elif price >= tp_lo:
            act_code, act_label = "exit", "CHỐT LỜI"
        else:
            act_code, act_label = "hold", "NẮM GIỮ"
    elif stype == "BÁN":
        if bs <= 2:
            act_code, act_label = "exit", "THOÁT / BÁN"
        else:
            act_code, act_label = "wait", "ĐỨNG NGOÀI"
    else:
        act_code, act_label = "wait", "CHƯA CÓ TÍN HIỆU"

    rows.append({
        "tk": tk, "p": price,
        "d": (price - df.iloc[last - 1]["c"]) / df.iloc[last - 1]["c"] * 100,
        "type": stype, "bs": bs, "sp": sig_p, "dt": ent["t"].strftime("%d/%m/%Y"),
        "pnl": pnl, "act_code": act_code, "act_label": act_label,
        "retest": f"{retest_lo:.2f} - {retest_hi:.2f}".replace(".", ","),
        "sl_p": sl_price, "sl_pct": sl_pct_now,
        "tp_zone": f"{tp_lo:.2f} - {tp_hi:.2f}".replace(".", ","),
        "tp_peak": tp_peak, "tp_pct": tp_pct_now,
        "bb_sum": bb_summary,
        "g": cur["gtgd"], "g20": cur["gtgd20"], "h52": cur["h52"],
        "m100": (price - cur["ma100"]) / cur["ma100"] * 100 if pd.notna(cur["ma100"]) else 0.0,
        "m200": (price - cur["ma200"]) / cur["ma200"] * 100 if pd.notna(cur["ma200"]) else 0.0,
        "wr": wr, "df": df, "trs": trs
    })

rows.sort(key=lambda x: (x["bs"], -x["g"]))
vn = lambda x, d=2, s="": f"{s}{x:,.{d}f}".replace(".", ",") if pd.notna(x) else "N/A"

if rows:
    html = '<div class="tbl-wrap"><table class="tbl"><thead><tr><th>Mã</th><th>Giá</th><th>% Tăng</th><th>Trạng thái</th><th>Hành động</th><th>Cách (p) ▲</th><th>Giá tín hiệu</th><th>Vùng mua Re-test</th><th>Giá Bán Cắt Lỗ</th><th>Chốt Lời (Đỉnh bán)</th><th>Tín hiệu Bollinger (D/W/M)</th><th>Lãi/Lỗ %</th><th>GTGD (tỷ)</th><th>% MA200</th><th>Tỉ lệ thắng</th></tr></thead><tbody>'
    for r in rows:
        dc = "g" if r["d"] > 0 else ("r" if r["d"] < 0 else "")
        pc = "g" if r["pnl"] > 0 else ("r" if r["pnl"] < 0 else "")
        if r["type"] == "BÁN":
            bd = '<span class="b-sell">BÁN</span>'
        elif r["type"] == "CHỜ":
            bd = '<span class="act-wait">CHỜ</span>'
        elif mk == "hunt":
            bd = f'<span class="b-hunt">NỀN</span>{"<span class=b-new>MỚI</span>" if r["bs"] == 0 else ""}'
        else:
            bd = f'<span class="b-buy">MUA</span>{"<span class=b-new>MỚI</span>" if r["bs"] == 0 else ""}'

        act_html = f"<span class='act-{r['act_code']}'>{r['act_label']}</span>"
        retest_html = r["retest"] if r["type"] == "MUA" else "—"
        sl_html = f"{vn(r['sl_p'], 2)} ({vn(r['sl_pct'], 1)}%)"
        tp_html = f"{r['tp_zone']} (+{vn(r['tp_pct'], 1)}%)"
        bb_cls = "r" if "Trên" in r["bb_sum"] else ("g" if "Dưới" in r["bb_sum"] else "")
        bs_txt = str(r["bs"]) if r["bs"] < 999 else "—"

        html += (
            f"<tr>"
            f"<td>{r['tk']}</td>"
            f"<td><b>{vn(r['p'], 2).rstrip('0').rstrip(',')}</b></td>"
            f"<td class='{dc}'>{vn(r['d'], 2, '+' if r['d'] > 0 else '')}%</td>"
            f"<td>{bd}</td>"
            f"<td>{act_html}</td>"
            f"<td>{bs_txt}</td>"
            f"<td>{vn(r['sp'], 2).rstrip('0').rstrip(',')}</td>"
            f"<td class='retest-cell'>{retest_html}</td>"
            f"<td class='sl-cell'>{sl_html}</td>"
            f"<td class='tp-cell'>{tp_html}</td>"
            f"<td class='{bb_cls}'>{r['bb_sum']}</td>"
            f"<td class='{pc}'>{vn(r['pnl'], 2, '+' if r['pnl'] >= 0 else '')}%</td>"
            f"<td>{vn(r['g'], 2)}</td>"
            f"<td class='{'g' if r['m200'] > 0 else 'r'}'>{vn(r['m200'], 2, '+' if r['m200'] > 0 else '')}%</td>"
            f"<td>{r['wr']}%</td>"
            f"</tr>"
        )
    st.markdown(html + "</tbody></table></div>", unsafe_allow_html=True)
    st.caption("Cột 'Chốt Lời (Đỉnh bán)' tính theo vùng đỉnh cũ/râu nến bị xả gần nhất. Cột 'Bollinger' tự cảnh báo khi giá chạm dải trên/dưới khung Ngày, Tuần, Tháng.")

    st.markdown("---")
    sel = st.selectbox("🔍 Chọn mã để mở biểu đồ IchiSmart Pro & Dải Bollinger:", [x["tk"] for x in rows])
    ch = next(x for x in rows if x["tk"] == sel)
    df_c, trs = ch["df"].tail(130).copy(), ch["trs"]
    c_pnl = sum(t["pnl"] for t in trs)
    o_pnl = ch["pnl"] if ch["type"] == "MUA" else 0.0
    t_pnl = c_pnl + o_pnl

    k1, k2, k3, k4 = st.columns(4)
    k1.markdown(f"<div class='kpi'><div class='kpi-t'>Hiệu suất Robot</div><div class='kpi-v'>{ch['wr']}% thắng ({len(trs)} lệnh)</div><div class='kpi-s'>Tổng lãi/lỗ: <b class='{'g' if t_pnl>=0 else 'r'}'>{vn(t_pnl,1,'+')}%</b></div></div>", unsafe_allow_html=True)
    k2.markdown(f"<div class='kpi'><div class='kpi-t'>Vùng Mua Re-test (LO)</div><div class='kpi-v g'>{ch['retest']}</div><div class='kpi-s'>Giá tín hiệu: {vn(ch['sp'],2)}</div></div>", unsafe_allow_html=True)
    k3.markdown(f"<div class='kpi'><div class='kpi-t'>Giá Bán Cắt Lỗ (SL)</div><div class='kpi-v r'>{vn(ch['sl_p'], 2)}</div><div class='kpi-s'>Rủi ro từ giá hiện tại: {vn(ch['sl_pct'], 1)}%</div></div>", unsafe_allow_html=True)
    k4.markdown(f"<div class='kpi'><div class='kpi-t'>Chốt Lời (Đỉnh bị bán gần nhất)</div><div class='kpi-v' style='color:#1D4ED8'>{ch['tp_zone']}</div><div class='kpi-s'>Dư địa tới đỉnh bán: +{vn(ch['tp_pct'], 1)}%</div></div>", unsafe_allow_html=True)

    c_left, c_right = st.columns([3.1, 1.2])
    with c_left:
        fig = go.Figure()
        reg_s, t_s, s_i = df_c[f"reg_{mk}"].values, df_c["t"].values, 0
        for i in range(1, len(df_c)):
            if reg_s[i] != reg_s[i - 1] or i == len(df_c) - 1:
                if reg_s[s_i] != 0:
                    fig.add_vrect(
                        x0=t_s[s_i], x1=t_s[i],
                        fillcolor="rgba(16,185,129,0.08)" if reg_s[s_i] == 1 else "rgba(239,68,68,0.08)",
                        layer="below", line_width=0
                    )
                s_i = i

        fig.add_trace(go.Scatter(x=df_c["t"], y=df_c["bb_u_d"], name="BB Trên (1D)", line=dict(color="rgba(59,130,246,0.45)", width=1, dash="dot")))
        fig.add_trace(go.Scatter(x=df_c["t"], y=df_c["bb_l_d"], name="BB Dưới (1D)", line=dict(color="rgba(59,130,246,0.45)", width=1, dash="dot"), fill="tonexty", fillcolor="rgba(59,130,246,0.04)"))

        fig.add_trace(go.Candlestick(x=df_c["t"], open=df_c["o"], high=df_c["h"], low=df_c["l"], close=df_c["c"], name=sel, increasing_line_color="#10B981", decreasing_line_color="#EF4444"))
        fig.add_trace(go.Scatter(x=df_c["t"], y=df_c["l1"], name="Kijun 65", line=dict(color="#00897B", width=2)))
        fig.add_trace(go.Scatter(x=df_c["t"], y=df_c["l2"], name="Kijun 129", line=dict(color="#795548", width=1.2)))
        fig.add_trace(go.Scatter(x=df_c["t"], y=df_c["ma200"], name="MA200", line=dict(color="#9C27B0", width=1.8)))

        fig.add_hline(y=ch["sl_p"], line_dash="dash", line_color="#DC2626", annotation_text=f"Cắt lỗ {vn(ch['sl_p'],2)}", annotation_position="bottom right")
        fig.add_hline(y=ch["tp_peak"], line_dash="dash", line_color="#2563EB", annotation_text=f"Chốt lời {vn(ch['tp_peak'],2)}", annotation_position="top right")

        buys, sells = df_c[df_c[f"sig_{mk}"] == "MUA"], df_c[df_c[f"sig_{mk}"] == "BÁN"]
        fig.add_trace(go.Scatter(x=buys["t"], y=buys["l"] * 0.985, mode="markers+text", text=["MUA " + str(round(x, 2)) for x in buys["c"]], textposition="bottom center", marker=dict(symbol="triangle-up", size=10, color="#10B981"), name="MUA"))
        fig.add_trace(go.Scatter(x=sells["t"], y=sells["h"] * 1.015, mode="markers+text", text=["BÁN " + str(round(x, 2)) for x in sells["c"]], textposition="top center", marker=dict(symbol="triangle-down", size=10, color="#EF4444"), name="BÁN"))
        fig.update_layout(height=480, margin=dict(l=10, r=10, t=20, b=10), xaxis_rangeslider_visible=False, plot_bgcolor="#FFF", paper_bgcolor="#FFF", legend=dict(orientation="h", y=1.06))
        st.plotly_chart(fig, use_container_width=True)

    with c_right:
        st.markdown(f"<div class='{'sbox' if ch['type'] == 'MUA' else 'sbox-r'}'><div style='font-size:.8rem;opacity:.9'>Trạng thái ({ch['act_label']})</div><div style='font-size:1.25rem;font-weight:700'>ĐANG {ch['type']} @ {vn(ch['sp'], 2)}</div><div style='font-size:.78rem;margin-top:3px'>Từ {ch['dt']} ({vn(ch['pnl'], 2, '+' if ch['pnl'] >= 0 else '')}%)</div></div>", unsafe_allow_html=True)
        lr = ch["df"].iloc[-1]
        st_d = bb_touch_status(lr["h"], lr["l"], lr["c"], lr["bb_u_d"], lr["bb_l_d"], "Ngày")
        st_w = bb_touch_status(lr["h"], lr["l"], lr["c"], lr["bb_u_w"], lr["bb_l_w"], "Tuần")
        st_m = bb_touch_status(lr["h"], lr["l"], lr["c"], lr["bb_u_m"], lr["bb_l_m"], "Tháng")

        st.markdown(f"""
        <div class="info-card">
            <b>🎯 Kế hoạch Giao dịch</b><br>
            • <b>Canh mua LO:</b> <span class="g">{ch['retest']}</span><br>
            • <b>Bán Chốt lời (Đỉnh cũ):</b> <span style="color:#1D4ED8;font-weight:700">{ch['tp_zone']}</span> (+{vn(ch['tp_pct'],1)}%)<br>
            • <b>Bán Cắt lỗ (SL):</b> <span class="r">{vn(ch['sl_p'],2)}</span> ({vn(ch['sl_pct'],1)}%)
        </div>
        <div class="info-card">
            <b>📏 Bollinger Đa Khung (20, 2)</b><br>
            • {st_d}<br>
            • {st_w}<br>
            • {st_m}
        </div>
        <div class="info-card">
            <b>📊 Thông số IchiSmart Pro</b><br>
            • <b>65 / 129 / 234:</b> {vn(lr['l1'], 2)} / {vn(lr['l2'], 2)} / {vn(lr['l3'], 2)}<br>
            • <b>MCDX:</b> Lập <b class="r">{int(lr['bnk'])}%</b> | Cơ <b class="warn">{int(lr['hot'])}%</b> | Cá <b class="g">{int(lr['ret'])}%</b><br>
            • <b>RSI(14):</b> {vn(lr['rsi'], 1)} | <b>Mây:</b> {'Trên 🟢' if lr['c'] > lr['cloud'] else 'Dưới 🔴'}
        </div>
        """, unsafe_allow_html=True)
else:
    if len(data_map) == 0:
        st.error("Không tải được dữ liệu cho mã này từ các nguồn sàn VN. Hãy bấm nút '↻ Cập nhật' để thử lại.")
    else:
        st.info(f"Đã quét xong {len(data_map)} mã, không có mã nào khớp bộ lọc hiện tại (thử tăng số phiên từ 1 lên 3).")
