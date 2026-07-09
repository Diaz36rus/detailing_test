import streamlit as st
import database as db

st.set_page_config(layout="wide")
st.title("🧽 Мойка & Химчистка")

orders = db.get_all_orders()
shop_orders = [o for o in orders if o[3] in ["Мойка (кузов)", "Мойка (салон)", "Химчистка"]]

if shop_orders:
    for o in shop_orders:
        oid, cn, cm, cs, pr, nt, pa, ph, due, created = o # Добавили due и created
        with st.form(key=f"shop_wash_{oid}"):
            col1, col2 = st.columns([3, 1])
            with col1:
                st.write(f"**{cm}** | 👤 {cn}")
                debt = pr - pa
                st.caption(f"Долг: {debt} ₽" if debt > 0 else "Оплачено ✅")
            with col2:
                curr_idx = db.STATUSES.index(cs) if cs in db.STATUSES else 0
                new_status = st.selectbox("Передать в:", db.STATUSES, index=curr_idx)
            
            if st.form_submit_button("✅ Передать", use_container_width=True):
                db.update_status(oid, new_status)
                if new_status == "Выдан":
                    st.toast("Машина выдана и ушла в архив!")
                    st.rerun()
                else:
                    st.toast(f"Статус: {new_status}")
                    st.rerun()
        st.divider()
else:
    st.info("Машин в этом цеху нет.")