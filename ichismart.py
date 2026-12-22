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
    from_ts = int((datetime.now() - timedelta(days=520)).timestamp())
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

def run_ichismart(df, mode="Trend", sl_p=6.0, tp_p=12.0, b_vol=1.1):
    df = df.copy()
    df['L1'], df['L2'], df['L3'] = donchian_mid(df, 65), donchian_mid(df, 129), donchian_mid(df, 234)
    df['MA100'] = df['close'].rolling(100, min_periods=1).mean()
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
    df['MACD'] = df['close'].ewm(span=12, adjust=False).mean() - df['close'].ewm(span=26, adjust=False).mean()
    df['SIG'] = df['MACD'].ewm(span=9, adjust=False).mean()
    df['V_MA'] = df['volume'].rolling(20, min_periods=1).mean()
    df['GTGD'] = (df['close'] * df['volume']) / 1e6
    df['GTGD_TB20'] = df['GTGD'].rolling(20, min_periods=1).mean()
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
        if mode == "Trend":
            raw_buy = (l1_up or (ab3 and m_up_x)) and (ab_c or r['BNK'] >= 20) and (r['volume'] >= r['V_MA'] * b_vol)
            raw_sell = l1_dn and (not macd_up) and ((not ab_c) or r['RSI'] < 45)
        else:
            raw_buy = ((r['RSI'] > 38 and p['RSI'] <= 38) or (r['close'] > r['KJ'] and m_up_x)) and (r['volume'] >= r['V_MA'] * 0.9)
            raw_sell = (r['RSI'] > 74) or (r['close'] < r['KJ'] and p['close'] >= p['KJ'])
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
    last, prev_l = df.iloc[-1], df.iloc[-2] if len(df) > 1 else df.iloc[-1]
    chg_pct = ((last['close'] - prev_l['close']) / prev_l['close'] * 100.0) if prev_l['close'] > 0 else 0.0
    hi_52w = df['high'].tail(250).max()
    pct_52w = ((last['close'] - hi_52w) / hi_52w * 100.0) if hi_52w > 0 else 0.0
    pct_ma100 = ((last['close'] - last['MA100']) / last['MA100'] * 100.0) if last['MA100'] > 0 else 0.0
    pct_ma200 = ((last['close'] - last['MA200']) / last['MA200'] * 100.0) if last['MA200'] > 0 else 0.0
    closed_t = [t for t in trades if t['status'] == 'closed']
    win_rate = round(len([t for t in closed_t if t['pnl_pct'] > 0]) / len(closed_t) * 100) if closed_t else 0
    bars_since_buy = (len(df) - 1 - buy_pts[-1][3]) if buy_pts else 999
    sig_price = buy_pts[-1][2] if buy_pts else last['close']
    sig_pnl = ((last['close'] - sig_price) / sig_price * 100.0) if (state == 1 and sig_price > 0) else 0.0
    info = {
        "chg_pct": chg_pct, "gtgd_ty": last['GTGD'], "gtgd_tb20": last['GTGD_TB20'],
        "hi_52w": hi_52w, "pct_52w": pct_52w, "pct_ma100": pct_ma100, "pct_ma200": pct_ma200,
        "win_rate": win_rate, "bars_since_buy": bars_since_buy, "sig_price": sig_price,
        "sig_date": buy_pts[-1][0].strftime('%d/%m/%Y') if buy_pts else "",
        "sig_pnl": sig_pnl, "is_open": (state == 1)
    }
    return df, trades, buy_pts, sell_pts, zones, info

def scan_symbols_parallel(tickers, res, mode, sl_p, tp_p, b_vol):
    sec_map = {sym: sec for sec, syms in MARKET_SECTORS.items() for sym in syms}
    def worker(sym):
        try:
            sdf = fetch_vn_stock(sym, res)
            if sdf is not None and len(sdf) > 30:
                _, _, _, _, _, d = run_ichismart(sdf, mode, sl_p, tp_p, b_vol)
                st_lbl = "MUA MỚI" if (d['is_open'] and d['bars_since_buy'] == 0) else ("MUA" if d['is_open'] else "BÁN")
                return {
                    "Mã": sym, "Ngành": sec_map.get(sym, "Khác"), "Giá": round(sdf.iloc[-1]['close'], 2),
                    "% Tăng": f"{d['chg_pct']:+.2f}%", "Trạng thái": st_lbl,
                    "Cách (phiên)": d['bars_since_buy'] if d['is_open'] else 999,
                    "Giá tín hiệu": round(d['sig_price'], 2), "Lãi/Lỗ %": f"{d['sig_pnl']:+.2f}%",
                    "GTGD (tỷ)": round(d['gtgd_ty'], 2), "GTGD TB20 (tỷ)": round(d['gtgd_tb20'], 2),
                    "Đỉnh 52T": round(d['hi_52w'], 2), "% so đỉnh 52T": f"{d['pct_52w']:+.2f}%",
                    "% MA100": f"{d['pct_ma100']:+.2f}%", "% MA200": f"{d['pct_ma200']:+.2f}%",
                    "Tỉ lệ thắng": f"{d['win_rate']}%", "is_open": d['is_open'], "gtgd_num": d['gtgd_ty']
                }
        except Exception:
            return None
    with ThreadPoolExecutor(max_workers=12) as ex:
        results = [r for r in ex.map(worker, tickers) if r is not None]
    return pd.DataFrame(results)
