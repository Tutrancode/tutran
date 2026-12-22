import streamlit as st
import pandas as pd
import numpy as np
import requests
from datetime import datetime, timedelta

st.set_page_config(page_title="Bộ lọc cổ phiếu", layout="wide")
st.markdown("""<meta name="google" content="notranslate"><style>
.stApp{background:#FFF;color:#1F2937}.block-container{padding-top:1.5rem;max-width:1400px}
div[data-testid="stHorizontalBlock"] .stButton>button{border-radius:20px;font-weight:600;border:1px solid #E5E7EB;background:#F3F4F6;color:#374151}
div[data-testid="stHorizontalBlock"] .stButton>button[kind="primary"]{background:#111827;color:#FFF;border-color:#111827}
.up-btn button{background:#F59E0B!important;color:#FFF!important;border:none!important;border-radius:8px!important}
.tbl{width:100%;border-collapse:collapse;font-size:.86rem;border:1px solid #F3F4F6}
.tbl th{background:#FAFAFA;color:#6B7280;padding:10px;border-bottom:1px solid #E5E7EB;text-align:right;white-space:nowrap}
.tbl td{padding:10px;border-bottom:1px solid #F3F4F6;text-align:right;white-space:nowrap}
.tbl th:first-child,.tbl td:first-child{text-align:left;font-weight:700}
.tbl th:nth-child(4),.tbl td:nth-child(4){text-align:left}
.b-buy{background:#10B981;color:#FFF;padding:2px 7px;border-radius:4px;font-size:.72rem;font-weight:700}
.b-sell{background:#EF4444;color:#FFF;padding:2px 7px;border-radius:4px;font-size:.72rem;font-weight:700}
.b-new{color:#EF4444;font-size:.72rem;font-weight:700;margin-left:4px}
.g{color:#10B981;font-weight:600}.r{color:#EF4444;font-weight:600}
</style>""", unsafe_allow_html=True)

TICKERS = ['ACB','BID','CTG','MBB','TCB','VCB','VPB','STB','VIB','TPB','SSB','HDB','LPB','SHB','SSI','VND','VCI','HCM','VIX','SHS','MBS','FTS','BSI','HPG','HSG','NKG','VGC','KBC','SZC','IDC','DIG','DXG','PDR','NVL','NLG','KDH','PVS','PVD','BSR','OIL','GAS','PLX','PVT','POS','VNM','VJC','MWG','FPT','DGW','FRT','PNJ','MSN','DGC','DCM','DPM','KSB','HHV','VCG','CTR','GEX','PC1','REE','DBC','HAG','ANV','VHC','HAH','GMD']

@st.cache_data(ttl=900)
def get_data(tk):
    try:
        to_t = int(datetime.now().timestamp())
        fr_t = int((datetime.now() - timedelta(days=400)).timestamp())
        r = requests.get(f"https://vndirect.com.vn{tk}&from={fr_t}&to={to_t}", headers={"User-Agent":"Mozilla/5.0"}, timeout=5).json()
        if r.get("s") != "ok" or len(r.get("c",[])) < 200: return None
        df = pd.DataFrame({"t":pd.to_datetime(r["t"],unit="s"),"o":np.array(r["o"],float),"h":np.array(r["h"],float),"l":np.array(r["l"],float),"c":np.array(r["c"],float),"v":np.array(r["v"],float)})
        c, h, l, v = df["c"], df["h"], df["l"], df["v"]
        df["gtgd"] = (c * v) / 1e6
        df["gtgd20"] = df["gtgd"].rolling(20).mean()
        df["ema10"], df["ema20"] = c.ewm(span=10).mean(), c.ewm(span=20).mean()
        df["ma100"], df["ma200"] = c.rolling(100).mean(), c.rolling(200).mean()
        df["h52"] = h.rolling(250, min_periods=100).max()
        d = c.diff()
        df["rsi"] = 100 - (100 / (1 + d.where(d>0,0).rolling(14).mean() / (-d.where(d<0,0)).rolling(14).mean().replace(0,np.nan)))
        df["hist"] = (c.ewm(span=12).mean() - c.ewm(span=26).mean()) - (c.ewm(span=12).mean() - c.ewm(span=26).mean()).ewm(span=9).mean()
        tk_l, kj_l = (h.rolling(9).max()+l.rolling(9).min())/2, (h.rolling(26).max()+l.rolling(26).min())/2
        df["cloud"] = np.maximum(((tk_l+kj_l)/2).shift(26), ((h.rolling(52).max()+l.rolling(52).min())/2).shift(26))
        b_t = (v > v.rolling(20).mean()*1.15) & (c > df["ema20"]) & (df["ema10"] >= df["ema20"]) & (c > df["o"]) & (df["rsi"].between(48,74)) & (df["hist"] > 0)
        b_v = (c > df["cloud"]) & (tk_l > kj_l) & (c > df["ma200"]) & (v > v.rolling(20).mean()*1.05)
        b_p = (c > df["ema10"]) & (df["ema10"] > df["ema20"]) & (df["hist"] > 0) & (df["hist"] > df["hist"].shift(1))
        df["buy_t"], df["buy_v"], df["buy_p"] = b_t & (~b_t.shift(1).fillna(False)), b_v & (~b_v.shift(1).fillna(False)), b_p & (~b_p.shift(1).fillna(False))
        return df
    except: return None

if "rb" not in st.session_state: st.session_state.rb = "Lướt sóng T+"
st.markdown("### Bộ lọc cổ phiếu\n<span style='color:#6B7280;font-size:.9rem'>Mỗi robot một bảng lọc, quét trên giá thật.</span>", unsafe_allow_html=True)

c1, c2, c3, _ = st.columns([1.3, 1.6, 1.7, 5])
for col, name in zip([c1, c2, c3], ["Lướt sóng T+", "Cơ sở • VIP Trend", "Phái sinh • VIP Trend"]):
    if col.button(name, type="primary" if st.session_state.rb==name else "secondary"):
        st.session_state.rb = name; st.rerun()

f1, f2, f3, f4, f5, f6 = st.columns([2, 1, 1.5, 1.8, 1.5, 1.2])
sig_op = f1.selectbox("Tín hiệu", ["Tín hiệu MUA mới", "Tất cả tín hiệu", "Tín hiệu BÁN"], label_visibility="collapsed")
bars_max = f2.number_input("Phiên", 0, 20, 3, label_visibility="collapsed")
liq_ok = f3.checkbox("Đủ thanh khoản", True)
q_tk = f4.text_input("Tìm", placeholder="Tìm mã...", label_visibility="collapsed").strip().upper()
f5.markdown(f"<div style='padding-top:8px;color:#6B7280;font-size:.82rem;text-align:right'>Dữ liệu lúc {datetime.now().strftime('%H:%M')}</div>", unsafe_allow_html=True)
with f6:
    st.markdown('<div class="up-btn">', unsafe_allow_html=True)
    if st.button("↻ Cập nhật"): st.cache_data.clear(); st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

col_k = {"Lướt sóng T+":"buy_t", "Cơ sở • VIP Trend":"buy_v", "Phái sinh • VIP Trend":"buy_p"}[st.session_state.rb]
scan = [q_tk] if q_tk else TICKERS
rows = []
for tk in scan:
    df = get_data(tk)
    if df is None: continue
    idxs = df.index[df[col_k]].tolist()
    if not idxs: continue
    last, b_idx = len(df)-1, idxs[-1]
    bs = last - b_idx
    cur, ent = df.iloc[last], df.iloc[b_idx]
    p, sp = cur["c"], ent["c"]
    pnl = (p - sp)/sp * 100
    is_sell = (p < cur["ema20"]) or (pnl <= -5)
    if liq_ok and cur["gtgd"] <= 2: continue
    if not q_tk and bs > bars_max: continue
    if sig_op == "Tín hiệu MUA mới" and is_sell: continue
    if sig_op == "Tín hiệu BÁN" and not is_sell: continue
    w = sum(1 for i in idxs[:-1] if i+10<last and (df.iloc[i+1:i+11]["h"].max()-df.iloc[i]["c"])/df.iloc[i]["c"]>=0.04)
    tot = sum(1 for i in idxs[:-1] if i+10<last)
    rows.append({"tk":tk,"p":p,"d":(p-df.iloc[last-1]["c"])/df.iloc[last-1]["c"]*100,"sell":is_sell,"bs":bs,"sp":sp,"pnl":pnl,"g":cur["gtgd"],"g20":cur["gtgd20"],"h52":cur["h52"],"p52":(p-cur["h52"])/cur["h52"]*100,"m100":(p-cur["ma100"])/cur["ma100"]*100,"m200":(p-cur["ma200"])/cur["ma200"]*100,"wr":int(w/tot*100) if tot else 35,"df":df})

rows.sort(key=lambda x: (x["bs"], -x["g"]))
vn = lambda x, d=2, s="": f"{s}{x:,.{d}f}".replace(".", ",")
if rows:
    html = '<table class="tbl"><thead><tr><th>Mã</th><th>Giá</th><th>% Tăng</th><th>Trạng thái</th><th>Cách (phiên) ▲</th><th>Giá tín hiệu</th><th>Lãi/Lỗ %</th><th>GTGD (tỷ)</th><th>GTGD TB20</th><th>Đỉnh 52T</th><th>% Đỉnh 52T</th><th>% MA100</th><th>% MA200</th><th>Tỉ lệ thắng</th></tr></thead><tbody>'
    for r in rows:
        dc = "g" if r["d"]>0 else ("r" if r["d"]<0 else "")
        pc = "g" if r["pnl"]>0 else ("r" if r["pnl"]<0 else "")
        bd = '<span class="b-sell">BÁN</span>' if r["sell"] else f'<span class="b-buy">MUA</span>{"<span class=b-new>MỚI</span>" if r["bs"]==0 else ""}'
        html += f"<tr><td>{r['tk']}</td><td>{vn(r['p'],2).rstrip('0').rstrip(',')}</td><td class='{dc}'>{vn(r['d'],2,'+' if r['d']>0 else '')}%</td><td>{bd}</td><td>{r['bs']}</td><td>{vn(r['sp'],2).rstrip('0').rstrip(',')}</td><td class='{pc}'>{vn(r['pnl'],2,'+' if r['pnl']>=0 else '')}%</td><td>{vn(r['g'],2)}</td><td>{vn(r['g20'],2)}</td><td>{vn(r['h52'],2)}</td><td>{vn(r['p52'],2)}%</td><td class='{'g' if r['m100']>0 else 'r'}'>{vn(r['m100'],2,'+' if r['m100']>0 else '')}%</td><td class='{'g' if r['m200']>0 else 'r'}'>{vn(r['m200'],2,'+' if r['m200']>0 else '')}%</td><td>{r['wr']}%</td></tr>"
    st.markdown(html + "</tbody></table>", unsafe_allow_html=True)
    st.caption(f"Quét {len(scan)} mã, {len(rows)} mã khớp. Điều kiện thanh khoản: GTGD phiên > 2 tỷ.")
    sel = st.selectbox("Mở biểu đồ mã:", ["--- Chọn mã ---"] + [x["tk"] for x in rows])
    if sel != "--- Chọn mã ---":
        ch = next(x for x in rows if x["tk"]==sel)
        st.info(f"**{sel}** | Giá tín hiệu: **{ch['sp']}** | Chốt lời (+8%): **{round(ch['sp']*1.08,2)}** | Cắt lỗ (-5%): **{round(ch['sp']*0.95,2)}**")
        st.line_chart(ch["df"].tail(90).set_index("t")[["c","ema20","ma100"]])
else:
    st.info("Không có mã nào khớp điều kiện.")
