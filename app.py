import sqlite3
import smtplib
from datetime import datetime
from email.mime.text import MIMEText
from flask import Flask, request, render_template_string, redirect, url_for

app = Flask(__name__)
DB_NAME = "hotel.db"

# Настройки почты Яндекс
SMTP_SERVER = "smtp.yandex.ru"
SMTP_PORT = 465
SMTP_USER = "marsel.arushanov@yandex.ru"
SMTP_PASSWORD = "не крадите пароль"
ADMIN_EMAIL = "marsel.arushanov@yandex.ru"

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS rooms (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT NOT NULL,
                price INTEGER NOT NULL
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                room_id INTEGER NOT NULL,
                guest_name TEXT NOT NULL,
                guest_phone TEXT NOT NULL,
                check_in TEXT NOT NULL,
                check_out TEXT NOT NULL,
                nights INTEGER NOT NULL,
                total_price INTEGER NOT NULL,
                status TEXT DEFAULT 'Новая',
                FOREIGN KEY (room_id) REFERENCES rooms (id)
            )
        """)
        cur.execute("SELECT COUNT(*) FROM rooms")
        if cur.fetchone()[0] == 0:
            cur.executemany(
                "INSERT INTO rooms (name, description, price) VALUES (?, ?, ?)",
                [
                    ("Стандарт 1-местный", "Уютный номер с одной кроватью, рабочим столом и Wi-Fi.", 2500),
                    ("Комфорт 2-местный", "Просторный номер с большой двуспальной кроватью и видом во двор.", 4000),
                    ("Люкс Семейный", "Двухкомнатный номер с гостиной зоной, мини-баром и панорамными окнами.", 6500)
                ]
            )
        conn.commit()

def send_admin_email(booking_info):
    msg = MIMEText(booking_info, "plain", "utf-8")
    msg["Subject"] = "Новая бронь в мини-отеле"
    msg["From"] = SMTP_USER
    msg["To"] = ADMIN_EMAIL

    try:
        with smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT) as server:
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.send_message(msg)
    except Exception as e:
        print(f"Ошибка отправки Email: {e}")

COMMON_CSS = """
<style>
    * { box-sizing: border-box; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; }
    body { margin: 0; background: #f0f2f5; color: #333; }
    .navbar { background: #1a252f; color: white; padding: 15px 30px; display: flex; justify-content: space-between; align-items: center; }
    .navbar-title { font-size: 20px; font-weight: bold; }
    .nav-btn { background: #3498db; color: white; border: none; padding: 8px 16px; border-radius: 6px; cursor: pointer; font-weight: 600; }
    .nav-btn:hover { background: #2980b9; }
    .hero { background: linear-gradient(135deg, #1e3c72, #2a5298); color: white; text-align: center; padding: 35px 20px; }
    .hero h1 { margin: 0 0 10px 0; font-size: 28px; }
    .hero p { margin: 0; opacity: 0.9; }
    .container { max-width: 1000px; margin: 30px auto; padding: 0 20px; }
    .grid { display: grid; grid-template-columns: 1.2fr 1fr; gap: 25px; }
    @media (max-width: 768px) { .grid { grid-template-columns: 1fr; } }
    .card { background: white; border-radius: 12px; padding: 20px; box-shadow: 0 4px 12px rgba(0,0,0,0.06); margin-bottom: 15px; }
    .room-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
    .room-title { font-size: 18px; font-weight: bold; margin: 0; }
    .price-badge { background: #e8f4fd; color: #1e3c72; padding: 5px 12px; border-radius: 20px; font-weight: bold; }
    .form-group { margin-bottom: 15px; }
    .form-group label { display: block; margin-bottom: 5px; font-weight: 600; font-size: 14px; }
    .form-control { width: 100%; padding: 10px; border: 1px solid #ccc; border-radius: 6px; font-size: 15px; }
    .row-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
    .preview-box { background: #f8f9fa; border: 1px solid #dee2e6; padding: 12px; border-radius: 6px; text-align: center; margin-bottom: 15px; font-size: 15px; }
    .submit-btn { width: 100%; background: #27ae60; color: white; border: none; padding: 12px; border-radius: 6px; font-size: 16px; font-weight: bold; cursor: pointer; }
    .submit-btn:hover { background: #219150; }
    .alert-ok { background: #d4edda; color: #155724; padding: 15px; border-radius: 8px; margin-bottom: 20px; border: 1px solid #c3e6cb; }
    .alert-err { background: #f8d7da; color: #721c24; padding: 15px; border-radius: 8px; margin-bottom: 20px; border: 1px solid #f5c6cb; }
    .badge-new { background: #ffc107; color: #000; padding: 3px 8px; border-radius: 4px; font-size: 12px; font-weight: bold; }
    .badge-ok { background: #28a745; color: #fff; padding: 3px 8px; border-radius: 4px; font-size: 12px; font-weight: bold; }
    .btn-sm { padding: 6px 12px; border: none; border-radius: 5px; cursor: pointer; font-weight: 600; color: white; }
    .btn-confirm { background: #28a745; }
    .btn-del { background: #dc3545; }
</style>
"""

INDEX_HTML = """
<!doctype html>
<html lang="ru">
<head>
    <meta charset="utf-8">
    <title>Мини-отель «Айсберг» — Бронирование</title>
    """ + COMMON_CSS + """
</head>
<body>
    <div class="navbar">
        <div class="navbar-title">Мини-отель «Айсберг»</div>
        <button class="nav-btn" onclick="location.href='/admin'">Панель администратора</button>
    </div>

    <div class="hero">
        <h1>Онлайн-бронирование номеров</h1>
        <p>Выберите подходящий номер и даты проживания</p>
    </div>

    <div class="container">
        {% if message %}<div class="alert-ok">{{ message }}</div>{% endif %}
        {% if error %}<div class="alert-err">{{ error }}</div>{% endif %}

        <div class="grid">
            <div>
                <h3 style="margin-top:0;">Наши номера</h3>
                {% for r in rooms %}
                <div class="card">
                    <div class="room-header">
                        <h4 class="room-title">{{ r[1] }}</h4>
                        <span class="price-badge">{{ r[3] }} ₽ / ночь</span>
                    </div>
                    <p style="margin:0; color:#666; font-size:14px;">{{ r[2] }}</p>
                </div>
                {% endfor %}
            </div>

            <div>
                <div class="card">
                    <h3 style="margin-top:0;">Оформить бронь</h3>
                    <form method="post">
                        <div class="form-group">
                            <label>Категория номера</label>
                            <select name="room_id" id="roomSelect" class="form-control" required>
                                {% for r in rooms %}
                                <option value="{{ r[0] }}" data-price="{{ r[3] }}">{{ r[1] }} ({{ r[3] }} ₽/ночь)</option>
                                {% endfor %}
                            </select>
                        </div>
                        <div class="row-2 form-group">
                            <div>
                                <label>Дата заезда</label>
                                <input type="date" name="check_in" id="checkIn" class="form-control" required>
                            </div>
                            <div>
                                <label>Дата выезда</label>
                                <input type="date" name="check_out" id="checkOut" class="form-control" required>
                            </div>
                        </div>
                        <div class="form-group">
                            <label>Ваше имя</label>
                            <input type="text" name="guest_name" class="form-control" placeholder="Иван Иванов" required>
                        </div>
                        <div class="form-group">
                            <label>Телефон</label>
                            <input type="text" name="guest_phone" class="form-control" placeholder="+7 (999) 000-00-00" required>
                        </div>

                        <div class="preview-box" id="pricePreview">
                            Выберите даты для расчета стоимости
                        </div>

                        <button type="submit" class="submit-btn">Забронировать номер</button>
                    </form>
                </div>
            </div>
        </div>
    </div>

    <script>
        const roomSelect = document.getElementById('roomSelect');
        const checkIn = document.getElementById('checkIn');
        const checkOut = document.getElementById('checkOut');
        const pricePreview = document.getElementById('pricePreview');

        function updatePrice() {
            if (checkIn.value && checkOut.value) {
                const d1 = new Date(checkIn.value);
                const d2 = new Date(checkOut.value);
                const nights = Math.ceil((d2 - d1) / (1000 * 60 * 60 * 24));
                const pricePerNight = Number(roomSelect.options[roomSelect.selectedIndex].dataset.price);

                if (nights > 0) {
                    const total = nights * pricePerNight;
                    pricePreview.innerHTML = 'Ночей: <b>' + nights + '</b> | Итого к оплате: <b>' + total.toLocaleString('ru-RU') + ' ₽</b>';
                } else {
                    pricePreview.innerHTML = '<span style="color:#dc3545;">Дата выезда должна быть позже даты заезда</span>';
                }
            }
        }

        roomSelect.addEventListener('change', updatePrice);
        checkIn.addEventListener('change', updatePrice);
        checkOut.addEventListener('change', updatePrice);
    </script>
</body>
</html>
"""

ADMIN_HTML = """
<!doctype html>
<html lang="ru">
<head>
    <meta charset="utf-8">
    <title>Панель администратора — Мини-отель</title>
    """ + COMMON_CSS + """
</head>
<body>
    <div class="navbar">
        <div class="navbar-title">Мини-отель «Айсберг» — Админ-панель</div>
        <button class="nav-btn" onclick="location.href='/'">На сайт бронирования</button>
    </div>

    <div class="container">
        <h3 style="margin-top:0;">Список всех бронирований</h3>
        {% if bookings %}
            {% for b in bookings %}
            <div class="card" style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:15px;">
                <div>
                    <div style="margin-bottom:6px;">
                        <strong style="font-size:17px;">#{{ b[0] }} — {{ b[1] }}</strong>
                        {% if b[8] == 'Подтверждена' %}
                            <span class="badge-ok" style="margin-left:8px;">Подтверждена</span>
                        {% else %}
                            <span class="badge-new" style="margin-left:8px;">Новая</span>
                        {% endif %}
                    </div>
                    <div style="color:#555; font-size:14px; margin-bottom:4px;">
                        Гость: <b>{{ b[2] }}</b> ({{ b[3] }}) | Даты: с <b>{{ b[4] }}</b> по <b>{{ b[5] }}</b>
                    </div>
                    <div style="font-size:14px;">
                        Длительность: <b>{{ b[6] }} ноч.</b> | Итого: <b style="color:#1e3c72;">{{ b[7] }} ₽</b>
                    </div>
                </div>
                <div style="display:flex; gap:8px;">
                    {% if b[8] != 'Подтверждена' %}
                        <button class="btn-sm btn-confirm" onclick="location.href='/admin/confirm/{{ b[0] }}'">Подтвердить</button>
                    {% endif %}
                    <button class="btn-sm btn-del" onclick="location.href='/admin/delete/{{ b[0] }}'">Удалить</button>
                </div>
            </div>
            {% endfor %}
        {% else %}
            <div class="card">Пока нет ни одной брони.</div>
        {% endif %}
    </div>
</body>
</html>
"""

@app.route("/", methods=["GET", "POST"])
def index():
    message, error = None, None
    with sqlite3.connect(DB_NAME) as conn:
        cur = conn.cursor()
        if request.method == "POST":
            room_id = request.form["room_id"]
            check_in = request.form["check_in"]
            check_out = request.form["check_out"]
            guest_name = request.form["guest_name"]
            guest_phone = request.form["guest_phone"]

            d1 = datetime.strptime(check_in, "%Y-%m-%d")
            d2 = datetime.strptime(check_out, "%Y-%m-%d")
            nights = (d2 - d1).days

            if nights <= 0:
                error = "Дата выезда должна быть позже даты заезда."
            else:
                cur.execute("""
                    SELECT COUNT(*) FROM bookings
                    WHERE room_id = ? AND (? < check_out AND ? > check_in)
                """, (room_id, check_in, check_out))
                if cur.fetchone()[0] > 0:
                    error = "На выбранные даты этот номер уже занят. Выберите другие даты или другой номер."
                else:
                    cur.execute("SELECT name, price FROM rooms WHERE id = ?", (room_id,))
                    room_name, price_per_night = cur.fetchone()
                    total_price = nights * price_per_night

                    cur.execute("""
                        INSERT INTO bookings (room_id, guest_name, guest_phone, check_in, check_out, nights, total_price)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (room_id, guest_name, guest_phone, check_in, check_out, nights, total_price))
                    conn.commit()

                    info = (
                        f"Поступила новая бронь на сайте мини-отеля!\n\n"
                        f"Номер: {room_name}\n"
                        f"Гость: {guest_name}\n"
                        f"Телефон: {guest_phone}\n"
                        f"Заезд: {check_in}\n"
                        f"Выезд: {check_out}\n"
                        f"Количество ночей: {nights}\n"
                        f"Итоговая стоимость: {total_price} руб."
                    )
                    send_admin_email(info)
                    message = f"Бронь успешно создана ({nights} ноч., сумма {total_price} ₽)! Уведомление отправлено администратору."

        cur.execute("SELECT * FROM rooms")
        rooms = cur.fetchall()

    return render_template_string(INDEX_HTML, rooms=rooms, message=message, error=error)

@app.route("/admin")
def admin():
    with sqlite3.connect(DB_NAME) as conn:
        cur = conn.cursor()
        cur.execute("""
            SELECT b.id, r.name, b.guest_name, b.guest_phone, b.check_in, b.check_out, b.nights, b.total_price, b.status
            FROM bookings b
            JOIN rooms r ON b.room_id = r.id
            ORDER BY b.id DESC
        """)
        bookings = cur.fetchall()
    return render_template_string(ADMIN_HTML, bookings=bookings)

@app.route("/admin/confirm/<int:booking_id>")
def confirm_booking(booking_id):
    with sqlite3.connect(DB_NAME) as conn:
        cur = conn.cursor()
        cur.execute("UPDATE bookings SET status = 'Подтверждена' WHERE id = ?", (booking_id,))
        conn.commit()
    return redirect(url_for("admin"))

@app.route("/admin/delete/<int:booking_id>")
def delete_booking(booking_id):
    with sqlite3.connect(DB_NAME) as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM bookings WHERE id = ?", (booking_id,))
        conn.commit()
    return redirect(url_for("admin"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)

