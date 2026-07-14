"""
Telegram-бот для отметки студентов на паре по геолокации.
Курсовая работа, 2024.

Токен бота и API-ключ геокодера берутся из файла .env (см. .env.example),
поэтому их безопасно хранить вне кода и не публиковать в репозитории.
"""

import os
from datetime import datetime

import requests
import telebot
from telebot import types
from openpyxl import load_workbook
from dotenv import load_dotenv

# --- Загрузка секретов из .env ---
load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
YANDEX_API_KEY = os.getenv("YANDEX_API_KEY")

if not BOT_TOKEN or not YANDEX_API_KEY:
    raise RuntimeError(
        "Не найдены BOT_TOKEN и/или YANDEX_API_KEY. "
        "Создайте файл .env по образцу .env.example и впишите свои ключи."
    )

bot = telebot.TeleBot(BOT_TOKEN)

# Переменные, которые нужно передавать между шагами диалога
napr2 = ""
group2 = ""


# ==========================================================================
#  Работа с внешним API (геокодер Яндекса)
# ==========================================================================
def get_address(coordinat):
    """Возвращает адрес по координатам "долгота,широта" через геокодер Яндекса."""
    params = {
        "apikey": YANDEX_API_KEY,
        "format": "json",
        "lang": "ru_RU",
        "kind": "house",
        "geocode": coordinat,
    }
    try:
        r = requests.get("https://geocode-maps.yandex.ru/1.x/", params=params)
        data = r.json()
        return (
            data["response"]["GeoObjectCollection"]["featureMember"][0]
            ["GeoObject"]["metaDataProperty"]["GeocoderMetaData"]
            ["AddressDetails"]["Country"]["AddressLine"]
        )
    except Exception:
        return "Что-то пошло не так 🙀"


# ==========================================================================
#  Проверки корректности ввода
# ==========================================================================
def check_for_RUSSIAN(string):
    """True, если строка состоит только из заглавных русских букв (напр. 'ИБ')."""
    alphabet = "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ"
    return len(string) > 0 and all(ch in alphabet for ch in string)


def check_for_nomber(string):
    """True, если строка — это номер группы из цифр (напр. '123')."""
    return len(string) > 0 and string.isdigit()


def check_for_russian(string):
    """True, если строка — русский текст (ФИО): буквы обоих регистров и пробелы."""
    alphabet = (
        "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ"
        "абвгдеёжзийклмнопрстуфхцчшщъыьэюя "
    )
    return len(string) > 0 and all(ch in alphabet for ch in string)


# ==========================================================================
#  Шаги диалога
# ==========================================================================
@bot.message_handler(commands=["start"])
def start(message):
    bot.send_message(
        message.chat.id,
        f"Привет, {message.from_user.first_name}! 😺\n\n"
        f"Я бот-кот, который отмечает тебя на парах.\n"
        f"Введи своё направление в формате: ИБ",
        parse_mode="html",
    )
    bot.register_next_step_handler(message, naprav)


def naprav(message):
    """Принимает направление и, если формат верный, спрашивает номер группы."""
    napr = message.text
    if check_for_RUSSIAN(napr):
        bot.send_message(
            message.chat.id,
            "Введи номер своей группы в формате: 123",
            parse_mode="html",
        )
        bot.register_next_step_handler(message, nomber7, napr)
    else:
        bot.send_message(
            message.chat.id,
            "К сожалению, я тебя не понимаю 😿.\n\n"
            "Введи, пожалуйста, направление ещё раз в формате: ИБ",
            parse_mode="html",
        )
        bot.register_next_step_handler(message, naprav)


def nomber7(message, napr):
    """Принимает номер группы и просит подтвердить его кнопками Да/Нет."""
    nomber = message.text
    if check_for_nomber(nomber):
        global group2, napr2
        napr2 = napr
        group2 = napr + nomber

        markup = types.InlineKeyboardMarkup()
        markup.row(
            types.InlineKeyboardButton("Да", callback_data="Da"),
            types.InlineKeyboardButton("Нет", callback_data="Net"),
        )
        bot.reply_to(message, f"Твоя группа {napr}{nomber}?", reply_markup=markup)
    else:
        bot.send_message(
            message.chat.id,
            "Какая досада, я тебя не понимаю 😿.\n\n"
            "Введи, пожалуйста, номер группы ещё раз в формате: 345",
            parse_mode="html",
        )
        bot.register_next_step_handler(message, nomber7, napr)


@bot.callback_query_handler(func=lambda callback: True)
def callback_message(callback):
    """Обрабатывает нажатие кнопок подтверждения группы."""
    if callback.data == "Da":
        bot.send_message(
            callback.message.chat.id,
            "Супер 😺! Напиши свои имя и фамилию в формате: Котов Иван",
            parse_mode="html",
        )
        bot.register_next_step_handler(callback.message, name7)
    elif callback.data == "Net":
        bot.send_message(
            callback.message.chat.id,
            "Начнём сначала. Введи своё направление в формате: ИБ",
            parse_mode="html",
        )
        bot.register_next_step_handler(callback.message, naprav)


def name7(message):
    """Принимает ФИО и ищет актуальную пару в базе по дате и времени."""
    napr = napr2
    group = group2
    name = message.text

    date = int(datetime.now().strftime("%d%m%Y"))
    time1 = int(datetime.now().strftime("%H%M"))
    time2 = (time1 // 100) * 60 + time1 % 100  # текущее время в минутах

    if not check_for_russian(name):
        bot.send_message(
            message.chat.id,
            "Ой, ты что-то ввёл неправильно 😿.\n\n"
            "Введи, пожалуйста, имя и фамилию ещё раз в формате: Котов Иван",
            parse_mode="html",
        )
        bot.register_next_step_handler(message, name7)
        return

    wb = load_workbook(filename=f"{napr}.xlsx")
    ws = wb[group]

    found = False
    i = 1
    while ws[f"A{i}"].value is not None:
        # ищем строку, где совпадает дата и текущее время попадает в интервал пары
        if (
            ws[f"A{i}"].value == date
            and ws[f"C{i}"].value < time2 < ws[f"D{i}"].value
        ):
            gran = ws[f"D{i}"].value  # время окончания пары
            keyboard = types.ReplyKeyboardMarkup(row_width=1, resize_keyboard=True)
            keyboard.add(
                types.KeyboardButton(
                    text="Отправить местоположение", request_location=True
                )
            )
            bot.send_message(
                message.chat.id,
                "У тебя сейчас пара, отправь мне свою геопозицию, чтобы я тебя отметил.",
                reply_markup=keyboard,
            )
            bot.register_next_step_handler(
                message, location, i, wb, ws, name, date, time2, group, gran, napr
            )
            found = True
            break
        i += 1

    if not found:
        bot.send_message(message.chat.id, "У тебя сейчас нет пары, отдыхай!")


def location(message, i, wb, ws, name, date, time2, group, gran, napr):
    """Сверяет геолокацию студента с адресом пары и отмечает его в базе."""
    if message.content_type == "location":
        coordinat = f"{message.location.longitude},{message.location.latitude}"
        address = get_address(coordinat)

        if ws[f"F{i}"].value == address:
            # дописываем ФИО в список отмеченных студентов
            ws[f"H{i}"].value = (ws[f"H{i}"].value or "") + "|" + name
            wb.save(filename=f"{napr}.xlsx")
            wb.close()
            bot.send_message(message.chat.id, "Молодец! Ты отмечен!")
            bot.register_next_step_handler(message, relax, gran)
        else:
            bot.send_message(message.chat.id, "Ты не на месте, иди учись.")
    else:
        bot.send_message(
            message.chat.id,
            "Видимо, мы не понимаем друг друга.\n"
            "Отправь мне, пожалуйста, свою геопозицию.",
        )
        bot.register_next_step_handler(
            message, location, i, wb, ws, name, date, time2, group, gran, napr
        )


def relax(message, gran):
    """Не даёт студенту отметиться повторно до конца пары."""
    r1 = int(datetime.now().strftime("%H%M"))
    r2 = (r1 // 100) * 60 + r1 % 100
    if gran > r2:
        bot.send_message(message.chat.id, "Ты уже отмечен.")
        bot.register_next_step_handler(message, relax, gran)
    else:
        bot.register_next_step_handler(message, start)


if __name__ == "__main__":
    bot.polling(none_stop=True)
