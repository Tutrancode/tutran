import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from ichismart import MARKET_SECTORS, ALL_MARKET_TICKERS, fetch_vn_stock, run_ichismart, scan_symbols_parallel

st.set_page_config(page_title="ROBOT TÍN HIỆU - IchiSmart Pro", layout="wide", initial_sidebar_state="collapsed")
st.markdown("<style>.block-container{padding-top:1.1rem;padding-bottom:1rem;}.kpi-grid{display:grid;grid-template-columns:repeat(2,1fr);gap:10px;margin-bottom:10px;}@media(min-width:768px){.kpi-grid{grid-template-columns:repeat(4,1fr);}}.kpi-card{background:#fff;border:1px solid #e2e8f0;border-radius:10px;padding:12px 14px;}.kpi-title{font-size:12px;color:#64748b;}.kpi-val{font-size:21px;font-weight:700;color:#0f172a;}.kpi-sub{font-size:11px;color:#64748b;}.sig-buy{background:linear-gradient(135deg,#059669,#10b981);color:#fff;padding:14px;border-radius:10px;margin-bottom:10px;}.sig-sell{background:linear-gradient(135deg,#dc2626,#ef4444);color:#fff;padding:14px;border-radius:10px;margin-bottom:10px;}.dash-box{background:#fff;border:1px solid #e2e8f0;border-radius:10px;overflow:hidden;}.dash-row{display:flex;justify-content:space-between;padding:7px 10px;border-bottom:1px solid #f1f5f9;font-size:12.5px;}.dash-k{color:#475569;}.dash-v{font-weight:700;color:#0f172a;}</style>", unsafe_allow_html=True)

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

tab_mkt, tab_chart, tab_sec = st.tabs(["🌐 Bộ Lọc Toàn Thị Trường", "📊 Biểu đồ IchiSmart", "🏢 Lọc Theo Ngành"])

with tab_mkt:
    st.markdown(f"#### 🌐 Bộ Lọc Cổ Phiếu Toàn Thị Trường ({len(ALL_MARKET_TICKERS)} mã thanh khoản cao)")
    f_mode = st.selectbox("Chọn tiêu chí lọc cơ hội:", ["🟢 Chỉ hiện mã có TÍN HIỆU MUA (Hôm nay & 1-3 phiên gần)", "🔥 Top cổ phiếu Xác suất T+ >= 70% & Dòng tiền Tạo lập mạnh", "🎯 Cổ phiếu đang Tích lũy nén chặt (Chuẩn bị bùng nổ)", "📋 Toàn bộ thị trường (Xếp hạng theo Xác suất T+)"])
    if st.button("🚀 Quét Toàn Thị Trường Ngay", type="primary"):
        with st.spinner("Đang quét hơn 120 mã cổ phiếu toàn thị trường..."):
            mkt_df = get_scan(tuple(ALL_MARKET_TICKERS), timeframe, sl_pct, tp_pct, buy_v, spike_v)
        if not mkt_df.empty:
            if "TÍN HIỆU MUA" in f_mode:
                sub = mkt_df[mkt_df['is_new'] | mkt_df['is_rec']].sort_values(['is_new', 'XS T+'], ascending=[False, False])
            elif "Xác suất T+" in f_mode:
                sub = mkt_df[(mkt_df['XS T+'] >= 70) & (mkt_df['MCDX Lập'] >= 20)].sort_values(['XS T+', 'MCDX Lập'], ascending=[False, False])
            elif "Tích lũy nén" in f_mode:
                sub = mkt_df[mkt_df['acc'] >= 6].sort_values(['acc', 'XS T+'], ascending=[False, False])
            else:
                sub = mkt_df.sort_values(['XS T+', 'MCDX Lập'], ascending=[False, False])
            st.success(f"Tìm thấy **{len(sub)}** mã thỏa mãn bộ lọc kỹ thuật!")
            show_cols = ["Mã", "Ngành", "Giá", "Tín hiệu", "Pha TT", "XS T+", "MCDX Lập", "Vol%", "Vùng Mua", "SL / Mục tiêu"]
            st.dataframe(sub[show_cols], hide_index=True, width="stretch")

with tab_chart:
    c1, c2 = st.columns(2)
    sel_sym = c1.selectbox("Chọn mã phổ biến:", ALL_MARKET_TICKERS, index=ALL_MARKET_TICKERS.index("MSB") if "MSB" in ALL_MARKET_TICKERS else 0)
    inp_sym = c2.text_input("Hoặc gõ mã bất kỳ:", "").upper().strip()
    symbol = inp_sym if inp_sym else sel_sym
    raw_df = get_one(symbol, timeframe)
    if raw_df is not None and not raw_df.empty:
        df, trades, buy_pts, sell_pts, dash = run_ichismart(raw_df, sl_pct, tp_pct, buy_v, spike_v)
        closed_t, open_t = [t for t in trades if t['status'] == 'closed'], [t for t in trades if t['status'] == 'open']
        num_c, wins = len(closed_t), len([t for t in closed_t if t['pnl_pct'] > 0])
        win_r = (wins / num_c * 100) if num_c > 0 else 0
        c_pnl, o_pnl = sum([t['pnl_pct'] for t in closed_t]), sum([t['pnl_pct'] for t in open_t])
        tot_pnl, max_dd, curr_p = c_pnl + o_pnl, min([t['pnl_pct'] for t in closed_t] + [0.0]), df.iloc[-1]['close']
        pnl_clr = "#059669" if tot_pnl >= 0 else "#dc2626"
        st.markdown(f"<div class='kpi-grid'><div class='kpi-card'><div class='kpi-title'>Số lệnh đã đóng</div><div class='kpi-val'>{num_c}</div><div class='kpi-sub'>Từ {df.iloc[0]['time'].strftime('%d/%m/%Y')}</div></div><div class='kpi-card'><div class='kpi-title'>Tỉ lệ thắng</div><div class='kpi-val'>{win_r:.0f}%</div><div class='kpi-sub'>{wins} thắng - {num_c-wins} thua</div></div><div class='kpi-card'><div class='kpi-title'>Tổng lãi/lỗ</div><div class='kpi-val' style='color:{pnl_clr}'>{tot_pnl:+.1f}%</div><div class='kpi-sub'>Chốt {c_pnl:+.1f}% • Mở {o_pnl:+.1f}%</div></div><div class='kpi-card'><div class='kpi-title'>Giá hiện tại ({symbol})</div><div class='kpi-val'>{curr_p:,.2f}</div><div class='kpi-sub'>Max DD: {max_dd:.1f}%</div></div></div>", unsafe_allow_html=True)
        col_g, col_d = st.columns([2.6, 1.4])
        with col_g:
            plot_df = df.tail(150).copy()
            fig = go.Figure()
            for t in trades:
                if t['exit_date'] >= plot_df.iloc[0]['time']:
                    fig.add_vrect(x0=max(t['entry_date'], plot_df.iloc[0]['time']), x1=t['exit_date'], fillcolor="rgba(16,185,129,0.12)" if t['pnl_pct'] >= 0 else "rgba(239,68,68,0.10)", layer="below", line_width=0)
            fig.add_trace(go.Candlestick(x=plot_df['time'], open=plot_df['open'], high=plot_df['high'], low=plot_df['low'], close=plot_df['close'], name=symbol, increasing_line_color='#10b981', decreasing_line_color='#ef4444'))
            fig.add_trace(go.Scatter(x=plot_df['time'], y=plot_df['L1'], line=dict(color='#00897B', width=2), name='Kijun 65'))
            fig.add_trace(go.Scatter(x=plot_df['time'], y=plot_df['L2'], line=dict(color='#795548', width=1.2, dash='dot'), name='Kijun 129'))
            fig.add_trace(go.Scatter(x=plot_df['time'], y=plot_df['L3'], line=dict(color='#2962FF', width=1.2, dash='dot'), name='Kijun 234'))
            fig.add_trace(go.Scatter(x=plot_df['time'], y=plot_df['MA200'], line=dict(color='#9C27B0', width=1.5), name='MA200'))
            fig.add_trace(go.Scatter(x=plot_df['time'], y=plot_df['SA'], line=dict(color='rgba(76,175,80,0.4)', width=1), name='Span A'))
            fig.add_trace(go.Scatter(x=plot_df['time'], y=plot_df['SB'], line=dict(color='rgba(244,67,54,0.4)', width=1), fill='tonexty', fillcolor='rgba(76,175,80,0.08)', name='Mây Kumo'))
            min_t = plot_df.iloc[0]['time']
            b_f, s_f = [p for p in buy_pts if p[0] >= min_t], [p for p in sell_pts if p[0] >= min_t]
            if b_f:
                fig.add_trace(go.Scatter(x=[p[0] for p in b_f], y=[p[1]*0.985 for p in b_f], mode='markers+text', marker=dict(symbol='triangle-up', size=12, color='#2E7D32'), text=[f"MUA {p[2]:.2f}" for p in b_f], textposition="bottom center", name='MUA'))
            if s_f:
                fig.add_trace(go.Scatter(x=[p[0] for p in s_f], y=[p[1]*1.015 for p in s_f], mode='markers+text', marker=dict(symbol='triangle-down', size=12, color='#C62828'), text=[f"BÁN {p[2]:.2f}" for p in s_f], textposition="top center", name='BÁN'))
            fig.update_layout(title=f"IchiSmart Pro: {symbol} ({timeframe})", xaxis_rangeslider_visible=False, height=460, margin=dict(l=5, r=5, t=35, b=5), template="plotly_white", legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="left", x=0, font=dict(size=10)))
            col_g.plotly_chart(fig, width="stretch")
        with col_d:
            if open_t:
                lt = open_t[-1]
                col_d.markdown(f"<div class='sig-buy'><div style='font-size:11px;'>TÍN HIỆU HIỆN TẠI</div><div style='font-size:19px;font-weight:bold;'>ĐANG MUA @ {lt['entry_price']:.2f}</div><div style='font-size:12px;'>Ngày {lt['entry_date'].strftime('%d/%m/%Y')} • Lãi/lỗ: <b>{lt['pnl_pct']:+.2f}%</b></div></div>", unsafe_allow_html=True)
            else:
                ls = sell_pts[-1] if sell_pts else None
                s_inf = f"BÁN @ {ls[2]:.2f} ({ls[0].strftime('%d/%m/%Y')})" if ls else "Chờ điểm mua đạt chuẩn"
                col_d.markdown(f"<div class='sig-sell'><div style='font-size:11px;'>TÍN HIỆU HIỆN TẠI</div><div style='font-size:19px;font-weight:bold;'>ĐỨNG NGOÀI / ĐÃ BÁN</div><div style='font-size:12px;'>{s_inf}</div></div>", unsafe_allow_html=True)
            rows_html = "".join([f"<div class='dash-row'><span class='dash-k'>{k}</span><span class='dash-v'>{v}</span></div>" for k, v in dash.items() if not k.startswith("is_") and not k.endswith("_num") and k != "open_pnl"])
            col_d.markdown(f"<div class='dash-box'>{rows_html}</div>", unsafe_allow_html=True)

with tab_sec:
    sec_choice = st.selectbox("Chọn nhóm ngành:", list(MARKET_SECTORS.keys()))
    sec_df = get_scan(tuple(MARKET_SECTORS[sec_choice]), timeframe, sl_pct, tp_pct, buy_v, spike_v)
    if not sec_df.empty:
        show_cols = ["Mã", "Giá", "Tín hiệu", "Pha TT", "XS T+", "MCDX Lập", "Vol%", "Vùng Mua"]
        st.dataframe(sec_df.sort_values('XS T+', ascending=False)[show_cols], hide_index=True, width="stretch")
