import pandas as pd
import numpy as np
import urllib.request
import json
from datetime import datetime, timedelta

def fetch_vn_stock(ticker, resolution):
    to_ts = int(datetime.now().timestamp())
    from_ts = int((datetime.now() - timedelta(days=500)).timestamp())
    host = "dchart-api" + ".vndirect" + ".com.vn"
    path = "/dchart/history?resolution=" + resolution + "&symbol=" + ticker + "&from=" + str(from_ts) + "&to=" + str(to_ts)
    api_url = "https://" + host + path
    req = urllib.request.Request(api_url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=12) as resp:
        data = json.loads(resp.read().decode())
    if data.get('s') != 'ok' or not data.get('t'):
        return None
    df = pd.DataFrame({
        'time': pd.to_datetime(data['t'], unit='s'),
        'open': data['o'], 'high': data['h'], 'low': data['l'], 'close': data['c'], 'volume': data['v']
    })
    return df.sort_values('time').reset_index(drop=True)

def donchian_mid(df, length):
    return (df['low'].rolling(length, min_periods=1).min() + df['high'].rolling(length, min_periods=1).max()) / 2.0

def run_ichismart(df, sl_p=6.0, tp_p=12.0, b_vol=1.1, spk_vol=1.5):
    df = df.copy()
    df['L1'] = donchian_mid(df, 65)
    df['L2'] = donchian_mid(df, 129)
    df['L3'] = donchian_mid(df, 234)
    df['MA200'] = df['close'].rolling(200, min_periods=1).mean()
    df['TK'] = donchian_mid(df, 9)
    df['KJ'] = donchian_mid(df, 26)
    df['SA'] = ((df['TK'] + df['KJ']) / 2.0).shift(25).bfill()
    df['SB'] = donchian_mid(df, 52).shift(25).bfill()
    delta = df['close'].diff()
    gain = delta.where(delta > 0, 0).rolling(14, min_periods=1).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(14, min_periods=1).mean()
    df['RSI'] = (100 - (100 / (1 + gain / loss.replace(0, np.nan)))).fillna(50)
    gain50 = delta.where(delta > 0, 0).rolling(50, min_periods=1).mean()
    loss50 = (-delta.where(delta < 0, 0)).rolling(50, min_periods=1).mean()
    rsi50 = (100 - (100 / (1 + gain50 / loss50.replace(0, np.nan)))).fillna(50)
    df['BNK'] = np.clip((rsi50 - 50) * 2.5, 0, 100)
    df['HOT'] = np.clip((df['RSI'] - 40) * 2.0, 0, 100)
    df['RET'] = np.maximum(100 - df['HOT'], 0)
    ema12 = df['close'].ewm(span=12, adjust=False).mean()
    ema26 = df['close'].ewm(span=26, adjust=False).mean()
    df['MACD'] = ema12 - ema26
    df['SIG'] = df['MACD'].ewm(span=9, adjust=False).mean()
    df['HIST'] = df['MACD'] - df['SIG']
    df['V_MA'] = df['volume'].rolling(20, min_periods=1).mean()
    df['V_RAT'] = (df['volume'] / df['V_MA'].replace(0, np.nan)) * 100
    df['V_SPK'] = (df['volume'] > df['V_MA'] * spk_vol) & (df['close'] > df['open'])
    state, l_buy, entry_date = 0, np.nan, None
    trades, buy_pts, sell_pts, bot_pts, top_pts, spk_pts = [], [], [], [], [], []
    for i in range(1, len(df)):
        r, p = df.iloc[i], df.iloc[i-1]
        ab3 = r['close'] > max(r['L1'], r['L2'], r['L3'])
        ab_c = r['close'] > max(r['SA'], r['SB'])
        macd_up = r['MACD'] > r['SIG']
        m_up_x = (r['MACD'] > r['SIG']) and (p['MACD'] <= p['SIG'])
        m_dn_x = (r['MACD'] < r['SIG']) and (p['MACD'] >= p['SIG'])
        l1_up = (r['close'] > r['L1']) and (p['close'] <= p['L1'])
        l1_dn = (r['close'] < r['L1']) and (p['close'] >= p['L1'])
        raw_buy = (l1_up or (ab3 and m_up_x)) and (ab_c or r['BNK'] >= 20) and (r['volume'] >= r['V_MA'] * b_vol)
        raw_sell = l1_dn and (not macd_up) and ((not ab_c) or r['RSI'] < 45)
        s_buy = raw_buy and (state != 1)
        hit_sl = (state == 1) and (not np.isnan(l_buy)) and (r['close'] < l_buy * (1 - sl_p / 100.0))
        s_sell = (raw_sell or hit_sl) and (state == 1)
        if s_buy:
            state, l_buy, entry_date = 1, r['close'], r['time']
            buy_pts.append((r['time'], r['low'], r['close']))
        elif s_sell:
            state = -1
            pnl = ((r['close'] - l_buy) / l_buy) * 100.0
            trades.append({'entry_date': entry_date, 'exit_date': r['time'], 'entry_price': l_buy, 'exit_price': r['close'], 'pnl_pct': pnl, 'status': 'closed'})
            sell_pts.append((r['time'], r['high'], r['close']))
            l_buy = np.nan
        if ((r['RSI'] > 35 and p['RSI'] <= 35) or (r['RSI'] < 45 and m_up_x)) and not s_buy:
            bot_pts.append((r['time'], r['low']))
        if ((r['RSI'] < 72 and p['RSI'] >= 72) or (r['RSI'] > 68 and m_dn_x)) and not s_sell:
            top_pts.append((r['time'], r['high']))
        if r['V_SPK'] and not s_buy:
            spk_pts.append((r['time'], r['high']))
    if state == 1 and not np.isnan(l_buy):
        curr = df.iloc[-1]['close']
        trades.append({'entry_date': entry_date, 'exit_date': df.iloc[-1]['time'], 'entry_price': l_buy, 'exit_price': curr, 'pnl_pct': ((curr - l_buy) / l_buy) * 100.0, 'status': 'open'})
    last = df.iloc[-1]
    prev_l = df.iloc[-2] if len(df) > 1 else last
    hi20, lo20, lo5 = df['high'].tail(20).max(), df['low'].tail(20).min(), df['low'].tail(5).min()
    acc_cnt = 0
    for idx in range(max(0, len(df)-30), len(df)):
        sub = df.iloc[max(0, idx-9):idx+1]
        if len(sub) >= 5:
            rng = (sub['high'].max() - sub['low'].min()) / max(sub['low'].min(), 0.01) * 100.0
            acc_cnt = min(acc_cnt + 1, 30) if rng <= 11.0 else 0
    ab3_n = last['close'] > max(last['L1'], last['L2'], last['L3'])
    bl3_n = last['close'] < min(last['L1'], last['L2'], last['L3'])
    ab_c_n = last['close'] > max(last['SA'], last['SB'])
    m_up_n = last['MACD'] > last['SIG']
    st_prob = min(95, (20 if last['close'] > last['TK'] else 0) + (15 if last['close'] > last['KJ'] else 0) + (20 if m_up_n else 0) + (10 if last['HIST'] > prev_l['HIST'] else 0) + (15 if last['V_RAT'] >= 100 and last['close'] > last['open'] else 0) + (10 if 45 <= last['RSI'] <= 68 else 0))
    is_ov = (last['close'] < last['L1']) and (last['RSI'] <= 38)
    is_ac = (acc_cnt >= 6) or (((hi20 - lo20) / max(lo20, 0.01) * 100.0 <= 13.0) and (abs(last['close'] - last['L1']) / max(last['L1'], 0.01) * 100.0 <= 4.5))
    is_up = (last['close'] >= last['L1']) and (ab_c_n or m_up_n)
    pid = 3 if is_up else (2 if is_ac else (1 if is_ov else 0))
    phase_txt = "SÓNG TĂNG (Retest)" if pid == 3 else ("TÍCH LŨY NÉN" if pid == 2 else ("GIẢM SÂU (Hồi)" if pid == 1 else "DÒ ĐÁY (Chờ)"))
    buy_zone = f"{min(last['TK'], last['KJ']):.2f} - {last['TK']:.2f}" if pid == 3 else (f"Gom {last['L1']*0.995:.2f} | >{hi20:.2f}" if pid == 2 else (f"Hồi {lo5*0.995:.2f} - {last['close']:.2f}" if pid == 1 else f"Vượt {last['KJ']:.2f}"))
    sl_tp_txt = f"SL {last['L1']*0.995:.2f} | TP {last['close']*(1+tp_p/100):.2f}" if pid == 3 else (f"SL {lo20*0.98:.2f} | TP {hi20*1.10:.2f}" if pid == 2 else f"Cản {last['KJ']:.2f} | {last['L1']:.2f}")
    dash = {
        "Pha thị trường": phase_txt, "Vùng giá mua": buy_zone, "SL / Mục tiêu": sl_tp_txt,
        "Xác suất T+": f"{st_prob}%", "Đếm tích lũy": f"Nén {acc_cnt}/20 phiên",
        "Vol phiên (20p)": f"{'BÙNG NỔ' if last['V_RAT'] >= spk_vol*100 else 'Thường'} ({last['V_RAT']:.0f}%)",
        "MCDX Lập|Cơ|Cá": f"{last['BNK']:.0f}% | {last['HOT']:.0f}% | {last['RET']:.0f}%",
        "RSI (14)": f"{last['RSI']:.1f}", "MACD": f"{'Tăng ▲' if m_up_n else 'Giảm ▼'} ({last['MACD']:.2f})",
        "Vị thế 3 đường": "Trên 3 đường" if ab3_n else ("Dưới 3 đường" if bl3_n else "Trong 3 đường"),
        "Mây & MA200": f"{'Trên Mây' if ab_c_n else 'Dưới Mây'} | {'>MA200' if last['close'] > last['MA200'] else '<MA200'}",
        "is_new_buy": (len(buy_pts) > 0 and buy_pts[-1][0] == last['time']),
        "is_new_sell": (len(sell_pts) > 0 and sell_pts[-1][0] == last['time']),
        "st_prob_num": st_prob
    }
    return df, trades, buy_pts, sell_pts, bot_pts, top_pts, spk_pts, dash
