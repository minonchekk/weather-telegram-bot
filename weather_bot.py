import telebot
import requests
from datetime import datetime, timedelta
import re
import os
import json
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
WEATHER_API_KEY = os.getenv("WEATHER_API_KEY")

bot = telebot.TeleBot(BOT_TOKEN)

# Файл для хранения данных пользователей
USER_DATA_FILE = "user_data.json"

def load_user_data():
    if os.path.exists(USER_DATA_FILE):
        with open(USER_DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_user_data(data):
    with open(USER_DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

user_data = load_user_data()
user_states = {}

from telebot.types import ReplyKeyboardMarkup, KeyboardButton

def main_keyboard():
    markup = ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(KeyboardButton("🌤 Погода сейчас"))
    markup.add(KeyboardButton("🌤 Погода сегодня"))
    markup.add(KeyboardButton("⏰ Погода завтра"))
    markup.add(KeyboardButton("📅 Прогноз на 5 дней"))
    markup.add(KeyboardButton("🕐 Погода в определённое время"))
    markup.add(KeyboardButton("🏠 Сменить населённый пункт"))
    return markup

@bot.message_handler(commands=['start'])
def start(message):
    chat_id = str(message.chat.id)
    
    if chat_id in user_data and "city" in user_data[chat_id]:
        city = user_data[chat_id]["city"]
        bot.send_message(
            message.chat.id,
            f"Привет! 👋\n\n"
            f"Твой сохранённый населённый пункт: *{city}*\n"
            f"Использую его для прогнозов.\n\n"
            f"Чтобы сменить, нажми «🏠 Сменить населённый пункт»",
            parse_mode="Markdown",
            reply_markup=main_keyboard()
        )
    else:
        bot.send_message(
            message.chat.id,
            "Привет! Я бот погоды. 🌦\n\n"
            "Введи название своего населённого пункта:\n"
            "🏙 Город\n"
            "🏘 Посёлок\n"
            "🌄 Деревня\n"
            "🏡 Село\n\n"
            "Я запомню его для следующих запросов.",
            reply_markup=main_keyboard()
        )
        user_states[chat_id] = {"action": "set_city"}

@bot.message_handler(func=lambda message: message.text == "🏠 Сменить населённый пункт")
def change_city(message):
    chat_id = str(message.chat.id)
    bot.send_message(
        message.chat.id,
        "Введи новый населённый пункт:\n"
        "Например: Москва, Краснодар, село Ивановка, посёлок Солнечный"
    )
    user_states[chat_id] = {"action": "set_city"}

@bot.message_handler(func=lambda message: message.text == "🌤 Погода сейчас")
def weather_now(message):
    chat_id = str(message.chat.id)
    
    if chat_id in user_data and "city" in user_data[chat_id]:
        city = user_data[chat_id]["city"]
        get_current_weather(message.chat.id, city)
    else:
        bot.send_message(
            message.chat.id,
            "Сначала укажи свой населённый пункт. Нажми «🏠 Сменить населённый пункт» или просто отправь его название."
        )
        user_states[chat_id] = {"action": "set_city"}

@bot.message_handler(func=lambda message: message.text == "🌤 Погода сегодня")
def weather_today(message):
    chat_id = str(message.chat.id)
    
    if chat_id in user_data and "city" in user_data[chat_id]:
        city = user_data[chat_id]["city"]
        get_today_weather(message.chat.id, city)
    else:
        bot.send_message(
            message.chat.id,
            "Сначала укажи свой населённый пункт. Нажми «🏠 Сменить населённый пункт» или просто отправь его название."
        )
        user_states[chat_id] = {"action": "set_city"}

@bot.message_handler(func=lambda message: message.text == "⏰ Погода завтра")
def weather_tomorrow(message):
    chat_id = str(message.chat.id)
    
    if chat_id in user_data and "city" in user_data[chat_id]:
        city = user_data[chat_id]["city"]
        get_tomorrow_weather(message.chat.id, city)
    else:
        bot.send_message(
            message.chat.id,
            "Сначала укажи свой населённый пункт. Нажми «🏠 Сменить населённый пункт» или просто отправь его название."
        )
        user_states[chat_id] = {"action": "set_city"}

@bot.message_handler(func=lambda message: message.text == "📅 Прогноз на 5 дней")
def weather_forecast(message):
    chat_id = str(message.chat.id)
    
    if chat_id in user_data and "city" in user_data[chat_id]:
        city = user_data[chat_id]["city"]
        get_forecast_5days(message.chat.id, city)
    else:
        bot.send_message(
            message.chat.id,
            "Сначала укажи свой населённый пункт. Нажми «🏠 Сменить населённый пункт» или просто отправь его название."
        )
        user_states[chat_id] = {"action": "set_city"}

@bot.message_handler(func=lambda message: message.text == "🕐 Погода в определённое время")
def weather_time(message):
    chat_id = str(message.chat.id)
    
    if chat_id in user_data and "city" in user_data[chat_id]:
        city = user_data[chat_id]["city"]
        bot.send_message(
            message.chat.id,
            f"Введи дату и время для *{city}*\n"
            "Формат: `2026-08-20 15:00`\n\n"
            "📌 Можно указать только дату — покажу погоду на весь день.",
            parse_mode="Markdown"
        )
        user_states[chat_id] = {"action": "time", "city": city}
    else:
        bot.send_message(
            message.chat.id,
            "Сначала укажи свой населённый пункт. Нажми «🏠 Сменить населённый пункт» или просто отправь его название."
        )
        user_states[chat_id] = {"action": "set_city"}

@bot.message_handler(func=lambda message: True)
def handle_city_input(message):
    chat_id = str(message.chat.id)
    text = message.text
    
    if chat_id not in user_states:
        user_states[chat_id] = {}
    
    action = user_states[chat_id].get("action", "set_city")
    
    if action == "set_city":
        if check_location_exists(text):
            if chat_id not in user_data:
                user_data[chat_id] = {}
            user_data[chat_id]["city"] = text
            save_user_data(user_data)
            
            location_type = detect_location_type(text)
            
            bot.send_message(
                message.chat.id,
                f"✅ *{text}* сохранён! ({location_type})",
                parse_mode="Markdown",
                reply_markup=main_keyboard()
            )
            user_states.pop(chat_id, None)
        else:
            bot.send_message(
                message.chat.id,
                "❌ Не удалось найти этот населённый пункт. Проверь название и попробуй ещё раз.\n\n"
                "💡 Совет: попробуй уточнить регион или страну.\n"
                "Например: «Москва» или «Краснодар, Россия»"
            )
        
    elif action == "time":
        city = user_states[chat_id].get("city", user_data.get(chat_id, {}).get("city", ""))
        parse_time_request(message.chat.id, text, city)
        user_states.pop(chat_id, None)
    else:
        if chat_id not in user_data or "city" not in user_data[chat_id]:
            user_states[chat_id] = {"action": "set_city"}
            bot.send_message(
                message.chat.id,
                "Я не знаю твой населённый пункт. Введи его название:"
            )
        else:
            city = user_data[chat_id]["city"]
            get_current_weather(message.chat.id, city)

def detect_location_type(city_name):
    city_lower = city_name.lower()
    
    if any(word in city_lower for word in ["село", "с.", "сельское"]):
        return "🌾 Село"
    elif any(word in city_lower for word in ["деревня", "д.", "дер."]):
        return "🌄 Деревня"
    elif any(word in city_lower for word in ["посёлок", "пос.", "пгт", "кп"]):
        return "🏘 Посёлок"
    elif any(word in city_lower for word in ["город", "г.", "гор."]):
        return "🏙 Город"
    else:
        return "📍 Населённый пункт"

def check_location_exists(city_name):
    url = f"http://api.openweathermap.org/data/2.5/weather?q={city_name}&appid={WEATHER_API_KEY}&units=metric&lang=ru"
    try:
        response = requests.get(url, timeout=10)
        return response.status_code == 200
    except:
        return False

def format_time_period(weather_list, icon, label):
    """Форматирует период времени для вывода"""
    if not weather_list:
        return None
    
    avg_temp = sum(w["temp"] for w in weather_list) / len(weather_list)
    desc = max(set(w["desc"] for w in weather_list), key=list(w["desc"] for w in weather_list).count)
    
    start_time = weather_list[0]['time'].strftime('%H:%M')
    end_time = weather_list[-1]['time'].strftime('%H:%M')
    
    if start_time == end_time:
        time_str = start_time
    else:
        time_str = f"{start_time} - {end_time}"
    
    return f"   {icon} *{label}* ({time_str}): {avg_temp:.1f}°C, {desc.capitalize()}"

def group_by_time_period(weather_data):
    """Группирует данные по времени суток с правильными интервалами"""
    morning = []
    day = []
    evening = []
    night = []
    
    for w in weather_data:
        hour = w["time"].hour
        if 6 <= hour <= 11:
            morning.append(w)
        elif 12 <= hour <= 17:
            day.append(w)
        elif 18 <= hour <= 23:
            evening.append(w)
        else:  # 0-5
            night.append(w)
    
    return morning, day, evening, night

def get_current_weather(chat_id, city):
    url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={WEATHER_API_KEY}&units=metric&lang=ru"
    response = requests.get(url)

    if response.status_code != 200:
        bot.send_message(
            chat_id, 
            "❌ Населённый пункт не найден.\n"
            "Проверь название и попробуй ещё раз.\n\n"
            "💡 Попробуй уточнить: «Москва» или «Краснодар, Россия»"
        )
        return

    data = response.json()
    temp = data['main']['temp']
    feels = data['main']['feels_like']
    desc = data['weather'][0]['description']
    wind = data['wind']['speed']
    humidity = data['main']['humidity']
    
    location_type = detect_location_type(data['name'])

    msg = (
        f"📍 *{data['name']}* ({location_type})\n"
        f"🌡 Температура: {temp:.1f}°C (ощущается как {feels:.1f}°C)\n"
        f"☁️ {desc.capitalize()}\n"
        f"💨 Ветер: {wind} м/с\n"
        f"💧 Влажность: {humidity}%"
    )
    bot.send_message(chat_id, msg, parse_mode="Markdown", reply_markup=main_keyboard())

def get_today_weather(chat_id, city):
    today = datetime.now()
    today_str = today.strftime("%Y-%m-%d")
    
    url = f"http://api.openweathermap.org/data/2.5/forecast?q={city}&appid={WEATHER_API_KEY}&units=metric&lang=ru&cnt=40"
    response = requests.get(url)

    if response.status_code != 200:
        bot.send_message(chat_id, "❌ Населённый пункт не найден.")
        return

    data = response.json()
    weather_data = []
    
    for item in data['list']:
        dt = datetime.fromtimestamp(item['dt'])
        if dt.strftime("%Y-%m-%d") == today_str:
            weather_data.append({
                "time": dt,
                "temp": item['main']['temp'],
                "feels": item['main']['feels_like'],
                "desc": item['weather'][0]['description'],
                "wind": item['wind']['speed'],
                "humidity": item['main']['humidity']
            })
    
    if not weather_data:
        bot.send_message(chat_id, "❌ Нет данных на сегодня.")
        return
    
    morning, day, evening, night = group_by_time_period(weather_data)
    location_type = detect_location_type(city)
    
    msg = f"📅 *Погода на сегодня для {city}*\n"
    msg += f"({location_type})\n"
    msg += f"📆 {today.strftime('%d.%m.%Y')}\n\n"
    
    all_temps = [w["temp"] for w in weather_data]
    avg_temp = sum(all_temps) / len(all_temps)
    msg += f"🌡 Средняя температура: {avg_temp:.1f}°C\n\n"
    
    for period, icon, label in [(morning, "🌅", "Утро"), (day, "☀️", "День"), (evening, "🌆", "Вечер"), (night, "🌙", "Ночь")]:
        line = format_time_period(period, icon, label)
        if line:
            msg += line + "\n"
    
    first_data = weather_data[0]
    msg += f"\n💨 Ветер: {first_data['wind']:.1f} м/с"
    msg += f"\n💧 Влажность: {first_data['humidity']}%"
    
    bot.send_message(chat_id, msg, parse_mode="Markdown", reply_markup=main_keyboard())

def get_tomorrow_weather(chat_id, city):
    tomorrow = datetime.now() + timedelta(days=1)
    tomorrow_str = tomorrow.strftime("%Y-%m-%d")
    
    url = f"http://api.openweathermap.org/data/2.5/forecast?q={city}&appid={WEATHER_API_KEY}&units=metric&lang=ru&cnt=40"
    response = requests.get(url)

    if response.status_code != 200:
        bot.send_message(chat_id, "❌ Населённый пункт не найден.")
        return

    data = response.json()
    weather_data = []
    
    for item in data['list']:
        dt = datetime.fromtimestamp(item['dt'])
        if dt.strftime("%Y-%m-%d") == tomorrow_str:
            weather_data.append({
                "time": dt,
                "temp": item['main']['temp'],
                "feels": item['main']['feels_like'],
                "desc": item['weather'][0]['description'],
                "wind": item['wind']['speed'],
                "humidity": item['main']['humidity']
            })
    
    if not weather_data:
        bot.send_message(chat_id, "❌ Нет данных на завтра.")
        return
    
    morning, day, evening, night = group_by_time_period(weather_data)
    location_type = detect_location_type(city)
    
    msg = f"📅 *Погода на завтра для {city}*\n"
    msg += f"({location_type})\n"
    msg += f"📆 {tomorrow.strftime('%d.%m.%Y')}\n\n"
    
    all_temps = [w["temp"] for w in weather_data]
    avg_temp = sum(all_temps) / len(all_temps)
    msg += f"🌡 Средняя температура: {avg_temp:.1f}°C\n\n"
    
    for period, icon, label in [(morning, "🌅", "Утро"), (day, "☀️", "День"), (evening, "🌆", "Вечер"), (night, "🌙", "Ночь")]:
        line = format_time_period(period, icon, label)
        if line:
            msg += line + "\n"
    
    first_data = weather_data[0]
    msg += f"\n💨 Ветер: {first_data['wind']:.1f} м/с"
    msg += f"\n💧 Влажность: {first_data['humidity']}%"
    
    bot.send_message(chat_id, msg, parse_mode="Markdown", reply_markup=main_keyboard())

def get_forecast_5days(chat_id, city):
    url = f"http://api.openweathermap.org/data/2.5/forecast?q={city}&appid={WEATHER_API_KEY}&units=metric&lang=ru&cnt=40"
    response = requests.get(url)

    if response.status_code != 200:
        bot.send_message(chat_id, "❌ Населённый пункт не найден.")
        return

    data = response.json()
    forecast_by_day = {}
    
    for item in data['list']:
        dt = datetime.fromtimestamp(item['dt'])
        day_key = dt.strftime("%Y-%m-%d")
        if day_key not in forecast_by_day:
            forecast_by_day[day_key] = {
                "data": [],
                "date": dt
            }
        forecast_by_day[day_key]["data"].append({
            "time": dt,
            "temp": item['main']['temp'],
            "feels": item['main']['feels_like'],
            "desc": item['weather'][0]['description'],
            "wind": item['wind']['speed'],
            "humidity": item['main']['humidity']
        })
    
    days = sorted(forecast_by_day.keys())[:6]
    location_type = detect_location_type(city)
    
    msg = f"📅 *Прогноз для {city} на 5 дней*\n"
    msg += f"({location_type})\n\n"
    
    for i, day in enumerate(days):
        day_data = forecast_by_day[day]
        date_obj = day_data["date"]
        weather_list = day_data["data"]
        
        if i == 0:
            label = "Сегодня"
        elif i == 1:
            label = "Завтра"
        else:
            label = date_obj.strftime("%d.%m.%Y")
        
        msg += f"*{label}* ({date_obj.strftime('%d.%m.%Y')})\n"
        
        morning, day_period, evening, night = group_by_time_period(weather_list)
        
        for period, icon, period_label in [(morning, "🌅", "Утро"), (day_period, "☀️", "День"), (evening, "🌆", "Вечер"), (night, "🌙", "Ночь")]:
            line = format_time_period(period, icon, period_label)
            if line:
                msg += line + "\n"
        
        all_temps = [w["temp"] for w in weather_list]
        avg_temp_day = sum(all_temps) / len(all_temps)
        all_wind = [w["wind"] for w in weather_list]
        avg_wind = sum(all_wind) / len(all_wind)
        all_humidity = [w["humidity"] for w in weather_list]
        avg_humidity = sum(all_humidity) / len(all_humidity)
        
        msg += f"   📊 Средняя за день: {avg_temp_day:.1f}°C, ветер {avg_wind:.1f} м/с, влажность {avg_humidity:.0f}%\n"
        msg += "\n"
    
    bot.send_message(chat_id, msg, parse_mode="Markdown", reply_markup=main_keyboard())

def parse_time_request(chat_id, text, city):
    try:
        if " " in text:
            target_dt = datetime.strptime(text, "%Y-%m-%d %H:%M")
        else:
            target_dt = datetime.strptime(text, "%Y-%m-%d")
    except ValueError:
        bot.send_message(chat_id, "❌ Неверный формат даты. Используйте: `2026-08-20` или `2026-08-20 15:00`")
        return

    now = datetime.now()
    if target_dt < now - timedelta(days=1):
        bot.send_message(chat_id, "❌ Нельзя узнать погоду в прошлом.")
        return
    if target_dt > now + timedelta(days=5):
        bot.send_message(chat_id, "❌ Прогноз доступен только на 5 дней вперёд.")
        return

    url = f"http://api.openweathermap.org/data/2.5/forecast?q={city}&appid={WEATHER_API_KEY}&units=metric&lang=ru&cnt=40"
    response = requests.get(url)

    if response.status_code != 200:
        bot.send_message(chat_id, "❌ Населённый пункт не найден.")
        return

    data = response.json()
    closest = None
    min_diff = timedelta.max

    for item in data['list']:
        dt = datetime.fromtimestamp(item['dt'])
        diff = abs(dt - target_dt)
        if diff < min_diff:
            min_diff = diff
            closest = item

    if not closest:
        bot.send_message(chat_id, "❌ Нет данных для указанной даты.")
        return

    dt = datetime.fromtimestamp(closest['dt'])
    temp = closest['main']['temp']
    feels = closest['main']['feels_like']
    desc = closest['weather'][0]['description']
    wind = closest['wind']['speed']
    humidity = closest['main']['humidity']
    
    location_type = detect_location_type(city)

    msg = (
        f"🕐 *Погода в {city}*\n"
        f"({location_type})\n"
        f"📆 {dt.strftime('%d.%m.%Y %H:%M')}\n\n"
        f"🌡 {temp:.1f}°C (ощущается {feels:.1f}°C)\n"
        f"☁️ {desc.capitalize()}\n"
        f"💨 Ветер: {wind} м/с\n"
        f"💧 Влажность: {humidity}%"
    )
    bot.send_message(chat_id, msg, parse_mode="Markdown", reply_markup=main_keyboard())

if __name__ == "__main__":
    print("✅ Бот успешно запущен! Ожидаю сообщения...")
    bot.infinity_polling()