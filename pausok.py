#!/usr/bin/env python3
import json
import random
import time
import threading
import urllib.request
import urllib.parse
from datetime import datetime, timedelta
import hashlib
import os
import sys

TOKEN = "8443352730:AAE1IccGDAPbYx5usmT7rOpmuC87ybZIUfw"
ADMIN_ID = 8443023607  # Твой ID

# ==================== БАЗЫ ДАННЫХ ====================
GAMES_FILE = "mafia_games.json"
PROFILES_FILE = "mafia_profiles.json"
PROMO_FILE = "mafia_promocodes.json"

# Инициализация файлов
for file in [GAMES_FILE, PROFILES_FILE, PROMO_FILE]:
    if not os.path.exists(file):
        with open(file, "w") as f:
            json.dump({}, f)

# Загрузка данных
def load_json(file):
    try:
        with open(file, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {}

def save_json(file, data):
    with open(file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

# Глобальные переменные
games = load_json(GAMES_FILE)
player_profiles = load_json(PROFILES_FILE)
promo_codes = load_json(PROMO_FILE)
night_actions = {}
votes = {}
game_timers = {}

# Вспомогательная функция для отображения Юзернеймов
def get_name(user_id):
    uid = str(user_id)
    if uid in player_profiles:
        prof = player_profiles[uid]
        if prof.get("username"):
            return f"@{prof['username']}"
    return f"Игрок {uid}"

# ==================== 45 РОЛЕЙ С СПОСОБНОСТЯМИ ====================
ROLES = {
    # Мафия
    "Мафия": {"desc": "🔪 Основной убийца. Ночью убивает вместе с напарником.", "team": "mafia", "price": 500},
    "Мафия 2": {"desc": "🔪 Второй убийца. Координирует действия с мафией.", "team": "mafia", "price": 500},
    "Дон мафии": {"desc": "👑 Глава мафии. Проверяет, комиссар ли игрок.", "team": "mafia", "price": 1500},
    "Консильери": {"desc": "🎩 Советник мафии. Знает одного мирного жителя.", "team": "mafia", "price": 1200},
    
    # Силы порядка
    "Комиссар": {"desc": "👮 Проверяет игроков на принадлежность к мафии.", "team": "town", "price": 1000},
    "Сержант": {"desc": "🛡️ Помощник комиссара. Знает кто комиссар.", "team": "town", "price": 800},
    "Детектив": {"desc": "🔍 Один раз может узнать точную роль любого игрока.", "team": "town", "price": 1300},
    
    # Лечебные
    "Доктор": {"desc": "🏥 Лечит одного игрока от смертельной раны.", "team": "town", "price": 900},
    "Санитар": {"desc": "🚑 Один раз может воскресить убитого игрока.", "team": "town", "price": 1100},
    "Аптекарь": {"desc": "💊 Знает кто доктор. Может защитить его одну ночь.", "team": "town", "price": 750},
    "Психолог": {"desc": "🧠 Снимает эффекты блокировки, культа, вампиризма.", "town": "town", "price": 950},
    
    # Мирные жители
    "Мирный житель": {"desc": "👤 Обычный горожанин. Выявляет мафию голосованием.", "team": "town", "price": 0},
    "Мирный житель 2": {"desc": "👤 Второй мирный житель. Наблюдателен.", "team": "town", "price": 0},
    "Телохранитель": {"desc": "💂 Может защитить игрока, пожертвовав собой.", "team": "town", "price": 850},
    "Свидетель": {"desc": "👁️ Видит кто кого посещал ночью (только факт).", "team": "town", "price": 700},
    "Журналист": {"desc": "📰 Может задать один вопрос 'да/нет' днём.", "team": "town", "price": 600},
    "Судья": {"desc": "⚖️ Голос считается за два голоса.", "team": "town", "price": 1400},
    "Анархист": {"desc": "⚫ Может отменить голосование один раз за игру.", "team": "town", "price": 950},
    "Патриот": {"desc": "🇷🇺 Если мафия победила, но он жив - побеждает город.", "team": "town", "price": 1600},
    "Фермер": {"desc": "🌾 Если его убьют, следующий день длится в 2 раза дольше.", "team": "town", "price": 650},
    "Охотник на вампиров": {"desc": "🧛‍♂️ Знает кто вампир с начала игры.", "team": "town", "price": 1250},
    "Экзорцист": {"desc": "🙏 Может изгнать культиста.", "team": "town", "price": 1150},
    "Священник": {"desc": "⛪ Защищает от обращения в культ.", "team": "town", "price": 800},
    
    # Нейтральные/злые
    "Маньяк": {"desc": "🔪 Каждую ночь убивает одного игрока.", "team": "neutral", "price": 1200},
    "Культист": {"desc": "👤 Обращает игроков в культистов.", "team": "neutral", "price": 1350},
    "Проститутка": {"desc": "💋 Ночью блокирует способность любого игрока.", "team": "neutral", "price": 900},
    "Вампир": {"desc": "🧛 Кусает игроков. Укушенный станет вампиром через 2 ночи.", "team": "neutral", "price": 2000},
    "Самозванец": {"desc": "🎭 Выдаёт себя за комиссара.", "team": "neutral", "price": 1100},
    "Шпион": {"desc": "🕵️‍♂️ Знает всех мафиози, но мафия не знает его.", "team": "neutral", "price": 1800},
    "Двойной агент": {"desc": "🦹‍♂️ Знает одного мафиози, но мафия считает его своим.", "team": "neutral", "price": 1450},
    "Трикстер": {"desc": "🃏 Может поменять роли двух игроков на одну ночь.", "team": "neutral", "price": 1550},
    "Иллюзионист": {"desc": "🎩 Подменяет цель ночного действия другого игрока.", "team": "neutral", "price": 1300},
    "Алхимик": {"desc": "⚗️ Может создать зелье: лечение, проверка или убийство (1 раз).", "team": "neutral", "price": 2200},
    "Хакер": {"desc": "💻 Может подделать результат проверки комиссара/дона.", "team": "neutral", "price": 1600},
    "Оборотень": {"desc": "🐺 Первые две ночи - мирный, потом становится маньяком.", "team": "neutral", "price": 1700},
    "Некромант": {"desc": "💀 Может говорить с мёртвыми игроками.", "team": "neutral", "price": 2500},
    "Дипломат": {"desc": "🤝 Может остановить игру на 1 минуту для переговоров.", "team": "neutral", "price": 950},
    "Торговец": {"desc": "💰 Может продать информацию о роли.", "team": "neutral", "price": 1400},
    "Клоун": {"desc": "🤡 Если его убьют, игра заканчивается ничьей.", "team": "neutral", "price": 1900},
    "Пророк": {"desc": "🔮 Знает кто умрёт следующей ночью.", "team": "neutral", "price": 1650},
    "Сектант": {"desc": "👥 Знает всех культистов.", "team": "neutral", "price": 1250},
    "Лжепророк": {"desc": "🎭 Может объявить ложную проверку любого игрока.", "team": "neutral", "price": 1100},
    "Ангел-хранитель": {"desc": "👼 Автоматически защищает случайного игрока каждую ночь.", "team": "neutral", "price": 2100},
    "Демон": {"desc": "😈 Может совратить игрока: тот будет голосовать как хочет демон.", "team": "neutral", "price": 1850},
    "Ассасин": {"desc": "🗡️ Может убить игрока днём, но тогда все узнают, что он ассасин.", "team": "neutral", "price": 2300},
    "Бессмертный": {"desc": "☠️ Может выжить после одного убийства.", "team": "neutral", "price": 3000},
    "Хозяин ночи": {"desc": "🌃 Ночью видит всех, кто действует.", "team": "neutral", "price": 1950},
    "Плачущий": {"desc": "😭 Если его исключили, следующий день отменяется.", "team": "neutral", "price": 1150},
    "Шут": {"desc": "🃏 Если его исключили днём, он выбирает следующую жертву.", "team": "neutral", "price": 1350},
    "Тень": {"desc": "👤 Невозможно отследить ночные посещения.", "team": "neutral", "price": 1750},
    "Голем": {"desc": "🗿 Имеет 2 жизни. Требуется убить дважды.", "team": "neutral", "price": 2800},
    "Хрономант": {"desc": "⏳ Может добавить/убрать 30 секунд к любой фазе.", "team": "neutral", "price": 2400},
    "Миротворец": {"desc": "🕊️ Может отменить все ночные убийства один раз.", "team": "neutral", "price": 2050},
    "Диктатор": {"desc": "👑 Может назначить исключение без голосования (1 раз).", "team": "neutral", "price": 2600},
}

# ==================== СИСТЕМА ПРОФИЛЕЙ ====================
def get_profile(user_id, username=""):
    uid = str(user_id)
    if uid not in player_profiles:
        player_profiles[uid] = {
            "username": username or f"Player_{uid}",
            "coins": 100,
            "level": 1,
            "exp": 0,
            "games_played": 0,
            "games_won": 0,
            "favorite_role": "Мирный житель",
            "inventory": ["Мирный житель"],
            "role_stats": {},
            "created": datetime.now().isoformat(),
            "last_active": datetime.now().isoformat()
        }
        save_json(PROFILES_FILE, player_profiles)
    
    player_profiles[uid]["last_active"] = datetime.now().isoformat()
    return player_profiles[uid]

def update_profile(user_id, updates):
    profile = get_profile(user_id)
    profile.update(updates)
    save_json(PROFILES_FILE, player_profiles)

def add_coins(user_id, amount, reason=""):
    profile = get_profile(user_id)
    profile["coins"] = max(0, profile["coins"] + amount)
    save_json(PROFILES_FILE, player_profiles)
    return profile["coins"]

def add_exp(user_id, exp_amount):
    profile = get_profile(user_id)
    profile["exp"] += exp_amount
    
    exp_needed = profile["level"] * 100
    while profile["exp"] >= exp_needed:
        profile["level"] += 1
        profile["exp"] -= exp_needed
        add_coins(user_id, 50, f"Level up to {profile['level']}")
        exp_needed = profile["level"] * 100
    
    save_json(PROFILES_FILE, player_profiles)
    return profile["level"]

# ==================== ПРОМОКОДЫ ====================
def create_promo_code(creator_id, coins_amount, uses=1, expires_hours=24):
    code = hashlib.md5(f"{creator_id}{time.time()}{random.random()}".encode()).hexdigest()[:8].upper()
    
    promo_codes[code] = {
        "creator": creator_id,
        "coins": coins_amount,
        "max_uses": uses,
        "used": 0,
        "created": datetime.now().isoformat(),
        "expires": (datetime.now() + timedelta(hours=expires_hours)).isoformat(),
        "users_activated": []
    }
    
    save_json(PROMO_FILE, promo_codes)
    return code

def activate_promo(user_id, code):
    code = code.upper().strip()
    
    if code not in promo_codes:
        return False, "❌ Промокод не найден"
    
    promo = promo_codes[code]
    
    expires = datetime.fromisoformat(promo["expires"])
    if expires < datetime.now():
        del promo_codes[code]
        save_json(PROMO_FILE, promo_codes)
        return False, "❌ Промокод истёк"
    
    if promo["used"] >= promo["max_uses"]:
        return False, "❌ Промокод уже использован"
    
    if user_id in promo["users_activated"]:
        return False, "❌ Вы уже активировали этот промокод"
    
    promo["used"] += 1
    promo["users_activated"].append(user_id)
    add_coins(user_id, promo["coins"], f"Promo {code}")
    
    save_json(PROMO_FILE, promo_codes)
    return True, f"✅ Активирован промокод {code}! +{promo['coins']} 🪙"

# ==================== МАГАЗИН ====================
def buy_role(user_id, role_name):
    if role_name not in ROLES:
        return False, "❌ Такой роли не существует"
    
    profile = get_profile(user_id)
    
    if role_name in profile["inventory"]:
        return False, "❌ У вас уже есть эта роль"
    
    price = ROLES[role_name]["price"]
    
    if profile["coins"] < price:
        return False, f"❌ Недостаточно коинов. Нужно {price} 🪙"
    
    profile["coins"] -= price
    profile["inventory"].append(role_name)
    save_json(PROFILES_FILE, player_profiles)
    
    return True, f"✅ Куплена роль {role_name} за {price} 🪙!"

# ==================== API ФУНКЦИИ ====================
def bot_api(method, params=None):
    try:
        url = f"https://api.telegram.org/bot{TOKEN}/{method}"
        if params:
            if 'reply_markup' in params:
                params['reply_markup'] = json.dumps(params['reply_markup'])
            data = urllib.parse.urlencode(params, doseq=True).encode()
            req = urllib.request.Request(url, data=data, 
                headers={'Content-Type': 'application/x-www-form-urlencoded'})
        else:
            req = urllib.request.Request(url)
        
        response = urllib.request.urlopen(req, timeout=10)
        return json.loads(response.read().decode())
    except Exception as e:
        print(f"API Error {method}: {e}")
        return {"ok": False}

def send(chat_id, text, markup=None):
    params = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True
    }
    if markup:
        params["reply_markup"] = markup
    return bot_api("sendMessage", params)

def edit(chat_id, msg_id, text, markup=None):
    params = {
        "chat_id": chat_id,
        "message_id": msg_id,
        "text": text,
        "parse_mode": "HTML"
    }
    if markup:
        params["reply_markup"] = markup
    return bot_api("editMessageText", params)

def delete(chat_id, msg_id):
    return bot_api("deleteMessage", {"chat_id": chat_id, "message_id": msg_id})

def answer_callback(callback_id, text=""):
    params = {"callback_query_id": callback_id}
    if text:
        params["text"] = text
    return bot_api("answerCallbackQuery", params)

# ==================== ИГРА ====================
def start_game(chat_id):
    if str(chat_id) in games:
        return "❌ Игра уже идет!"
    
    games[str(chat_id)] = {
        "phase": "registration",
        "players": [],
        "alive": {},
        "roles": {},
        "day": 1,
        "registration_end": time.time() + 120,
        "message_id": None,
        "winner": None
    }
    
    msg = send(chat_id,
        "🌃 <b>ТЁМНЫЙ ГОРОД</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "⏳ <b>РЕГИСТРАЦИЯ: 120 секунд</b>\n"
        "👥 <b>Игроков:</b> 0/5+\n\n"
        "<code>Город засыпает... Кто останется в живых?</code>",
        {"inline_keyboard": [[
            {"text": "✅ ПРИСОЕДИНИТЬСЯ", "callback_data": f"join_{chat_id}"},
            {"text": "⚡ БЫСТРЫЙ СТАРТ", "callback_data": f"fast_{chat_id}"}
        ]]}
    )
    
    if msg.get("ok"):
        games[str(chat_id)]["message_id"] = msg["result"]["message_id"]
    
    save_json(GAMES_FILE, games)
    threading.Thread(target=registration_timer, args=(chat_id,), daemon=True).start()
    return "🎮 Набор игроков начался!"

def registration_timer(chat_id):
    chat_id = str(chat_id)
    if chat_id not in games:
        return
    
    game = games[chat_id]
    end_time = game["registration_end"]
    
    while time.time() < end_time and chat_id in games:
        time_left = int(end_time - time.time())
        players = len(game["players"])
        
        if time_left % 10 == 0 or time_left <= 10:
            edit(chat_id, game["message_id"],
                f"🌃 <b>ТЁМНЫЙ ГОРОД</b>\n"
                f"━━━━━━━━━━━━━━━━━━━━\n"
                f"⏳ <b>Осталось: {time_left} сек</b>\n"
                f"👥 <b>Игроков:</b> {players}/5+\n\n"
                f"<code>{'Время истекает!' if time_left < 30 else 'Присоединяйтесь!'}</code>",
                {"inline_keyboard": [[
                    {"text": f"✅ ПРИСОЕДИНИТЬСЯ ({players})", "callback_data": f"join_{chat_id}"},
                    {"text": "⚡ БЫСТРЫЙ СТАРТ", "callback_data": f"fast_{chat_id}"}
                ]]}
            )
        
        time.sleep(1)
    
    if chat_id in games:
        if len(game["players"]) >= 5:
            assign_roles(chat_id)
        else:
            send(chat_id, "❌ <b>РЕГИСТРАЦИЯ ПРОВАЛЕНА</b>\nНедостаточно игроков...")
            del games[chat_id]
            save_json(GAMES_FILE, games)

def assign_roles(chat_id):
    chat_id = str(chat_id)
    if chat_id not in games:
        return
    
    game = games[chat_id]
    players = game["players"]
    
    # Выбор ролей по количеству игроков
    if len(players) <= 7:
        role_pool = ["Мафия", "Комиссар", "Доктор", "Маньяк", "Мирный житель", "Мирный житель 2", "Свидетель"]
    elif len(players) <= 10:
        role_pool = ["Мафия", "Мафия 2", "Дон мафии", "Комиссар", "Доктор", "Маньяк", "Проститутка", "Телохранитель", "Сержант", "Аптекарь"]
    else:
        role_pool = ["Мафия", "Мафия 2", "Дон мафии", "Комиссар", "Доктор", "Маньяк", "Вампир", "Шпион", "Алхимик", "Некромант", "Хрономант", "Бессмертный"]
        while len(role_pool) < len(players):
            role_pool.append(random.choice(["Мирный житель", "Мирный житель 2", "Свидетель", "Журналист"]))
    
    random.shuffle(role_pool)
    role_pool = role_pool[:len(players)]
    
    for i, player_id in enumerate(players):
        role = role_pool[i]
        game["roles"][str(player_id)] = role
        game["alive"][str(player_id)] = True
        
        # Отправляем роль в ЛС
        role_info = ROLES[role]
        send(player_id,
            f"🌙 <b>НОЧЬ ПЕРВАЯ</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"🎭 <b>ТВОЯ РОЛЬ: {role}</b>\n"
            f"{role_info['desc']}\n\n"
            f"<code>Ночь опустилась на город... Твоя судьба начинается.</code>"
        )
    
    game["phase"] = "night"
    game["day"] = 1
    save_json(GAMES_FILE, games)
    
    send(chat_id,
        f"🌙 <b>НОЧЬ {game['day']}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"Роли распределены. Спецроли получают задания в ЛС.\n\n"
        f"<code>Город погружается во тьму... Будьте осторожны.</code>"
    )
    
    # Отправляем ночные действия
    for player_id in game["players"]:
        if game["alive"][str(player_id)]:
            role = game["roles"][str(player_id)]
            send_night_action(chat_id, player_id, role)
    
    # Таймер ночи
    game_timers[chat_id] = threading.Timer(60.0, end_night, [chat_id])
    game_timers[chat_id].start()

def send_night_action(chat_id, player_id, role):
    chat_id = str(chat_id)
    if chat_id not in games:
        return
    
    game = games[chat_id]
    player_id = str(player_id)
    
    if role in ["Мафия", "Мафия 2", "Дон мафии"]:
        targets = [p for p in game["players"] if game["alive"][str(p)] and 
                  game["roles"][str(p)] not in ["Мафия", "Мафия 2", "Дон мафии"]]
        if targets:
            markup = {"inline_keyboard": []}
            for target in targets[:8]:
                markup["inline_keyboard"].append([
                    {"text": f"🎯 {get_name(target)}", "callback_data": f"night_kill_{chat_id}_{target}"}
                ])
            send(player_id, "🔪 Выбери цель:", markup)
    
    elif role == "Комиссар":
        targets = [p for p in game["players"] if game["alive"][str(p)] and str(p) != player_id]
        if targets:
            markup = {"inline_keyboard": []}
            for target in targets[:8]:
                markup["inline_keyboard"].append([
                    {"text": f"👤 {get_name(target)}", "callback_data": f"night_check_{chat_id}_{target}"}
                ])
            send(player_id, "🔍 Проверь подозреваемого:", markup)
    
    elif role == "Доктор":
        targets = [p for p in game["players"] if game["alive"][str(p)]]
        if targets:
            markup = {"inline_keyboard": []}
            for target in targets[:8]:
                markup["inline_keyboard"].append([
                    {"text": f"💊 {get_name(target)}", "callback_data": f"night_heal_{chat_id}_{target}"}
                ])
            send(player_id, "💉 Кого спасти сегодня?:", markup)
    
    elif role == "Маньяк":
        targets = [p for p in game["players"] if game["alive"][str(p)] and str(p) != player_id]
        if targets:
            markup = {"inline_keyboard": []}
            for target in targets[:8]:
                markup["inline_keyboard"].append([
                    {"text": f"🔪 {get_name(target)}", "callback_data": f"night_maniac_{chat_id}_{target}"}
                ])
            send(player_id, "🩸 Жажда крови зовёт:", markup)

def end_night(chat_id):
    chat_id = str(chat_id)
    if chat_id not in games:
        return
    
    game = games[chat_id]
    game["phase"] = "day"
    
    # Обработка убийств
    killed = []
    if chat_id in night_actions:
        for action in night_actions[chat_id].values():
            if action["type"] in ["kill", "maniac"]:
                target = str(action["target"])
                if game["alive"].get(target, False):
                    # Проверяем лечение
                    healed = any(
                        a["type"] == "heal" and str(a["target"]) == target 
                        for a in night_actions[chat_id].values()
                    )
                    if not healed:
                        game["alive"][target] = False
                        killed.append(target)
        
        night_actions[chat_id] = {}
    
    # Утреннее сообщение
    morning_text = f"🌅 <b>УТРО {game['day']}</b>\n━━━━━━━━━━━━━━━━━━━━\n"
    
    if killed:
        morning_text += "🔪 <b>ЭТОЙ НОЧЬЮ УБИТЫ:</b>\n"
        for victim in killed:
            morning_text += f"• {get_name(victim)}\n"
        morning_text += "\n"
    else:
        morning_text += "✅ <b>НИКТО НЕ ПОГИБ</b>\n\n"
    
    morning_text += "⏳ <b>60 СЕКУНД НА ОБСУЖДЕНИЕ</b>\n<code>Говорите. Обвиняйте. Выживайте.</code>"
    
    send(chat_id, morning_text)
    save_json(GAMES_FILE, games)
    
    # Таймер обсуждения
    if chat_id in game_timers:
        game_timers[chat_id].cancel()
    game_timers[chat_id] = threading.Timer(60.0, start_voting, [chat_id])
    game_timers[chat_id].start()

def start_voting(chat_id):
    chat_id = str(chat_id)
    if chat_id not in games:
        return
    
    game = games[chat_id]
    game["phase"] = "voting"
    votes[chat_id] = {}
    
    alive = [p for p in game["players"] if game["alive"][str(p)]]
    
    # Отправляем голосование в ЛС
    for voter in alive:
        markup = {"inline_keyboard": []}
        
        for target in alive:
            if str(target) != str(voter):
                markup["inline_keyboard"].append([
                    {"text": f"☠️ {get_name(target)}", "callback_data": f"vote_{chat_id}_{target}"}
                ])
        
        markup["inline_keyboard"].append([
            {"text": "🤐 ВОЗДЕРЖАТЬСЯ", "callback_data": f"novote_{chat_id}"}
        ])
        
        send(voter,
            "🗳️ <b>ГОЛОСОВАНИЕ</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Кого отправить на виселицу?\n\n"
            "<code>Ваш выбор решит чью-то судьбу...</code>",
            markup
        )
    
    send(chat_id,
        "⚖️ <b>ГОЛОСОВАНИЕ НАЧАЛОСЬ</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "Голосуйте в личных сообщениях.\n"
        "<code>Суд свершится через 45 секунд...</code>"
    )
    
    # Таймер голосования
    if chat_id in game_timers:
        game_timers[chat_id].cancel()
    game_timers[chat_id] = threading.Timer(45.0, end_voting, [chat_id])
    game_timers[chat_id].start()

def end_voting(chat_id):
    chat_id = str(chat_id)
    if chat_id not in games:
        return
    
    game = games[chat_id]
    
    # Подсчет голосов
    vote_count = {}
    current_votes = votes.get(chat_id, {})
    
    for target in current_votes.values():
        if target and target != "novote":
            vote_count[str(target)] = vote_count.get(str(target), 0) + 1
    
    # Результаты
    result_text = "⚰️ <b>ПРИГОВОР</b>\n━━━━━━━━━━━━━━━━━━━━\n"
    
    if vote_count:
        # Кто за кого голосовал
        votes_by_target = {}
        for voter, target in current_votes.items():
            if target and target != "novote":
                target_str = str(target)
                if target_str not in votes_by_target:
                    votes_by_target[target_str] = []
                votes_by_target[target_str].append(voter)
        
        for target, voters in votes_by_target.items():
            result_text += f"<b>За {get_name(target)}:</b> {len(voters)} голосов\n"
        
        # Исключаем игрока
        eliminated = max(vote_count, key=vote_count.get)
        game["alive"][eliminated] = False
        result_text += f"\n☠️ <b>{get_name(eliminated)} КАЗНЁН</b>"
    else:
        result_text += "✅ <b>НИКТО НЕ КАЗНЁН</b>"
    
    send(chat_id, result_text)
    save_json(GAMES_FILE, games)
    
    # Очищаем голоса
    votes[chat_id] = {}
    
    # Проверяем конец игры
    time.sleep(3)
    check_game_end(chat_id)

def check_game_end(chat_id):
    chat_id = str(chat_id)
    if chat_id not in games:
        return
    
    game = games[chat_id]
    
    alive = [p for p in game["players"] if game["alive"][str(p)]]
    mafia = [p for p in alive if game["roles"][str(p)] in ["Мафия", "Мафия 2", "Дон мафии"]]
    town = len(alive) - len(mafia)
    
    if len(mafia) == 0:
        game["winner"] = "town"
        send(chat_id, "🏆 <b>ГОРОД ПОБЕДИЛ!</b>\nМафия уничтожена.")
        end_game_with_rewards(chat_id, "town")
    elif len(mafia) >= town:
        game["winner"] = "mafia"
        send(chat_id, "🔫 <b>МАФИЯ ПОБЕДИЛА!</b>\nГород пал.")
        end_game_with_rewards(chat_id, "mafia")
    else:
        # Продолжаем игру - Переход к следующей ночи
        time.sleep(3)
        game["phase"] = "night"
        game["day"] += 1
        save_json(GAMES_FILE, games)
        
        send(chat_id, f"🌙 <b>НОЧЬ {game['day']}</b>\n━━━━━━━━━━━━━━━━━━━━\nГород снова засыпает...")
        
        # Отправляем ночные действия
        for player_id in game["players"]:
            if game["alive"][str(player_id)]:
                role = game["roles"][str(player_id)]
                send_night_action(chat_id, player_id, role)
        
        # Перезапуск таймера ночи
        if chat_id in game_timers:
            game_timers[chat_id].cancel()
        game_timers[chat_id] = threading.Timer(60.0, end_night, [chat_id])
        game_timers[chat_id].start()

def end_game_with_rewards(chat_id, winner):
    chat_id = str(chat_id)
    if chat_id not in games:
        return
    
    game = games[chat_id]
    
    # Показываем роли
    roles_text = "🎭 <b>ВСЕ РОЛИ</b>\n━━━━━━━━━━━━━━━━━━━━\n"
    for player_id in game["players"]:
        player_id_str = str(player_id)
        status = "💀" if not game["alive"][player_id_str] else "❤️"
        roles_text += f"{status} {get_name(player_id)} — {game['roles'][player_id_str]}\n"
    
    send(chat_id, roles_text)
    
    # Выдаем награды
    time.sleep(2)
    for player_id in game["players"]:
        player_id_str = str(player_id)
        role = game["roles"][player_id_str]
        
        # Определяем победил ли игрок
        player_won = False
        if winner == "town" and role not in ["Мафия", "Мафия 2", "Дон мафии"]:
            player_won = True
        elif winner == "mafia" and role in ["Мафия", "Мафия 2", "Дон мафии"]:
            player_won = True
        
        # Награды
        if player_won:
            coins_won = random.randint(100, 250)
            exp_won = random.randint(50, 150)
            add_coins(player_id, coins_won)
            new_level = add_exp(player_id, exp_won)
            update_profile(player_id, {"games_won": get_profile(player_id)["games_won"] + 1})
            
            send(player_id,
                f"🎁 <b>НАГРАДА ЗА ПОБЕДУ</b>\n"
                f"━━━━━━━━━━━━━━━━━━━━\n"
                f"🏆 <b>ПОБЕДА!</b>\n"
                f"💰 +{coins_won} 🪙\n"
                f"📈 +{exp_won} XP\n"
                f"⭐ Уровень: {new_level}\n\n"
                f"<code>Ваша роль: {role}</code>"
            )
        else:
            coins_won = random.randint(20, 80)
            exp_won = random.randint(10, 40)
            add_coins(player_id, coins_won)
            add_exp(player_id, exp_won)
            
            send(player_id,
                f"🎁 <b>НАГРАДА ЗА УЧАСТИЕ</b>\n"
                f"━━━━━━━━━━━━━━━━━━━━\n"
                f"💀 <b>ПОРАЖЕНИЕ</b>\n"
                f"💰 +{coins_won} 🪙\n"
                f"📈 +{exp_won} XP\n\n"
                f"<code>Ваша роль: {role}</code>"
            )
        
        # Обновляем статистику
        profile = get_profile(player_id)
        profile["games_played"] += 1
        update_profile(player_id, profile)
    
    # Очищаем игру
    if chat_id in game_timers:
        game_timers[chat_id].cancel()
        del game_timers[chat_id]
    
    del games[chat_id]
    save_json(GAMES_FILE, games)

# ==================== КОМАНДЫ ====================
def handle_command(user_id, chat_id, text, username=""):
    # ЛС команды
    if str(chat_id) == str(user_id):
        if text == "/start":
            profile = get_profile(user_id, username)
            send(user_id,
                f"🎮 <b>ДОБРО ПОЖАЛОВАТЬ В МАФИЮ</b>\n"
                f"━━━━━━━━━━━━━━━━━━━━\n"
                f"👤 <b>Игрок:</b> {profile['username']}\n"
                f"💰 <b>Коины:</b> {profile['coins']} 🪙\n"
                f"⭐ <b>Уровень:</b> {profile['level']}\n\n"
                f"<b>Доступные команды:</b>\n"
                f"• /profile - ваш профиль\n"
                f"• /shop - магазин ролей\n"
                f"• /buy РОЛЬ - купить роль\n"
                f"• /promo КОД - активировать промокод\n"
                f"• /inventory - ваш инвентарь\n"
                f"• /top - топ игроков\n\n"
                f"<b>Для начала игры в группе:</b>\n"
                f"Отправьте /mafia в групповом чате."
            )
        
        elif text == "/profile":
            send(user_id, format_profile(user_id))
        
        elif text == "/shop":
            profile = get_profile(user_id)
            shop_text = "🛒 <b>МАГАЗИН РОЛЕЙ</b>\n━━━━━━━━━━━━━━━━━━━━\n"
            shop_text += f"💰 <b>Ваш баланс:</b> {profile['coins']} 🪙\n━━━━━━━━━━━━━━━━━━━━\n\n"
            
            for role, info in ROLES.items():
                if info["price"] > 0:
                    owned = "✅" if role in profile["inventory"] else "❌"
                    shop_text += f"{owned} <b>{role}</b> - {info['price']} 🪙\n"
                    shop_text += f"<i>{info['desc']}</i>\n\n"
            
            shop_text += "<b>Для покупки:</b>\n<code>/buy РОЛЬ</code>\nПример: <code>/buy Мафия</code>"
            send(user_id, shop_text)
        
        elif text.startswith("/buy "):
            role_name = text[5:].strip()
            success, message = buy_role(user_id, role_name)
            send(user_id, message)
        
        elif text.startswith("/promo "):
            code = text[7:].strip()
            success, message = activate_promo(user_id, code)
            send(user_id, message)
        
        elif text == "/inventory":
            profile = get_profile(user_id)
            inv_text = "🎒 <b>ВАШ ИНВЕНТАРЬ</b>\n━━━━━━━━━━━━━━━━━━━━\n"
            if profile["inventory"]:
                for item in profile["inventory"]:
                    inv_text += f"• {item}\n"
            else:
                inv_text += "❌ Инвентарь пуст\n"
            inv_text += f"\n💰 <b>Баланс:</b> {profile['coins']} 🪙"
            send(user_id, inv_text)
        
        elif text == "/top":
            top_players = sorted(
                [(pid, data) for pid, data in player_profiles.items() if isinstance(data, dict)],
                key=lambda x: (x[1].get("level", 0), x[1].get("coins", 0)),
                reverse=True
            )[:10]
            top_text = "🏆 <b>ТОП 10 ИГРОКОВ</b>\n━━━━━━━━━━━━━━━━━━━━\n"
            for i, (pid, data) in enumerate(top_players, 1):
                top_text += f"{i}. <b>{data.get('username', f'Player_{pid}')}</b>\n"
                top_text += f"   ⭐ Ур. {data.get('level', 1)} | 💰 {data.get('coins', 0)} 🪙 | 🏆 {data.get('games_won', 0)}\n"
            send(user_id, top_text)
            
        elif text.startswith("/create_promo ") and user_id == ADMIN_ID:
            parts = text.split()
            if len(parts) >= 2:
                try:
                    coins = int(parts[1])
                    uses = int(parts[2]) if len(parts) >= 3 else 1
                    code = create_promo_code(user_id, coins, uses)
                    send(user_id, f"✅ Создан промокод: <code>{code}</code>\n💰 {coins} 🪙 | 🔄 {uses} использований")
                except:
                    send(user_id, "❌ Формат: /create_promo СУММА [КОЛИЧЕСТВО]")
    
    else:
        if text.lower() in ["/mafia", "/мафия", "/start_mafia"]:
            send(chat_id, start_game(chat_id))
        elif text == "/profile":
            send(chat_id, format_profile(user_id))

def format_profile(user_id):
    profile = get_profile(user_id)
    profile_text = f"""
✨ <b>ПРОФИЛЬ ИГРОКА</b>
━━━━━━━━━━━━━━━━━━━━
<b>👤 Имя:</b> {profile['username']}
<b>🆔 ID:</b> <code>{user_id}</code>

<b>💰 Коины:</b> {profile['coins']} 🪙
<b>⭐ Уровень:</b> {profile['level']}
<b>📊 Опыт:</b> {profile['exp']}/{profile['level'] * 100} XP

<b>🎮 Игр сыграно:</b> {profile['games_played']}
<b>🏆 Побед:</b> {profile['games_won']}
<b>📈 Win Rate:</b> {(profile['games_won']/profile['games_played']*100 if profile['games_played'] > 0 else 0):.1f}%

<b>❤️ Любимая роль:</b> {profile['favorite_role']}
━━━━━━━━━━━━━━━━━━━━
"""
    return profile_text

# ==================== ГЛАВНЫЙ ЦИКЛ ====================
def bot_loop():
    offset = 0
    print("🔥 ПОЛНОЦЕННАЯ МАФИЯ ЗАПУЩЕНА!")
    
    while True:
        try:
            url = f"https://api.telegram.org/bot{TOKEN}/getUpdates?offset={offset}&timeout=30"
            response = urllib.request.urlopen(url, timeout=60)
            data = json.loads(response.read().decode())
            
            if data.get("ok"):
                for update in data["result"]:
                    offset = update["update_id"] + 1
                    
                    if "message" in update:
                        msg = update["message"]
                        chat_id = msg["chat"]["id"]
                        user_id = msg["from"]["id"]
                        username = msg["from"].get("username", "")
                        text = msg.get("text", "").strip()
                        
                        get_profile(user_id, username)
                        
                        if text.startswith("/"):
                            handle_command(user_id, chat_id, text, username)
                    
                    elif "callback_query" in update:
                        callback = update["callback_query"]
                        data_cb = callback.get("data", "")
                        user_id = callback["from"]["id"]
                        cb_id = callback["id"]
                        
                        if data_cb.startswith("join_"):
                            chat_id = data_cb.split("_")[1]
                            if chat_id in games and games[chat_id]["phase"] == "registration":
                                if user_id not in games[chat_id]["players"]:
                                    games[chat_id]["players"].append(user_id)
                                    answer_callback(cb_id, "✅ Вы в игре!")
                                else:
                                    answer_callback(cb_id, "❌ Вы уже в игре!")
                        
                        elif data_cb.startswith("fast_"):
                            chat_id = data_cb.split("_")[1]
                            if chat_id in games and len(games[chat_id]["players"]) >= 5:
                                games[chat_id]["registration_end"] = time.time() + 5
                                answer_callback(cb_id, "⚡ Быстрый старт!")
                        
                        elif data_cb.startswith("vote_"):
                            parts = data_cb.split("_")
                            cid, target = parts[1], parts[2]
                            if cid in games:
                                if str(user_id) not in votes.get(cid, {}):
                                    votes.setdefault(cid, {})[str(user_id)] = target
                                    answer_callback(cb_id, "⚖️ Голос принят!")
                                    send(cid, f"⚖️ {get_name(user_id)} проголосовал.")
                                else:
                                    answer_callback(cb_id, "❌ Вы уже голосовали!")
                                    
                        elif data_cb.startswith("night_"):
                            parts = data_cb.split("_")
                            cid, action, target = parts[1], parts[2], parts[3]
                            if cid in games:
                                night_actions.setdefault(cid, {})[str(user_id)] = {"type": action, "target": target}
                                answer_callback(cb_id, "✅ Действие записано!")

            time.sleep(0.1)
        except Exception as e:
            print(f"Ошибка: {e}")
            time.sleep(5)

if __name__ == "__main__":
    bot_loop()
