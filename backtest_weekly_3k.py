"""
週K 3K法突破 回測（依《天機圖老師規則手冊》）

規則
- 進場：本週最高價 > 前 2 週最高價的最高者 → 以突破價買進（跳空開高則用開盤價）
- 出場：本週最低價 < 前 2 週最低價的最低者 → 以跌破價賣出（跳空開低則用開盤價）
- 進場當週不檢查出場，從下一週開始

比較的版本（同一套進出場，只差進場條件）
  A 基本版          ：只看週 3K 突破
  B +週漲幅≥5%      ：突破當週收盤漲幅 ≥ 5%（追價力）
  C +週KD<50        ：突破前一週的週 K 值 < 50（手冊：週線突破且 KD 在 50 以下漲幅空間大）
  D +站上年線季線    ：突破當週收盤 > 日線 MA60 與 MA240（手冊：股價永遠買在年線和季線之上）
  E C + D 合併

用法（在專案資料夾執行，python 請換成你這台電腦的完整路徑）
  python backtest_weekly_3k.py                 # 用 FinLab 資料回測
  python backtest_weekly_3k.py --start 2015-01-01
  python backtest_weekly_3k.py --demo          # 不連 FinLab，用隨機資料測試程式能不能跑

FinLab token：先設定環境變數 FINLAB_API_TOKEN，或直接把 token 填進下面的 FINLAB_TOKEN。
輸出：螢幕上印出各版本的統計，並存成 backtest_3k_summary.csv、backtest_3k_by_year.csv、backtest_3k_trades.csv
"""

import argparse
import os

import numpy as np
import pandas as pd

FINLAB_TOKEN = os.environ.get("FINLAB_API_TOKEN", "")

FEE_RATE = 0.001425        # 手續費（單邊）
FEE_DISCOUNT = 0.6         # 手續費折扣，例如六折填 0.6
TAX_RATE = 0.003           # 證交稅（賣出）
MIN_PRICE = 20             # 進場價低於 20 元不做（和選股平台一致）
MIN_VOLUME_LOTS = 300      # 突破當週日均量至少幾張


# ---------------------------------------------------------------- 資料

def load_finlab(start):
    from finlab import data
    import finlab
    if FINLAB_TOKEN:
        finlab.login(FINLAB_TOKEN)
    o = data.get("price:開盤價")
    h = data.get("price:最高價")
    l = data.get("price:最低價")
    c = data.get("price:收盤價")
    v = data.get("price:成交股數")
    keep = [s for s in c.columns if len(str(s)) == 4 and str(s).isdigit() and not str(s).startswith("0")]
    frames = [x.loc[start:, keep] for x in (o, h, l, c, v)]
    return frames


def load_demo(start, n_stocks=60, seed=1):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range(start, "2026-12-25")
    cols = [str(1000 + i) for i in range(n_stocks)]
    ret = rng.normal(0.0004, 0.025, (len(idx), n_stocks))
    c = pd.DataFrame(50 * np.exp(np.cumsum(ret, axis=0)), idx, cols)
    o = c.shift(1).fillna(c) * (1 + rng.normal(0, 0.005, c.shape))
    h = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 0.01, c.shape)))
    l = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 0.01, c.shape)))
    v = pd.DataFrame(rng.integers(200_000, 5_000_000, c.shape), idx, cols)
    return o, h, l, c, v


# ---------------------------------------------------------------- 週K

def to_weekly(o, h, l, c, v):
    rule = "W-FRI"
    wo = o.resample(rule).first()
    wh = h.resample(rule).max()
    wl = l.resample(rule).min()
    wc = c.resample(rule).last()
    days = c.resample(rule).count()
    wv = v.resample(rule).sum() / days.replace(0, np.nan) / 1000   # 週內日均量（張）
    ma60 = c.rolling(60, min_periods=60).mean().resample(rule).last()
    ma240 = c.rolling(240, min_periods=240).mean().resample(rule).last()
    return wo, wh, wl, wc, wv, ma60, ma240


def weekly_kd(wh, wl, wc, n=9):
    """週K值，算法與平台的日KD策略相同"""
    low_n = wl.rolling(n, min_periods=1).min()
    high_n = wh.rolling(n, min_periods=1).max()
    rsv = ((wc - low_n) / (high_n - low_n).replace(0, np.nan) * 100).clip(0, 100).fillna(50)
    return rsv.ewm(alpha=1/3, adjust=False).mean()


# ---------------------------------------------------------------- 回測

def run(wo, wh, wl, wc, wv, ma60, ma240, kd, variant):
    prev_hi = wh.shift(1).combine(wh.shift(2), np.fmax)
    prev_lo = wl.shift(1).combine(wl.shift(2), np.fmin)
    week_chg = wc / wc.shift(1) - 1

    entry_ok = (wh > prev_hi) & (wv >= MIN_VOLUME_LOTS)
    if variant in ("B",):
        entry_ok &= week_chg >= 0.05
    if variant in ("C", "E"):
        entry_ok &= kd.shift(1) < 50
    if variant in ("D", "E"):
        entry_ok &= (wc > ma60) & (wc > ma240)

    trades = []
    dates = wc.index
    for s in wc.columns:
        O, H, L = wo[s].values, wh[s].values, wl[s].values
        PH, PL, OK = prev_hi[s].values, prev_lo[s].values, entry_ok[s].values
        pos = False
        for i in range(2, len(dates)):
            if np.isnan(O[i]) or np.isnan(H[i]):
                continue
            if not pos:
                if OK[i]:
                    price = max(O[i], PH[i])
                    if price >= MIN_PRICE:
                        pos, ep, ei = True, price, i
            else:
                if L[i] < PL[i]:
                    xp = min(O[i], PL[i])
                    trades.append((s, dates[ei], ep, dates[i], xp, i - ei))
                    pos = False
    t = pd.DataFrame(trades, columns=["股票", "進場週", "進場價", "出場週", "出場價", "持有週數"])
    cost = FEE_RATE * FEE_DISCOUNT * 2 + TAX_RATE
    t["報酬率"] = t["出場價"] / t["進場價"] - 1 - cost
    t["版本"] = variant
    return t


def summarize(t):
    r = t["報酬率"]
    win, loss = r[r > 0], r[r <= 0]
    return pd.Series({
        "交易次數": len(r),
        "勝率": (r > 0).mean(),
        "平均報酬": r.mean(),
        "中位數報酬": r.median(),
        "平均賺": win.mean(),
        "平均賠": loss.mean(),
        "賺賠比": win.mean() / -loss.mean() if len(loss) else np.nan,
        "期望值(每筆)": r.mean(),
        "賺20%以上比例": (r >= 0.20).mean(),
        "賺100%以上比例": (r >= 1.0).mean(),
        "平均持有週數": t["持有週數"].mean(),
    })


NAMES = {"A": "A 基本版", "B": "B +週漲幅≥5%", "C": "C +週KD<50", "D": "D +站上年線季線", "E": "E KD<50+年季線"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2012-01-01")
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()

    o, h, l, c, v = (load_demo if args.demo else load_finlab)(args.start)
    wo, wh, wl, wc, wv, ma60, ma240 = to_weekly(o, h, l, c, v)
    kd = weekly_kd(wh, wl, wc)

    all_t = pd.concat([run(wo, wh, wl, wc, wv, ma60, ma240, kd, k) for k in NAMES])
    summ = all_t.groupby("版本").apply(summarize).rename(index=NAMES)
    all_t["年"] = all_t["進場週"].dt.year
    by_year = all_t.pivot_table(index="年", columns="版本", values="報酬率", aggfunc="mean").rename(columns=NAMES)

    pd.set_option("display.width", 200)
    pd.set_option("display.float_format", lambda x: f"{x:,.4f}")
    print("\n=== 各版本統計（報酬率已扣手續費與證交稅）===")
    print(summ.T)
    print("\n=== 各年度平均每筆報酬 ===")
    print(by_year)

    summ.to_csv("backtest_3k_summary.csv", encoding="utf-8-sig")
    by_year.to_csv("backtest_3k_by_year.csv", encoding="utf-8-sig")
    all_t.to_csv("backtest_3k_trades.csv", index=False, encoding="utf-8-sig")
    print("\n已存檔：backtest_3k_summary.csv、backtest_3k_by_year.csv、backtest_3k_trades.csv")


if __name__ == "__main__":
    main()
