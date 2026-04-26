from flask import Flask, render_template, request, redirect, session, url_for, Response
from functools import wraps
import sqlite3

app = Flask(__name__)
app.secret_key = 'super-secret-key'

# Настройки админа
ADMIN_USERNAME = "baobab"
ADMIN_PASSWORD = "54321"

# Функция для проверки логина и пароля
def check_auth(username, password):
    return username == ADMIN_USERNAME and password == ADMIN_PASSWORD

def authenticate():
    return Response(
        'Требуется авторизация', 401,
        {'WWW-Authenticate': 'Basic realm="Login Required"'})

def requires_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth = request.authorization
        if not auth or not check_auth(auth.username, auth.password):
            return authenticate()
        return f(*args, **kwargs)
    return decorated

# Подключение к БД
def get_db_connection():
    conn = sqlite3.connect('food_delivery.db')
    conn.row_factory = sqlite3.Row
    return conn

# Инициализация БД
def init_db():
    conn = get_db_connection()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            customer_phone TEXT NOT NULL,
            customer_address TEXT NOT NULL,
            order_items TEXT NOT NULL,
            total_price INTEGER NOT NULL,
            status TEXT DEFAULT 'Новый',
            order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

# Меню (заполните своими позициями)
menu = [
        {"id": 1, "name": "Пепперони", "price": 450, "category": "Пицца"},
        {"id": 2, "name": "Маргарита", "price": 350, "category": "Пицца"},
        {"id": 3, "name": "Цезарь", "price": 320, "category": "Салаты"},
        {"id": 4, "name": "Греческий", "price": 280, "category": "Салаты"},
        {"id": 5, "name": "Кола 0.5", "price": 100, "category": "Напитки"},
        {"id": 6, "name": "Сок апельсиновый", "price": 150, "category": "Напитки"},
        {"id": 7, "name": "Сок яблочный", "price": 150, "category": "Напитки"},
        {"id": 8, "name": "Сок вишнёвый", "price": 150, "category": "Напитки"},
        {"id": 9, "name": "Крабовый", "price": 300, "category": "Салаты"},
        {"id": 10, "name": "Оливье", "price": 260, "category": "Салаты"},
        {"id": 11, "name": "Барбекю", "price": 500, "category": "Пицца"}
    ]
# Маршруты
@app.route('/')
def index():
    return render_template('index.html', menu=menu)

@app.route('/add_to_cart/<int:item_id>')
def add_to_cart(item_id):
    if 'cart' not in session:
        session['cart'] = []
    session['cart'].append(item_id)
    return redirect('/')

@app.route('/remove_from_cart/<int:item_id>')
def remove_from_cart(item_id):
    if 'cart' in session and item_id in session['cart']:
        session['cart'].remove(item_id)
    return redirect('/cart')

@app.route('/cart')
def cart():
    cart_items = []
    total = 0
    if 'cart' in session:
        for item_id in session['cart']:
            item = next((x for x in menu if x['id'] == item_id), None)
            if item:
                cart_items.append(item)
                total += item['price']
    return render_template('cart.html', items=cart_items, total=total)

@app.route('/order')
def order():
    return render_template('order.html')

@app.route('/place_order', methods=['POST'])
def place_order():
    name = request.form['name']
    phone = request.form['phone']
    address = request.form['address']
    cart_items = []
    total = 0
    if 'cart' in session:
        for item_id in session['cart']:
            item = next((x for x in menu if x['id'] == item_id), None)
            if item:
                cart_items.append(item['name'])
                total += item['price']
    conn = get_db_connection()
    conn.execute('INSERT INTO orders (customer_name, customer_phone, customer_address, order_items, total_price) VALUES (?, ?, ?, ?, ?)',
                 (name, phone, address, ', '.join(cart_items), total))
    conn.commit()
    conn.close()
    session.pop('cart', None)
    return "Заказ оформлен! <a href='/'>Вернуться в меню</a>"

@app.route('/admin')
@requires_auth
def admin():
    conn = get_db_connection()
    orders = conn.execute('SELECT * FROM orders ORDER BY order_date DESC').fetchall()
    conn.close()
    return render_template('admin.html', orders=orders)

@app.route('/update_status/<int:order_id>/<status>')
@requires_auth
def update_status(order_id, status):
    conn = get_db_connection()
    conn.execute('UPDATE orders SET status = ? WHERE id = ?', (status, order_id))
    conn.commit()
    conn.close()
    return redirect('/admin')

@app.route('/logout')
def logout():
    return Response(
        'Вы вышли. <a href="/admin">Войти снова</a>', 401,
        {'WWW-Authenticate': 'Basic realm="Login Required"'})

if __name__ == '__main__':
    init_db()
    app.run(debug=True)

