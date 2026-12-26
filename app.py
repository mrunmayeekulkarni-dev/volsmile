import matplotlib.pyplot as plt
import streamlit as st

from vol import demo_chain, read_bhavcopy, smile

st.set_page_config(page_title="NIFTY volatility smile")
st.title("NIFTY volatility smile")
st.write("Upload one or two NSE F&O bhavcopy files (.zip or .csv). Upload two to compare days.")

files = st.file_uploader("Bhavcopy files", type=["zip", "csv"], accept_multiple_files=True)
r = st.number_input("Risk-free rate (% a year, an assumption)", 0.0, 20.0, 6.5) / 100

chains = []
try:
    for f in files[:2]:
        chains.append(read_bhavcopy(f.getvalue(), f.name))
except Exception as e:
    st.error(f"Could not read the file: {e}")
    st.stop()
if not files:
    st.warning("Showing SYNTHETIC demo data (made-up prices, not the market).")
    chains = [demo_chain()]

fig, ax = plt.subplots()
for i, df in enumerate(chains):
    if df.empty:
        st.error("No traded NIFTY options found in this file.")
        continue
    day = df["TradDt"].iloc[0].date()
    expiries = sorted(df["XpryDt"].dt.date.unique())
    weekish = next((n for n, e in enumerate(expiries) if (e - day).days >= 7), 0)
    expiry = st.selectbox(f"Expiry for {day}", expiries, index=weekish, key=f"expiry{i}")
    try:
        table, F = smile(df[df["XpryDt"].dt.date == expiry], r)
    except ValueError as e:
        st.error(str(e))
        continue
    if table.empty:
        st.error("Could not solve any implied volatility for this expiry.")
        continue
    atm = table.iloc[(table["moneyness"] - 1).abs().argmin()]["iv"]
    label = "demo" if not files else str(day)
    st.write(f"**{label}**: forward {F:,.0f}, at-the-money IV {atm:.1f}%, {(expiry - day).days} days to expiry")
    ax.plot(table["moneyness"], table["iv"], marker=".", label=f"{label} ({(expiry - day).days}d)")

if ax.lines:
    ax.set_xlabel("Strike / forward")
    ax.set_ylabel("Implied volatility (%)")
    ax.legend()
    st.pyplot(fig)
st.caption("Uses daily closing prices, which may not be from the same moment. Educational only, not investment advice.")
