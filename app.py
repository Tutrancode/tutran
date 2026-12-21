import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime, timedelta
from vnstock import Vnstock
import ta

st.set_page_config(page_title="ROBOT TÍN HIỆU", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
    .metric-card {
        background-color: #ffffff;
        border: 1px solid #e0e4e8;
        border-radius: 10px;
        padding: 15px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.03);
    }
    .metric-title { font-size: 13px; color: #6c757d; margin-bottom: 4px; }
    .metric-value { font-size: 24px; font-weight: 700; color: #1e293b; }
    .metric-sub { font-size: 12px; color: #64748b; margin-top: 2px; }
    .signal-box-buy {
        background: linear-gradient(135deg, #10b981 0%, #059669 100%);
        color: white; padding: 18px; border-radius: 10px; margin-bottom: 15px;
    }
    .signal-box-sell {
        background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
        color: white; padding: 18px; border-radius: 10px; margin-bottom: 15px;
    }
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("### 🤖 ROBOT TÍN HIỆU")
    st.caption("Tín hiệu mua bán tự động")
    st.divider()
    
    strategy = st.radio(
        "CHỨNG KHOÁN CƠ SỞ",
        ["📈 Đánh theo Trend (EMA + MACD)", "⚡ Lướt sóng T+ (RSI + EMA)"],
        index=0
    )
    st.divider()
    
    st.markdown("**Danh mục theo dõi nhanh**")
    watch_list = ["MSB", "PVS", "POS", "VIB", "LPB", "SSB", "EIB", "OCB", "NAB", "SSI", "HPG", "DIG"]
    selected_symbol = st.selectbox("Chọn hoặc nhập mã cổ phiếu:", watch_list, index=0)
    custom_symbol = st.text_input("Hoặc gõ mã khác (VD: FPT, VCB):", "").upper().strip()
    symbol = custom_symbol if custom_symbol else selected_symbol
    
    timeframe = st.selectbox("Khung thời gian:", ["1D", "1W"], index=0)

@st.cache_data(ttl=300)
def load_and_analyze(ticker, interval, strat):
    end_date = datetime.now().strftime("%Y-%m-%d")
    start_date = (datetime.now() - timedelta(days=450)).strftime("%Y-%m-%d")
    
    stock = Vnstock().stock(symbol=ticker, source='VCI')
    df = stock.quote.history(start=start_date, end=end_date, interval=interval)
    
    if df is None or df.empty:
        return None, [], [], []
        
    df['time'] = pd.to_datetime(df['time'])
    df = df.sort_values('time').reset_index(drop=True)
    
    df['EMA20'] = ta.trend.ema_indicator(df['close'], window=20)
    df['EMA50'] = ta.trend.ema_indicator(df['close'], window=50)
    df['RSI'] = ta.momentum.rsi(df['close'], window=14)
    macd = ta.trend.MACD(df['close'])
    df['MACD'] = macd.macd()
    df['MACD_Signal'] = macd.macd_signal()
    
    in_position = False
    entry_price = 0
    entry_date = None
    trades = []
    buy_points = []
    sell_points = []
    
    for i in range(1, len(df)):
        row = df.iloc[i]
        prev = df.iloc[i-1]
        
        if "Trend" in strat:
            buy_cond = (row['close'] > row['EMA20']) and (row['EMA20'] > row['EMA50']) and (row['MACD'] > row['MACD_Signal'])
            sell_cond = (row['close'] < row['EMA20']) and (prev['close'] >= prev['EMA20'])
        else:
            buy_cond = (row['RSI'] > 35 and prev['RSI'] <= 35) or ((row['close'] > row['EMA20']) and (row['RSI'] > 50) and (prev['RSI'] <= 50))
            sell_cond = (row['RSI'] > 72) or (row['close'] < row['EMA20'] * 0.97)
            
        if not in_position and buy_cond:
            in_position = True
            entry_price = row['close']
            entry_date = row['time']
            buy_points.append((row['time'], row['low'], row['close']))
        elif in_position and sell_cond:
            in_position = False
            exit_price = row['close']
            pnl_pct = ((exit_price - entry_price) / entry_price) * 100
            trades.append({
                'entry_date': entry_date, 'exit_date': row['time'],
                'entry_price': entry_price, 'exit_price': exit_price,
                'pnl_pct': pnl_pct, 'status': 'closed'
            })
            sell_points.append((row['time'], row['high'], row['close']))
            
    if in_position:
        curr_price = df.iloc[-1]['close']
        pnl_pct = ((curr_price - entry_price) / entry_price) * 100
        trades.append({
            'entry_date': entry_date, 'exit_date': df.iloc[-1]['time'],
            'entry_price': entry_price, 'exit_price': curr_price,
            'pnl_pct': pnl_pct, 'status': 'open'
        })
        
    return df, trades, buy_points, sell_points

try:
    df, trades, buy_points, sell_points = load_and_analyze(symbol, timeframe, strategy)
except Exception as e:
    st.error(f"Không thể tải dữ liệu cho mã {symbol}. Vui lòng thử lại sau ít phút. Chi tiết: {e}")
    st.stop()

if df is not None and not df.empty:
    closed_trades = [t for t in trades if t['status'] == 'closed']
    open_trades = [t for t in trades if t['status'] == 'open']
    
    num_closed = len(closed_trades)
    wins = len([t for t in closed_trades if t['pnl_pct'] > 0])
    losses = num_closed - wins
    win_rate = (wins / num_closed * 100) if num_closed > 0 else 0
    
    closed_pnl = sum([t['pnl_pct'] for t in closed_trades])
    open_pnl = sum([t['pnl_pct'] for t in open_trades])
    total_pnl = closed_pnl + open_pnl
    max_dd = min([t['pnl_pct'] for t in closed_trades] + [0.0])
    current_price = df.iloc[-1]['close']
    
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(f"""<div class="metric-card">
            <div class="metric-title">Số lệnh đã đóng</div>
            <div class="metric-value">{num_closed}</div>
            <div class="metric-sub">Từ {df.iloc[0]['time'].strftime('%d/%m/%Y')}</div>
        </div>""", unsafe_allow_html=True)
    with c2:
        st.markdown(f"""<div class="metric-card">
            <div class="metric-title">Tỉ lệ thắng</div>
            <div class="metric-value">{win_rate:.0f}%</div>
            <div class="metric-sub">{wins} thắng - {losses} thua</div>
        </div>""", unsafe_allow_html=True)
    with c3:
        color_pnl = "#10b981" if total_pnl >= 0 else "#ef4444"
        st.markdown(f"""<div class="metric-card">
            <div class="metric-title">Tổng lãi/lỗ (gồm lệnh mở)</div>
            <div class="metric-value" style="color:{color_pnl}">{total_pnl:+.1f}%</div>
            <div class="metric-sub">Đã chốt {closed_pnl:+.1f}% • Đang mở {open_pnl:+.1f}%</div>
        </div>""", unsafe_allow_html=True)
    with c4:
        st.markdown(f"""<div class="metric-card">
            <div class="metric-title">Giá hiện tại ({symbol})</div>
            <div class="metric-value">{current_price:,.2f}</div>
            <div class="metric-sub">Cập nhật tự động</div>
        </div>""", unsafe_allow_html=True)
        
    st.caption(f"⚠️ Rủi ro: mức lỗ đơn lệnh lớn nhất **{max_dd:.1f}%** • Chưa trừ phí, thuế. Kết quả quá khứ không đảm bảo tương lai.")
    
    col_chart, col_side = st.columns([3, 1])
    
    with col_chart:
        fig = go.Figure()
        fig.add_trace(go.Candlestick(
            x=df['time'], open=df['open'], high=df['high'], low=df['low'], close=df['close'],
            name=symbol, increasing_line_color='#10b981', decreasing_line_color='#ef4444'
        ))
        fig.add_trace(go.Scatter(x=df['time'], y=df['EMA20'], line=dict(color='#3b82f6', width=1.2), name='EMA 20'))
        fig.add_trace(go.Scatter(x=df['time'], y=df['EMA50'], line=dict(color='#f59e0b', width=1.2), name='EMA 50'))
        
        if buy_points:
            fig.add_trace(go.Scatter(
                x=[p[0] for p in buy_points],
                y=[p[1] * 0.98 for p in buy_points],
                mode='markers+text',
                marker=dict(symbol='triangle-up', size=12, color='#059669'),
                text=[f"MUA {p[2]:.2f}" for p in buy_points],
                textposition="bottom center",
                textfont=dict(color='#059669', size=10),
                name='Điểm MUA'
            ))
            
        if sell_points:
            fig.add_trace(go.Scatter(
                x=[p[0] for p in sell_points],
                y=[p[1] * 1.02 for p in sell_points],
                mode='markers+text',
                marker=dict(symbol='triangle-down', size=12, color='#dc2626'),
                text=[f"BÁN {p[2]:.2f}" for p in sell_points],
                textposition="top center",
                textfont=dict(color='#dc2626', size=10),
                name='Điểm BÁN'
            ))
            
        fig.update_layout(
            title=f"Biểu đồ kỹ thuật {symbol} ({timeframe})",
            xaxis_rangeslider_visible=False,
            height=520,
            margin=dict(l=10, r=10, t=40, b=10),
            template="plotly_white",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        st.plotly_chart(fig, use_container_width=True)
        
    with col_side:
        if open_trades:
            last_t = open_trades[-1]
            st.markdown(f"""<div class="signal-box-buy">
                <div style="font-size:12px; opacity:0.9;">Tín hiệu hiện tại</div>
                <div style="font-size:22px; font-weight:bold; margin:4px 0;">ĐANG MUA @ {last_t['entry_price']:.2f}</div>
                <div style="font-size:12px;">Từ {last_t['entry_date'].strftime('%d/%m/%Y')} • Lãi/lỗ: <b>{last_t['pnl_pct']:+.2f}%</b></div>
            </div>""", unsafe_allow_html=True)
        else:
            last_sell = sell_points[-1] if sell_points else None
            sell_info = f"BÁN @ {last_sell[2]:.2f} ({last_sell[0].strftime('%d/%m/%Y')})" if last_sell else "Chờ điểm mua mới"
            st.markdown(f"""<div class="signal-box-sell">
                <div style="font-size:12px; opacity:0.9;">Tín hiệu hiện tại</div>
                <div style="font-size:22px; font-weight:bold; margin:4px 0;">ĐỨNG NGOÀI / ĐÃ BÁN</div>
                <div style="font-size:12px;">{sell_info}</div>
            </div>""", unsafe_allow_html=True)
