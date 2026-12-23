import streamlit as st
import pandas as pd
import numpy as np
import requests
import plotly.graph_objects as go
from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor

st.set_page_config(page_title="Robot Tín Hiệu - Bộ Lọc Cổ Phiếu", layout="wide")

st.markdown("""<meta name="google" content="notranslate"><style>
.stApp{background:#F8FAFC;color:#1E3A8A;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}
.block-container{padding-top:1.2rem;padding-bottom:2rem;max-width:1540px}
div[data-testid="stHorizontalBlock"] .stButton>button{border-radius:20px;font-weight:700;font-size:.86rem;border:1px solid #93C5FD;background:#EFF6FF;color:#1D4ED8;box-shadow:0 1px 3px rgba(37,99,235,.12);transition:all .2s}
div[data-testid="stHorizontalBlock"] .stButton>button:hover{background:#DBEAFE;border-color:#3B82F6;color:#1E40AF}
div[data-testid="stHorizontalBlock"] .stButton>button[kind="primary"]{background:linear-gradient(135deg,#0284C7,#2563EB);color:#FFF;border:none;box-shadow:0 3px 8px rgba(37,99,235,.32)}
.up-btn button{background:linear-gradient(135deg,#F59E0B,#EA580C)!important;color:#FFF!important;border:none!important;border-radius:8px!important;font-weight:700!important;box-shadow:0 2px 6px rgba(234,88,12,.25)!important}
.tbl-wrap{overflow-x:auto;background:#FFFFFF;border-radius:12px;border:1px solid #BAE6FD;box-shadow:0 2px 6px rgba(2,132,199,.06)}
.tbl{width:100%;border-collapse:collapse;font-size:.83rem}
.tbl th{background:linear-gradient(135deg,#0284C7,#2563EB);color:#FFFFFF;padding:11px 8px;border-bottom:2px solid #1D4ED8;text-align:right;white-space:nowrap;font-weight:700}
.tbl td{padding:10px 8px;border-bottom:1px solid #E0F2FE;text-align:right;white-space:nowrap;color:#1E293B}
.tbl th:first-child,.tbl td:first-child{text-align:left;padding-left:14px;font-weight:700;color:#1D4ED8}
.tbl th:nth-child(4),.tbl td:nth-child(4),.tbl th:nth-child(5),.tbl td:nth-child(5){text-align:left}
.tbl tr:hover{background:#F0F9FF}
.b-buy{background:#10B981;color:#FFF;padding:3px 8px;border-radius:5px;font-size:.72rem;font-weight:700;display:inline-block}
.b-sell{background:#EF4444;color:#FFF;padding:3px 8px;border-radius:5px;font-size:.72rem;font-weight:700;display:inline-block}
.b-hunt{background:#6366F1;color:#FFF;padding:3px 8px;border-radius:5px;font-size:.72rem;font-weight:700;display:inline-block}
.b-new{color:#DC2626;font-size:.72rem;font-weight:800;margin-left:4px}
.act-new{background:#DCFCE7;color:#15803D;padding:3px 8px;border-radius:6px;font-weight:700;font-size:.73rem;display:inline-block}
.act-hold{background:#E0F2FE;color:#0369A1;padding:3px 8px;border-radius:6px;font-weight:700;font-size:.73rem;display:inline-block}
.act-exit{background:#FEE2E2;color:#B91C1C;padding:3px 8px;border-radius:6px;font-weight:700;font-size:.73rem;display:inline-block}
.act-wait{background:#E0E7FF;color:#4338CA;padding:3px 8px;border-radius:6px;font-weight:600;font-size:.73rem;display:inline-block}
.retest-cell{background:#F0FDF4;color:#166534;font-weight:700}
.sl-cell{background:#FEF2F2;color:#B91C1C;font-weight:700}
.tp-cell{background:#EFF6FF;color:#1D4ED8;font-weight:700}
.g{color:#059669;font-weight:700}
.r{color:#DC2626;font-weight:700}
.warn{color:#D97706;font-weight:700}
.kpi{border:1px solid #BAE6FD;border-radius:12px;padding:13px 16px;background:#FFF;box-shadow:0 2px 4px rgba(2,132,199,.05)}
.kpi-t{color:#0284C7;font-size:.78rem;margin-bottom:3px;font-weight:700}
.kpi-v{font-size:1.3rem;font-weight:800;color:#1E3A8A}
.kpi-s{font-size:.75rem;color:#475569;margin-top:2px}
.sbox{background:linear-gradient(135deg,#059669,#10B981);color:#FFF;border-radius:12px;padding:12px 15px;margin-bottom:10px;box-shadow:0 2px 6px rgba(16,185,129,.25)}
.sbox-r{background:linear-gradient(135deg,#DC2626,#EF4444);color:#FFF;border-radius:12px;padding:12px 15px;margin-bottom:10px;box-shadow:0 2px 6px rgba(239,68,68,.25)}
.stat-tbl{width:100%;border-collapse:separate;border-spacing:0 3px;font-size:.8rem}
.stat-tbl td.lbl{background:#0284C7;color:#FFF;padding:6px 10px;font-weight:600;border-radius:5px 0 0 5px;width:38%;white-space:nowrap}
.stat-tbl td.val{color:#FFF;padding:6px 10px;font-weight:700;text-align:center;border-radius:0 5px 5px 0}
.bg-purp{background:#7C3AED}
.bg-teal{background:#0D9488}
.bg-red{background:#DC2626}
.bg-grn{background:#16A34A}
.bg-org{background:#EA580C}
.bg-slate{background:#0369A1}
.bg-blue{background:#2563EB}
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

def fmt_bb_val(val):
    if pd.isna(val):
        return "?"
    return f"{val:.2f}".rstrip("0").rstrip(".")

def format_bb_3tf(row):
    d_str = f"D-{fmt_bb_val(row['bb_l_d'])}/{fmt_bb_val(row['bb_u_d'])}"
    w_str = f"W-{fmt_bb_val(row['bb_l_w'])}/{fmt_bb_val(row['bb_u_w'])}"
    m_str = f"M-{fmt_bb_val(row['bb_l_m'])}/{fmt_bb_val(row['bb_u_m'])}"
    return f"{d_str}; {w_str}; {m_str}"

def get_bb_touch_status(row):
    hits_up, hits_dn = [], []
    for tf, u_col, l_col in [("D", "bb_u_d", "bb_l_d"), ("W", "bb_u_w", "bb_l_w"), ("M", "bb_u_m", "bb_l_m")]:
        if pd.notna(row[u_col]) and row["h"] >= row[u_col] * 0.992:
            hits_up.append(tf)
        elif pd.notna(row[l_col]) and row["l"] <= row[l_col] * 1.008:
            hits_dn.append(tf)

    if hits_up and hits_dn:
        return f"Trên {'/'.join(hits_up)} | Dưới {'/'.join(hits_dn)}", "warn"
    if hits_up:
        return f"Chạm Trên {'/'.join(hits_up)}", "r"
    if hits_dn:
        return f"Chạm Dưới {'/'.join(hits_dn)}", "g"
    return "Trong biên D/W/M", ""

def calc_rsi(c, n=14):
    d = c.diff()
    up = d.where(d > 0, 0.0).ewm(alpha=1/n, adjust=False).mean()
    dn = (-d.where(d < 0, 0.0)).ewm(alpha=1/n, adjust=False).mean()
    return 100 - (100 / (1 + up / dn.replace(0, np.nan)))

def detect_rsi_div(c, rsi, lookback=14):
    if len(c) < lookback + 5:
        return "Không PK", "bg-blue"
    c_sub = c.tail(lookback).values
    r_sub = rsi.tail(lookback).values
    mid = lookback // 2
    p1_min, p2_min = np.min(c_sub[:mid]), np.min(c_sub[mid:])
    r1_min, r2_min = np.min(r_sub[:mid]), np.min(r_sub[mid:])
    p1_max, p2_max = np.max(c_sub[:mid]), np.max(c_sub[mid:])
    r1_max, r2_max = np.max(r_sub[:mid]), np.max(r_sub[mid:])
    if p2_min < p1_min * 0.995 and r2_min > r1_min + 1.5:
        return "PK Dương ▲", "bg-teal"
    if p2_max > p1_max * 1.005 and r2_max < r1_max - 1.5:
        return "PK Âm ▼", "bg-red"
    return "Không PK", "bg-blue"

def analyze_swings(h_s, l_s, order=3):
    hi, lo = h_s.values, l_s.values
    n = len(hi)
    if n < order * 4:
        return "Đáy~ | Đỉnh~"
    peaks, troughs = [], []
    for i in range(order, n - order):
        if hi[i] == np.max(hi[i - order:i + order + 1]):
            peaks.append(hi[i])
        if lo[i] == np.min(lo[i - order:i + order + 1]):
            troughs.append(lo[i])
    if len(troughs) >= 2:
        t_st = "Đáy↑" if troughs[-1] > troughs[-2] * 1.005 else ("Đáy↓" if troughs[-1] < troughs[-2] * 0.995 else "Đáy~")
    else:
        t_st = "Đáy~"
    if len(peaks) >= 2:
        p_st = "Đỉnh↑" if peaks[-1] > peaks[-2] * 1.005 else ("Đỉnh↓" if peaks[-1] < peaks[-2] * 0.995 else "Đỉnh~")
    else:
        p_st = "Đỉnh~"
    return f"{t_st} | {p_st}"

def calc_bb_and_macd_mtf(df):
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
    macd_w = c_w.ewm(span=12, adjust=False).mean() - c_w.ewm(span=26, adjust=False).mean()
    sig_w = macd_w.ewm(span=9, adjust=False).mean()
    mtf_w = pd.DataFrame({
        "bb_u_w": mb_w + 2 * sd_w,
        "bb_m_w": mb_w,
        "bb_l_w": mb_w - 2 * sd_w,
        "macd_w_up": (macd_w > sig_w).astype(int)
    })

    c_m = df_idx["c"].resample("ME").last().dropna()
    mb_m = c_m.rolling(20, min_periods=6).mean()
    sd_m = c_m.rolling(20, min_periods=6).std()
    macd_m = c_m.ewm(span=12, adjust=False).mean() - c_m.ewm(span=26, adjust=False).mean()
    sig_m = macd_m.ewm(span=9, adjust=False).mean()
    mtf_m = pd.DataFrame({
        "bb_u_m": mb_m + 2 * sd_m,
        "bb_m_m": mb_m,
        "bb_l_m": mb_m - 2 * sd_m,
        "macd_m_up": (macd_m > sig_m).astype(int)
    })

    df_merged = pd.merge_asof(df.sort_values("t"), mtf_w.sort_index(), left_on="t", right_index=True, direction="backward")
    df_merged = pd.merge_asof(df_merged, mtf_m.sort_index(), left_on="t", right_index=True, direction="backward")
    return df_merged

def predict_kijun_cross(df):
    if len(df) < 10:
        return "Chưa đủ dữ liệu", "bg-slate"

    pairs = [
        ("65x129", "l1", "l2"),
        ("129x234", "l2", "l3"),
        ("65x234", "l1", "l3")
    ]
    candidates = []
    for label, fast_col, slow_col in pairs:
        s_fast = df[fast_col].tail(6).dropna()
        s_slow = df[slow_col].tail(6).dropna()
        if len(s_fast) < 6 or len(s_slow) < 6:
            continue
        diff = s_fast.values - s_slow.values
        cur_diff = diff[-1]
        vel = (diff[-1] - diff[0]) / 5.0

        if abs(cur_diff) < 1e-6:
            candidates.append((0, f"{label}: Đang cắt ({'Lên ▲' if vel >= 0 else 'Xuống ▼'})", "bg-grn" if vel >= 0 else "bg-red"))
        elif cur_diff < 0 and vel > 0:
            bars = int(np.ceil(abs(cur_diff) / vel))
            if bars <= 25:
                candidates.append((bars, f"{label}: ~{bars}p (Cắt lên ▲)", "bg-grn"))
        elif cur_diff > 0 and vel < 0:
            bars = int(np.ceil(abs(cur_diff) / abs(vel)))
            if bars <= 25:
                candidates.append((bars, f"{label}: ~{bars}p (Cắt xuống ▼)", "bg-red"))

    if candidates:
        candidates.sort(key=lambda x: x[0])
        return candidates[0][1], candidates[0][2]

    lr = df.iloc[-1]
    if pd.notna(lr["l1"]) and pd.notna(lr["l2"]) and pd.notna(lr["l3"]):
        if lr["l1"] > lr["l2"] > lr["l3"]:
            return "Mở rộng Tăng ▲ (65>129>234)", "bg-grn"
        if lr["l1"] < lr["l2"] < lr["l3"]:
            return "Mở rộng Giảm ▼ (65<129<234)", "bg-red"
    return "Đi ngang (Chưa cắt <25p)", "bg-org"

def fmt_vol_shares(v_avg):
    if pd.isna(v_avg) or v_avg <= 0:
        return "N/A"
    if v_avg >= 1e6:
        return f"{v_avg / 1e6:,.2f} Tr CP".replace(".", ",")
    return f"{v_avg / 1e3:,.1f} Nghìn CP".replace(".", ",")

def find_supply_zone(df, price):
    h, o, c = df["h"].values, df["o"].values, df["c"].values
    n = len(df)
    peaks = []
    for i in range(max(5, n - 120), n - 1):
        if 2 <= i <= n - 3:
            if h[i] >= h[i-1] and h[i] >= h[i-2] and h[i] >= h[i+1] and h[i] >= h[i+2]:
                if h[i] > price * 1.008:
                    peaks.append(h[i])
        body = abs(c[i] - o[i])
        upper_wick = h[i] - max(o[i], c[i])
        if upper_wick > body * 1.2 and h[i] > price * 1.008:
            peaks.append(h[i])

    if peaks:
        tp_near = min(peaks)
        return round(tp_near * 0.99, 2), round(tp_near, 2), tp_near
    tp_near = round(price * 1.10, 2)
    return round(price * 1.08, 2), tp_near, tp_near

def fetch_one(tk):
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    to_t = int(datetime.now().timestamp())
    fr_t = int((datetime.now() - timedelta(days=600)).timestamp())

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

@st.cache_data(ttl=900, show_spinner=False)
def fetch_vni_and_1h(tk):
    headers = {"User-Agent": "Mozilla/5.0"}
    to_t = int(datetime.now().timestamp())
    vni_txt, vni_cls = "N/A", "bg-slate"
    try:
        fr_vni = int((datetime.now() - timedelta(days=60)).timestamp())
        rv = requests.get(f"https://dchart-api.vndirect.com.vn/dchart/history?resolution=D&symbol=VNINDEX&from={fr_vni}&to={to_t}", headers=headers, timeout=5).json()
        if rv.get("s") == "ok" and len(rv.get("v", [])) >= 5:
            vols = np.array(rv["v"], float)
            closes = np.array(rv["c"], float)
            val_cur = (vols[-1] * closes[-1] * 22) / 1e9
            val_ma20 = np.mean(vols[-20:] * closes[-20:] * 22) / 1e9
            pct_vni = int(round((val_cur / val_ma20) * 100)) if val_ma20 > 0 else 100
            vni_txt = f"{val_cur:,.1f} Nghìn Tỷ ({pct_vni}%)"
            vni_cls = "bg-teal" if pct_vni >= 100 else "bg-slate"
    except Exception:
        pass

    rsi_1h_txt, rsi_1h_cls = "N/A", "bg-blue"
    try:
        fr_1h = int((datetime.now() - timedelta(days=45)).timestamp())
        rh = requests.get(f"https://dchart-api.vndirect.com.vn/dchart/history?resolution=60&symbol={tk}&from={fr_1h}&to={to_t}", headers=headers, timeout=5).json()
        if rh.get("s") == "ok" and len(rh.get("c", [])) >= 20:
            c1h = pd.Series(np.array(rh["c"], float))
            r1h = calc_rsi(c1h, 14)
            pk1h, cls1h = detect_rsi_div(c1h, r1h, lookback=16)
            rsi_1h_txt = f"{r1h.iloc[-1]:.1f} | {pk1h}"
            rsi_1h_cls = cls1h
    except Exception:
        pass

    return vni_txt, vni_cls, rsi_1h_txt, rsi_1h_cls

def compute_indicators(df):
    df = calc_bb_and_macd_mtf(df)
    c, h, l, v = df["c"], df["h"], df["l"], df["v"]
    df["gtgd"] = (c * v) / 1e6
    df["gtgd20"] = df["gtgd"].rolling(20, min_periods=5).mean()
    df["v_ma20"] = v.rolling(20, min_periods=5).mean()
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
    df["vol_pct"] = (v / df["v_ma20"].replace(0, np.nan)) * 100

    ab3 = (c > df["l1"]) & (c > df["l2"]) & (c > df["l3"])
    ab_c = c > df["cloud"]
    m_up = df["macd"] > df["sig"]
    x_l1 = (c > df["l1"]) & (c.shift(1) <= df["l1"].shift(1))
    x_mc = m_up & (~m_up.shift(1).fillna(False))
    x_kj = (c > df["kj"]) & (c.shift(1) <= df["kj"].shift(1))

    rb_vip = (x_l1 | (ab3 & x_mc)) & (ab_c | (df["bnk"] >= 20)) & (v >= df["v_ma20"] * 1.1)
    rs_vip = (c < df["l1"]) & (c.shift(1) >= df["l1"].shift(1)) & (~m_up) & ((~ab_c) | (df["rsi"] < 45))

    rb_t = (x_kj | ((c > df["kj"]) & x_mc)) & (c > df["tk"]) & (df["rsi"].between(48, 74)) & (v >= df["v_ma20"] * 1.15)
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

st.markdown("""<h3 style='color:#0284C7;margin-bottom:4px;font-weight:800'>🚀 Bộ lọc cổ phiếu • IchiSmart Pro & Bollinger MTF</h3>
<div style='color:#2563EB;font-size:.88rem;margin-bottom:12px'>Tích hợp <b>Cảnh báo chạm Bollinger (D/W/M)</b>, <b>3 đường 65/129/234</b>, <b>MACD 3 khung</b> và <b>Dự báo giao cắt</b>.</div>""", unsafe_allow_html=True)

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
q_tk = f4.text_input("Tìm", placeholder="Tìm mã (VD: PVS, POS, PCB)...", label_visibility="collapsed").strip().upper()
f5.markdown(f"<div style='padding-top:8px;color:#0284C7;font-size:.82rem;text-align:right'>Dữ liệu lúc <b>{now_vn}</b></div>", unsafe_allow_html=True)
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

rows = []
for tk, df in data_map.items():
    sigs = df[df[f"sig_{mk}"] != ""]
    last = len(df) - 1
    cur = df.iloc[last]

    if sigs.empty:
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

    bb_touch_txt, bb_cls = get_bb_touch_status(cur)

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
        "retest_lo": retest_lo, "retest_hi": retest_hi,
        "sl_p": sl_price, "sl_pct": sl_pct_now,
        "tp_zone": f"{tp_lo:.2f} - {tp_hi:.2f}".replace(".", ","),
        "tp_peak": tp_peak, "tp_pct": tp_pct_now,
        "bb_touch": bb_touch_txt, "bb_cls": bb_cls,
        "g": cur["gtgd"], "g20": cur["gtgd20"], "h52": cur["h52"],
        "m100": (price - cur["ma100"]) / cur["ma100"] * 100 if pd.notna(cur["ma100"]) else 0.0,
        "m200": (price - cur["ma200"]) / cur["ma200"] * 100 if pd.notna(cur["ma200"]) else 0.0,
        "wr": wr, "df": df, "trs": trs
    })

rows.sort(key=lambda x: (x["bs"], -x["g"]))
vn = lambda x, d=2, s="": f"{s}{x:,.{d}f}".replace(".", ",") if pd.notna(x) else "N/A"

if rows:
    html = '<div class="tbl-wrap"><table class="tbl"><thead><tr><th>Mã</th><th>Giá</th><th>% Tăng</th><th>Trạng thái</th><th>Hành động</th><th>Cách (p) ▲</th><th>Giá tín hiệu</th><th>Vùng mua Re-test</th><th>Giá Bán Cắt Lỗ</th><th>Chốt Lời (Đỉnh bán)</th><th>Chạm Bollinger (D/W/M)</th><th>Lãi/Lỗ %</th><th>GTGD (tỷ)</th><th>% MA200</th><th>Tỉ lệ thắng</th></tr></thead><tbody>'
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
            f"<td class='{r['bb_cls']}'>{r['bb_touch']}</td>"
            f"<td class='{pc}'>{vn(r['pnl'], 2, '+' if r['pnl'] >= 0 else '')}%</td>"
            f"<td>{vn(r['g'], 2)}</td>"
            f"<td class='{'g' if r['m200'] > 0 else 'r'}'>{vn(r['m200'], 2, '+' if r['m200'] > 0 else '')}%</td>"
            f"<td>{r['wr']}%</td>"
            f"</tr>"
        )
    st.markdown(html + "</tbody></table></div>", unsafe_allow_html=True)

    st.markdown("---")
    sel = st.selectbox("🔍 Chọn mã để mở biểu đồ IchiSmart Pro & Bảng Thống Kê Chi Tiết:", [x["tk"] for x in rows])
    ch = next(x for x in rows if x["tk"] == sel)
    df_full = ch["df"]
    df_c, trs = df_full.tail(130).copy(), ch["trs"]
    c_pnl = sum(t["pnl"] for t in trs)
    o_pnl = ch["pnl"] if ch["type"] == "MUA" else 0.0
    t_pnl = c_pnl + o_pnl

    k1, k2, k3, k4 = st.columns(4)
    k1.markdown(f"<div class='kpi'><div class='kpi-t'>Hiệu suất Robot</div><div class='kpi-v'>{ch['wr']}% thắng ({len(trs)} lệnh)</div><div class='kpi-s'>Tổng lãi/lỗ: <b class='{'g' if t_pnl>=0 else 'r'}'>{vn(t_pnl,1,'+')}%</b></div></div>", unsafe_allow_html=True)
    k2.markdown(f"<div class='kpi'><div class='kpi-t'>Vùng Mua Re-test (LO)</div><div class='kpi-v g'>{ch['retest']}</div><div class='kpi-s'>Giá tín hiệu: {vn(ch['sp'],2)}</div></div>", unsafe_allow_html=True)
    k3.markdown(f"<div class='kpi'><div class='kpi-t'>Giá Bán Cắt Lỗ (SL)</div><div class='kpi-v r'>{vn(ch['sl_p'], 2)}</div><div class='kpi-s'>Rủi ro từ giá hiện tại: {vn(ch['sl_pct'], 1)}%</div></div>", unsafe_allow_html=True)
    k4.markdown(f"<div class='kpi'><div class='kpi-t'>Chốt Lời (Đỉnh bị bán gần nhất)</div><div class='kpi-v' style='color:#1D4ED8'>{ch['tp_zone']}</div><div class='kpi-s'>Dư địa tới đỉnh bán: +{vn(ch['tp_pct'], 1)}%</div></div>", unsafe_allow_html=True)

    c_left, c_right = st.columns([2.9, 1.45])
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

        fig.add_trace(go.Scatter(x=df_c["t"], y=df_c["l3"], name="Kijun 234", line=dict(color="#1E3A8A", width=3.2)))
        fig.add_trace(go.Scatter(x=df_c["t"], y=df_c["l2"], name="Kijun 129", line=dict(color="#8D4004", width=2.2)))
        fig.add_trace(go.Scatter(x=df_c["t"], y=df_c["l1"], name="Kijun 65", line=dict(color="#0D9488", width=1.4)))
        fig.add_trace(go.Scatter(x=df_c["t"], y=df_c["ma200"], name="MA200", line=dict(color="#9C27B0", width=1.6, dash="dash")))

        fig.add_hline(y=ch["sl_p"], line_dash="dash", line_color="#DC2626", annotation_text=f"Cắt lỗ {vn(ch['sl_p'],2)}", annotation_position="bottom right")
        fig.add_hline(y=ch["tp_peak"], line_dash="dash", line_color="#2563EB", annotation_text=f"Chốt lời {vn(ch['tp_peak'],2)}", annotation_position="top right")

        buys, sells = df_c[df_c[f"sig_{mk}"] == "MUA"], df_c[df_c[f"sig_{mk}"] == "BÁN"]
        fig.add_trace(go.Scatter(x=buys["t"], y=buys["l"] * 0.985, mode="markers+text", text=["MUA " + str(round(x, 2)) for x in buys["c"]], textposition="bottom center", marker=dict(symbol="triangle-up", size=10, color="#10B981"), name="MUA"))
        fig.add_trace(go.Scatter(x=sells["t"], y=sells["h"] * 1.015, mode="markers+text", text=["BÁN " + str(round(x, 2)) for x in sells["c"]], textposition="top center", marker=dict(symbol="triangle-down", size=10, color="#EF4444"), name="BÁN"))
        fig.update_layout(height=600, margin=dict(l=10, r=10, t=20, b=10), xaxis_rangeslider_visible=False, plot_bgcolor="#FFF", paper_bgcolor="#FFF", legend=dict(orientation="h", y=1.05))
        st.plotly_chart(fig, use_container_width=True)

    with c_right:
        st.markdown(f"<div class='{'sbox' if ch['type'] == 'MUA' else 'sbox-r'}'><div style='font-size:.8rem;opacity:.9'>Trạng thái ({ch['act_label']})</div><div style='font-size:1.2rem;font-weight:700'>ĐANG {ch['type']} @ {vn(ch['sp'], 2)}</div><div style='font-size:.78rem;margin-top:2px'>Từ {ch['dt']} ({vn(ch['pnl'], 2, '+' if ch['pnl'] >= 0 else '')}%)</div></div>", unsafe_allow_html=True)

        lr = df_full.iloc[-1]
        vni_txt, vni_cls, rsi_1h_txt, rsi_1h_cls = fetch_vni_and_1h(sel)

        ab3_now = lr["c"] > max(lr["l1"], lr["l2"], lr["l3"])
        bl3_now = lr["c"] < min(lr["l1"], lr["l2"], lr["l3"])
        if ab3_now and lr["c"] > lr["cloud"]:
            pha_txt, pha_cls = "TĂNG MẠNH (Uptrend)", "bg-grn"
        elif bl3_now and lr["rsi"] < 42:
            pha_txt, pha_cls = "GIẢM SÂU (Hồi)" if lr["c"] > df_full.iloc[-2]["c"] else "GIẢM SÂU", "bg-purp"
        else:
            pha_txt, pha_cls = "TÍCH LŨY / SIDEWAY", "bg-org"

        ret5 = (df_full["c"].shift(-5) - df_full["c"]) / df_full["c"] * 100
        prob_t = int(round((ret5.dropna() > 0).mean() * 100)) if len(ret5.dropna()) > 10 else 55
        t_plus_txt = f"{'TĂNG' if prob_t >= 50 else 'GIẢM'} T+ {prob_t if prob_t >= 50 else 100 - prob_t}% (~3-6p)"
        t_plus_cls = "bg-grn" if prob_t >= 50 else "bg-red"

        ret24 = (df_full["c"].shift(-24) - df_full["c"]) / df_full["c"] * 100
        valid24 = ret24.dropna()
        if len(valid24) > 10:
            up24_prob = int(round((valid24 > 0).mean() * 100))
            avg24 = valid24.mean()
            if up24_prob >= 50:
                long_txt, long_cls = f"TĂNG {up24_prob}% (~24p {avg24:+.1f}%)", "bg-grn"
            else:
                long_txt, long_cls = f"GIẢM {100 - up24_prob}% (~24p {avg24:+.1f}%)", "bg-red"
        else:
            long_txt, long_cls = "TÍCH LŨY (~24p)", "bg-slate"

        rng20 = (df_full["h"].tail(20).max() - df_full["l"].tail(20).min()) / df_full["l"].tail(20).min()
        base_bars = int(((df_full["c"].tail(20) - df_full["c"].tail(20).mean()).abs() / df_full["c"].tail(20).mean() <= 0.04).sum())
        rem_bars = max(0, 20 - base_bars)
        acc_txt = f"Nến {base_bars}/20p | Còn ~{rem_bars}p"
        acc_cls = "bg-org" if rng20 <= 0.12 else "bg-slate"

        vp = int(round(lr["vol_pct"])) if pd.notna(lr["vol_pct"]) else 100
        vol_txt = f"{'Đột biến' if vp >= 130 else 'Thường'} ({vp}%)"
        vol_cls = "bg-teal" if vp >= 130 else "bg-slate"
        avg_vol_txt = f"{fmt_vol_shares(lr['v_ma20'])} ({vn(lr['gtgd20'], 1)} tỷ)"

        pk1d, cls1d = detect_rsi_div(df_full["c"], df_full["rsi"], lookback=14)
        rsi_1d_txt = f"{lr['rsi']:.1f} | {pk1d}"

        d_m_up = lr["macd"] > lr["sig"]
        w_m_up = bool(lr["macd_w_up"] == 1) if pd.notna(lr["macd_w_up"]) else d_m_up
        m_m_up = bool(lr["macd_m_up"] == 1) if pd.notna(lr["macd_m_up"]) else w_m_up
        macd_3tf_txt = f"D:{'Tăng▲' if d_m_up else 'Giảm▼'} | W:{'Tăng▲' if w_m_up else 'Giảm▼'} | M:{'Tăng▲' if m_m_up else 'Giảm▼'}"
        up_cnt = int(d_m_up) + int(w_m_up) + int(m_m_up)
        macd_3tf_cls = "bg-grn" if up_cnt >= 2 else ("bg-red" if up_cnt == 0 else "bg-org")

        dist_l1 = (lr["c"] - lr["l1"]) / lr["l1"] * 100 if pd.notna(lr["l1"]) else 0.0
        if ab3_now:
            pos3_txt, pos3_cls = f"Trên 3 đường ({dist_l1:+.1f}%)", "bg-grn"
        elif bl3_now:
            pos3_txt, pos3_cls = f"Dưới 3 đường ({dist_l1:+.1f}%)", "bg-red"
        else:
            pos3_txt, pos3_cls = f"Giữa 3 đường ({dist_l1:+.1f}%)", "bg-org"

        cross_txt, cross_cls = predict_kijun_cross(df_full)

        c_cloud = "Trên Mây" if lr["c"] > lr["cloud"] else "Dưới Mây"
        ck_ok = lr["c"] > df_full["c"].iloc[-26] if len(df_full) >= 26 else True
        c_ck = "CK+" if ck_ok else "CK-"
        c_200 = ">200" if (pd.notna(lr["ma200"]) and lr["c"] > lr["ma200"]) else "<200"
        cloud_txt = f"{c_cloud} | {c_ck} | {c_200}"
        cloud_cls = "bg-teal" if (lr["c"] > lr["cloud"] and ck_ok) else "bg-slate"

        sw_1d = analyze_swings(df_full["h"].tail(60), df_full["l"].tail(60), order=3)
        df_idx = df_full.set_index("t")
        df_w = df_idx.resample("W-FRI").agg({"h": "max", "l": "min"}).dropna()
        df_m = df_idx.resample("ME").agg({"h": "max", "l": "min"}).dropna()
        sw_w = analyze_swings(df_w["h"].tail(30), df_w["l"].tail(30), order=2)
        sw_m = analyze_swings(df_m["h"].tail(20), df_m["l"].tail(20), order=1)
        sw_wm = f"W: {sw_w} | M: {sw_m}"

        bb_row_txt = format_bb_3tf(lr)

        st.markdown(f"""
        <table class="stat-tbl">
            <tr><td class="lbl">Pha TT</td><td class="val {pha_cls}">{pha_txt}</td></tr>
            <tr><td class="lbl">Vùng Giá Mua</td><td class="val bg-teal">{ch['retest']}</td></tr>
            <tr><td class="lbl">SL / Mục tiêu</td><td class="val bg-red">SL {vn(ch['sl_p'],2)} | TP {vn(ch['tp_peak'],2)}</td></tr>
            <tr><td class="lbl">Xác suất T+</td><td class="val {t_plus_cls}">{t_plus_txt}</td></tr>
            <tr><td class="lbl">Đếm Tích lũy</td><td class="val {acc_cls}">{acc_txt}</td></tr>
            <tr><td class="lbl">Dự báo Dài</td><td class="val {long_cls}">{long_txt}</td></tr>
            <tr><td class="lbl">Vol Mã (20p)</td><td class="val {vol_cls}">{vol_txt}</td></tr>
            <tr><td class="lbl">KLGD TB 1 phiên</td><td class="val bg-slate">{avg_vol_txt}</td></tr>
            <tr><td class="lbl">Thanh khoản VNI</td><td class="val {vni_cls}">{vni_txt}</td></tr>
            <tr><td class="lbl">MCDX Lập/Cơ/Cá</td><td class="val bg-slate">{int(lr['bnk'])}% | {int(lr['hot'])}% | {int(lr['ret'])}%</td></tr>
            <tr><td class="lbl">RSI 1D (14)</td><td class="val {cls1d}">{rsi_1d_txt}</td></tr>
            <tr><td class="lbl">RSI 1H (PK)</td><td class="val {rsi_1h_cls}">{rsi_1h_txt}</td></tr>
            <tr><td class="lbl">MACD (D/W/M)</td><td class="val {macd_3tf_cls}">{macd_3tf_txt}</td></tr>
            <tr><td class="lbl">Vị thế 3 đường</td><td class="val {pos3_cls}">{pos3_txt}</td></tr>
            <tr><td class="lbl">Giao cắt 65/129/234</td><td class="val {cross_cls}">{cross_txt}</td></tr>
            <tr><td class="lbl">Mây & MA200</td><td class="val {cloud_cls}">{cloud_txt}</td></tr>
            <tr><td class="lbl">3 Đáy/Đỉnh (1D)</td><td class="val bg-red">{sw_1d}</td></tr>
            <tr><td class="lbl">3 Đáy/Đỉnh W/M</td><td class="val bg-slate">{sw_wm}</td></tr>
            <tr><td class="lbl">Bollinger D/W/M</td><td class="val bg-blue">{bb_row_txt}</td></tr>
        </table>
        """, unsafe_allow_html=True)
else:
    if len(data_map) == 0:
        st.error("Không tải được dữ liệu cho mã này từ các nguồn sàn VN. Hãy bấm nút '↻ Cập nhật' để thử lại.")
    else:
        st.info(f"Đã quét xong {len(data_map)} mã, không có mã nào khớp bộ lọc hiện tại (thử tăng số phiên từ 1 lên 3).")
