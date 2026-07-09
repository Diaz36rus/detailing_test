import streamlit as st
import database as db
st.set_page_config(layout="wide")
db.init_default_inventory()
st.title("Склад")
items = db.get_inventory()
if items:
    for i in items:
        c1, c2 = st.columns([4, 1])
        color = "#ef4444" if i[2] < 5 else "#f8fafc"
        c1.markdown(f"<span style='color:{color}'>{i[1]} ({i[3]})</span>", unsafe_allow_html=True)
        c2.metric("Остаток", i[2])
        st.divider()
else: st.info("Пусто.")