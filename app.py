import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from ichismart import fetch_vn_stock, run_ichismart

st.set_page_config(page_title="ROBOT TÍN HIỆU - IchiSmart Pro", layout="wide", initial_sidebar_state="collapsed")
st.markdown("<style>.block-container{padding-top:1.1rem;padding-bottom:1rem;}.kpi-grid{display:grid;grid-template-columns:repeat(2,1fr);gap:10px;margin-bottom:10px;}@media(min-width:768px){.kpi-grid{grid-template-columns:repeat(4,1fr);}}.kpi-card{background:#fff;border:1px solid #e2e8f0;border-radius:10px;padding:12px 14px;}.kpi-title{font-size:12px;color:#64748b;}.kpi-val{font-size:21px;font-weight:700;color:#0f172a;}.kpi-sub{font-size:11px;color:#64748b;}.sig-buy{background:linear-gradient(135deg,#059669,#10b981);color:#fff;padding:14px;border-radius:10px;margin-bottom:10px;}.sig-sell{background:linear-gradient(135deg,#dc2626,#ef4444);color:#fff;padding:14px;border-radius:10px;margin-bottom:10px;}.dash-box{background:#fff;border:1px solid #e2e8f0;border-radius:10px;overflow:hidden;}.dash-row{display:flex;justify-content:space-between;padding:7px 10px;border-bottom:1px solid #f1f5f9;font-size:12.5px;}.dash-k{color:#475569;}.dash-v{font-weight:700;color:#0f172a;}</style>", unsafe_allow_html=True)

DEFAULT_WATCHLIST = ["MSB", "PVS", "POS", "HID", "VIB", "LPB", "SSB", "EIB", "OCB", "SSI", "HPG", "DIG", "FPT", "VCB", "MWG", "STB"]

with st.sidebar:
    st.markdown("### 🤖 ROBOT TÍN HIỆU")
    timeframe = st.selectbox("Khung thời gian:", ["D", "W"], index=0)
    sl_pct = st.number_input("Cắt lỗ sóng (%):", 2.0, 15.0, 6.0, 0.5)
    tp_pct = st.number_input("Chốt lời mục tiêu (%):", 5.0, 30.0, 12.0, 0.5)
    buy_v = st.number_input("Vol MUA tối thiểu (x MA20):", 0.5, 3.0, 1.1, 0.1)
    spike_v = st.number_input("Vol Bùng nổ VOL! (x MA20):", 1.1, 4.0, 1.5, 0.1)
    custom_list_str = st.text_area("Danh mục quét:", ", ".join(DEFAULT_WATCHLIST))
    watch_list = [s.strip().upper() for s in custom_list_str.split(",") if s.strip()]

@st.cache_data(ttl=300)
def get_data(ticker, res):
    return fetch_vn_stock(ticker, res)

tab_chart, tab_scan = st.tabs(["📊 Biểu đồ & Tín hiệu Chi tiết", "🔍 Quét Toàn Bộ Danh Mục"])

with tab_chart:
    c1, c2 = st.columns(2)
    sel_sym = c1.selectbox("Chọn mã trong danh mục:", watch_list, index=0)
    inp_sym = c2.text_input("Hoặc gõ mã bất kỳ:", "").upper().strip()
    symbol = inp_sym if inp_sym else sel_sym
    raw_df = get_data(symbol, timeframe)
    if raw_df is None or raw_df.empty:
        st.warning(f"Không có dữ liệu cho mã {symbol}")
        st.stop()
    df, trades, buy_pts, sell_pts, bot_pts, top_pts, spk_pts, dash = run_ichismart(raw_df, sl_pct, tp_pct, buy_v, spike_v)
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
            fig.add_trace(go.Scatter(x=[p[0] for p in b_f], y=[p[1]*0.985 for p in b_f], mode='markers+text', marker=dict(symbol='triangle-up', size=12, color='#2E7D32'), text=[f"MUA {p[2]:.2f}" for p in b_f], textposition="bottom center", textfont=dict(color='#2E7D32', size=10), name='MUA'))
        if s_f:
            fig.add_trace(go.Scatter(x=[p[0] for p in s_f], y=[p[1]*1.015 for p in s_f], mode='markers+text', marker=dict(symbol='triangle-down', size=12, color='#C62828'), text=[f"BÁN {p[2]:.2f}" for p in s_f], textposition="top center", textfont=dict(color='#C62828', size=10), name='BÁN'))
        fig.update_layout(title=f"IchiSmart Pro: {symbol} ({timeframe})", xaxis_rangeslider_visible=False, height=470, margin=dict(l=5, r=5, t=35, b=5), template="plotly_white", legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="left", x=0, font=dict(size=10)))
        col_g.plotly_chart(fig, use_container_width=True)
    with col_d:
        if open_t:
            lt = open_t[-1]
            col_d.markdown(f"<div class='sig-buy'><div style='font-size:11px;'>TÍN HIỆU HIỆN TẠI</div><div style='font-size:19px;font-weight:bold;'>ĐANG MUA @ {lt['entry_price']:.2f}</div><div style='font-size:12px;'>Ngày {lt['entry_date'].strftime('%d/%m/%Y')} • Lãi/lỗ: <b>{lt['pnl_pct']:+.2f}%</b></div></div>", unsafe_allow_html=True)
        else:
            ls = sell_pts[-1] if sell_pts else None
            s_inf = f"BÁN @ {ls[2]:.2f} ({ls[0].strftime('%d/%m/%Y')})" if ls else "Chờ điểm mua đạt chuẩn"
            col_d.markdown(f"<div class='sig-sell'><div style='font-size:11px;'>TÍN HIỆU HIỆN TẠI</div><div style='font-size:19px;font-weight:bold;'>ĐỨNG NGOÀI / ĐÃ BÁN</div><div style='font-size:12px;'>{s_inf}</div></div>", unsafe_allow_html=True)
        col_d.markdown("**📋 Bảng Chỉ Số IchiSmart Pro**")
        rows_html = "".join([f"<div class='dash-row'><span class='dash-k'>{k}</span><span class='dash-v'>{v}</span></div>" for k, v in dash.items() if not k.startswith("is_") and k != "st_prob_num"])
        col_d.markdown(f"<div class='dash-box'>{rows_html}</div>", unsafe_allow_html=True)

with tab_scan:
    st.markdown(f"#### 🔍 Quét Toàn Danh Mục ({len(watch_list)} mã - Khung {timeframe})")
    if st.button("🔄 Quét lại ngay", type="primary"):
        st.cache_data.clear()
    scan_results = []
    for sym in watch_list:
        try:
            sdf = get_data(sym, timeframe)
            if sdf is not None and len(sdf) > 30:
                _, strades, _, _, _, _, _, sdash = run_ichismart(sdf, sl_pct, tp_pct, buy_v, spike_v)
                s_open = [t for t in strades if t['status'] == 'open']
                sig_label = "🟢 MUA MỚI" if sdash['is_new_buy'] else (f"🔵 ĐANG GIỮ ({s_open[-1]['pnl_pct']:+.1f}%)" if s_open else ("🔴 BÁN MỚI" if sdash['is_new_sell'] else "⚪ ĐỨNG NGOÀI"))
                scan_results.append({"Mã": sym, "Giá": round(sdf.iloc[-1]['close'], 2), "Tín hiệu": sig_label, "Pha TT": sdash["Pha thị trường"], "XS T+": f"{sdash['st_prob_num']}%", "Vùng Mua": sdash["Vùng giá mua"], "MCDX": sdash["MCDX Lập|Cơ|Cá"]})
        except Exception:
            pass
    if scan_results:
        st.dataframe(pd.DataFrame(scan_results), hide_index=True, use_container_width=True)
