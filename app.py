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
.block-container{padding-top:1.2rem;padding-bottom:2rem;max-width:1480px}
div[data-testid="stHorizontalBlock"] .stButton>button{border-radius:20px;font-weight:600;font-size:.86rem;border:1px solid #CBD5E1;background:#FFFFFF;color:#334155;box-shadow:0 1px 2px rgba(0,0,0,.04)}
div[data-testid="stHorizontalBlock"] .stButton>button[kind="primary"]{background:linear-gradient(135deg,#0F172A,#1E293B);color:#FFF;border-color:#0F172A}
.up-btn button{background:linear-gradient(135deg,#F59E0B,#D97706)!important;color:#FFF!important;border:none!important;border-radius:8px!important;font-weight:700!important}
.tbl-wrap{overflow-x:auto;background:#FFFFFF;border-radius:12px;border:1px solid #E2E8F0;box-shadow:0 1px 3px rgba(0,0,0,.04)}
.tbl{width:100%;border-collapse:collapse;font-size:.84rem}
.tbl th{background:#F1F5F9;color:#475569;padding:11px 9px;border-bottom:1px solid #CBD5E1;text-align:right;white-space:nowrap;font-weight:700}
.tbl td{padding:10px 9px;border-bottom:1px solid #F1F5F9;text-align:right;white-space:nowrap}
.tbl th:first-child,.tbl td:first-child{text-align:left;padding-left:14px;font-weight:700;color:#0F172A}
.tbl th:nth-child(4),.tbl td:nth-child(4),.tbl th:nth-child(5),.tbl td:nth-child(5){text-align:left}
.tbl tr:hover{background:#F8FAFC}
.b-buy{background:#10B981;color:#FFF;padding:3px 8px;border-radius:5px;font-size:.72rem;font-weight:700;display:inline-block}
.b-sell{background:#EF4444;color:#FFF;padding:3px 8px;border-radius:5px;font-size:.72rem;font-weight:700;display:inline-block}
.b-hunt{background:#6366F1;color:#FFF;padding:3px 8px;border-radius:5px;font-size:.72rem;font-weight:700;display:inline-block}
.b-new{color:#DC2626;font-size:.72rem;font-weight:800;margin-left:4px}
.act-new{background:#DCFCE7;color:#15803D;padding:3px 8px;border-radius:6px;font-weight:700;font-size:.74rem;display:inline-block}
.act-hold{background:#E0F2FE;color:#0369A1;padding:3px 8px;border-radius:6px;font-weight:700;font-size:.74rem;display:inline-block}
.act-exit{background:#FEE2E2;color:#B91C1C;padding:3px 8px;border-radius:6px;font-weight:700;font-size:.74rem;display:inline-block}
.act-wait{background:#F1F5F9;color:#64748B;padding:3px 8px;border-radius:6px;font-weight:600;font-size:.74rem;display:inline-block}
.retest-cell{background:#F0FDF4;color:#166534;font-weight:700;border-radius:4px}
.g{color:#059669;font-weight:700}
.r{color:#DC2626;font-weight:700}
.warn{color:#D97706;font-weight:700}
.kpi{border:1px solid #E2E8F0;border-radius:12px;padding:13px 16px;background:#FFF;box-shadow:0 1px 2px rgba(0,0,0,.03)}
.kpi-t{color:#64748B;font-size:.78rem;margin-bottom:3px;font-weight:600}
.kpi-v{font-size:1.32rem;font-weight:800;color:#0F172A}
.kpi-s{font-size:.75rem;color:#64748B;margin-top:2px}
.sbox{background:linear-gradient(135deg,#059669,#10B981);color:#FFF;border-radius:12px;padding:14px 16px;margin-bottom:12px;box-shadow:0 2px 6px rgba(16,185,129,.25)}
.sbox-r{background:linear-gradient(135deg,#DC2626,#EF4444);color:#FFF;border-radius:12px;padding:14px 16px;margin-bottom:12px;box-shadow:0 2px 6px rgba(239,68,68,.25)}
.info-card{background:#FFF;border:1px solid #E2E8F0;border-radius:12px;padding:14px;font-size:.83rem;line-height:1.75;box-shadow:0 1px 2px rgba(0,0,0,.03)}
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

def fetch_one(tk):
    try:
        to_t = int(datetime.now().timestamp())
        fr_t = int((datetime.now() - timedelta(days=500)).timestamp())
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        
        url_tcbs = f"https://apipubaws.tcbs.com.vn/stock-insight/v1/stock/bars-long-term?ticker={tk}&type=stock&resolution=D&from={fr_t}&to={to_t}"
        r = requests.get(url_tcbs, headers=headers, timeout=3)
        if r.status_code == 200:
            data = r.json().get("data", [])
            if len(data) >= 120:
                df = pd.DataFrame(data)
                df["t"] = pd.to_datetime(df["tradingDate"])
                df["o"] = pd.to_numeric(df["open"]) / 1000.0
                df["h"] = pd.to_numeric(df["high"]) / 1000.0
                df["l"] = pd.to_numeric(df["low"]) / 1000.0
                df["c"] = pd.to_numeric(df["close"]) / 1000.0
                df["v"] = pd.to_numeric(df["volume"])
                return tk, df[["t", "o", "h", "l", "c", "v"]].sort_values("t").reset_index(drop=True)

        url_vnd = f"https://dchart-api.vndirect.com.vn/dchart/history?resolution=D&symbol={tk}&from={fr_t}&to={to_t}"
        r2 = requests.get(url_vnd, headers=headers, timeout=3).json()
        if r2.get("s") == "ok" and len(r2.get("c", [])) >= 120:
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
    return tk, None

def compute_indicators(df):
    c, h, l, v = df["c"], df["h"], df["l"], df["v"]
    df["gtgd"] = (c * v) / 1e6
    df["gtgd20"] = df["gtgd"].rolling(20).mean()
    df["ma100"] = c.rolling(100, min_periods=50).mean()
    df["ma200"] = c.rolling(200, min_periods=100).mean()
    df["h52"] = h.rolling(250, min_periods=60).max()

    dc = lambda n: (h.rolling(n, min_periods=min(n, 20)).max() + l.rolling(n, min_periods=min(n, 20)).min()) / 2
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
    v_ma = v.rolling(20).mean()

    ab3 = (c > df["l1"]) & (c > df["l2"]) & (c > df["l3"])
    ab_c = c > df["cloud"]
    m_up = df["macd"] > df["sig"]
    x_l1 = (c > df["l1"]) & (c.shift(1) <= df["l1"].shift(1))
    x_mc = m_up & (~m_up.shift(1).fillna(False))
    x_kj = (c > df["kj"]) & (c.shift(1) <= df["kj"].shift(1))

    # 1. Cơ sở VIP Trend (IchiSmart Pro)
    rb_vip = (x_l1 | (ab3 & x_mc)) & (ab_c | (df["bnk"] >= 20)) & (v >= v_ma * 1.1)
    rs_vip = (c < df["l1"]) & (c.shift(1) >= df["l1"].shift(1)) & (~m_up) & ((~ab_c) | (df["rsi"] < 45))

    # 2. Lướt sóng T+
    rb_t = (x_kj | ((c > df["kj"]) & x_mc)) & (c > df["tk"]) & (df["rsi"].between(48, 74)) & (v >= v_ma * 1.15)
    rs_t = (c < df["kj"]) & (c.shift(1) >= df["kj"].shift(1)) & (df["hist"] < 0)

    # 3. Phái sinh VIP Trend
    rb_ps = (c > df["tk"]) & (df["tk"] > df["kj"]) & m_up & (df["hist"] > df["hist"].shift(1))
    rs_ps = (c < df["tk"]) & (~m_up)

    # 4. Săn điểm nổ tại nền (Tích lũy biên hẹp trên hỗ trợ, chưa chạy xa)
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
    with ThreadPoolExecutor(max_workers=20) as ex:
        for tk, df in ex.map(fetch_one, ticker_tuple):
            if df is not None:
                results[tk] = compute_indicators(df)
    return results

if "rb" not in st.session_state:
    st.session_state.rb = "Lướt sóng T+"

vn_tz = timezone(timedelta(hours=7))
now_vn = datetime.now(vn_tz).strftime("%H:%M")

st.markdown("""### Bộ lọc cổ phiếu • IchiSmart Pro
<div style='color:#64748B;font-size:.88rem;margin-bottom:12px'>Quét song song trên giá thật. Ưu tiên khung giờ <b>14:15 – 14:28</b> để lọc điểm Mua/Bán chuẩn nhất.</div>""", unsafe_allow_html=True)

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

with st.spinner("Đang quét song song dữ liệu thị trường..."):
    data_map = scan_all_parallel(scan_tuple)

rows = []
for tk, df in data_map.items():
    sigs = df[df[f"sig_{mk}"] != ""]
    if sigs.empty:
        continue
    l_sig, last = sigs.index[-1], len(df) - 1
    bs = last - l_sig
    cur, ent = df.iloc[last], df.iloc[l_sig]
    stype = ent[f"sig_{mk}"]

    # Chỉ lọc thanh khoản khi quét toàn bộ, mở khóa khi tìm mã cụ thể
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
    pnl = (price - sig_p) / sig_p * 100

    # Tính vùng mua Re-test tối ưu (quanh Kijun 26 hoặc -1.5% dưới giá hiện tại)
    sup_ref = max(cur["kj"], cur["l1"]) if price >= max(cur["kj"], cur["l1"]) else cur["kj"]
    retest_lo = round(min(price * 0.985, max(sup_ref, price * 0.975)), 2)
    retest_hi = round(price * 0.995, 2)

    # Tính kháng cự gần nhất phía trên & dư địa tăng %
    res_candidates = [x for x in [cur["l1"], cur["l2"], cur["l3"], cur["ma200"], cur["h52"]] if pd.notna(x) and x > price * 1.005]
    nearest_res = min(res_candidates) if res_candidates else cur["h52"]
    room_pct = ((nearest_res - price) / price) * 100 if pd.notna(nearest_res) and nearest_res > price else 15.0

    # Xác định cột Hành động tức thời
    if stype == "MUA":
        if bs == 0:
            act_code, act_label = "new", "MUA MỚI"
        elif pnl < -4.5:
            act_code, act_label = "exit", "CẢNH BÁO SL"
        else:
            act_code, act_label = "hold", "NẮM GIỮ"
    else:
        if bs <= 2:
            act_code, act_label = "exit", "THOÁT / BÁN"
        else:
            act_code, act_label = "wait", "ĐỨNG NGOÀI"

    rows.append({
        "tk": tk,
        "p": price,
        "d": (price - df.iloc[last - 1]["c"]) / df.iloc[last - 1]["c"] * 100,
        "type": stype,
        "bs": bs,
        "sp": sig_p,
        "dt": ent["t"].strftime("%d/%m/%Y"),
        "pnl": pnl,
        "act_code": act_code,
        "act_label": act_label,
        "retest": f"{retest_lo:.2f} - {retest_hi:.2f}".replace(".", ","),
        "res": nearest_res,
        "room": room_pct,
        "g": cur["gtgd"],
        "g20": cur["gtgd20"],
        "h52": cur["h52"],
        "p52": (price - cur["h52"]) / cur["h52"] * 100,
        "m100": (price - cur["ma100"]) / cur["ma100"] * 100,
        "m200": (price - cur["ma200"]) / cur["ma200"] * 100,
        "wr": wr,
        "df": df,
        "trs": trs
    })

rows.sort(key=lambda x: (x["bs"], -x["g"]))
vn = lambda x, d=2, s="": f"{s}{x:,.{d}f}".replace(".", ",") if pd.notna(x) else "N/A"

if rows:
    html = '<div class="tbl-wrap"><table class="tbl"><thead><tr><th>Mã</th><th>Giá</th><th>% Tăng</th><th>Trạng thái</th><th>Hành động</th><th>Cách (phiên) ▲</th><th>Giá tín hiệu</th><th>Vùng mua Re-test</th><th>Cản trên (Dư địa)</th><th>Lãi/Lỗ %</th><th>GTGD (tỷ)</th><th>% MA100</th><th>% MA200</th><th>Tỉ lệ thắng</th></tr></thead><tbody>'
    for r in rows:
        dc = "g" if r["d"] > 0 else ("r" if r["d"] < 0 else "")
        pc = "g" if r["pnl"] > 0 else ("r" if r["pnl"] < 0 else "")
        room_cls = "g" if r["room"] >= 5.0 else "warn"
        room_txt = f"{vn(r['res'], 2)} (+{vn(r['room'], 1)}%)" if r["room"] >= 5.0 else f"{vn(r['res'], 2)} (Sát cản +{vn(r['room'], 1)}%)"
        
        if r["type"] == "BÁN":
            bd = '<span class="b-sell">BÁN</span>'
        elif mk == "hunt":
            bd = f'<span class="b-hunt">NỀN</span>{"<span class=b-new>MỚI</span>" if r["bs"] == 0 else ""}'
        else:
            bd = f'<span class="b-buy">MUA</span>{"<span class=b-new>MỚI</span>" if r["bs"] == 0 else ""}'

        act_html = f"<span class='act-{r['act_code']}'>{r['act_label']}</span>"
        retest_html = r["retest"] if r["type"] == "MUA" else "—"

        html += (
            f"<tr>"
            f"<td>{r['tk']}</td>"
            f"<td><b>{vn(r['p'], 2).rstrip('0').rstrip(',')}</b></td>"
            f"<td class='{dc}'>{vn(r['d'], 2, '+' if r['d'] > 0 else '')}%</td>"
            f"<td>{bd}</td>"
            f"<td>{act_html}</td>"
            f"<td>{r['bs']}</td>"
            f"<td>{vn(r['sp'], 2).rstrip('0').rstrip(',')}</td>"
            f"<td class='retest-cell'>{retest_html}</td>"
            f"<td class='{room_cls}'>{room_txt}</td>"
            f"<td class='{pc}'>{vn(r['pnl'], 2, '+' if r['pnl'] >= 0 else '')}%</td>"
            f"<td>{vn(r['g'], 2)}</td>"
            f"<td class='{'g' if r['m100'] > 0 else 'r'}'>{vn(r['m100'], 2, '+' if r['m100'] > 0 else '')}%</td>"
            f"<td class='{'g' if r['m200'] > 0 else 'r'}'>{vn(r['m200'], 2, '+' if r['m200'] > 0 else '')}%</td>"
            f"<td>{r['wr']}%</td>"
            f"</tr>"
        )
    st.markdown(html + "</tbody></table></div>", unsafe_allow_html=True)
    st.caption(f"Quét {len(scan_tuple)} mã ({len(data_map)} mã có dữ liệu), {len(rows)} mã khớp. Nền xanh nhạt 'Vùng mua Re-test' là giá canh đặt lệnh LO chống mua đuổi.")

    st.markdown("---")
    sel = st.selectbox("🔍 Chọn mã để mở biểu đồ IchiSmart Pro:", [x["tk"] for x in rows])
    ch = next(x for x in rows if x["tk"] == sel)
    df_c, trs = ch["df"].tail(130).copy(), ch["trs"]
    c_pnl = sum(t["pnl"] for t in trs)
    o_pnl = ch["pnl"] if ch["type"] == "MUA" else 0.0
    t_pnl = c_pnl + o_pnl

    k1, k2, k3, k4 = st.columns(4)
    k1.markdown(f"<div class='kpi'><div class='kpi-t'>Số lệnh đã đóng</div><div class='kpi-v'>{len(trs)}</div><div class='kpi-s'>Từ {ch['df']['t'].iloc[0].strftime('%d/%m/%Y')}</div></div>", unsafe_allow_html=True)
    k2.markdown(f"<div class='kpi'><div class='kpi-t'>Tỉ lệ thắng</div><div class='kpi-v'>{ch['wr']}%</div><div class='kpi-s'>{sum(1 for t in trs if t['pnl'] > 0)} thắng · {sum(1 for t in trs if t['pnl'] <= 0)} thua</div></div>", unsafe_allow_html=True)
    k3.markdown(f"<div class='kpi'><div class='kpi-t'>Tổng lãi/lỗ (% gồm lệnh mở)</div><div class='kpi-v {'g' if t_pnl >= 0 else 'r'}'>{'Lãi' if t_pnl >= 0 else 'Lỗ'} {vn(t_pnl, 1, '+' if t_pnl >= 0 else '')}%</div><div class='kpi-s'>Đã chốt: {vn(c_pnl, 1, '+')}% · Mở: {vn(o_pnl, 1, '+')}%</div></div>", unsafe_allow_html=True)
    k4.markdown(f"<div class='kpi'><div class='kpi-t'>Giá hiện tại & Kế hoạch</div><div class='kpi-v'>{vn(ch['p'], 2)}</div><div class='kpi-s'>SL: <b class='r'>{vn(ch['sp'] * 0.94, 2)}</b> | TP: <b class='g'>{vn(ch['sp'] * 1.12, 2)}</b></div></div>", unsafe_allow_html=True)

    c_left, c_right = st.columns([3.2, 1.1])
    with c_left:
        fig = go.Figure()
        reg_s, t_s, s_i = df_c[f"reg_{mk}"].values, df_c["t"].values, 0
        for i in range(1, len(df_c)):
            if reg_s[i] != reg_s[i - 1] or i == len(df_c) - 1:
                if reg_s[s_i] != 0:
                    fig.add_vrect(
                        x0=t_s[s_i],
                        x1=t_s[i],
                        fillcolor="rgba(16,185,129,0.10)" if reg_s[s_i] == 1 else "rgba(239,68,68,0.10)",
                        layer="below",
                        line_width=0
                    )
                s_i = i

        fig.add_trace(go.Candlestick(x=df_c["t"], open=df_c["o"], high=df_c["h"], low=df_c["l"], close=df_c["c"], name=sel, increasing_line_color="#10B981", decreasing_line_color="#EF4444"))
        fig.add_trace(go.Scatter(x=df_c["t"], y=df_c["l1"], name="Kijun 65", line=dict(color="#00897B", width=2)))
        fig.add_trace(go.Scatter(x=df_c["t"], y=df_c["l2"], name="Kijun 129", line=dict(color="#795548", width=1.2)))
        fig.add_trace(go.Scatter(x=df_c["t"], y=df_c["l3"], name="Kijun 234", line=dict(color="#2962FF", width=1.2)))
        fig.add_trace(go.Scatter(x=df_c["t"], y=df_c["ma200"], name="MA200", line=dict(color="#9C27B0", width=1.8)))

        buys, sells = df_c[df_c[f"sig_{mk}"] == "MUA"], df_c[df_c[f"sig_{mk}"] == "BÁN"]
        fig.add_trace(go.Scatter(x=buys["t"], y=buys["l"] * 0.985, mode="markers+text", text=["MUA " + str(round(x, 2)) for x in buys["c"]], textposition="bottom center", marker=dict(symbol="triangle-up", size=10, color="#10B981"), name="MUA"))
        fig.add_trace(go.Scatter(x=sells["t"], y=sells["h"] * 1.015, mode="markers+text", text=["BÁN " + str(round(x, 2)) for x in sells["c"]], textposition="top center", marker=dict(symbol="triangle-down", size=10, color="#EF4444"), name="BÁN"))
        fig.update_layout(height=460, margin=dict(l=10, r=10, t=20, b=10), xaxis_rangeslider_visible=False, plot_bgcolor="#FFF", paper_bgcolor="#FFF", legend=dict(orientation="h", y=1.06))
        st.plotly_chart(fig, use_container_width=True)

    with c_right:
        st.markdown(f"<div class='{'sbox' if ch['type'] == 'MUA' else 'sbox-r'}'><div style='font-size:.8rem;opacity:.9'>Tín hiệu hiện tại ({ch['act_label']})</div><div style='font-size:1.3rem;font-weight:700'>ĐANG {ch['type']} @ {vn(ch['sp'], 2)}</div><div style='font-size:.8rem;margin-top:3px'>Từ {ch['dt']} ({vn(ch['pnl'], 2, '+' if ch['pnl'] >= 0 else '')}%)</div></div>", unsafe_allow_html=True)
        lr = ch["df"].iloc[-1]
        is_std = (lr['c'] > lr['cloud']) and (lr['c'] > lr['l1']) and (ch['room'] >= 5.0)
        std_badge = "<span style='background:#DCFCE7;color:#15803D;padding:2px 8px;border-radius:6px;font-weight:700'>✅ ĐẠT CHUẨN MUA</span>" if is_std else "<span style='background:#FEF3C7;color:#B45309;padding:2px 8px;border-radius:6px;font-weight:700'>⚠️ CẨN TRỌNG / SÁT CẢN</span>"
        st.markdown(f"""
        <div class="info-card">
            <div style="margin-bottom:6px">{std_badge}</div>
            <b>📊 Thông số IchiSmart Pro</b><br>
            • <b>65 / 129 / 234:</b> {vn(lr['l1'], 2)} / {vn(lr['l2'], 2)} / {vn(lr['l3'], 2)}<br>
            • <b>MCDX:</b> Lập <b class="r">{int(lr['bnk'])}%</b> | Cơ <b class="warn">{int(lr['hot'])}%</b> | Cá <b class="g">{int(lr['ret'])}%</b><br>
            • <b>RSI(14):</b> {vn(lr['rsi'], 1)} | <b>MACD:</b> {vn(lr['macd'], 2)}<br>
            • <b>Mây Ichi:</b> {'Trên Mây 🟢' if lr['c'] > lr['cloud'] else 'Dưới Mây 🔴'}<br>
            • <b>Vùng mua Re-test:</b> <span class="g">{ch['retest']}</span><br>
            • <b>SL (-6%) / TP (+12%):</b> <span class="r">{vn(ch['sp'] * 0.94, 2)}</span> / <span class="g">{vn(ch['sp'] * 1.12, 2)}</span>
        </div>
        """, unsafe_allow_html=True)
else:
    if len(data_map) == 0:
        st.error("Máy chủ nước ngoài đang tạm nghẽn kết nối tới sàn VN. Hãy bấm nút '↻ Cập nhật' để thử lại.")
    else:
        st.info(f"Đã quét xong {len(data_map)} mã, không có mã nào khớp bộ lọc hiện tại (thử tăng số phiên từ 1 lên 3).")
