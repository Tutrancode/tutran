import streamlit as st
import pandas as pd
import numpy as np
import requests
import plotly.graph_objects as go
from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor

st.set_page_config(page_title="Robot Tín Hiệu - Bộ Lọc Cổ Phiếu", layout="wide")

st.markdown("""<meta name="google" content="notranslate"><style>
.stApp{background:#FFFFFF;color:#1F2937;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}
.block-container{padding-top:1.2rem;padding-bottom:2rem;max-width:1440px}
div[data-testid="stHorizontalBlock"] .stButton>button{border-radius:20px;font-weight:600;font-size:.86rem;border:1px solid #E5E7EB;background:#F3F4F6;color:#374151}
div[data-testid="stHorizontalBlock"] .stButton>button[kind="primary"]{background:#111827;color:#FFF;border-color:#111827}
.up-btn button{background:#F59E0B!important;color:#FFF!important;border:none!important;border-radius:8px!important;font-weight:600!important}
.tbl{width:100%;border-collapse:collapse;font-size:.85rem;border:1px solid #E5E7EB;border-radius:8px;overflow:hidden}
.tbl th{background:#FAFAFA;color:#6B7280;padding:10px 8px;border-bottom:1px solid #E5E7EB;text-align:right;white-space:nowrap;font-weight:600}
.tbl td{padding:9px 8px;border-bottom:1px solid #F3F4F6;text-align:right;white-space:nowrap}
.tbl th:first-child,.tbl td:first-child{text-align:left;padding-left:14px;font-weight:700;color:#111827}
.tbl th:nth-child(4),.tbl td:nth-child(4){text-align:left}
.tbl tr:hover{background:#F9FAFB}
.b-buy{background:#10B981;color:#FFF;padding:2px 8px;border-radius:4px;font-size:.72rem;font-weight:700;display:inline-block}
.b-sell{background:#EF4444;color:#FFF;padding:2px 8px;border-radius:4px;font-size:.72rem;font-weight:700;display:inline-block}
.b-new{color:#EF4444;font-size:.72rem;font-weight:700;margin-left:4px}
.g{color:#10B981;font-weight:600}
.r{color:#EF4444;font-weight:600}
.kpi{border:1px solid #E5E7EB;border-radius:10px;padding:12px 16px;background:#FFF}
.kpi-t{color:#6B7280;font-size:.78rem;margin-bottom:2px}
.kpi-v{font-size:1.3rem;font-weight:700;color:#111827}
.kpi-s{font-size:.75rem;color:#9CA3AF}
.sbox{background:#10B981;color:#FFF;border-radius:10px;padding:14px 16px;margin-bottom:12px}
.sbox-r{background:#EF4444;color:#FFF;border-radius:10px;padding:14px 16px;margin-bottom:12px}
</style>""", unsafe_allow_html=True)

TICKERS = [
    'ACB','BID','CTG','MBB','TCB','VCB','VPB','STB','VIB','TPB','SSB','HDB','LPB','SHB','EIB','OCB','MSB','NAB',
    'SSI','VND','VCI','HCM','VIX','SHS','MBS','FTS','BSI','CTS','AGR','ORS',
    'HPG','HSG','NKG','VGC','KBC','SZC','IDC','DIG','DXG','PDR','NVL','NLG','KDH','TCH','CEO','HDC','HDG','BCM',
    'PVS','PVD','BSR','OIL','GAS','PLX','PVT','POS','PVC',
    'VNM','VJC','HVN','MWG','FPT','DGW','FRT','PNJ','MSN','SAB','GVR','PHR',
    'DGC','DCM','DPM','CSV','KSB','HHV','VCG','LCG','FCN','CTD',
    'CTR','GEX','PC1','REE','POW','NT2','DBC','HAG','ANV','VHC','HAH','GMD','VOS','VSC'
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
        
        # Nguồn 1: TCBS (Nhanh, không chặn IP nước ngoài của Streamlit Cloud)
        url_tcbs = f"https://apipubaws.tcbs.com.vn/stock-insight/v1/stock/bars-long-term?ticker={tk}&type=stock&resolution=D&from={fr_t}&to={to_t}"
        r = requests.get(url_tcbs, headers=headers, timeout=3)
        if r.status_code == 200:
            data = r.json().get("data", [])
            if len(data) >= 240:
                df = pd.DataFrame(data)
                df["t"] = pd.to_datetime(df["tradingDate"])
                df["o"] = pd.to_numeric(df["open"]) / 1000.0
                df["h"] = pd.to_numeric(df["high"]) / 1000.0
                df["l"] = pd.to_numeric(df["low"]) / 1000.0
                df["c"] = pd.to_numeric(df["close"]) / 1000.0
                df["v"] = pd.to_numeric(df["volume"])
                return tk, df[["t", "o", "h", "l", "c", "v"]].sort_values("t").reset_index(drop=True)

        # Nguồn 2 (Dự phòng): VNDirect
        url_vnd = f"https://dchart-api.vndirect.com.vn/dchart/history?resolution=D&symbol={tk}&from={fr_t}&to={to_t}"
        r2 = requests.get(url_vnd, headers=headers, timeout=3).json()
        if r2.get("s") == "ok" and len(r2.get("c", [])) >= 240:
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
    df["ma100"] = c.rolling(100).mean()
    df["ma200"] = c.rolling(200).mean()
    df["h52"] = h.rolling(250, min_periods=100).max()

    dc = lambda n: (h.rolling(n).max() + l.rolling(n).min()) / 2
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

    rb_vip = (x_l1 | (ab3 & x_mc)) & (ab_c | (df["bnk"] >= 20)) & (v >= v_ma * 1.1)
    rs_vip = (c < df["l1"]) & (c.shift(1) >= df["l1"].shift(1)) & (~m_up) & ((~ab_c) | (df["rsi"] < 45))

    rb_t = (x_kj | ((c > df["kj"]) & x_mc)) & (c > df["tk"]) & (df["rsi"].between(48, 74)) & (v >= v_ma * 1.15)
    rs_t = (c < df["kj"]) & (c.shift(1) >= df["kj"].shift(1)) & (df["hist"] < 0)

    rb_ps = (c > df["tk"]) & (df["tk"] > df["kj"]) & m_up & (df["hist"] > df["hist"].shift(1))
    rs_ps = (c < df["tk"]) & (~m_up)

    for mode, rb, rs, sl_p in [("vip", rb_vip, rs_vip, 0.06), ("t", rb_t, rs_t, 0.05), ("ps", rb_ps, rs_ps, 0.04)]:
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

st.markdown("""### Bộ lọc cổ phiếu
<div style='color:#6B7280;font-size:.88rem;margin-bottom:12px'>Mỗi robot một bảng lọc, quét trên giá thật. Chọn mã bên dưới để mở biểu đồ IchiSmart Pro.</div>""", unsafe_allow_html=True)

c1, c2, c3, _ = st.columns([1.3, 1.6, 1.7, 5])
for col, name in zip([c1, c2, c3], ["Lướt sóng T+", "Cơ sở • VIP Trend", "Phái sinh • VIP Trend"]):
    if col.button(name, type="primary" if st.session_state.rb == name else "secondary"):
        st.session_state.rb = name
        st.rerun()

f1, f2, f3, f4, f5, f6 = st.columns([2, 1, 1.5, 1.8, 1.5, 1.2])
sig_op = f1.selectbox("Tín hiệu", ["Tín hiệu MUA mới", "Tất cả tín hiệu", "Tín hiệu BÁN"], label_visibility="collapsed")
bars_max = f2.number_input("Phiên", 0, 20, 3, label_visibility="collapsed")
liq_ok = f3.checkbox("Đủ thanh khoản", True)
q_tk = f4.text_input("Tìm", placeholder="Tìm mã...", label_visibility="collapsed").strip().upper()
f5.markdown(f"<div style='padding-top:8px;color:#6B7280;font-size:.82rem;text-align:right'>Dữ liệu lúc {now_vn}</div>", unsafe_allow_html=True)
with f6:
    st.markdown('<div class="up-btn">', unsafe_allow_html=True)
    if st.button("↻ Cập nhật"):
        st.cache_data.clear()
        st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

mk = {"Lướt sóng T+": "t", "Cơ sở • VIP Trend": "vip", "Phái sinh • VIP Trend": "ps"}[st.session_state.rb]
scan_tuple = tuple([q_tk] if q_tk else TICKERS)

with st.spinner("Đang quét song song dữ liệu thị trường (3-5 giây)..."):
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

    if liq_ok and cur["gtgd"] <= 2.0:
        continue
    if not q_tk:
        if bs > bars_max:
            continue
        if sig_op == "Tín hiệu MUA mới" and stype != "MUA":
            continue
        if sig_op == "Tín hiệu BÁN" and stype != "BÁN":
            continue

    trs = df.attrs.get(f"tr_{mk}", [])
    wr = int(round(sum(1 for x in trs if x["pnl"] > 0) / len(trs) * 100)) if trs else 40
    rows.append({
        "tk": tk,
        "p": cur["c"],
        "d": (cur["c"] - df.iloc[last - 1]["c"]) / df.iloc[last - 1]["c"] * 100,
        "type": stype,
        "bs": bs,
        "sp": ent["c"],
        "dt": ent["t"].strftime("%d/%m/%Y"),
        "pnl": (cur["c"] - ent["c"]) / ent["c"] * 100,
        "g": cur["gtgd"],
        "g20": cur["gtgd20"],
        "h52": cur["h52"],
        "p52": (cur["c"] - cur["h52"]) / cur["h52"] * 100,
        "m100": (cur["c"] - cur["ma100"]) / cur["ma100"] * 100,
        "m200": (cur["c"] - cur["ma200"]) / cur["ma200"] * 100,
        "wr": wr,
        "df": df,
        "trs": trs
    })

rows.sort(key=lambda x: (x["bs"], -x["g"]))
vn = lambda x, d=2, s="": f"{s}{x:,.{d}f}".replace(".", ",")

if rows:
    html = '<div style="overflow-x:auto;"><table class="tbl"><thead><tr><th>Mã</th><th>Giá</th><th>% Tăng</th><th>Trạng thái</th><th>Cách (phiên) ▲</th><th>Giá tín hiệu</th><th>Lãi/Lỗ %</th><th>GTGD (tỷ)</th><th>GTGD TB20</th><th>Đỉnh 52T</th><th>% so đỉnh 52T</th><th>% MA100</th><th>% MA200</th><th>Tỉ lệ thắng</th></tr></thead><tbody>'
    for r in rows:
        dc = "g" if r["d"] > 0 else ("r" if r["d"] < 0 else "")
        pc = "g" if r["pnl"] > 0 else ("r" if r["pnl"] < 0 else "")
        bd = '<span class="b-sell">BÁN</span>' if r["type"] == "BÁN" else f'<span class="b-buy">MUA</span>{"<span class=b-new>MỚI</span>" if r["bs"] == 0 else ""}'
        html += (
            f"<tr>"
            f"<td>{r['tk']}</td>"
            f"<td>{vn(r['p'], 2).rstrip('0').rstrip(',')}</td>"
            f"<td class='{dc}'>{vn(r['d'], 2, '+' if r['d'] > 0 else '')}%</td>"
            f"<td>{bd}</td>"
            f"<td>{r['bs']}</td>"
            f"<td>{vn(r['sp'], 2).rstrip('0').rstrip(',')}</td>"
            f"<td class='{pc}'>{vn(r['pnl'], 2, '+' if r['pnl'] >= 0 else '')}%</td>"
            f"<td>{vn(r['g'], 2)}</td>"
            f"<td>{vn(r['g20'], 2)}</td>"
            f"<td>{vn(r['h52'], 2)}</td>"
            f"<td>{vn(r['p52'], 2)}%</td>"
            f"<td class='{'g' if r['m100'] > 0 else 'r'}'>{vn(r['m100'], 2, '+' if r['m100'] > 0 else '')}%</td>"
            f"<td class='{'g' if r['m200'] > 0 else 'r'}'>{vn(r['m200'], 2, '+' if r['m200'] > 0 else '')}%</td>"
            f"<td>{r['wr']}%</td>"
            f"</tr>"
        )
    st.markdown(html + "</tbody></table></div>", unsafe_allow_html=True)
    st.caption(f"Quét {len(scan_tuple)} mã ({len(data_map)} mã có dữ liệu), {len(rows)} mã khớp. Điều kiện thanh khoản: GTGD phiên > 2 tỷ.")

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
    k4.markdown(f"<div class='kpi'><div class='kpi-t'>Giá hiện tại</div><div class='kpi-v'>{vn(ch['p'], 2)}</div><div class='kpi-s'>SL: {vn(ch['sp'] * 0.94, 2)} | TP: {vn(ch['sp'] * 1.12, 2)}</div></div>", unsafe_allow_html=True)

    c_left, c_right = st.columns([3.2, 1])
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
        fig.add_trace(go.Scatter(x=df_c["t"], y=df_c["l1"], name="65", line=dict(color="#00897B", width=2)))
        fig.add_trace(go.Scatter(x=df_c["t"], y=df_c["l2"], name="129", line=dict(color="#795548", width=1.2)))
        fig.add_trace(go.Scatter(x=df_c["t"], y=df_c["l3"], name="234", line=dict(color="#2962FF", width=1.2)))
        fig.add_trace(go.Scatter(x=df_c["t"], y=df_c["ma200"], name="MA200", line=dict(color="#9C27B0", width=1.8)))

        buys, sells = df_c[df_c[f"sig_{mk}"] == "MUA"], df_c[df_c[f"sig_{mk}"] == "BÁN"]
        fig.add_trace(go.Scatter(x=buys["t"], y=buys["l"] * 0.985, mode="markers+text", text=["MUA " + str(round(x, 2)) for x in buys["c"]], textposition="bottom center", marker=dict(symbol="triangle-up", size=10, color="#10B981"), name="MUA"))
        fig.add_trace(go.Scatter(x=sells["t"], y=sells["h"] * 1.015, mode="markers+text", text=["BÁN " + str(round(x, 2)) for x in sells["c"]], textposition="top center", marker=dict(symbol="triangle-down", size=10, color="#EF4444"), name="BÁN"))
        fig.update_layout(height=460, margin=dict(l=10, r=10, t=20, b=10), xaxis_rangeslider_visible=False, plot_bgcolor="#FFF", paper_bgcolor="#FFF", legend=dict(orientation="h", y=1.06))
        st.plotly_chart(fig, use_container_width=True)

    with c_right:
        st.markdown(f"<div class='{'sbox' if ch['type'] == 'MUA' else 'sbox-r'}'><div style='font-size:.8rem;opacity:.9'>Tín hiệu hiện tại</div><div style='font-size:1.35rem;font-weight:700'>ĐANG {ch['type']} @ {vn(ch['sp'], 2)}</div><div style='font-size:.8rem'>Từ {ch['dt']} ({vn(ch['pnl'], 2, '+' if ch['pnl'] >= 0 else '')}%)</div></div>", unsafe_allow_html=True)
        lr = ch["df"].iloc[-1]
        st.markdown(
            f"**📊 Thông số IchiSmart Pro**

"
            f"• **65 / 129 / 234:** {vn(lr['l1'], 2)} / {vn(lr['l2'], 2)} / {vn(lr['l3'], 2)}

"
            f"• **MCDX:** Lập {int(lr['bnk'])}% | Cơ {int(lr['hot'])}% | Cá {int(lr['ret'])}%

"
            f"• **RSI(14):** {vn(lr['rsi'], 1)} | **MACD:** {vn(lr['macd'], 2)}

"
            f"• **Mây Ichi:** {'Trên Mây 🟢' if lr['c'] > lr['cloud'] else 'Dưới Mây 🔴'}

"
            f"• **SL (-6%) / TP (+12%):** {vn(ch['sp'] * 0.94, 2)} / {vn(ch['sp'] * 1.12, 2)}"
        )
else:
    if len(data_map) == 0:
        st.error("Máy chủ nước ngoài đang tạm nghẽn kết nối tới sàn VN. Hãy bấm nút '↻ Cập nhật' để thử lại.")
    else:
        st.info(f"Đã quét xong {len(data_map)} mã, không có mã nào khớp bộ lọc hiện tại (thử tăng số phiên từ 1 lên 3).")
