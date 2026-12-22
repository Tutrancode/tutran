import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from ichismart import MARKET_SECTORS, ALL_MARKET_TICKERS, fetch_vn_stock, run_ichismart, scan_symbols_parallel

st.set_page_config(page_title="ROBOT TÍN HIỆU", layout="wide", initial_sidebar_state="collapsed")
st.markdown("<style>[data-testid='stSidebar']{background:#161d2f;color:#cbd5e1;}[data-testid='stSidebar'] *{color:#e2e8f0!important;}.brand-box{display:flex;align-items:center;gap:10px;padding:8px 0 14px 0;border-bottom:1px solid #2d3748;margin-bottom:12px;}.brand-logo{background:#ea580c;color:#fff!important;font-weight:800;font-size:18px;width:34px;height:34px;border-radius:8px;display:flex;align-items:center;justify-content:center;}.kpi-grid{display:grid;grid-template-columns:repeat(2,1fr);gap:8px;margin-bottom:8px;}@media(min-width:768px){.kpi-grid{grid-template-columns:repeat(4,1fr);}}.kpi-card{background:#fff;border:1px solid #e2e8f0;border-radius:8px;padding:10px 12px;}.kpi-title{font-size:11.5px;color:#64748b;}.kpi-val{font-size:21px;font-weight:700;color:#0f172a;}.kpi-sub{font-size:11px;color:#64748b;}.sig-buy{background:#10b981;color:#fff;padding:14px 16px;border-radius:8px;margin-bottom:10px;}.sig-sell{background:#ef4444;color:#fff;padding:14px 16px;border-radius:8px;margin-bottom:10px;}.sec-item{display:flex;justify-content:space-between;padding:7px 10px;border-bottom:1px solid #f1f5f9;font-size:12.5px;}</style>", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("<div class='brand-box'><div class='brand-logo'>R</div><div><div style='font-weight:700;font-size:15px;'>ROBOT TÍN HIỆU</div><div style='font-size:11px;opacity:0.7;'>Tín hiệu mua bán tự động</div></div></div>", unsafe_allow_html=True)
    nav_page = st.radio("CHỨNG KHOÁN CƠ SỞ", ["📈 Đánh theo Trend", "⚡ Lướt sóng T+", "🔍 Bộ lọc cổ phiếu"], index=0)
    st.divider()
    sl_pct = st.number_input("Cắt lỗ sóng (%):", 2.0, 15.0, 6.0, 0.5)
    tp_pct = st.number_input("Chốt lời mục tiêu (%):", 5.0, 30.0, 12.0, 0.5)
    buy_v = st.number_input("Vol MUA tối thiểu (x MA20):", 0.5, 3.0, 1.1, 0.1)

@st.cache_data(ttl=300)
def get_one(ticker, res):
    return fetch_vn_stock(ticker, res)

@st.cache_data(ttl=300)
def get_scan(tickers, res, sl, tp, bv):
    return scan_symbols_parallel(tickers, res, sl, tp, bv)

top_c1, top_c2, top_c3 = st.columns(3)
if top_c1.button("📈 Đánh theo Trend", width="stretch"):
    st.session_state['page'] = "Trend"
if top_c2.button("⚡ Lướt sóng T+", width="stretch"):
    st.session_state['page'] = "T+"
if top_c3.button("🔍 Bộ lọc cổ phiếu", width="stretch"):
    st.session_state['page'] = "Filter"

cur_page = st.session_state.get('page', "Filter" if "Bộ lọc" in nav_page else ("T+" if "Lướt sóng" in nav_page else "Trend"))

if cur_page == "Filter":
    st.markdown("### Bộ lọc cổ phiếu")
    rb_mode = st.radio("Chọn robot:", ["Lướt sóng T+", "Cơ sở • VIP Trend (IchiSmart)"], horizontal=True)
    m_code = "T+" if "Lướt sóng" in rb_mode else "Trend"
    f1, f2, f3, f4 = st.columns([2, 1, 1.2, 1.5])
    f_stat = f1.selectbox("Tín hiệu:", ["Tín hiệu MUA mới", "Tất cả lệnh MUA", "Toàn bộ thị trường"])
    max_b = f2.number_input("Trong (phiên):", 0, 30, 3, 1)
    liq_ok = f3.checkbox("Đủ thanh khoản (>2 tỷ)", value=True)
    search_q = f4.text_input("Tìm mã...", "").upper().strip()
    if st.button("🔄 Cập nhật", type="primary"):
        st.cache_data.clear()
    with st.spinner("Đang quét dữ liệu thật toàn thị trường..."):
        df_scan = get_scan(tuple(ALL_MARKET_TICKERS), "D", m_code, sl_pct, tp_pct, buy_v)
    if not df_scan.empty:
        sub = df_scan[df_scan['gtgd_num'] >= 2.0] if liq_ok else df_scan.copy()
        if search_q:
            sub = sub[sub['Mã'].str.contains(search_q)]
        if f_stat == "Tín hiệu MUA mới":
            sub = sub[sub['is_open'] & (sub['Cách (phiên)'] <= max_b)].sort_values(['Cách (phiên)', 'gtgd_num'], ascending=[True, False])
        elif f_stat == "Tất cả lệnh MUA":
            sub = sub[sub['is_open']].sort_values(['Cách (phiên)', 'gtgd_num'], ascending=[True, False])
        else:
            sub = sub.sort_values(['gtgd_num'], ascending=False)
        show_cols = ["Mã", "Giá", "% Tăng", "Trạng thái", "Cách (phiên)", "Giá tín hiệu", "Lãi/Lỗ %", "GTGD (tỷ)", "GTGD TB20 (tỷ)", "Đỉnh 52T", "% so đỉnh 52T", "% MA100", "% MA200", "Tỉ lệ thắng"]
        st.dataframe(sub[show_cols], hide_index=True, width="stretch")
else:
    m_code = "T+" if cur_page == "T+" else "Trend"
    c_s1, c_s2, c_s3, c_s4 = st.columns([2, 1.5, 1, 1.5])
    sel_sym = c_s1.selectbox("🔍 Tìm mã cổ phiếu:", ALL_MARKET_TICKERS, index=ALL_MARKET_TICKERS.index("MSB") if "MSB" in ALL_MARKET_TICKERS else 0)
    inp_sym = c_s2.text_input("Hoặc gõ mã (VD: PVT):", "").upper().strip()
    tf = c_s3.selectbox("Khung:", ["D", "W"], index=0)
    show_ind = c_s4.checkbox("Hiện đường chỉ báo", value=False)
    symbol = inp_sym if inp_sym else sel_sym
    raw_df = get_one(symbol, tf)
    if raw_df is not None and not raw_df.empty:
        df, trades, buy_pts, sell_pts, zones, info = run_ichismart(raw_df, m_code, sl_pct, tp_pct, buy_v)
        closed_t, open_t = [t for t in trades if t['status'] == 'closed'], [t for t in trades if t['status'] == 'open']
        num_c, wins = len(closed_t), len([t for t in closed_t if t['pnl_pct'] > 0])
        win_r = (wins / num_c * 100) if num_c > 0 else 0
        c_pnl, o_pnl = sum([t['pnl_pct'] for t in closed_t]), sum([t['pnl_pct'] for t in open_t])
        tot_pnl, max_dd, curr_p = c_pnl + o_pnl, min([t['pnl_pct'] for t in closed_t] + [0.0]), df.iloc[-1]['close']
        pnl_clr = "#10b981" if tot_pnl >= 0 else "#ef4444"
        st.markdown(f"<div class='kpi-grid'><div class='kpi-card'><div class='kpi-title'>Số lệnh đã đóng</div><div class='kpi-val'>{num_c}</div><div class='kpi-sub'>Từ {df.iloc[0]['time'].strftime('%d/%m/%Y')}</div></div><div class='kpi-card'><div class='kpi-title'>Tỉ lệ thắng</div><div class='kpi-val'>{win_r:.0f}%</div><div class='kpi-sub'>{wins} thắng - {num_c-wins} thua</div></div><div class='kpi-card'><div class='kpi-title'>Tổng lãi/lỗ (gồm lệnh mở)</div><div class='kpi-val' style='color:{pnl_clr}'>{tot_pnl:+.1f}%</div><div class='kpi-sub'>Đã chốt {c_pnl:+.1f}% • Đang mở {o_pnl:+.1f}%</div></div><div class='kpi-card'><div class='kpi-title'>Giá hiện tại</div><div class='kpi-val'>{curr_p:,.2f}</div><div class='kpi-sub'>Sụt giảm lớn nhất: {max_dd:.1f}%</div></div></div>", unsafe_allow_html=True)
        col_chart, col_right = st.columns([2.7, 1.3])
        with col_chart:
            plot_df = df.tail(150).copy()
            min_t = plot_df.iloc[0]['time']
            fig = go.Figure()
            for z in zones:
                if z['end'] >= min_t:
                    z_col = "rgba(16, 185, 129, 0.14)" if z['type'] == 'buy' else "rgba(239, 68, 68, 0.11)"
                    fig.add_vrect(x0=max(z['start'], min_t), x1=z['end'], fillcolor=z_col, layer="below", line_width=0)
            fig.add_trace(go.Candlestick(x=plot_df['time'], open=plot_df['open'], high=plot_df['high'], low=plot_df['low'], close=plot_df['close'], name=symbol, increasing_line_color='#10b981', decreasing_line_color='#ef4444'))
            if show_ind:
                fig.add_trace(go.Scatter(x=plot_df['time'], y=plot_df['L1'], line=dict(color='#00897B', width=1.6), name='Kijun 65'))
                fig.add_trace(go.Scatter(x=plot_df['time'], y=plot_df['MA200'], line=dict(color='#9C27B0', width=1.3), name='MA200'))
            fig.add_hline(y=curr_p, line_dash="dash", line_color="#ef4444", line_width=1.2, annotation_text=f"{curr_p:.2f}", annotation_position="right")
            for p in buy_pts:
                if p[0] >= min_t:
                    fig.add_annotation(x=p[0], y=p[1]*0.985, text=f"MUA {p[2]:.2f}", showarrow=True, arrowhead=2, arrowcolor="#10b981", bgcolor="#10b981", font=dict(color="white", size=10), borderpad=3, ay=22)
            for p in sell_pts:
                if p[0] >= min_t:
                    fig.add_annotation(x=p[0], y=p[1]*1.015, text=f"BÁN {p[2]:.2f}", showarrow=True, arrowhead=2, arrowcolor="#ef4444", bgcolor="#ef4444", font=dict(color="white", size=10), borderpad=3, ay=-22)
            fig.add_annotation(xref="paper", yref="paper", x=0.97, y=0.96, text=f"<b>{symbol}</b>", showarrow=False, font=dict(size=28, color="rgba(100, 116, 139, 0.35)"))
            fig.update_layout(xaxis_rangeslider_visible=False, height=480, margin=dict(l=5, r=35, t=15, b=5), template="plotly_white", showlegend=False)
            col_chart.plotly_chart(fig, width="stretch")
        with col_right:
            if open_t:
                lt = open_t[-1]
                col_right.markdown(f"<div class='sig-buy'><div style='font-size:11px;'>Tín hiệu hiện tại</div><div style='font-size:20px;font-weight:bold;'>ĐANG MUA @ {lt['entry_price']:.2f}</div><div style='font-size:12px;'>Từ {lt['entry_date'].strftime('%d/%m/%Y')} • đang lãi <b>{lt['pnl_pct']:+.2f}%</b></div></div>", unsafe_allow_html=True)
            else:
                ls = sell_pts[-1] if sell_pts else None
                s_inf = f"BÁN @ {ls[2]:.2f} ({ls[0].strftime('%d/%m/%Y')})" if ls else "Chờ điểm mua mới"
                col_right.markdown(f"<div class='sig-sell'><div style='font-size:11px;'>Tín hiệu hiện tại</div><div style='font-size:20px;font-weight:bold;'>ĐỨNG NGOÀI / ĐÃ BÁN</div><div style='font-size:12px;'>{s_inf}</div></div>", unsafe_allow_html=True)
            t_sig, t_sec = col_right.tabs(["Sổ lệnh", "Danh sách ngành"])
            with t_sig:
                if trades:
                    hdf = pd.DataFrame(trades)[['entry_date', 'entry_price', 'exit_price', 'pnl_pct', 'status']].tail(10)
                    hdf['entry_date'] = hdf['entry_date'].dt.strftime('%d/%m/%y')
                    hdf.columns = ['Ngày', 'Mua', 'Bán/HT', 'Lãi%', 'TT']
                    st.dataframe(hdf, hide_index=True, width="stretch")
            with t_sec:sec_name = st.selectbox("Nhóm ngành:", list(MARKET_SECTORS.keys()), label_visibility="collapsed")
for s_item in MARKET_SECTORS[sec_name][:8]:
st.markdown(f"{s_item}{sec_name}", unsafe_allow_html=True)
