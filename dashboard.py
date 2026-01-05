import streamlit as st
import pandas as pd
from supabase import create_client
import plotly.express as px
from streamlit_autorefresh import st_autorefresh

# 1. PAGE CONFIG
st.set_page_config(page_title="Shop Analytics", layout="wide")

# 2. SETUP AUTO-REFRESH (Every 30 seconds)
st_autorefresh(interval=20000, key="stall_refresh")

# Custom CSS for a professional look
st.markdown("""
    <style>
    .main { background-color: #f5f7f9; }
    [data-testid="stMetricValue"] { font-size: 28px; color: #1a1a1a; }
    </style>
    """, unsafe_allow_html=True)

# --- LOGO & TITLE SECTION ---
col_logo, col_title = st.columns([1, 5])
with col_logo:
    try:
        st.image("Shop Logo.png", width=150)
    except:
        st.write("SHOP Name") # Fallback icon if image is missing

with col_title:
    st.title("Shop Dashboard")
    st.write("Real-time Sales & Payment Analytics")

# --- CLOUD CONFIG ---
URL = "https://llayuhozckyudnppdyzu.supabase.co".strip()
KEY = "sb_publishable_1LzvSfd62KF-S5Co9KDGhQ_aLhOPkNm".strip()

try:
    # Initialize connection
    supabase = create_client(URL, KEY)
    
    # FETCH DATA FROM sales_cloud
    res = supabase.table("sales_cloud").select("*").execute()
    
    if res.data:
        df = pd.DataFrame(res.data)
        
        # --- TOP LEVEL METRICS ---
        total_rev = df['total_price'].sum()
        total_items = df['quantity'].sum()
        
        m1, m2, m3 = st.columns(3)
        m1.metric("Total Revenue", f"KES {total_rev:,.2f}")
        m2.metric("Total Items Sold", int(total_items))
        m3.metric("Transaction Count", len(df))

        st.divider()

        # --- VISUAL ANALYTICS ---
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("Revenue by Payment Method")
            if 'payment_method' in df.columns:
                pay_counts = df.groupby('payment_method')['total_price'].sum().reset_index()
                fig_pay = px.pie(
                    pay_counts, 
                    values='total_price', 
                    names='payment_method', 
                    hole=0.4, 
                    color_discrete_sequence=px.colors.qualitative.Bold
                )
                st.plotly_chart(fig_pay, use_container_width=True)

        with col2:
            st.subheader("Top 10 Items by Revenue")
            item_sales = df.groupby('item_name')['total_price'].sum().sort_values(ascending=False).head(10)
            st.bar_chart(item_sales)

        # --- RAW DATA TABLE ---
        st.subheader("Detailed Transaction Log")
        st.dataframe(df.sort_values(by='id', ascending=False), use_container_width=True)

    else:
        st.info("Connected to Cloud! Waiting for your first sale.")

except Exception as e:

    st.error(f"⚠️ Connection Error: {e}")
