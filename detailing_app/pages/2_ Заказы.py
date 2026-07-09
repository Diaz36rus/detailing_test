import streamlit as st
import database as db 
from datetime import date

st.set_page_config(page_title="Заказы", layout="wide")

if "clear_pay" not in st.session_state: 
    st.session_state.clear_pay = None

st.title("Управление заказами")
tab1, tab2 = st.tabs(["🚗 В работе", "✅ Завершенные"])

PROGRESS_MAP = {
    "Принят в работу": 0.0, "Осмотр": 0.05,
    "Мойка (кузов)": 0.15, "Мойка (салон)": 0.2, "Химчистка": 0.25,
    "Оклейка (подготовка)": 0.35, "Оклейка": 0.6,
    "Полировка": 0.75,
    "Тонировка": 0.8, "Перешив": 0.85, "Оборудование": 0.9,
    "Подготовка к выдаче": 0.95, "Выдан": 1.0
}

with tab1:
    # ==========================================
    # БЛОК СОЗДАНИЯ ЗАКАЗА
    # ==========================================
    with st.expander("➕ Создать новый заказ", expanded=False):
        with st.form("new_order_form_tab"):
            col_n, col_p = st.columns(2)
            with col_n: cl_name = st.text_input("Имя клиента", key="tab_name")
            with col_p: cl_phone = st.text_input("Телефон", value="+7", key="tab_phone")
            
            st.write("**Выберите или добавьте автомобиль:**")
            car_make = st.text_input("Марка и модель", key="tab_make")
            col_g, col_v = st.columns(2)
            with col_g: car_plate = st.text_input("Госномер *", key="tab_plate")
            with col_v: car_vin = st.text_input("VIN", key="tab_vin")
            
            selected_services = st.multiselect("Направления работ:", options=list(db.SERVICES.keys()), key="tab_services")
            total_price = sum(db.SERVICES[s] for s in selected_services) if selected_services else 0
            if total_price > 0: st.markdown(f"#### 💰 Ориентировочно: {total_price} ₽")
            use_custom = st.checkbox("Изменить сумму", key="tab_custom")
            final_price = st.number_input("Итоговая сумма", min_value=0, step=500, key="tab_price") if use_custom else total_price
            notes = st.text_area("Комментарий", height=50, key="tab_notes")
            
            if st.form_submit_button("Принять в работу", use_container_width=True, type="primary"):
                if not cl_name or not cl_phone or not car_plate:
                    st.error("Укажите клиента и госномер!")
                elif final_price <= 0:
                    st.error("Укажите сумму!")
                else:
                    # 1. Ищем/создаем клиента
                    all_c = db.get_clients_list()
                    f_id = next((c[0] for c in all_c if c[2] == cl_phone), None)
                    if not f_id:
                        db.add_client(cl_name, cl_phone)
                        f_id = db.get_clients_list()[0][0]
                    
                    # 2. Ищем/создаем авто по госномеру
                    car_id = db.find_car_id(f_id, car_plate)
                    if not car_id:
                        db.add_car(f_id, car_make, car_plate, car_vin)
                        car_id = db.get_client_cars(f_id)[0][0]
                    
                    # 3. Создаем заказ на конкретную машину
                    db.add_order(f_id, car_id, final_price, f"[{', '.join(selected_services)}]. {notes}")
                    st.toast("Заказ создан!"); st.rerun()

    st.divider()
    orders = db.get_all_orders()
    s_query = st.text_input("🔍 Поиск:", key="sq")
    f_status = st.selectbox("Фильтр:", ["Все"] + db.STATUSES, key="fs")
    st.divider()
    
    filt = [o for o in orders if (s_query.lower() in o[1].lower() or s_query.lower() in o[2].lower()) and (f_status == "Все" or o[3] == f_status)]

    if filt:
        # СОЗДАЕМ СЕТКУ
        col_grid1, col_grid2 = st.columns(2)
        
        for i, o in enumerate(filt):
            oid, cn, cm, cs, pr, nt, pa, ph = o[0], o[1], o[2], o[3], o[4], o[5], o[6], o[7]
            due = o[8] if len(o) > 8 else ""
            created = o[9] if len(o) > 9 else ""
            debt = pr - pa
            
            with col_grid1 if i % 2 == 0 else col_grid2:
                
                with st.container(border=True):
                    
                    # ВЕРХ
                    st.write(f"**ЗАКАЗ №{oid}** | 👤 {cn}")
                    st.caption(f"📱 {ph} | 🚗 *{cm}*")
                    st.divider()
                    
                    # СЕРЕДИНА
                    new_status = st.selectbox("Статус:", db.STATUSES, index=db.STATUSES.index(cs), key=f"s_{oid}")
                    progress_val = PROGRESS_MAP.get(cs, 0)
                    st.progress(progress_val, text=f"{int(progress_val*100)}%")
                    st.divider()
                    
                    # ЗАДАЧИ
                    lines = nt.split('\n') if nt else []
                    tasks = [l for l in lines if l.strip().startswith('- [ ]') or l.strip().startswith('- [x]')]
                    other_notes = [l for l in lines if not (l.strip().startswith('- [ ]') or l.strip().startswith('- [x]'))]
                    
                    new_tasks = []
                    changed = False
                    for j, task in enumerate(tasks):
                        is_done = '- [x]' in task
                        text = task.replace('- [x]', '').replace('- [ ]', '').strip()
                        col_task, col_del = st.columns([5, 1])
                        with col_task:
                            key = f"task_{oid}_{j}"
                            if key not in st.session_state: st.session_state[key] = is_done
                            if st.checkbox(text, value=st.session_state[key], key=key):
                                new_task = f"- [x] {text}" if not is_done else task
                                if not is_done: changed = True
                            else:
                                new_task = f"- [ ] {text}" if is_done else task
                                if is_done: changed = True
                            new_tasks.append(new_task)
                        with col_del:
                            if st.button("❌", key=f"del_task_{oid}_{j}"):
                                db.update_order_notes(oid, '\n'.join([t for idx, t in enumerate(tasks) if idx != j] + other_notes))
                                st.rerun()
                                
                    if changed: db.update_order_notes(oid, '\n'.join(new_tasks + other_notes)); st.rerun()
                    if not tasks: st.caption("_Нет задач_")
                    
                    # КОММЕНТАРИИ
                    if other_notes:
                        for j, note in enumerate(other_notes):
                            if note.strip():
                                col_com, col_del = st.columns([5, 1])
                                with col_com: st.caption(f"💬 {note.strip()}")
                                with col_del:
                                    if st.button("❌", key=f"del_com_{oid}_{j}"):
                                        db.update_order_notes(oid, '\n'.join(tasks + [n for idx, n in enumerate(other_notes) if idx != j]))
                                        st.rerun()
                    st.divider()
                    
                    # БЛОК ДОБАВЛЕНИЯ
                    with st.form(key=f"add_info_{oid}"):
                        if st.session_state.get(f"clear_add_form_{oid}", False):
                            st.session_state[f"new_task_{oid}"] = ""
                            st.session_state[f"new_com_{oid}"] = ""
                            del st.session_state[f"clear_add_form_{oid}"]
                        col_add1, col_add2 = st.columns(2)
                        with col_add1: add_task = st.text_input("Задача", key=f"new_task_{oid}")
                        with col_add2: add_comment = st.text_input("Коммент", key=f"new_com_{oid}")
                        
                        c_save, c_empty = st.columns([1, 3])
                        with c_save:
                            if st.form_submit_button("💾", use_container_width=True):
                                upd = []
                                task_dup = False
                                if add_task.strip():
                                    clean = add_task.strip().lstrip('- ').strip()
                                    if any(t.replace('- [x]','').replace('- [ ]','').strip().lower() == clean.lower() for t in new_tasks): 
                                        task_dup = True
                                    else: upd.append(f"- [ ] {clean}")
                                if add_comment.strip():
                                    c_com = add_comment.strip()
                                    if c_com.startswith('- [ ]'): c_com = c_com[6:].strip()
                                    elif c_com.startswith('- [x]'): c_com = c_com[6:].strip()
                                    upd.append(c_com)
                                    
                                if task_dup:
                                    st.warning("❌ Задача дубликат (комментарий сохранен)!")
                                if upd:
                                    full_new_notes = '\n'.join(new_tasks + other_notes + upd)
                                    db.update_order_notes(oid, full_new_notes)
                                    st.session_state[f"clear_add_form_{oid}"] = True
                                    st.toast("Сохранено!")
                                    st.rerun()
                                elif not task_dup:
                                    st.warning("Введите текст")
                    st.divider()

                    # НИЗ КАРТОЧКИ
                    col_bottom_left, col_bottom_right = st.columns(2)
                    
                    with col_bottom_left:
                        st.caption(f"📅 Прием: {created}")
                        today = date.today().isoformat()
                        curr_date = due if due else today
                        new_due = st.date_input("Выдача:", value=date.fromisoformat(curr_date), key=f"d_{oid}")
                    
                    with col_bottom_right:
                        st.metric(label="Сумма / Долг", value=f"{int(debt):,} ₽".replace(",", " "), delta=f"Оплачено: {int(pa):,} ₽".replace(",", " "))
                        with st.form(key=f"actions_{oid}"):
                            pm = st.number_input("Оплата ₽", min_value=0, step=500, key=f"p_{oid}", label_visibility="collapsed")
                            c_btns = st.columns(3)
                            with c_btns[0]: b_pay = st.form_submit_button("💰", use_container_width=True)
                            with c_btns[1]: b_save = st.form_submit_button("🔄", use_container_width=True)
                            with c_btns[2]: bd = st.form_submit_button("🗑️", use_container_width=True)
                            
                            if b_save:
                                db.update_status(oid, new_status)
                                db.update_due_date(oid, new_due.isoformat())
                                if new_status == "Выдан": st.toast("Выдан!"); st.rerun()
                                else: st.toast("Обновлено!")
                            if bd: db.delete_order(oid); st.toast("Удален!"); st.rerun()
                            if b_pay and pm > 0: 
                                db.add_payment(oid, pm)
                                st.toast(f"+{pm}₽"); 
                                st.session_state.clear_pay = oid
                                st.rerun()

    else: st.info("Пусто.")

# ==========================================
# ЗАВЕРШЕННЫЕ ЗАКАЗЫ
# ==========================================
with tab2:
    comp = db.get_completed_orders()
    if comp:
        col_z1, col_z2 = st.columns(2)
        for i, o in enumerate(comp):
            with col_z1 if i % 2 == 0 else col_z2:
                with st.container(border=True):
                    st.write(f"**{o[2]}** | 👤 {o[1]}")
                    st.caption(f"Оплачено: {o[6]} из {o[4]} ₽")
    else: st.info("Завершенных нет.")