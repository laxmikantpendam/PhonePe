import json
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="PhonePe Pulse Dashboard", page_icon="💜", layout="wide")
PUR, MID, ORG = "#5F259F", "#8E5CC9", "#FF6B00"
SCALE = ["#E8D9FF", MID, "#3F1A6B"]
# dataset state name -> shape name(s) in india_states.geojson
GEO = {"Andaman & Nicobar Islands": ["Andaman & Nicobar Island"], "Arunachal Pradesh": ["Arunanchal Pradesh"],
       "Dadra and Nagar Haveli and Daman and Diu": ["Dadara & Nagar Havelli", "Daman & Diu"],
       "Delhi": ["NCT of Delhi"], "Ladakh": ["Jammu & Kashmir"]}
METRICS = ["Total Amount", "Total Transactions", "Registered Users", "Avg Transaction Value"]

BASE = Path(__file__).parent
NEEDED = ["aggregated_transaction.csv", "aggregated_user.csv", "map_transaction.csv", "map_user.csv", "india_states.geojson"]


def find(name):
    for p in (BASE / "data" / name, BASE / name):  # works with a data/ folder or files at the repo root
        if p.exists(): return p
    return None


_missing = [n for n in NEEDED if find(n) is None]
if _missing:
    st.error("These files are missing in the GitHub repository: " + ", ".join(_missing) +
             ". Upload them to the repository (inside a folder named data, or at the top level) and reload.")
    st.stop()


@st.cache_data
def load():
    fix_s = lambda s: s.str.replace("-", " ").str.title().str.replace("Dadra & Nagar Haveli & Daman & Diu", "Dadra and Nagar Haveli and Daman and Diu", regex=False)
    fix_d = lambda s: s.str.replace(" district", "", regex=False).str.strip().str.title()
    at, au = pd.read_csv(find("aggregated_transaction.csv")), pd.read_csv(find("aggregated_user.csv"))
    mt, mu = pd.read_csv(find("map_transaction.csv")), pd.read_csv(find("map_user.csv"))
    for d in (at, au, mt, mu):
        d["State"] = fix_s(d["states"])
        d["t"] = d.year * 10 + d.quarter
    for d in (mt, mu):
        d["Label"] = fix_d(d["district"]) + " (" + d["State"] + ")"
    return at, au, mt, mu


@st.cache_data
def load_geo():
    return json.load(open(find("india_states.geojson"), encoding="utf-8"))


at, au, mt, mu = load()
GJ = load_geo()


def sel(df, y, q, s=None, tt=None):
    if y != "All": df = df[df.year == y]
    if q != "All": df = df[df.quarter == q]
    if s and s != "All": df = df[df.State == s]
    if tt and tt != "All": df = df[df.trans_type == tt]
    return df


def latest(df, col, by):
    """Cumulative snapshot columns: use only the latest quarter in the filter."""
    return df[df.t == df.t.max()].groupby(by)[col].sum() if len(df) else pd.Series(dtype=float)


def metric_by(by, A, U, m):
    if m == "Registered Users": return latest(U, "registered_user_counts", by)
    g = A.groupby(by)[["amount", "trans_counts"]].sum()
    return {"Total Amount": g.amount, "Total Transactions": g.trans_counts, "Avg Transaction Value": g.amount / g.trans_counts}[m]


def fmt(v, rupee=False):
    if pd.isna(v): return "-"
    for div, suf in ((1e12, "T"), (1e9, "bn"), (1e6, "M"), (1e3, "K")):
        if abs(v) >= div: return f"{'₹' if rupee else ''}{v / div:,.2f}{suf}"
    return f"{'₹' if rupee else ''}{v:,.2f}"


def bars(series, title, highlight=None):
    s = series.sort_values(ascending=False).head(topn)
    df = pd.DataFrame({"name": s.index, "v": s.values})
    df["c"] = ["Selected" if n == highlight else "Other" for n in df.name]
    df["txt"] = [fmt(v) for v in df.v]
    f = px.bar(df, x="v", y="name", orientation="h", text="txt", color="c", color_discrete_map={"Selected": ORG, "Other": PUR}, title=title)
    f.update_layout(showlegend=False, yaxis=dict(autorange="reversed", title=""), xaxis=dict(visible=False), height=420, margin=dict(l=0, r=10, t=40, b=0))
    return f


def show(fig): st.plotly_chart(fig, width="stretch")


# ---------------- 10 dropdowns ----------------
with st.sidebar:
    st.header("Filters")
    y = st.selectbox("Year", ["All"] + sorted(at.year.unique().tolist()))
    q = st.selectbox("Quarter", ["All", 1, 2, 3, 4])
    s = st.selectbox("State", ["All"] + sorted(at.State.unique()))
    pool = mt if s == "All" else mt[mt.State == s]
    d = st.selectbox("District", ["All"] + sorted(set(pool.Label)))
    tt = st.selectbox("Transaction Type", ["All"] + sorted(at.trans_type.unique()))
    br = st.selectbox("Device Brand", ["All"] + sorted(au.brand.unique()))
    metric = st.selectbox("Metric", METRICS)
    topn = st.selectbox("Top N", [5, 10, 15, 20], index=1)
    gtype = st.selectbox("Growth Type", ["YoY %", "QoQ %"])
    dview = st.selectbox("District View", ["Amount", "Transactions", "Users"])

st.title("PhonePe Pulse: Data Visualization and Exploration")
st.caption("Digital payments across Indian states and districts, 2018 to 2022  |  Laxmikant Mahadeo Pendam")

# ---------------- KPI cards ----------------
A, U = sel(at, y, q, s, tt), sel(mu, y, q, s)
amt, cnt = A.amount.sum(), A.trans_counts.sum()
users = U[U.t == U.t.max()].registered_user_counts.sum() if len(U) else 0
yr = sel(at, "All", "All", s, tt).groupby("year").amount.sum()
cagr = (yr.iloc[-1] / yr.iloc[0]) ** (1 / (yr.index[-1] - yr.index[0])) - 1 if len(yr) > 1 and yr.iloc[0] > 0 else float("nan")
k = st.columns(5)
k[0].metric("Total Amount", fmt(amt, True)); k[1].metric("Total Transactions", fmt(cnt))
k[2].metric("Avg Transaction Value", f"₹{amt / cnt:,.2f}" if cnt else "-"); k[3].metric("Registered Users", fmt(users))
k[4].metric("CAGR (2018 to 2022)", f"{cagr:.2%}" if cagr == cagr else "-")

t1, t2, t3 = st.tabs(["Overview", "Top Charts", "Insights"])

with t1:
    c1, c2 = st.columns([3, 2])
    with c1:
        def geo(df):
            x = df.copy(); x["Geo"] = x.State.map(lambda v: GEO.get(v, [v])); return x.explode("Geo")
        vals = metric_by("Geo", geo(sel(at, y, q, None, tt)), geo(sel(mu, y, q)), metric).rename("v").reset_index()
        fig = px.choropleth(vals, geojson=GJ, locations="Geo", featureidkey="properties.ST_NM", color="v", hover_name="Geo",
                            color_continuous_scale=SCALE, labels={"v": metric}, title=f"{metric} by state (selected state in orange)")
        if s != "All":
            g = GEO.get(s, [s])
            fig.add_trace(go.Choropleth(geojson=GJ, locations=g, z=[1] * len(g), featureidkey="properties.ST_NM",
                                        colorscale=[[0, ORG], [1, ORG]], showscale=False, hoverinfo="skip"))
        fig.update_geos(fitbounds="locations", visible=False)
        fig.update_layout(height=520, margin=dict(l=0, r=0, t=40, b=0))
        show(fig)
    with c2:
        if dview == "Users": ds = latest(sel(mu, y, q, s), "registered_user_counts", "Label")
        else:
            g = sel(mt, y, q, s).groupby("Label")[["amount", "trans_counts"]].sum()
            ds = g.amount if dview == "Amount" else g.trans_counts
        show(bars(ds, f"Top districts by {dview.lower()}", d))
        if d != "All" and d in ds.index:
            st.info(f"**{d}**: {dview} = {fmt(ds[d], dview == 'Amount')}, rank {int((ds > ds[d]).sum()) + 1} of {len(ds)}")

with t2:
    a, b = st.columns(2)
    with a:
        ms = metric_by("State", sel(at, y, q, None, tt), sel(mu, y, q), metric)
        show(bars(ms, f"Top states by {metric.lower()}", s))
    with b:
        pc = sel(at, y, q, s).groupby("trans_type").trans_counts.sum().reset_index()
        show(px.pie(pc, names="trans_type", values="trans_counts", hole=0.55, title="Payment categories (by transactions)",
                    color_discrete_sequence=[PUR, MID, ORG, "#BDB4C9", "#3F1A6B"]))
    a, b = st.columns(2)
    with a:
        B = sel(au, y, q, s)
        if len(B):
            lt = int(B.t.max()); bs = latest(B, "user_counts", "brand")
            show(bars(bs, f"Top device brands (as of {lt // 10} Q{lt % 10}; brand data ends 2022 Q1)", br))
        else: st.info("No device brand data for this selection.")
    with b:
        A2, U2 = sel(at, "All", "All", s, tt), sel(mu, "All", "All", s)
        per = pd.DataFrame({"amt": A2.groupby("t").amount.sum(), "cnt": A2.groupby("t").trans_counts.sum(),
                            "usr": U2.groupby("t").registered_user_counts.sum()})
        base = {"Total Amount": per.amt, "Total Transactions": per.cnt, "Registered Users": per.usr, "Avg Transaction Value": per.amt / per.cnt}[metric]
        gr = (base.pct_change(4) if gtype == "YoY %" else base.pct_change(1)).dropna().reset_index(name="g")
        if y != "All": gr = gr[gr.t // 10 == y]
        if q != "All": gr = gr[gr.t % 10 == q]
        gr["Period"] = (gr.t // 10).astype(str) + "-Q" + (gr.t % 10).astype(str)
        f = px.line(gr, x="Period", y="g", markers=True, title=f"Quarterly growth ({gtype}) of {metric.lower()}")
        f.update_traces(line_color=PUR); f.update_yaxes(tickformat=".0%", title=""); f.update_xaxes(title="")
        show(f)

with t3:
    st.subheader("Key insights (2018 to 2022)")
    texts = {
        "Transaction performance": "₹121.41 trillion across 71.72 billion transactions. Yearly value grew from ₹1.62T to ₹64.27T (CAGR 150.8%). YoY growth slowed from 286.7% (2019) to 85.7% (2022). Only dip: 2020 Q2 (-1.9% QoQ).",
        "Payment behavior": "Merchant payments are 46.2% of transactions but 15.8% of value. Peer-to-peer carries 80.1% of value (average ticket ₹3,343 vs ₹581). Merchant share of transactions rose from 10.4% to 52.7% and passed P2P in 2021.",
        "User adoption": "433.95M registered users (2022 Q4). Maharashtra 56.0M, Uttar Pradesh 45.6M, Karnataka 36.1M. Uttar Pradesh averages 57 transactions per user vs 91 nationally; Telangana 210.",
        "Brand analysis": "Xiaomi leads with 23.7% of users (2022 Q1), down from 26.1% in 2018 Q4. Vivo rose from 14.6% to 20.7% and overtook Samsung (17.7%). Brand data ends at 2022 Q1.",
        "Regional performance": "Top 5 states hold 54.3% of value. Telangana ₹16.52T, Maharashtra ₹14.77T, Karnataka ₹13.87T. Bengaluru Urban (₹7.82T) and Hyderabad (₹7.74T) lead 732 districts.",
        "Growth over time": "Q4 is the strongest quarter (average ₹7.77T vs ₹4.68T in Q1). Fastest growth 2019 to 2022: Andaman & Nicobar (194.6% CAGR), Manipur (159.3%), Assam (138.4%)."}
    cols = st.columns(3)
    for i, (h, t) in enumerate(texts.items()):
        with cols[i % 3]: st.markdown(f"**{h}**\n\n{t}")
    st.caption("Notes: registered users are cumulative quarterly snapshots, so the latest quarter is used. District data has no transaction type. "
               "The state map is a simplified community shape file (Ladakh is shown inside Jammu & Kashmir).")
