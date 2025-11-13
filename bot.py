import telebot
from telebot import types
import sqlite3
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from io import BytesIO
from datetime import datetime

# ==================== CONFIG ====================
TOKEN = '8338630001:AAHbjyWiZb2pOXDN-VuiSV8rpcd2RNDTNOk'
ADMINS = [8432451327]  # Admin Telegram ID
bot = telebot.TeleBot(TOKEN)

# ==================== DATABASE ====================
conn = sqlite3.connect('crm_murojaat.db', check_same_thread=False)
cursor = conn.cursor()
cursor.execute('''
CREATE TABLE IF NOT EXISTS murojaat (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    foydalanuvchi_id INTEGER,
    ism TEXT,
    manzil TEXT,
    mavzu TEXT,
    muammo TEXT,
    talab TEXT,
    dalillar TEXT,
    status TEXT,
    yaratilgan_sana TEXT
)
''')
conn.commit()

# ==================== 45 MAHALLA ====================
mahalla_list = ["Mahalla"] * 45

# ==================== USER DATA ====================
user_data = {}

# ==================== TELEGRAM BOT ====================
@bot.message_handler(commands=['start'])
def start(message):
    bot.send_message(message.chat.id,
        "Salom! Hokimyat murojaat botiga xush kelibsiz.\n"
        "/yarat - yangi murojaat yaratish\n"
        "/holat - murojaat statusini ko‘rish\n"
        "/admin - admin panel (faqat adminlar uchun)")

# --------- Yangi murojaat ---------
@bot.message_handler(commands=['yarat'])
def create_request(message):
    user_data[message.chat.id] = {}
    bot.send_message(message.chat.id, "Ismingizni kiriting:")
    bot.register_next_step_handler(message, get_name)

def get_name(message):
    user_data[message.chat.id]['ism'] = message.text
    choose_mahalla(message)

def choose_mahalla(message):
    markup = types.ReplyKeyboardMarkup(one_time_keyboard=True, row_width=3, resize_keyboard=True)
    buttons = [types.KeyboardButton(name) for name in mahalla_list]
    markup.add(*buttons)
    msg = bot.send_message(message.chat.id, "Iltimos, mahallangizni tanlang:", reply_markup=markup)
    bot.register_next_step_handler(msg, get_selected_mahalla)

def get_selected_mahalla(message):
    if message.text in mahalla_list:
        user_data[message.chat.id]['manzil'] = message.text
        bot.send_message(message.chat.id, f"Siz tanladingiz: {message.text}")
        bot.send_message(message.chat.id, "Mavzu yoki muammo turini kiriting:")
        bot.register_next_step_handler(message, get_subject)
    else:
        bot.send_message(message.chat.id, "Iltimos, ro‘yxatdan mahallani tanlang!")
        choose_mahalla(message)

def get_subject(message):
    user_data[message.chat.id]['mavzu'] = message.text
    bot.send_message(message.chat.id, "Muammo tavsifini yozing:")
    bot.register_next_step_handler(message, get_problem)

def get_problem(message):
    user_data[message.chat.id]['muammo'] = message.text
    bot.send_message(message.chat.id, "Talab yoki so‘rovingizni yozing:")
    bot.register_next_step_handler(message, get_request)

def get_request(message):
    user_data[message.chat.id]['talab'] = message.text
    bot.send_message(message.chat.id, "Qo‘shimcha dalillarni (foto, hujjat, video) ro‘yxatini kiriting:")
    bot.register_next_step_handler(message, get_evidence)

def get_evidence(message):
    user_data[message.chat.id]['dalillar'] = message.text
    save_request(message.chat.id)
    bot.send_message(message.chat.id, "Murojaatingiz yaratildi va PDF shaklida tayyorlandi ✅")

# --------- Saqlash va PDF ---------
def save_request(chat_id):
    data = user_data[chat_id]
    yaratilgan_sana = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    status = "Yangi"

    cursor.execute('''
        INSERT INTO murojaat (foydalanuvchi_id, ism, manzil, mavzu, muammo, talab, dalillar, status, yaratilgan_sana)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (chat_id, data['ism'], data['manzil'], data['mavzu'], data['muammo'], data['talab'], data['dalillar'], status, yaratilgan_sana))
    conn.commit()
    request_id = cursor.lastrowid

    # PDF yaratish BytesIO bilan
    pdf_file = BytesIO()
    c = canvas.Canvas(pdf_file, pagesize=A4)
    c.setFont("Helvetica",12)
    text = c.beginText(40,800)
    text.textLine(f"Murojaat ID: {request_id}")
    text.textLine(f"Status: {status}")
    text.textLine(f"Ism: {data['ism']}")
    text.textLine(f"Mahalla: {data['manzil']}")
    text.textLine(f"Mavzu: {data['mavzu']}")
    text.textLine(f"Muammo tavsifi: {data['muammo']}")
    text.textLine(f"Talab/So‘rov: {data['talab']}")
    text.textLine(f"Dalillar: {data['dalillar']}")
    text.textLine(f"Yaratilgan sana: {yaratilgan_sana}")
    text.textLine("\n--- Advanced Prompt ---")
    text.textLine("Hurmatli [Hokim],")
    text.textLine(f"Yuqoridagi muammo yuzasidan sizdan quyidagi yechimni kutyapman: {data['talab']}")
    text.textLine("Iltimos, murojaatni tez ko‘rib chiqing va javobni taqdim eting.")
    text.textLine("Hurmat bilan, " + data['ism'])
    c.drawText(text)
    c.save()
    pdf_file.seek(0)

    bot.send_document(chat_id, pdf_file, filename=f"murojaat_{request_id}.pdf")

# --------- Holat ---------
@bot.message_handler(commands=['holat'])
def check_status(message):
    cursor.execute('SELECT id, mavzu, status, yaratilgan_sana FROM murojaat WHERE foydalanuvchi_id=?',(message.chat.id,))
    rows = cursor.fetchall()
    if not rows:
        bot.send_message(message.chat.id, "Sizda murojaat yo‘q.")
    else:
        text = "Sizning murojaatlaringiz:\n"
        for r in rows:
            text += f"\nID: {r[0]}, Mavzu: {r[1]}, Status: {r[2]}, Yaratilgan sana: {r[3]}"
        bot.send_message(message.chat.id, text)

# --------- Inline Admin Panel ---------
@bot.message_handler(commands=['admin'])
def admin_panel(message):
    if message.chat.id not in ADMINS:
        bot.send_message(message.chat.id, "Siz admin emassiz!")
        return

    cursor.execute('SELECT id, ism, manzil, mavzu, status FROM murojaat')
    murojaatlar = cursor.fetchall()
    if not murojaatlar:
        bot.send_message(message.chat.id, "Hozircha murojaat yo‘q.")
        return

    for m in murojaatlar:
        markup = types.InlineKeyboardMarkup()
        buttons = [
            types.InlineKeyboardButton("Yangi", callback_data=f"status_{m[0]}_Yangi"),
            types.InlineKeyboardButton("Ko‘rib chiqilmoqda", callback_data=f"status_{m[0]}_Ko'rib chiqilmoqda"),
            types.InlineKeyboardButton("Javob berildi", callback_data=f"status_{m[0]}_Javob berildi")
        ]
        markup.add(*buttons)
        bot.send_message(message.chat.id,
            f"ID: {m[0]}\nIsm: {m[1]}\nMahalla: {m[2]}\nMavzu: {m[3]}\nStatus: {m[4]}",
            reply_markup=markup
        )

@bot.callback_query_handler(func=lambda call: call.data.startswith("status_"))
def callback_status(call):
    if call.chat.id not in ADMINS:
        bot.answer_callback_query(call.id, "Siz admin emassiz!")
        return

    parts = call.data.split("_")
    request_id = int(parts[1])
    new_status = "_".join(parts[2:])

    cursor.execute('UPDATE murojaat SET status=? WHERE id=?', (new_status, request_id))
    conn.commit()

    cursor.execute('SELECT foydalanuvchi_id FROM murojaat WHERE id=?', (request_id,))
    user_id = cursor.fetchone()[0]
    bot.send_message(user_id, f"Sizning murojaatingiz ID {request_id} statusini o‘zgardi: {new_status}")
    bot.edit_message_text(chat_id=call.message.chat.id,
                          message_id=call.message.message_id,
                          text=f"ID: {request_id}\nStatus: {new_status} ✅")

# ==================== RUN BOT ====================
bot.polling(none_stop=True)
