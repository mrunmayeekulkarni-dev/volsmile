# NIFTY volatility smile

**Question:** how does implied volatility change across NIFTY strikes, on calm and volatile days?

**Method:** NSE F&O bhavcopy closing prices; forward from put-call parity; out-of-the-money
options only; Black-Scholes inverted by bisection.

**Run:** `streamlit run app.py`. Without a file it shows synthetic demo data.

**Result:** (compare your two days here)

**Limitations:** closing prices may not be simultaneous, far strikes trade thinly, the rate is assumed.

Built with AI help.
