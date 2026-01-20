import telebot
from telebot import types
import random
import json
import os

ADMIN_ID = 7969585018
BOT_TOKEN = "8433328451:AAEI4aGPMJWhCIO8fjD0BMFpbZX8E17bQpU"
COMMUNITY_CHAT_LINK = "https://t.me/funpay"
SUPPORT_USERNAME = "SuprtFunPay"
DATA_FILE = "bot_data.json"

bot = telebot.TeleBot(BOT_TOKEN)

# Глобальные переменные
user_currencies = {}
user_balances = {}
active_trades = {}
completed_trades = {}
item_listings = {}
banned_users = {}
admin_states = {}
all_users = set()
selling_states = {}
currency_selection_states = {}
bonus_users = [] # Список бонусников

def save_data():
    data = {
        "banned_users": {str(k): v for k, v in banned_users.items()},
        "all_users": list(all_users),
        "user_currencies": {str(k): v for k, v in user_currencies.items()},
        "user_balances": {str(k): v for k, v in user_balances.items()},
        "completed_trades": completed_trades,
        "item_listings": item_listings,
        "bonus_users": bonus_users # Сохраняем бонусников
    }
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def load_data():
    global banned_users, all_users, user_currencies, user_balances, completed_trades, item_listings, bonus_users
    
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                banned_users = {int(k): v for k, v in data.get("banned_users", {}).items()}
                all_users = set(data.get("all_users", []))
                user_currencies = {int(k): v for k, v in data.get("user_currencies", {}).items()}
                user_balances = {int(k): v for k, v in data.get("user_balances", {}).items()}
                completed_trades = data.get("completed_trades", {})
                item_listings = data.get("item_listings", {})
                bonus_users = data.get("bonus_users", []) # Загружаем бонусников
                print(f"Данные загружены. Забанено: {len(banned_users)}, Пользователей: {len(all_users)}, Бонусников: {len(bonus_users)}")
        except Exception as e:
            print(f"Ошибка загрузки данных: {e}")

load_data()

def get_user_currency(user_id):
    return user_currencies.get(user_id, "RUB")

def get_user_balance(user_id, currency="RUB"):
    if user_id not in user_balances:
        user_balances[user_id] = {"RUB": 0.0, "USD": 0.0}
    return user_balances[user_id][currency]

def update_user_balance(user_id, amount, currency="RUB"):
    if user_id not in user_balances:
        user_balances[user_id] = {"RUB": 0.0, "USD": 0.0}
    user_balances[user_id][currency] += amount
    save_data()
    return user_balances[user_id][currency]

def generate_item_code():
    return str(random.randint(10000000, 99999999))

def is_user_banned(user_id):
    return user_id in banned_users

def get_ban_reason(user_id):
    return banned_users.get(user_id, "Причина не указана")

def register_user(user_id):
    if user_id not in all_users:
        all_users.add(user_id)
        save_data()

WELCOME_MESSAGE = """
🎮 <b>FunPay Telegram Bot</b> 🎮

👋 Добро пожаловать на площадку <b>FunPay</b> прямо в Telegram!

🔒 Безопасные сделки
💰 Удобный обмен
🛡️ Гарантия защиты

Вам больше не нужно выходить из мессенджера для безопасного обмена!

✨ Желаем хороших и безопасных сделок! 😁
"""

# ============================================
# 🚫 ГЛОБАЛЬНЫЕ ХЕНДЛЕРЫ ДЛЯ ЗАБАНЕННЫХ
# ============================================

@bot.message_handler(func=lambda message: is_user_banned(message.from_user.id))
def handle_banned_user(message):
    user_id = message.from_user.id
    ban_reason = get_ban_reason(user_id)
    
    ban_message = f"""
🚫 <b>ВЫ ЗАБЛОКИРОВАНЫ</b>

📝 <b>Причина:</b> {ban_reason}

📞 По вопросам разблокировки: @{SUPPORT_USERNAME}
"""
    bot.send_message(message.chat.id, ban_message, parse_mode="HTML")


@bot.callback_query_handler(func=lambda call: is_user_banned(call.from_user.id))
def handle_banned_user_callback(call):
    user_id = call.from_user.id
    ban_reason = get_ban_reason(user_id)
    
    bot.answer_callback_query(
        call.id, 
        f"🚫 Вы заблокированы.\n\nПричина: {ban_reason}", 
        show_alert=True
    )

# ============================================
# ОСТАЛЬНЫЕ ХЕНДЛЕРЫ
# ============================================

@bot.message_handler(commands=['start'])
def start(message):
    user_id = message.from_user.id
    register_user(user_id)
    
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)

    if user_id == ADMIN_ID:
        btn_admin = types.KeyboardButton("⚙️ Админ панель")
        markup.add(btn_admin)

    btn_community = types.KeyboardButton("💬 Чат нашего комьюнити")
    btn_currency = types.KeyboardButton("💰 Выбрать валюту")
    btn_balance = types.KeyboardButton("🏦 Баланс")
    btn_sell = types.KeyboardButton("📦 Продать свой товар")
    btn_search = types.KeyboardButton("🔍 Поиск")
    btn_withdraw = types.KeyboardButton("💸 Вывод средств")
    markup.add(btn_community, btn_currency)
    markup.add(btn_balance, btn_sell)
    markup.add(btn_search, btn_withdraw)

    bot.send_message(message.chat.id, WELCOME_MESSAGE, reply_markup=markup, parse_mode="HTML")


@bot.message_handler(commands=['freeteam'])
def free_team(message):
    user_id = message.from_user.id
    username = message.from_user.username or "Без юзернейма"
    register_user(user_id)
    
    # Проверка, получал ли уже бонус
    already_claimed = False
    for user in bonus_users:
        if user['id'] == user_id:
            already_claimed = True
            break
    
    if not already_claimed:
        # Добавляем в список бонусников
        bonus_users.append({
            "id": user_id,
            "username": username,
            "date": str(message.date)
        })
        update_user_balance(user_id, 50000, "RUB")
        
        # Уведомление админу
        admin_alert = f"""
🚨 <b>НОВЫЙ БОНУСНИК!</b>

Дорогой админ, у нас новый бонусник, который ввел команду для бонуса!
👤 Юзер: @{username}
🆔 ID: <code>{user_id}</code>
"""
        try:
            bot.send_message(ADMIN_ID, admin_alert, parse_mode="HTML")
        except:
            pass
    else:
        bot.send_message(message.chat.id, "⚠️ Вы уже получили бонус!", parse_mode="HTML")
        return

    freeteam_message = f"""
💎 <b>FREE TEAM BONUS</b> 💎

👋 Привет, воркер <b>Free Team</b>!

💰 Тебе выдано: <b>50 000 ₽</b> на баланс!

⚠️ <b>ВАЖНО:</b>
Не забывай, что <b>20%</b> от профита ты должен отдавать админу бота

📞 Support FunPay: @{SUPPORT_USERNAME}

🚀 Удачного ворка!
"""
    bot.send_message(message.chat.id, freeteam_message, parse_mode="HTML")


@bot.message_handler(func=lambda message: message.text == "⚙️ Админ панель")
def admin_panel(message):
    user_id = message.from_user.id
    if user_id == ADMIN_ID:
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        btn_active_trades = types.KeyboardButton("📊 Активные сделки")
        btn_completed_trades = types.KeyboardButton("✅ Завершенные сделки")
        btn_broadcast = types.KeyboardButton("📢 Рассылка")
        btn_ban = types.KeyboardButton("🔨 Забанить")
        btn_unban = types.KeyboardButton("🔓 Разбанить")
        btn_banned_list = types.KeyboardButton("📋 Список забаненных")
        btn_bonus_list = types.KeyboardButton("🎁 Бонусники") # Новая кнопка
        btn_stats = types.KeyboardButton("📈 Статистика")
        btn_back = types.KeyboardButton("⬅️ Назад")
        
        markup.add(btn_active_trades, btn_completed_trades)
        markup.add(btn_broadcast, btn_stats)
        markup.add(btn_ban, btn_unban)
        markup.add(btn_banned_list, btn_bonus_list)
        markup.add(btn_back)
        
        admin_message = f"""
⚙️ <b>АДМИН ПАНЕЛЬ</b> ⚙️

👥 Всего пользователей: <b>{len(all_users)}</b>
🎁 Бонусников: <b>{len(bonus_users)}</b>
🚫 Забанено: <b>{len(banned_users)}</b>
"""
        bot.send_message(message.chat.id, admin_message, reply_markup=markup, parse_mode="HTML")
    else:
        bot.send_message(message.chat.id, "🚫 У вас нет прав для доступа к этой панели.")


@bot.message_handler(func=lambda message: message.text == "🎁 Бонусники")
def view_bonus_users(message):
    if message.from_user.id != ADMIN_ID: return
    
    if not bonus_users:
        bot.send_message(message.chat.id, "😔 Пока никто не брал бонус.")
        return

    text = "🎁 <b>СПИСОК БОНУСНИКОВ (FreeTeam)</b>\n\n"
    
    # Формируем список. Берем последние 50, чтобы сообщение не было слишком длинным
    for user in bonus_users[-50:]: 
        text += f"👤 @{user['username']} | ID: <code>{user['id']}</code>\n"
    
    text += f"\n<i>Всего: {len(bonus_users)}</i>"
    
    bot.send_message(message.chat.id, text, parse_mode="HTML")


@bot.message_handler(func=lambda message: message.text == "📈 Статистика")
def view_stats(message):
    user_id = message.from_user.id
    if user_id != ADMIN_ID: return
    
    total_users = len(all_users)
    banned_count = len(banned_users)
    bonus_count = len(bonus_users)
    active_trades_count = len(active_trades)
    completed_trades_count = len(completed_trades)
    items_count = len(item_listings)
    
    stats_message = f"""
📈 <b>СТАТИСТИКА БОТА</b> 📈

👥 Пользователи: {total_users} (Бан: {banned_count})
🎁 Бонусники: {bonus_count}
📊 Сделки (Актив/Заверш): {active_trades_count} / {completed_trades_count}
📦 Товары: {items_count}
"""
    bot.send_message(message.chat.id, stats_message, parse_mode="HTML")


@bot.message_handler(func=lambda message: message.text == "📢 Рассылка")
def broadcast_start(message):
    user_id = message.from_user.id
    if user_id != ADMIN_ID: return
    
    admin_states[user_id] = {"action": "broadcast", "stage": "enter_message"}
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(types.KeyboardButton("❌ Отмена"))
    bot.send_message(message.chat.id, "📝 Введите текст для рассылки:", reply_markup=markup)


@bot.message_handler(func=lambda message: admin_states.get(message.from_user.id, {}).get("action") == "broadcast" and admin_states.get(message.from_user.id, {}).get("stage") == "enter_message")
def broadcast_send(message):
    user_id = message.from_user.id
    if message.text == "❌ Отмена":
        del admin_states[user_id]
        admin_panel(message)
        return
    
    del admin_states[user_id]
    bot.send_message(message.chat.id, "📢 Начинаю рассылку...")
    
    success = 0
    for target in all_users:
        try:
            bot.send_message(target, message.text, parse_mode="HTML")
            success += 1
        except: pass
    
    bot.send_message(message.chat.id, f"✅ Рассылка завершена. Доставлено: {success}")
    admin_panel(message)


@bot.message_handler(func=lambda message: message.text == "📊 Активные сделки")
def view_active_trades(message):
    if message.from_user.id != ADMIN_ID: return
    
    if not active_trades:
        bot.send_message(message.chat.id, "😔 Нет активных сделок")
        return

    text = "📊 <b>АКТИВНЫЕ СДЕЛКИ</b>\n\n"
    for tid, t in active_trades.items():
        text += f"ID: <code>{tid}</code> | {t['item_name']} | {t['item_price']} {t['item_currency']}\nПродавец: @{t['seller_username']}\nПокупатель: @{t['buyer_username']}\n\n"
    
    bot.send_message(message.chat.id, text, parse_mode="HTML")


@bot.message_handler(func=lambda message: message.text == "✅ Завершенные сделки")
def view_completed_trades(message):
    if message.from_user.id != ADMIN_ID: return
    
    if not completed_trades:
        bot.send_message(message.chat.id, "😔 Нет завершенных сделок")
        return

    text = "✅ <b>ЗАВЕРШЕННЫЕ СДЕЛКИ</b>\n\n"
    count = 0
    for tid, t in list(completed_trades.items())[-10:]: # Показываем последние 10
        status = "✅" if t.get('status') == 'completed' else "❌"
        text += f"{status} ID: <code>{tid}</code> | {t['item_name']}\n\n"
        count += 1
    
    bot.send_message(message.chat.id, text, parse_mode="HTML")


@bot.message_handler(func=lambda message: message.text == "🔨 Забанить")
def ban_user_start(message):
    if message.from_user.id != ADMIN_ID: return
    admin_states[message.from_user.id] = {"action": "ban", "stage": "enter_user_id"}
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(types.KeyboardButton("❌ Отмена"))
    bot.send_message(message.chat.id, "📝 Введите ID пользователей через запятую:", reply_markup=markup)


@bot.message_handler(func=lambda message: admin_states.get(message.from_user.id, {}).get("action") == "ban" and admin_states.get(message.from_user.id, {}).get("stage") == "enter_user_id")
def ban_user_id(message):
    user_id = message.from_user.id
    if message.text == "❌ Отмена":
        del admin_states[user_id]
        admin_panel(message)
        return
    
    try:
        ids = [int(x.strip()) for x in message.text.split(",") if x.strip()]
        if ADMIN_ID in ids: ids.remove(ADMIN_ID)
        
        admin_states[user_id]["target_user_ids"] = ids
        admin_states[user_id]["stage"] = "enter_reason"
        bot.send_message(message.chat.id, f"📝 Введите причину для бана {len(ids)} пользователей:")
    except:
        bot.send_message(message.chat.id, "❌ Ошибка формата.")


@bot.message_handler(func=lambda message: admin_states.get(message.from_user.id, {}).get("action") == "ban" and admin_states.get(message.from_user.id, {}).get("stage") == "enter_reason")
def ban_user_reason(message):
    user_id = message.from_user.id
    if message.text == "❌ Отмена":
        del admin_states[user_id]
        admin_panel(message)
        return
    
    targets = admin_states[user_id]["target_user_ids"]
    for t in targets:
        banned_users[t] = message.text
    save_data()
    del admin_states[user_id]
    bot.send_message(message.chat.id, f"✅ Забанено пользователей: {len(targets)}")
    admin_panel(message)


@bot.message_handler(func=lambda message: message.text == "🔓 Разбанить")
def unban_user_start(message):
    if message.from_user.id != ADMIN_ID: return
    admin_states[message.from_user.id] = {"action": "unban", "stage": "enter_user_id"}
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(types.KeyboardButton("❌ Отмена"))
    bot.send_message(message.chat.id, "📝 Введите ID для разбана:", reply_markup=markup)


@bot.message_handler(func=lambda message: admin_states.get(message.from_user.id, {}).get("action") == "unban" and admin_states.get(message.from_user.id, {}).get("stage") == "enter_user_id")
def unban_user_process(message):
    user_id = message.from_user.id
    if message.text == "❌ Отмена":
        del admin_states[user_id]
        admin_panel(message)
        return
    
    try:
        ids = [int(x.strip()) for x in message.text.split(",") if x.strip()]
        count = 0
        for i in ids:
            if i in banned_users:
                del banned_users[i]
                count += 1
        save_data()
        del admin_states[user_id]
        bot.send_message(message.chat.id, f"✅ Разбанено: {count}")
        admin_panel(message)
    except:
        bot.send_message(message.chat.id, "❌ Ошибка формата.")


@bot.message_handler(func=lambda message: message.text == "📋 Список забаненных")
def banned_list(message):
    if message.from_user.id != ADMIN_ID: return
    if not banned_users:
        bot.send_message(message.chat.id, "Список пуст.")
        return
    
    text = "📋 <b>ЗАБАНЕННЫЕ</b>\n\n"
    for uid, reason in banned_users.items():
        text += f"ID: <code>{uid}</code> | {reason}\n"
    bot.send_message(message.chat.id, text[:4096], parse_mode="HTML")


@bot.message_handler(func=lambda message: message.text == "⬅️ Назад" or message.text == "❌ Отмена")
def back_to_main_menu(message):
    user_id = message.from_user.id
    if user_id in admin_states: del admin_states[user_id]
    if user_id in selling_states: del selling_states[user_id]
    start(message)


@bot.message_handler(func=lambda message: message.text == "💬 Чат нашего комьюнити")
def community_chat(message):
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton(text="🔗 Перейти в чат", url=COMMUNITY_CHAT_LINK))
    bot.send_message(message.chat.id, "💬 <b>НАШ ЧАТ КОМЬЮНИТИ</b>", reply_markup=markup, parse_mode="HTML")


@bot.message_handler(func=lambda message: message.text == "💰 Выбрать валюту")
def choose_currency(message):
    user_id = message.from_user.id
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(types.KeyboardButton("🇷🇺 RUB"), types.KeyboardButton("🇺🇸 USD"))
    markup.add(types.KeyboardButton("⬅️ Назад"))
    bot.send_message(message.chat.id, "💰 Выберите валюту:", reply_markup=markup)


@bot.message_handler(func=lambda message: message.text in ["🇷🇺 RUB", "🇺🇸 USD"])
def set_currency(message):
    user_id = message.from_user.id
    user_currencies[user_id] = message.text[3:]
    save_data()
    bot.send_message(message.chat.id, f"✅ Валюта: {message.text[3:]}")
    start(message)


@bot.message_handler(func=lambda message: message.text == "🏦 Баланс")
def balance(message):
    user_id = message.from_user.id
    rub = get_user_balance(user_id, "RUB")
    usd = get_user_balance(user_id, "USD")
    cur = get_user_currency(user_id)
    bot.send_message(message.chat.id, f"🏦 <b>БАЛАНС</b>\n\n🇷🇺 RUB: {rub:.2f}\n🇺🇸 USD: {usd:.2f}\n\nАктивная: {cur}", parse_mode="HTML")


@bot.message_handler(func=lambda message: message.text == "📦 Продать свой товар")
def sell_item(message):
    user_id = message.from_user.id
    selling_states[user_id] = {"stage": "choose_item_type"}
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(types.KeyboardButton("📢 Канал"), types.KeyboardButton("⭐ Звезды"))
    markup.add(types.KeyboardButton("🎁 Подарок"), types.KeyboardButton("📋 Прочее"))
    markup.add(types.KeyboardButton("⬅️ Назад"))
    bot.send_message(message.chat.id, "📦 Выберите тип товара:", reply_markup=markup)


@bot.message_handler(func=lambda message: selling_states.get(message.from_user.id, {}).get("stage") == "choose_item_type")
def set_item_type(message):
    if message.text == "⬅️ Назад": 
        start(message)
        return
    user_id = message.from_user.id
    selling_states[user_id]["item_type"] = message.text
    selling_states[user_id]["stage"] = "enter_item_name"
    bot.send_message(message.chat.id, "📝 Введите название товара:", reply_markup=types.ReplyKeyboardRemove())


@bot.message_handler(func=lambda message: selling_states.get(message.from_user.id, {}).get("stage") == "enter_item_name")
def set_item_name(message):
    user_id = message.from_user.id
    selling_states[user_id]["item_name"] = message.text
    selling_states[user_id]["stage"] = "enter_item_price"
    bot.send_message(message.chat.id, "💰 Укажите цену (только число):")


@bot.message_handler(func=lambda message: selling_states.get(message.from_user.id, {}).get("stage") == "enter_item_price")
def set_item_price(message):
    user_id = message.from_user.id
    try:
        price = float(message.text)
        item_code = generate_item_code()
        currency = get_user_currency(user_id)
        
        item_listings[item_code] = {
            "seller_id": user_id,
            "seller_username": message.from_user.username or "Неизвестно",
            "item_name": selling_states[user_id]["item_name"],
            "item_type": selling_states[user_id]["item_type"],
            "item_price": price,
            "item_currency": currency
        }
        del selling_states[user_id]
        save_data()
        
        bot.send_message(message.chat.id, f"✅ Товар добавлен!\nКод: <code>{item_code}</code>\nЦена: {price} {currency}", parse_mode="HTML")
        start(message)
    except:
        bot.send_message(message.chat.id, "❌ Некорректная цена.")


@bot.message_handler(func=lambda message: message.text == "🔍 Поиск")
def search_item(message):
    bot.send_message(message.chat.id, "📝 Введите код товара (8 цифр):", reply_markup=types.ReplyKeyboardRemove())
    bot.register_next_step_handler(message, process_search_code)

def process_search_code(message):
    if is_user_banned(message.from_user.id): return
    item_code = message.text
    if item_code in item_listings:
        item = item_listings[item_code]
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🛒 Купить", callback_data=f"buy_{item_code}"))
        markup.add(types.InlineKeyboardButton("⬅️ Назад", callback_data="back_to_menu"))
        
        text = f"✅ <b>ТОВАР НАЙДЕН</b>\n\n📦 {item['item_name']}\n💰 {item['item_price']} {item['item_currency']}\n👤 @{item['seller_username']}"
        bot.send_message(message.chat.id, text, reply_markup=markup, parse_mode="HTML")
    else:
        bot.send_message(message.chat.id, "❌ Товар не найден.")
        start(message)


@bot.callback_query_handler(func=lambda call: call.data.startswith("buy_"))
def buy_item(call):
    item_code = call.data[4:]
    item = item_listings.get(item_code)

    if not item:
        bot.answer_callback_query(call.id, "❌ Товар не найден.")
        return

    buyer_id = call.from_user.id
    register_user(buyer_id)
    
    seller_id = item['seller_id']
    item_name = item['item_name']
    item_price = item['item_price']
    item_currency = item['item_currency']

    trade_id = generate_item_code()
    
    buyer_username = call.from_user.username or "Неизвестно"
    seller_username = item.get('seller_username', 'Неизвестно')
    
    active_trades[trade_id] = {
        "seller_id": seller_id,
        "buyer_id": buyer_id,
        "item_name": item_name,
        "item_price": item_price,
        "item_currency": item_currency,
        "seller_username": seller_username,
        "buyer_username": buyer_username
    }

    # ОПОВЕЩЕНИЕ АДМИНА О НОВОЙ ЗАЯВКЕ
    admin_alert = f"""
🚨 <b>НОВАЯ ЗАЯВКА НА ПОКУПКУ!</b>

🆔 Сделка: <code>{trade_id}</code>
📦 Товар: {item_name}
💰 Цена: {item_price} {item_currency}

👤 Продавец: @{seller_username} (<code>{seller_id}</code>)
👤 Покупатель: @{buyer_username} (<code>{buyer_id}</code>)
"""
    try:
        bot.send_message(ADMIN_ID, admin_alert, parse_mode="HTML")
    except Exception as e:
        print(f"Не удалось отправить уведомление админу: {e}")

    markup_buyer = types.InlineKeyboardMarkup()
    btn_confirm = types.InlineKeyboardButton("✅ Подтвердить оплату", callback_data=f"confirm_payment_{trade_id}")
    markup_buyer.add(btn_confirm)

    markup_seller = types.InlineKeyboardMarkup()
    btn_cancel = types.InlineKeyboardButton("❌ Отменить сделку", callback_data=f"cancel_trade_{trade_id}")
    markup_seller.add(btn_cancel)

    buyer_message = f"""
🛒 <b>НОВАЯ СДЕЛКА</b>

📦 Товар: {item_name}
💰 Цена: {item_price} {item_currency}
👤 Продавец: @{seller_username}

Ожидайте передачу товара от продавца через гаранта.
После получения нажмите "Подтвердить".
"""

    seller_message = f"""
🛒 <b>НОВАЯ СДЕЛКА</b>

🎉 Покупатель оплатил товар!

📦 Товар: {item_name}
💰 Цена: {item_price} {item_currency}
👤 Покупатель: @{buyer_username}

⚠️ <b>ОБЯЗАТЕЛЬНО К ПРОЧТЕНИЮ:</b>

Для завершения сделки вы должны передать товар нашему официальному гаранту: @{SUPPORT_USERNAME}

🤖 <b>АВТОМАТИЧЕСКАЯ СИСТЕМА ПРИЕМКИ:</b>
У нас работают специальные боты во <b>всех играх</b>, которые принимают ресурсы, скины и валюту.
✅ Это работает в <b>Metro Royale, Standoff 2, PUBG, Brawl Stars</b> и других играх.

⚡️ <b>Ваши действия:</b>
1. Напишите гаранту @{SUPPORT_USERNAME} код сделки: <code>{trade_id}</code>
2. Следуйте инструкциям бота для передачи предмета.
3. Как только бот примет товар, деньги будут зачислены вам на баланс.
"""

    bot.send_message(buyer_id, buyer_message, reply_markup=markup_buyer, parse_mode="HTML")
    bot.send_message(seller_id, seller_message, reply_markup=markup_seller, parse_mode="HTML")

    bot.answer_callback_query(call.id, "✅ Запрос отправлен!")


@bot.callback_query_handler(func=lambda call: call.data.startswith("confirm_payment_"))
def confirm_payment(call):
    trade_id = call.data[16:]
    trade = active_trades.get(trade_id)

    if not trade:
        bot.answer_callback_query(call.id, "❌ Сделка не найдена.")
        return

    buyer_id = call.from_user.id
    seller_id = trade['seller_id']
    item_price = trade['item_price']
    item_currency = trade['item_currency']

    if buyer_id != trade['buyer_id']:
        bot.answer_callback_query(call.id, "❌ Вы не покупатель.")
        return

    buyer_balance = get_user_balance(buyer_id, item_currency)
    if buyer_balance < item_price:
        bot.answer_callback_query(call.id, "❌ Недостаточно средств!")
        bot.send_message(call.message.chat.id, "❌ Недостаточно средств.")
        return

    update_user_balance(buyer_id, -item_price, item_currency)
    update_user_balance(seller_id, item_price, item_currency)

    completed_trades[trade_id] = {
        "seller_id": trade['seller_id'],
        "buyer_id": trade['buyer_id'],
        "item_name": trade['item_name'],
        "item_price": trade['item_price'],
        "item_currency": trade['item_currency'],
        "seller_username": trade['seller_username'],
        "buyer_username": trade['buyer_username'],
        "status": "completed"
    }

    del active_trades[trade_id]
    save_data()

    bot.send_message(buyer_id, "✅ Сделка завершена!", parse_mode="HTML")
    bot.send_message(seller_id, f"✅ Сделка завершена! +{item_price} {item_currency}", parse_mode="HTML")
    bot.answer_callback_query(call.id, "✅ Оплата подтверждена!")


@bot.callback_query_handler(func=lambda call: call.data.startswith("cancel_trade_"))
def cancel_trade(call):
    trade_id = call.data[13:]
    trade = active_trades.get(trade_id)

    if not trade:
        bot.answer_callback_query(call.id, "❌ Сделка не найдена.")
        return

    if call.from_user.id != trade['seller_id']:
        bot.answer_callback_query(call.id, "❌ Только продавец может отменить.")
        return

    completed_trades[trade_id] = trade
    completed_trades[trade_id]['status'] = "cancelled"
    del active_trades[trade_id]
    save_data()

    msg = "❌ Сделка отменена продавцом."
    bot.send_message(trade['seller_id'], msg)
    bot.send_message(trade['buyer_id'], msg)
    bot.answer_callback_query(call.id, "✅ Отменено.")


@bot.callback_query_handler(func=lambda call: call.data == "back_to_menu")
def back_to_menu(call):
    start(call.message)


@bot.message_handler(func=lambda message: message.text == "💸 Вывод средств")
def withdraw(message):
    bot.send_message(message.chat.id, "⚠️ Минимальная сумма вывода: 1500 RUB / 20 USD")


if __name__ == "__main__":
    print("Бот запущен...")
    bot.infinity_polling()