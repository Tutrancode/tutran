import pandas as pd
import numpy as np
import urllib.request
import json
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor

MARKET_SECTORS = {
    "Ngân hàng": ["VCB", "BID", "CTG", "TCB", "MBB", "ACB", "VPB", "HDB", "STB", "VIB", "LPB", "SSB", "EIB", "OCB", "MSB", "TPB", "SHB", "NAB"],
    "Chứng khoán": ["SSI", "VND", "VCI", "HCM", "SHS", "MBS", "FTS", "BSI", "CTS", "AGR", "VIX", "ORS", "BVS", "TVS"],
    "Bất động sản": ["VHM", "VIC", "VRE", "NVL", "PDR", "DIG", "DXG", "CEO", "KDH", "NLG", "HDC", "HDG", "TCH", "SCR", "AGG", "NTL"],
    "BĐS Khu công nghiệp": ["KBC", "IDC", "SZC", "VGC", "BCM", "GVR", "PHR", "DPR", "LHG", "SIP", "NTC"],
    "Thép & Vật liệu": ["HPG", "HSG", "NKG", "VGS", "TVN", "HT1", "BCC", "KSB", "PLC"],
    "Dầu khí & Năng lượng": ["GAS", "PVS", "PVD", "BSR", "PLX", "PVT", "PVC", "POW", "GEG", "PC1", "NT2", "REE"],
    "Bán lẻ & Tiêu dùng": ["MWG", "FRT", "DGW", "PNJ", "MSN", "VNM", "SAB", "DBC", "BAF", "HAG", "PAN", "TAR"],
    "Công nghệ & Viễn thông": ["FPT", "CMG", "ELC", "ITD", "CTR", "VGI", "FOX"],
    "Cảng biển & Vận tải": ["GMD", "HAH", "VOS", "VSC", "PVT", "DVP", "PHP"],
    "Hóa chất & Phân bón": ["DGC", "DCM", "DPM", "CSV", "LAS", "BFC"]
}

ALL_MARKET_TICKERS = sorted(list(set([sym for syms in MARKET_SECTORS.values() for sym in syms])))

def fetch_vn_stock(ticker, resolution):
    to_ts = int(datetime.now().timestamp())
    from_ts = int((datetime.now() - timedelta(days=480)).timestamp())
    domain = "dchart-api" + "." + "vndirect.com.vn"
    url = f"https://{domain}/dchart/history?resolution={resolution}&symbol={ticker}&from={from_ts}&to={to_ts}"
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=10) as resp:
        data = json.loads(resp.read().decode())
    if data.get('s') != 'ok' or not data.get('t'):
        return None
    df = pd.DataFrame({'time': pd.to_datetime(data['t'], unit='s'), 'open': data['o'], 'high': data['h'], 'low': data['l'], 'close': data['c'], 'volume': data['v']})
    return df.sort_values('time').reset_index(drop=True)

def donchian_mid(df, length):
    return (df['low'].rolling(length, min_periods=1).min() + df['high'].rolling(length, min_periods=1).max()) / 2.0

def run_ichismart(df, sl_p=6.0, tp_p=12.0, b_vol=1.1, spk_vol=1.5):
    df = df.copy()
    df['L1'], df['L2'], df['L3'] = donchian_mid(df, 65), donchian_mid(df, 129), donchian_mid(df, 234)
    df['MA200'] = df['close'].rolling(200, min_periods=1).mean()
    df['TK'], df['KJ'] = donchian_mid(df, 9), donchian_mid(df, 26)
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
    df['MACD'] = df['close'].ewm(span=12, adjust=False).mean() - df['close'].ewm(span=26, adjust=False).mean()
    df['SIG'] = df['MACD'].ewm(span=9, adjust=False).mean()
    df['HIST'] = df['MACD'] - df['SIG']
    df['V_MA'] = df['volume'].rolling(20, min_periods=1).mean()
    df['V_RAT'] = (df['volume'] / df['V_MA'].replace(0, np.nan)) * 100
    state, l_buy, entry_date, entry_idx = 0, np.nan, None, 0
    trades, buy_pts, sell_pts, zones = [], [], [], []
    for i in range(1, len(df)):
        r, p = df.iloc[i], df.iloc[i-1]
        ab3 = r['close'] > max(r['L1'], r['L2'], r['L3'])
        ab_c = r['close'] > max(r['SA'], r['SB'])
        macd_up = r['MACD'] > r['SIG']
        m_up_x = (r['MACD'] > r['SIG']) and (p['MACD'] <= p['SIG'])
        l1_up = (r['close'] > r['L1']) and (p['close'] <= p['L1'])
        l1_dn = (r['close'] < r['L1']) and (p['close'] >= p['L1'])
        raw_buy = (l1_up or (ab3 and m_up_x)) and (ab_c or r['BNK'] >= 20) and (r['volume'] >= r['V_MA'] * b_vol)
        raw_sell = l1_dn and (not macd_up) and ((not ab_c) or r['RSI'] < 45)
        s_buy = raw_buy and (state != 1)
        hit_sl = (state == 1) and (not np.isnan(l_buy)) and (r['close'] < l_buy * (1 - sl_p / 100.0))
        s_sell = (raw_sell or hit_sl) and (state == 1)
        if s_buy:
            if zones:
                zones[-1]['end'] = r['time']
            state, l_buy, entry_date, entry_idx = 1, r['close'], r['time'], i
            buy_pts.append((r['time'], r['low'], r['close'], i))
            zones.append({'start': r['time'], 'end': df.iloc[-1]['time'], 'type': 'buy'})
        elif s_sell:
            if zones:
                zones[-1]['end'] = r['time']
            state = -1
            trades.append({'entry_date': entry_date, 'exit_date': r['time'], 'entry_price': l_buy, 'exit_price': r['close'], 'pnl_pct': ((r['close'] - l_buy) / l_buy) * 100.0, 'status': 'closed'})
            sell_pts.append((r['time'], r['high'], r['close'], i))
            zones.append({'start': r['time'], 'end': df.iloc[-1]['time'], 'type': 'sell'})
            l_buy = np.nan
    if state == 1 and not np.isnan(l_buy):
        curr = df.iloc[-1]['close']
        trades.append({'entry_date': entry_date, 'exit_date': df.iloc[-1]['time'], 'entry_price': l_buy, 'exit_price': curr, 'pnl_pct': ((curr - l_buy) / l_buy) * 100.0, 'status': 'open'})
    last = df.iloc[-1]
    prev_l = df.iloc[-2] if len(df) > 1 else last
    chg_pct = ((last['close'] - prev_l['close']) / prev_l['close'] * 100.0) if prev_l['close'] > 0 else 0.0
    gtgd_ty = (last['close'] * last['volume']) / 1e6
    hi_52w = df['high'].tail(250).max()
    pct_52w = ((last['close'] - hi_52w) / hi_52w * 100.0) if hi_52w > 0 else 0.0
    pct_ma200 = ((last['close'] - last['MA200']) / last['MA200'] * 100.0) if last['MA200'] > 0 else 0.0
    closed_t = [t for t in trades if t['status'] == 'closed']
    win_rate = round(len([t for t in closed_t if t['pnl_pct'] > 0]) / len(closed_t) * 100) if closed_t else 0
    bars_since_buy = (len(df) - 1 - buy_pts[-1][3]) if buy_pts else 999
    sig_price = buy_pts[-1][2] if buy_pts else last['close']
    sig_pnl = ((last['close'] - sig_price) / sig_price * 100.0) if (state == 1 and sig_price > 0) else 0.0
    hi20, lo20, lo5 = df['high'].tail(20).max(), df['low'].tail(20).min(), df['low'].tail(5).min()
    ab_c_n, m_up_n = last['close'] > max(last['SA'], last['SB']), last['MACD'] > last['SIG']
    st_prob = min(95, (20 if last['close'] > last['TK'] else 0) + (15 if last['close'] > last['KJ'] else 0) + (20 if m_up_n else 0) + (10 if last['HIST'] > prev_l['HIST'] else 0) + (15 if last['V_RAT'] >= 100 and last['close'] > last['open'] else 0) + (10 if 45 <= last['RSI'] <= 68 else 0))
    is_up = (last['close'] >= last['L1']) and (ab_c_n or m_up_n)
    phase_txt = "SÓNG TĂNG" if is_up else ("TÍCH LŨY" if last['close'] >= last['L1']*0.96 else "DÒ ĐÁY")
    dash = {
        "Pha thị trường": phase_txt, "Xác suất T+": f"{st_prob}%",
        "Vùng mua": f"{min(last['TK'], last['KJ']):.2f} - {last['TK']:.2f}",
        "SL / Mục tiêu": f"SL {last['L1']*0.995:.2f} | TP {last['close']*(1+tp_p/100):.2f}",
        "MCDX Lập|Cơ|Cá": f"{last['BNK']:.0f}% | {last['HOT']:.0f}% | {last['RET']:.0f}%",
        "RSI (14) / MACD": f"{last['RSI']:.1f} | {'Tăng ▲' if m_up_n else 'Giảm ▼'}",
        "Mây & MA200": f"{'Trên Mây' if ab_c_n else 'Dưới Mây'} | {pct_ma200:+.1f}% MA200",
        "chg_pct": chg_pct, "gtgd_ty": gtgd_ty, "pct_52w": pct_52w, "pct_ma200": pct_ma200,
        "win_rate": win_rate, "bars_since_buy": bars_since_buy, "sig_price": sig_price,
        "sig_pnl": sig_pnl, "is_open": (state == 1), "st_prob_num": st_prob, "bnk_num": last['BNK']
    }
    return df, trades, buy_pts, sell_pts, zones, dash

def scan_symbols_parallel(tickers, res, sl_p, tp_p, b_vol, spk_vol):
    sec_map = {sym: sec for sec, syms in MARKET_SECTORS.items() for sym in syms}
    def worker(sym):
        try:
            sdf = fetch_vn_stock(sym, res)
            if sdf is not None and len(sdf) > 30:
                _, _, _, _, _, d = run_ichismart(sdf, sl_p, tp_p, b_vol, spk_vol)
                st_lbl = "🟢 MUA MỚI" if (d['is_open'] and d['bars_since_buy'] == 0) else ("🟢 MUA" if d['is_open'] else "🔴 BÁN")
                return {
                    "Mã": sym, "Ngành": sec_map.get(sym, "Khác"), "Giá": round(sdf.iloc[-1]['close'], 2),
                    "% Tăng": round(d['chg_pct'], 2), "Trạng thái": st_lbl,
                    "Cách (phiên)": d['bars_since_buy'] if d['is_open'] else 999,
                    "Giá tín hiệu": round(d['sig_price'], 2), "Lãi/Lỗ %": round(d['sig_pnl'], 2),
                    "GTGD (tỷ)": round(d['gtgd_ty'], 1), "% Đỉnh 52T": round(d['pct_52w'], 1),
                    "% MA200": round(d['pct_ma200'], 1), "Tỉ lệ thắng": f"{d['win_rate']}%",
                    "XS T+": d['st_prob_num'], "is_open": d['is_open']
                }
        except Exception:
            return None
    with ThreadPoolExecutor(max_workers=12) as ex:
        results = [r for r in ex.map(worker, tickers) if r is not None]
    return pd.DataFrame(results)
