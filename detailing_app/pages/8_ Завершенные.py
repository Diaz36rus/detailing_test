import streamlit as st
import database as db
st.set_page_config(layout="wide")
st.title("✅ Завершенные")
orders = db.get_completed_orders()
if orders:
    for o in orders:
        with st.container(border=True):
            st.write(f"**{o[2]}** | 👤 {o[1]}")
            st.caption(f"Сумма: {o[4]} ₽")
else: st.info("Пусто.")