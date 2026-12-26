"""Black-Scholes pricing, implied volatility and NSE bhavcopy parsing."""
import io
import math
import zipfile

import pandas as pd


def norm_cdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def option_price(S, K, T, r, sigma, kind="CE"):
    """European option. T in years, r and sigma as decimals."""
    d1 = (math.log(S / K) + (r + sigma ** 2 / 2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    call = S * norm_cdf(d1) - K * math.exp(-r * T) * norm_cdf(d2)
    return call if kind == "CE" else call - S + K * math.exp(-r * T)


def implied_vol(price, S, K, T, r, kind="CE"):
    """Bisection. Returns None if no volatility between 0.1% and 500% fits."""
    lo, hi = 0.001, 5.0
    if not option_price(S, K, T, r, lo, kind) <= price <= option_price(S, K, T, r, hi, kind):
        return None
    for _ in range(60):
        mid = (lo + hi) / 2
        if option_price(S, K, T, r, mid, kind) < price:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def read_bhavcopy(raw, name):
    """Return traded NIFTY index options from an NSE F&O UDiFF file (zip or csv)."""
    if name.lower().endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            raw = z.read(next(n for n in z.namelist() if n.lower().endswith(".csv")))
    df = pd.read_csv(io.BytesIO(raw))
    need = {"TradDt", "TckrSymb", "XpryDt", "StrkPric", "OptnTp", "ClsPric", "TtlTradgVol"}
    if not need <= set(df.columns):
        raise ValueError("Not an F&O UDiFF bhavcopy. Missing: " + ", ".join(sorted(need - set(df.columns))))
    df = df[(df["TckrSymb"] == "NIFTY") & df["OptnTp"].isin(["CE", "PE"])
            & (df["TtlTradgVol"] > 0) & (df["ClsPric"] > 0)].copy()
    df["TradDt"] = pd.to_datetime(df["TradDt"])
    df["XpryDt"] = pd.to_datetime(df["XpryDt"])
    return df[df["XpryDt"] > df["TradDt"]]


def forward_price(chain, T, r):
    """Put-call parity at the strike where call and put prices are closest."""
    p = chain.pivot_table(index="StrkPric", columns="OptnTp", values="ClsPric").dropna()
    if p.empty:
        raise ValueError("No strike has both a traded call and put")
    K = (p["CE"] - p["PE"]).abs().idxmin()
    return K + math.exp(r * T) * (p.at[K, "CE"] - p.at[K, "PE"])


def smile(chain, r):
    """Implied volatility from out-of-the-money options of one expiry."""
    T = (chain["XpryDt"].iloc[0] - chain["TradDt"].iloc[0]).days / 365
    F = forward_price(chain, T, r)
    S = F * math.exp(-r * T)
    rows = []
    for x in chain.itertuples():
        if (x.OptnTp == "PE") != (x.StrkPric < F) or not 0.85 <= x.StrkPric / F <= 1.15:
            continue
        iv = implied_vol(x.ClsPric, S, x.StrkPric, T, r, x.OptnTp)
        if iv is not None:
            rows.append((x.StrkPric / F, x.StrkPric, iv * 100))
    return pd.DataFrame(rows, columns=["moneyness", "strike", "iv"]).sort_values("strike"), F


def demo_chain():
    """Made-up prices with a built-in smile, so the app works without a file."""
    day, expiry, F, r = pd.Timestamp("2026-01-01"), pd.Timestamp("2026-01-29"), 25000, 0.065
    T = 28 / 365
    rows = []
    for K in range(22500, 27600, 100):
        m = math.log(K / F)
        sigma = 0.13 - 0.35 * m + 2.5 * m * m
        for kind in ("CE", "PE"):
            rows.append((day, expiry, K, kind, option_price(F * math.exp(-r * T), K, T, r, sigma, kind)))
    return pd.DataFrame(rows, columns=["TradDt", "XpryDt", "StrkPric", "OptnTp", "ClsPric"])
