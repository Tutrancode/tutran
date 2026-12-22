import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from ichismart import MARKET_SECTORS, ALL_MARKET_TICKERS, fetch_vn_stock, run_ichismart, scan_symbols_parallel

st.set_page_config(page_title="ROBOT TÍN HIỆU - IchiSmart Pro", layout="wide", initial_sidebar_state="collapsed")
st.markdown("<style>.block-container{padding-top:1rem;padding-bottom:1rem;}.kpi-grid{display:grid;grid-template-columns:repeat(2,1fr);gap:8px;margin-bottom:10px;}@media(min-width:768px){.kpi-grid{grid-template-columns:repeat(4,1fr);}}.kpi-card{background:#fff;border:1px solid #e2e8f0;border-radius:10px;padding:10px 12px;}.kpi-title{font-size:11.5px;color:#64748b;}.kpi-val{font-size:20px;font-weight:700;color:#0f172a;}.kpi-sub{font-size:11px;color:#64748b;}.sig-buy{background:#059669;color:#fff;padding:14px;border-radius:10px;margin-bottom:10px;}.sig-sell{background:#dc2626;color:#fff;padding:14px;border-radius:10px;margin-bottom:10px;}.dash-box{background:#fff;border:1px solid #e2e8f0;border-radius:10px;overflow:hidden;}.dash-row{display:flex;justify-content:space-between;padding:6px 10px;border-bottom:1px solid #f1f5f9;font-size:12px;}.dash-k{color:#475569;}.dash-v{font-weight:700;color:#0f172a;}</style>", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("### 🤖 ROBOT TÍN HIỆU")
    timeframe = st.selectbox("Khung thời gian:", ["D", "W"], index=0)
    sl_pct = st.number_input("Cắt lỗ sóng (%):", 2.0, 15.0, 6.0, 0.5)
    tp_pct = st.number_input("Chốt lời mục tiêu (%):", 5.0, 30.0, 12.0, 0.5)
    buy_v = st.number_input("Vol MUA tối thiểu (x MA20):", 0.5, 3.0, 1.1, 0.1)
    spike_v = st.number_input("Vol Bùng nổ VOL! (x MA20):", 1.1, 4.0, 1.5, 0.1)

@st.cache_data(ttl=300)
def get_one(ticker, res):
    return fetch_vn_stock(ticker, res)

@st.cache_data(ttl=300)
def get_scan(tickers, res, sl, tp, bv, sv):
    return scan_symbols_parallel(tickers, res, sl, tp, bv, sv)

tab_mkt, tab_chart = st.tabs(["🔍 Bộ Lọc Cổ Phiếu", "📊 Biểu Đồ Robot Tín Hiệu"])

with tab_mkt:
    st.markdown("#### Bộ lọc cổ phiếu toàn thị trường")
    c_f1, c_f2, c_f3 = st.columns([2, 1, 1])
    f_type = c_f1.selectbox("Trạng thái tín hiệu:", ["Tín hiệu MUA mới", "Đang nắm giữ (Tất cả lệnh MUA)", "Toàn bộ thị trường"])
    max_bars = c_f2.number_input("Trong số phiên gần nhất:", 0, 30, 3, 1)
    liq_only = c_f3.checkbox("Đủ thanh khoản (>2 tỷ)", value=True)
    if st.button("🔄 Cập nhật / Quét ngay", type="primary"):
        st.cache_data.clear()
    with st.spinner("Đang quét dữ liệu thật toàn thị trường..."):
        mkt_df = get_scan(tuple(ALL_MARKET_TICKERS), timeframe, sl_pct, tp_pct, buy_v, spike_v)
    if not mkt_df.empty:
        sub = mkt_df.copy()
        if liq_only:
            sub = sub[sub['GTGD (tỷ)'] >= 2.0]
        if f_type == "Tín hiệu MUA mới":
            sub = sub[sub['is_open'] & (sub['Cách (phiên)'] <= max_bars)].sort_values(['Cách (phiên)', 'XS T+'], ascending=[True, False])
        elif f_type == "Đang nắm giữ (Tất cả lệnh MUA)":
            sub = sub[sub['is_open']].sort_values(['Cách (phiên)', 'Lãi/Lỗ %'], ascending=[True, False])
        else:
            sub = sub.sort_values(['XS T+', 'GTGD (tỷ)'], ascending=[False, False])
        st.caption(f"Quét {len(mkt_df)} mã, **{len(sub)} mã khớp**. 'Cách (phiên)' = 0 là tín hiệu trong phiên gần nhất.")
        cols = ["Mã", "Giá", "% Tăng", "Trạng thái", "Cách (phiên)", "Giá tín hiệu", "Lãi/Lỗ %", "GTGD (tỷ)", "% Đỉnh 52T", "% MA200", "Tỉ lệ thắng"]
        st.dataframe(sub[cols], hide_index=True, width="stretch")

with tab_chart:
    c1, c2 = st.columns([2, 1])
    sel_sym = c1.selectbox("Chọn mã cổ phiếu:", ALL_MARKET_TICKERS, index=ALL_MARKET_TICKERS.index("PVT") if "PVT" in ALL_MARKET_TICKERS else 0)
    inp_sym = c2.text_input("Hoặc gõ mã (VD: MSB, PVT):", "").upper().strip()
    symbol = inp_sym if inp_sym else sel_sym
    raw_df = get_one(symbol, timeframe)
    if raw_df is not None and not raw_df.empty:
        df, trades, buy_pts, sell_pts, zones, dash = run_ichismart(raw_df, sl_pct, tp_pct, buy_v, spike_v)
        closed_t, open_t = [t for t in trades if t['status'] == 'closed'], [t for t in trades if t['status'] == 'open']
        num_c, wins = len(closed_t), len([t for t in closed_t if t['pnl_pct'] > 0])
        win_r = (wins / num_c * 100) if num_c > 0 else 0
        c_pnl, o_pnl = sum([t['pnl_pct'] for t in closed_t]), sum([t['pnl_pct'] for t in open_t])
        tot_pnl, max_dd, curr_p = c_pnl + o_pnl, min([t['pnl_pct'] for t in closed_t] + [0.0]), df.iloc[-1]['close']
        pnl_clr = "#059669" if tot_pnl >= 0 else "#dc2626"
        st.markdown(f"<div class='kpi-grid'><div class='kpi-card'><div class='kpi-title'>Số lệnh đã đóng</div><div class='kpi-val'>{num_c}</div><div class='kpi-sub'>Từ {df.iloc[0]['time'].strftime('%d/%m/%Y')}</div></div><div class='kpi-card'><div class='kpi-title'>Tỉ lệ thắng</div><div class='kpi-val'>{win_r:.0f}%</div><div class='kpi-sub'>{wins} thắng - {num_c-wins} thua</div></div><div class='kpi-card'><div class='kpi-title'>Tổng lãi/lỗ</div><div class='kpi-val' style='color:{pnl_clr}'>{tot_pnl:+.1f}%</div><div class='kpi-sub'>Chốt {c_pnl:+.1f}% • Mở {o_pnl:+.1f}%</div></div><div class='kpi-card'><div class='kpi-title'>Giá hiện tại ({symbol})</div><div class='kpi-val'>{curr_p:,.2f}</div><div class='kpi-sub'>Sụt giảm max: {max_dd:.1f}%</div></div></div>", unsafe_allow_html=True)
        col_g, col_d = st.columns([2.6, 1.4])
        with col_g:
            plot_df = df.tail(150).copy()
            min_t = plot_df.iloc[0]['time']
            fig = go.Figure()
            for z in zones:
                if z['end'] >= min_t:
                    z_col = "rgba(16, 185, 129, 0.14)" if z['type'] == 'buy' else "rgba(239, 68, 68, 0.12)"
                    fig.add_vrect(x0=max(z['start'], min_t), x1=z['end'], fillcolor=z_col, layer="below", line_width=0)
            fig.add_trace(go.Candlestick(x=plot_df['time'], open=plot_df['open'], high=plot_df['high'], low=plot_df['low'], close=plot_df['close'], name=symbol, increasing_line_color='#059669', decreasing_line_color='#dc2626'))
            fig.add_trace(go.Scatter(x=plot_df['time'], y=plot_df['L1'], line=dict(color='#00897B', width=1.8), name='Kijun 65'))
            fig.add_trace(go.Scatter(x=plot_df['time'], y=plot_df['MA200'], line=dict(color='#9C27B0', width=1.4), name='MA200'))
            fig.add_hline(y=curr_p, line_dash="dash", line_color="#dc2626", line_width=1.2, annotation_text=f"{curr_p:.2f}", annotation_position="right")
            for p in buy_pts:
                if p[0] >= min_t:
                    fig.add_annotation(x=p[0], y=p[1]*0.985, text=f"MUA {p[2]:.2f}", showarrow=True, arrowhead=2, arrowcolor="#059669", bgcolor="#059669", font=dict(color="white", size=10), borderpad=3, ay=22)
            for p in sell_pts:
                if p[0] >= min_t:
                    fig.add_annotation(x=p[0], y=p[1]*1.015, text=f"BÁN {p[2]:.2f}", showarrow=True, arrowhead=2, arrowcolor="#dc2626", bgcolor="#dc2626", font=dict(color="white", size=10), borderpad=3, ay=-22)
            fig.update_layout(title=f"{symbol} • Khung {timeframe}", xaxis_rangeslider_visible=False, height=480, margin=dict(l=5, r=35, t=35, b=5), template="plotly_white", showlegend=False)
            col_g.plotly_chart(fig, width="stretch")
        with col_d:
            if open_t:
                lt = open_t[-1]
                col_d.markdown(f"<div class='sig-buy'><div style='font-size:11px;'>TÍN HIỆU HIỆN TẠI</div><div style='font-size:19px;font-weight:bold;'>ĐANG MUA @ {lt['entry_price']:.2f}</div><div style='font-size:12px;'>Từ {lt['entry_date'].strftime('%d/%m/%Y')} • Lãi/lỗ: <b>{lt['pnl_pct']:+.2f}%</b></div></div>", unsafe_allow_html=True)
            else:
                ls = sell_pts[-1] if sell_pts else None
                s_inf = f"BÁN @ {ls[2]:.2f} ({ls[0].strftime('%d/%m/%Y')})" if ls else "Chờ điểm mua"
                col_d.markdown(f"<div class='sig-sell'><div style='font-size:11px;'>TÍN HIỆU HIỆN TẠI</div><div style='font-size:19px;font-weight:bold;'>ĐỨNG NGOÀI / ĐÃ BÁN</div><div style='font-size:12px;'>{s_inf}</div></div>", unsafe_allow_html=True)
            rows_html = "".join([f"<div class='dash-row'><span class='dash-k'>{k}</span><span class='dash-v'>{v}</span></div>" for k, v in dash.items() if k in ["Pha thị trường", "Xác suất T+", "Vùng mua", "SL / Mục tiêu", "MCDX Lập|Cơ|Cá", "RSI (14) / MACD", "Mây & MA200"]])
            col_d.markdown(f"<div class='dash-box'>{rows_html}</div>", unsafe_allow_html=True)
