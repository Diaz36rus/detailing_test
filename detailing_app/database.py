import sqlite3 
from datetime import datetime

SERVICES = {
    "Мойка": 1500, "Полировка": 10000, "Керамика": 10000, "Оклейка (Пленка)": 50000,
    "Тонировка": 9000, "Химчистка": 5000, "Шумоизоляция": 30000, "Тюнинг / Оборудование": 10000
}

RECIPES = {
    "Мойка кузова (бесконтактная)": [("Шампунь авто", 50), ("Микрофибра", 1)],
    "Мойка двигателя": [("Апгрейд", 30)],
    "Химчистка салона": [("Пена химчистки", 200), ("Микрофибра", 2)]
}

STATUSES = [
    "Принят в работу", "Осмотр", "Мойка (кузов)", "Мойка (салон)", "Химчистка",
    "Оклейка (подготовка)", "Оклейка", "Полировка",
    "Тонировка", "Перешив", "Оборудование", "Подготовка к выдаче", "Выдан"
]

def get_connection():
    conn = sqlite3.connect('detailing.db')
    conn.execute("PRAGMA foreign_keys = 1") 
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''CREATE TABLE IF NOT EXISTS clients (
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, phone TEXT DEFAULT ''
    )''')
    
    # НОВАЯ ТАБЛИЦА: АВТОМОБИЛИ
    cursor.execute('''CREATE TABLE IF NOT EXISTS cars (
        id INTEGER PRIMARY KEY AUTOINCREMENT, 
        client_id INTEGER NOT NULL, 
        make_model TEXT NOT NULL, 
        plate TEXT DEFAULT '', 
        vin TEXT DEFAULT '',
        FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE CASCADE
    )''')
    
    # ИЗМЕНЕНА ТАБЛИЦА: ЗАКАЗЫ (вместо текста машины теперь ID машины)
    cursor.execute('''CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT, 
        client_id INTEGER NOT NULL, 
        car_id INTEGER NOT NULL, 
        status TEXT DEFAULT 'Принят в работу', 
        price REAL DEFAULT 0, 
        notes TEXT DEFAULT '',
        paid_amount REAL DEFAULT 0, 
        is_completed INTEGER DEFAULT 0, 
        due_date TEXT DEFAULT '', 
        created_at TEXT DEFAULT '',
        FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE CASCADE,
        FOREIGN KEY (car_id) REFERENCES cars(id) ON DELETE CASCADE
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS inventory (
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, quantity REAL DEFAULT 0, unit TEXT DEFAULT 'шт'
    )''')

    conn.commit()
    conn.close()

# --- СКЛАД ---
def init_default_inventory():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM inventory")
    if cursor.fetchone()[0] == 0:
        cursor.executemany('INSERT INTO inventory (name, quantity, unit) VALUES (?, ?, ?)', 
            [("Шампунь авто", 5000, "мл"), ("Микрофибра", 100, "шт"), ("Апгрейд", 1000, "мл"), ("Пена химчистки", 5000, "мл")])
        conn.commit()
    conn.close()

def get_inventory():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT id, name, quantity, unit FROM inventory ORDER BY id')
    return cursor.fetchall()

def deduct_inventory(item_name, amount):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('UPDATE inventory SET quantity = quantity - ? WHERE name = ?', (amount, item_name))
    conn.commit()
    conn.close()

# --- КЛИЕНТЫ ---
def add_client(name, phone):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('INSERT INTO clients (name, phone) VALUES (?, ?)', (name, phone))
    conn.commit()
    conn.close()

def get_clients_list():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT id, name, phone FROM clients ORDER BY id DESC')
    return cursor.fetchall()

def delete_client(client_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM clients WHERE id = ?', (client_id,))
    conn.commit()
    conn.close()

# --- АВТОМОБИЛИ ---
def add_car(client_id, make_model, plate, vin=""):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('INSERT INTO cars (client_id, make_model, plate, vin) VALUES (?, ?, ?, ?)', 
                   (client_id, make_model, plate, vin))
    conn.commit()
    conn.close()

def get_client_cars(client_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT id, make_model, plate, vin FROM cars WHERE client_id = ?', (client_id,))
    return cursor.fetchall()

def find_car_id(client_id, plate):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT id FROM cars WHERE client_id = ? AND plate = ?', (client_id, plate))
    result = cursor.fetchone()
    return result[0] if result else None

def delete_car(car_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM cars WHERE id = ?', (car_id,))
    conn.commit()
    conn.close()

# --- ЗАКАЗЫ ---
def add_order(client_id, car_id, price, notes):
    conn = get_connection()
    cursor = conn.cursor()
    created_time = datetime.now().strftime("%Y-%m-%d %H:%M")
    cursor.execute('INSERT INTO orders (client_id, car_id, price, notes, paid_amount, created_at) VALUES (?, ?, ?, ?, 0, ?)', 
                   (client_id, car_id, price, notes, created_time))
    conn.commit()
    conn.close()

def get_all_orders():
    conn = get_connection()
    cursor = conn.cursor()
    # СОЕДИНЯЕМ ТАБЛИЦЫ, ЧТОБЫ ВЫТАЩИТЬ ДАННЫЕ МАШИНЫ
    cursor.execute('''SELECT orders.id, clients.name, cars.make_model, orders.status, 
               orders.price, orders.notes, orders.paid_amount, clients.phone, orders.due_date, orders.created_at
               FROM orders 
               JOIN clients ON orders.client_id = clients.id 
               JOIN cars ON orders.car_id = cars.id
               WHERE orders.is_completed = 0 ORDER BY orders.id DESC''')
    return cursor.fetchall()

def get_completed_orders():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''SELECT orders.id, clients.name, cars.make_model, orders.status, 
               orders.price, orders.notes, orders.paid_amount, clients.phone, orders.due_date, orders.created_at
               FROM orders JOIN clients ON orders.client_id = clients.id 
               JOIN cars ON orders.car_id = cars.id
               WHERE orders.is_completed = 1 ORDER BY orders.id DESC''')
    return cursor.fetchall()

def update_status(order_id, new_status):
    conn = get_connection()
    cursor = conn.cursor()
    is_comp = 1 if new_status == "Выдан" else 0
    cursor.execute('UPDATE orders SET status = ?, is_completed = ? WHERE id = ?', (new_status, is_comp, order_id))
    conn.commit()
    conn.close()

def update_order_notes(order_id, new_notes):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('UPDATE orders SET notes = ? WHERE id = ?', (new_notes, order_id))
    conn.commit()
    conn.close()

def update_due_date(order_id, date_str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('UPDATE orders SET due_date = ? WHERE id = ?', (date_str, order_id))
    conn.commit()
    conn.close()

def add_payment(order_id, amount):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('UPDATE orders SET paid_amount = paid_amount + ? WHERE id = ?', (amount, order_id))
    conn.commit()
    conn.close()

def delete_order(order_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM orders WHERE id = ?', (order_id,))
    conn.commit()
    conn.close()