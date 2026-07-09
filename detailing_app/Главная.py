import streamlit as st
import database as db

st.set_page_config(page_title="Детейлинг Студия", layout="wide")
db.init_db()

st.title("Главная")
orders = db.get_all_orders()

if orders:
    total_debt = sum((o[4] - o[6]) for o in orders)
    m1, m2 = st.columns(2)
    m1.metric(label="Машин в работе", value=len(orders))
    m2.metric(label="Общий долг", value=f"{int(total_debt):,} ₽".replace(",", " "))

st.divider()
col_left, col_right = st.columns([1, 3], gap="large")

with col_left:
    with st.container(border=True): 
        st.markdown("### ➕ Быстрая приемка")
        with st.form("main_order_form"):
            cl_name = st.text_input("Имя клиента")
            cl_phone = st.text_input("Телефон", value="+7")
            
            st.write("---")
            car_make = st.text_input("Марка и модель")
            col_g, col_v = st.columns(2)
            with col_g: car_plate = st.text_input("Госномер")
            with col_v: car_vin = st.text_input("VIN")
            
            st.write("---")
            selected_services = st.multiselect("Направления работ:", options=list(db.SERVICES.keys()))
            total_price = sum(db.SERVICES[s] for s in selected_services) if selected_services else 0
            if total_price > 0: st.markdown(f"#### 💰 Ориентировочно: {total_price} ₽")
            
            use_custom = st.checkbox("Изменить сумму")
            final_price = st.number_input("Итоговая сумма", min_value=0, step=500) if use_custom else total_price
            
            notes = st.text_area("Комментарий", height=50)
            
            if st.form_submit_button("Принять в работу", use_container_width=True, type="primary"):
                if not cl_name or not cl_phone or not car_make or not car_plate:
                    st.error("Заполните имя, телефон, марку и госномер!")
                elif final_price <= 0:
                    st.error("Выберите направление работ или укажите сумму!")
                else:
                    # 1. Ищем или создаем клиента
                    all_c = db.get_clients_list()
                    f_id = next((c[0] for c in all_c if c[2] == cl_phone), None)
                    if not f_id:
                        db.add_client(cl_name, cl_phone)
                        f_id = db.get_clients_list()[0][0]
                    
                    # 2. Ищем или создаем авто
                    car_id = db.find_car_id(f_id, car_plate)
                    if not car_id:
                        db.add_car(f_id, car_make, car_plate, car_vin)
                        car_id = db.get_client_cars(f_id)[0][0] # Получаем ID только что созданной машины
                    
                    # 3. Создаем заказ на конкретную машину
                    services_text = ", ".join(selected_services)
                    full_notes = f"[{services_text}]. {notes}".strip()
                    db.add_order(f_id, car_id, final_price, full_notes)
                    st.rerun()

with col_right:
    if orders:
        c1, c2, c3, c4, c5 = st.columns(5)
        def draw(o):
            with st.container(border=True):
                nm = o[2] if len(o[2]) <= 18 else o[2][:18] + "..."
                st.write(f"**{nm}**")
                st.caption(f"👤 {o[1]}")
                d = o[4] - o[6]
                st.caption(f"Долг: {d} ₽" if d > 0 else "Оплачено ✅")

        with c1:
            st.markdown("**Вход**")
            for o in [x for x in orders if x[3] in ["Принят в работу", "Осмотр"]]: draw(o)
        with c2:
            st.markdown("**Мойка**")
            for o in [x for x in orders if x[3] in ["Мойка (кузов)", "Мойка (салон)", "Химчистка"]]: draw(o)
        with c3:
            st.markdown("**Кузовные**")
            for o in [x for x in orders if x[3] in ["Оклейка (подготовка)", "Оклейка", "Полировка"]]: draw(o)
        with c4:
            st.markdown("**Тюнинг**")
            for o in [x for x in orders if x[3] in ["Тонировка", "Перешив", "Оборудование"]]: draw(o)
        with c5:
            st.markdown("**Финал**")
            for o in [x for x in orders if x[3] == "Подготовка к выдаче"]: draw(o)
    else:
        st.info("Нет активных заказов.")