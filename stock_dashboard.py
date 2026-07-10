import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objs as go
import plotly.express as px

# -------------------------------
# Dashboard Layout
# -------------------------------
st.set_page_config(page_title="Stock Market Dashboard", layout="wide")
st.markdown("<h1 style='text-align: center; color: #2E86C1;'>📈 Real-Time Stock Market Dashboard</h1>", unsafe_allow_html=True)

# Sidebar
st.sidebar.header("Stock Selection")
tickers = st.sidebar.multiselect(
    "Select Stocks (e.g., AAPL, TSLA, RELIANCE.NS, ^NSEI)",
    ["AAPL", "TSLA", "MSFT", "GOOG", "RELIANCE.NS", "^NSEI"],
    default=["AAPL", "TSLA", "MSFT"]
)
period = st.sidebar.selectbox("Data Period", ["1d","5d","1mo","3mo","6mo","1y","2y","5y","10y","ytd","max"])
interval = st.sidebar.selectbox("Interval", ["1m","5m","15m","30m","1h","1d","1wk","1mo"])

# -------------------------------
# Loop through each ticker
# -------------------------------
for ticker in tickers:
    st.markdown(f"## 📊 {ticker}")

    data = yf.download(ticker, period=period, interval=interval)

    # Flatten multi-index columns if needed
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = [col[0] for col in data.columns]

    if data.empty:
        st.error(f"No data found for {ticker}. Try another ticker or interval.")
        continue

    # -------------------------------
    # KPIs
    # -------------------------------
    if len(data) > 1:
        latest_price = data["Close"].values[-1].item()
        previous_price = data["Close"].values[-2].item()
        change = latest_price - previous_price
        pct_change = (change / previous_price) * 100

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Latest Price", f"{latest_price:.2f}", f"{pct_change:.2f}%")
        col2.metric("Day High", f"{data['High'].values[-1].item():.2f}")
        col3.metric("Day Low", f"{data['Low'].values[-1].item():.2f}")
        col4.metric("Volume", f"{int(data['Volume'].values[-1].item()):,}")
    else:
        st.warning("Not enough data points to calculate KPIs.")

    # -------------------------------
    # Moving Averages
    # -------------------------------
    data["MA20"] = data["Close"].rolling(window=20).mean()
    data["MA50"] = data["Close"].rolling(window=50).mean()

    # -------------------------------
    # Candlestick Chart
    # -------------------------------
    st.subheader("Candlestick Chart with Moving Averages")
    fig = go.Figure(data=[go.Candlestick(
        x=data.index,
        open=data['Open'],
        high=data['High'],
        low=data['Low'],
        close=data['Close'],
        name="Candlestick"
    )])
    fig.add_trace(go.Scatter(x=data.index, y=data["MA20"], line=dict(color='blue'), name="MA20"))
    fig.add_trace(go.Scatter(x=data.index, y=data["MA50"], line=dict(color='orange'), name="MA50"))
    fig.update_layout(template="plotly_dark", xaxis_rangeslider_visible=False)
    st.plotly_chart(fig, use_container_width=True)

    # -------------------------------
    # Reset index for Plotly Express
    # -------------------------------
    df_reset = data.reset_index()
    time_col = "Date" if "Date" in df_reset.columns else "Datetime"

    # -------------------------------
    # Volume Chart
    # -------------------------------
    st.subheader("Trading Volume")
    st.plotly_chart(
        px.bar(df_reset, x=time_col, y="Volume", title=f"{ticker} Volume Over Time", template="plotly_white"),
        use_container_width=True
    )

    # -------------------------------
    # RSI
    # -------------------------------
    st.subheader("Relative Strength Index (RSI)")
    delta = data["Close"].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    data["RSI"] = 100 - (100 / (1 + rs))
    df_reset = data.reset_index()
    st.plotly_chart(
        px.line(df_reset, x=time_col, y="RSI", title=f"{ticker} RSI Indicator", template="plotly_dark"),
        use_container_width=True
    )

    # -------------------------------
    # MACD
    # -------------------------------
    st.subheader("MACD vs Signal")
    exp1 = data["Close"].ewm(span=12, adjust=False).mean()
    exp2 = data["Close"].ewm(span=26, adjust=False).mean()
    data["MACD"] = exp1 - exp2
    data["Signal"] = data["MACD"].ewm(span=9, adjust=False).mean()
    df_reset = data.reset_index()
    st.plotly_chart(
        px.line(df_reset, x=time_col, y=["MACD","Signal"], title=f"{ticker} MACD Indicator", template="plotly_dark"),
        use_container_width=True
    )

    # -------------------------------
    # Bollinger Bands
    # -------------------------------
    st.subheader("Bollinger Bands")
    data["STD20"] = data["Close"].rolling(window=20).std()
    data["Upper"] = data["MA20"] + (data["STD20"] * 2)
    data["Lower"] = data["MA20"] - (data["STD20"] * 2)
    boll_fig = go.Figure()
    boll_fig.add_trace(go.Scatter(x=data.index, y=data["Close"], name="Close", line=dict(color="blue")))
    boll_fig.add_trace(go.Scatter(x=data.index, y=data["Upper"], name="Upper Band", line=dict(color="red", dash="dot")))
    boll_fig.add_trace(go.Scatter(x=data.index, y=data["Lower"], name="Lower Band", line=dict(color="green", dash="dot")))
    boll_fig.update_layout(title=f"{ticker} Bollinger Bands", template="plotly_dark")
    st.plotly_chart(boll_fig, use_container_width=True)

    # -------------------------------
    # Insights
    # -------------------------------
    st.subheader("Business Insights")
    if pct_change > 0:
        st.success(f"{ticker} is trending upward today with a {pct_change:.2f}% gain.")
    else:
        st.error(f"{ticker} is trending downward today with a {pct_change:.2f}% loss.")
