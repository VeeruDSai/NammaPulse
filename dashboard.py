import streamlit as st
import pandas as pd

st.set_page_config(page_title="NammaPulse — Bengaluru Traffic Analytics", layout="wide")
st.title("NammaPulse: Urban Mobility & Weather Analytics (Hadoop + Pig + PySpark)")

stats = pd.read_csv("published/corridor_stats.csv")
hourly = pd.read_csv("published/hourly_profile.csv")
corr = pd.read_csv("published/weather_corr.csv")
sev = pd.read_csv("published/severity_dist.csv")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Monitored Corridors", len(stats))
c2.metric("Worst Bottleneck", stats.iloc[0]["corridor_name"], f"Idx {stats.iloc[0]['avg_congestion_idx']}")
c3.metric("Citywide Mean Speed", f"{stats['avg_speed_kmph'].mean():.1f} km/h")
c4.metric("Total Gridlock Alerts", int(stats["gridlock_alerts"].sum()))

st.subheader("1. Corridor Speed & Congestion Rankings")
st.dataframe(stats, use_container_width=True)

col_left, col_right = st.columns(2)
with col_left:
    st.subheader("2. Diurnal Rush-Hour Speed Profile (24h)")
    st.line_chart(hourly.set_index("hour_of_day")[["avg_speed_kmph", "avg_congestion_idx"]])
with col_right:
    st.subheader("3. Rainfall vs. Traffic Speed Correlation (Pearson r)")
    st.bar_chart(corr.set_index("corridor_name")[["corr_speed_rain"]])

st.subheader("4. Corridor Map & Severity Breakdown")
st.map(stats[["lat", "lon"]])
piv = sev.pivot(index="corridor_name", columns="severity", values="count").fillna(0).reindex(columns=["Smooth", "Moderate", "Heavy", "Gridlock"], fill_value=0)
st.bar_chart(piv, color=["#22c55e", "#eab308", "#f97316", "#ef4444"])
