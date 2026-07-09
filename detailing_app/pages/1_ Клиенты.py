import streamlit as st
import database as db 

st.set_page_config(page_title="Клиенты", layout="wide")

st.title("Клиенты")
search = st.text_input("🔍 Поиск (Имя, телефон, авто...):")

# ==========================================
# РЕГИСТРАЦИЯ ЧИСТОГО КЛИЕНТА
# ==========================================
with st.expander("➕ Новый клиент"):
    with st.form("client_form"):
        c1, c2 = st.columns(2)
        c1.text_input("Имя *", key="n")
        c2.text_input("Телефон *", value="+7", key="p")
        
        if st.form_submit_button("Сохранить"):
            n, p = st.session_state.n, st.session_state.p
            if not n or p == "+7":
                st.error("Заполните имя и номер телефона!")
            else:
                all_c = db.get_clients_list()
                exists = next((c[0] for c in all_c if c[2] == p), None)
                if exists:
                    st.warning("Клиент с таким номером уже есть!")
                else:
                    db.add_client(n, p)
                    st.toast(f"Клиент {n} добавлен!")
                    st.rerun()

st.divider()

# ==========================================
# СПИСОК КЛИЕНТОВ И ИХ АВТОМОБИЛИ
# ==========================================
all_c = db.get_clients_list()
if all_c:
    for cl in all_c:
        cid, cn, cp = cl
        match = search.lower() in cn.lower() or search.lower() in cp.lower()
        if not match and search:
            for car in db.get_client_cars(cid):
                # Ищем по марке, номеру или VIN
                if search.lower() in car[1].lower() or search.lower() in car[2].lower() or search.lower() in car[3].lower(): 
                    match = True; break
        
        if match:
            with st.expander(f"👤 **{cn}** | 📱 {cp}"):
                c_i, c_d = st.columns([5, 1])
                with c_d:
                    if st.button("🗑️", key=f"d_{cid}"): db.delete_client(cid); st.rerun()
                
                # БЛОК ДОБАВЛЕНИЯ АВТОМОБИЛЯ
                with st.form(key=f"add_car_{cid}"):
                    st.write("🚗 **Добавить автомобиль в базу:**")
                    cm1, cm2 = st.columns(2)
                    with cm1: new_make = st.text_input("Марка/Модель *", key=f"make_{cid}")
                    with cm2: new_plate = st.text_input("Госномер *", key=f"plate_{cid}")
                    new_vin = st.text_input("VIN", key=f"vin_{cid}")
                    if st.form_submit_button("➕ Добавить авто", use_container_width=True):
                        if new_make and new_plate:
                            db.add_car(cid, new_make, new_plate, new_vin)
                            st.toast("Авто добавлено!")
                            st.rerun()
                        else:
                            st.error("Укажите марку и госномер!")
                st.divider()
                
                # ВЫВОД СПИСКА АВТОМОБИЛЕЙ
                with c_i:
                    cars = db.get_client_cars(cid)
                    if cars:
                        st.write("🚗 **Автомобили в базе:**")
                        for car in cars:
                            car_text = f"{car[1]} | 📍 {car[2]}"
                            if car[3]: car_text += f" | VIN: {car[3]}"
                            st.markdown(f"- **{car_text}**")
                    else:
                        st.info("Автомобилей пока нет.")
else: st.info("Пока нет ни одного клиента.")