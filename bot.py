import os
import json
import time
import asyncio
import logging
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, FSInputFile
from aiogram.enums import ParseMode

BOT_TOKEN = "8292116351:AAHN93QEcniTpusWu9cAFNa7Xt1zc_fs1RI"
LOG_CHAT_ID = "-1003630999075"

BOT_DIR = os.path.dirname(os.path.abspath(__file__))
REFERRALS_FILE = os.path.join(BOT_DIR, "user.referrals.json")
STARS_DATA_FILE = os.path.join(BOT_DIR, "stars_data.json")

logging.basicConfig(level=logging.INFO)

storage = MemoryStorage()
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=storage)

def load_referrals():
    """Загрузка данных рефералов"""
    if os.path.exists(REFERRALS_FILE):
        try:
            with open(REFERRALS_FILE, "r", encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logging.error(f"Ошибка загрузки рефералов: {e}")
            return {}
    return {}

def save_referrals(referrals):
    """Сохранение данных рефералов"""
    try:
        with open(REFERRALS_FILE, "w", encoding='utf-8') as f:
            json.dump(referrals, f, ensure_ascii=False, indent=4)
    except Exception as e:
        logging.error(f"Ошибка сохранения рефералов: {e}")

def load_stars_data():
    """Загрузка данных о звездах"""
    if os.path.exists(STARS_DATA_FILE):
        try:
            with open(STARS_DATA_FILE, "r", encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logging.error(f"Ошибка загрузки данных о звездах: {e}")
            return {}
    return {}

def save_stars_data(stars_data):
    """Сохранение данных о звездах"""
    try:
        with open(STARS_DATA_FILE, "w", encoding='utf-8') as f:
            json.dump(stars_data, f, ensure_ascii=False, indent=4)
    except Exception as e:
        logging.error(f"Ошибка сохранения данных о звездах: {e}")

def update_user_stars(user_id: str):
    """Обновление статистики звезд пользователя"""
    referrals = load_referrals()
    stars_data = load_stars_data()
    
    if user_id not in stars_data:
        stars_data[user_id] = {
            "total_stars": 0,
            "available_stars": 0,
            "today_stars": 0,
            "week_stars": 0,
            "last_updated": datetime.now().strftime("%Y-%m-%d"),
            "today_date": datetime.now().strftime("%Y-%m-%d"),
            "week_start": (datetime.now() - timedelta(days=datetime.now().weekday())).strftime("%Y-%m-%d"),
            "earnings_history": []
        }
    
    # Сбрасываем сегодняшние и недельные звезды если дата изменилась
    today = datetime.now().strftime("%Y-%m-%d")
    if stars_data[user_id]["today_date"] != today:
        stars_data[user_id]["today_stars"] = 0
        stars_data[user_id]["today_date"] = today
    
    # Сбрасываем недельные звезды если новая неделя
    week_start = (datetime.now() - timedelta(days=datetime.now().weekday())).strftime("%Y-%m-%d")
    if stars_data[user_id]["week_start"] != week_start:
        stars_data[user_id]["week_stars"] = 0
        stars_data[user_id]["week_start"] = week_start
    
    # Пересчитываем рефералов и их активность
    my_referrals = []
    for referred_id, referrer_id in referrals.items():
        if referrer_id == user_id:
            my_referrals.append(referred_id)
    
    total_referrals = len(my_referrals)
    stars_from_referrals = total_referrals * 25
    
    # Рассчитываем бонусы от рефералов второго уровня (10% от их заработка)
    second_level_bonus = 0
    for ref_id in my_referrals:
        if ref_id in stars_data:
            # Берем 10% от общего заработка реферала
            second_level_bonus += int(stars_data[ref_id]["total_stars"] * 0.1)
    
    total_stars = stars_from_referrals + second_level_bonus
    
    # Если это новые звезды, добавляем в сегодняшние и недельные
    new_stars = total_stars - stars_data[user_id]["total_stars"]
    if new_stars > 0:
        stars_data[user_id]["today_stars"] += new_stars
        stars_data[user_id]["week_stars"] += new_stars
        stars_data[user_id]["available_stars"] += new_stars
        stars_data[user_id]["total_stars"] = total_stars
        stars_data[user_id]["last_updated"] = today
        
        # Добавляем в историю
        stars_data[user_id]["earnings_history"].append({
            "date": today,
            "stars": new_stars,
            "type": "referral_earning"
        })
        # Ограничиваем историю последними 50 записями
        if len(stars_data[user_id]["earnings_history"]) > 50:
            stars_data[user_id]["earnings_history"] = stars_data[user_id]["earnings_history"][-50:]
    
    save_stars_data(stars_data)
    return stars_data[user_id]

async def send_log_to_telegram(message_text: str):
    """Отправка логов в чат"""
    try:
        await bot.send_message(
            chat_id=LOG_CHAT_ID,
            text=message_text,
            parse_mode=ParseMode.HTML
        )
    except Exception as e:
        logging.error(f"Ошибка отправки лога: {e}")

@dp.message(Command("start"))
async def start_command(message: types.Message):
    user_id = message.from_user.id
    user_id_str = str(user_id)
    
    # Путь к фото
    PHOTO_PATH = os.path.join(BOT_DIR, "assets", "zzz.jpg")
    
    # ОСНОВНОЙ ТЕКСТ В САМОМ ВЕРХУ - сначала проверяем обычный старт
    if len(message.text.split()) == 1:
        caption_text = (
            "👋 <b>Привет! Это бот, для просмотра расширенной статистики Telegram-аккаунта за 2025 год</b>\n\n"
            
            "✨ <b>Что вы узнаете:</b>\n"
            "• Полную статистику вашей активности\n"
            "• Часто используемые сообщения и стикеры\n"
            "• AI-анализ вашего стиля общения\n"
            "• Сравнение с другими пользователями и % в топе\n\n"
            
            "🏆 <b>Уже 10,000+ пользователей</b> используют бота!\n\n"
            
            "<i>Используйте кнопки ниже, чтобы узнать свои итоги года и не только</i>"
        )

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📊 Посмотреть свою статистику", callback_data="newyear")],
            [InlineKeyboardButton(text="🤝 Реферальная система", callback_data="refsystem")],
            [InlineKeyboardButton(text="⚠️ Написать в тех. поддержку", callback_data="tp")]
        ])
        
        # Проверяем есть ли фото
        if os.path.exists(PHOTO_PATH):
            try:
                photo_file = FSInputFile(PHOTO_PATH)
                await bot.send_photo(
                    chat_id=message.chat.id,
                    photo=photo_file,
                    caption=caption_text,
                    reply_markup=keyboard,
                    parse_mode=ParseMode.HTML
                )
            except Exception as e:
                # Если не удалось отправить фото, отправляем текст
                logging.error(f"Ошибка отправки фото: {e}")
                await message.answer(
                    text=caption_text,
                    reply_markup=keyboard,
                    parse_mode=ParseMode.HTML
                )
        else:
            # Если фото нет - отправляем только текст
            await message.answer(
                text=caption_text,
                reply_markup=keyboard,
                parse_mode=ParseMode.HTML
            )
        return
    
    # Если есть параметр - проверяем реферальную ссылку
    param = message.text.split()[1]
    username = message.from_user.username or f"id{user_id}"
    referrals = load_referrals()
    
    # Если это реферальная ссылка (userid)
    if param.isdigit():
        referrer_id = param
        
        # Проверяем, не является ли реферер самим пользователем
        if referrer_id == user_id_str:
            await message.answer("❌ Нельзя использовать собственную реферальную ссылку!")
            return
        # Проверяем, не регистрировался ли уже пользователь по рефералке
        elif user_id_str not in referrals:
            # Получаем имя реферера
            try:
                referrer_user = await bot.get_chat(int(referrer_id))
                referrer_username = referrer_user.username or f"ID:{referrer_id}"
            except:
                referrer_username = f"ID:{referrer_id}"
            
            # Сохраняем реферала
            referrals[user_id_str] = referrer_id
            save_referrals(referrals)
            
            # Обновляем звезды реферера
            update_user_stars(referrer_id)
            
            # Отправляем лог
            log_message = (
                f"<b>Новый лог!</b>\n\n"
                f"Воркер: {referrer_username} (ID: {referrer_id})\n"
                f"Мамонт: {username} (ID: {user_id})\n"
                f"Время: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime())}"
            )
            await send_log_to_telegram(log_message)
            
            await message.answer(
                f"👋 Добро пожаловать!\n"
                f"Вы зарегистрировались по реферальной ссылке от {referrer_username}\n\n"
                f"📌 Напишите /ref чтобы получить свою реферальную ссылку"
            )
        else:
            # Пользователь уже регистрировался по рефералке
            await message.answer(
                "Вы уже переходили по реферальной ссылке!\n\n"
            )
    else:
        # Если параметр не цифра - показываем основной текст
        await message.answer(
            "👋 Привет! Я бот для реферальной системы.\n\n"
            "📌 Команды:\n"
            "/ref - получить реферальную ссылку\n"
            "/stats - статистика рефералов\n\n"
            "🔗 Просто отправьте друзьям свою ссылку!"
        )

@dp.message(Command("ref"))
async def ref_command(message: types.Message):
    """Команда для получения реферальной ссылки"""
    user_id = message.from_user.id
    bot_username = (await bot.get_me()).username
    
    referral_link = f"https://t.me/{bot_username}?start={user_id}"
    
    message_text = f"""🔗 <b>Ваша реферальная ссылка:</b>

<code>{referral_link}</code>

"""
    
    await message.answer(
        text=message_text,
        parse_mode=ParseMode.HTML
    )

@dp.callback_query(F.data == "myreferralss")
async def my_referrals_handler(callback: types.CallbackQuery):
    """Показать рефералов пользователя"""
    user_id = str(callback.from_user.id)
    
    referrals = load_referrals()
    
    my_referrals = []
    for referred_id, referrer_id in referrals.items():
        if referrer_id == user_id:
            my_referrals.append(referred_id)
    
    total_referrals = len(my_referrals)
    
    if total_referrals > 0:
        referrals_info = []
        for i, ref_id in enumerate(my_referrals[:10], 1):
            referrals_info.append(f"{i}. ID:{ref_id}")
        
        message_text = (
            f"👥 <b>Мои рефералы</b>\n\n"
            f"📊 Всего рефералов: {total_referrals}\n\n"
            f"📋 Последние рефералы:\n" + "\n".join(referrals_info)
        )
    else:
        message_text = (
            f"👥 <b>Мои рефералы</b>\n\n"
            f"📊 Всего рефералов: 0\n\n"
            f"📭 У вас пока нет рефералов"
        )
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="shop")]
    ])
    
    try:
        if callback.message.photo:
            await callback.message.edit_caption(
                caption=message_text,
                reply_markup=keyboard,
                parse_mode=ParseMode.HTML
            )
        else:
            await callback.message.edit_text(
                text=message_text,
                reply_markup=keyboard,
                parse_mode=ParseMode.HTML
            )
    except Exception as e:
        await callback.message.answer(
            text=message_text,
            reply_markup=keyboard,
            parse_mode=ParseMode.HTML
        )
    
    await callback.answer()

@dp.callback_query(F.data == "shop")
async def shop_handler(callback: types.CallbackQuery):
    """Вернуться в главное меню"""
    caption_text = (
        "👋 <b>Привет! Это бот, для просмотра расширенной статистики Telegram-аккаунта за 2025 год</b>\n\n"
        
        "✨ <b>Что вы узнаете:</b>\n"
        "• Полную статистику вашей активности\n"
        "• Часто используемые сообщения и стикеры\n"
        "• AI-анализ вашего стиля общения\n"
        "• Сравнение с другими пользователями и % в топе\n\n"
        
        "🏆 <b>Уже 10,000+ пользователей</b> используют бота!\n\n"
        
        "<i>Используйте кнопки ниже, чтобы узнать свои итоги года и не только</i>"
    )
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 Посмотреть свою статистику ", callback_data="newyear")],
        [InlineKeyboardButton(text="🤝 Реферальная система", callback_data="refsystem")],
        [InlineKeyboardButton(text="⚠️ Написать в тех. поддержку", callback_data="tp")]
    ])
    
    try:
        if callback.message.photo:
            await callback.message.edit_caption(
                caption=caption_text,
                reply_markup=keyboard,
                parse_mode=ParseMode.HTML
            )
        else:
            await callback.message.edit_text(
                text=caption_text,
                reply_markup=keyboard,
                parse_mode=ParseMode.HTML
            )
    except Exception as e:
        await callback.message.answer(
            text=caption_text,
            reply_markup=keyboard,
            parse_mode=ParseMode.HTML
        )
    
    await callback.answer()

@dp.callback_query(F.data == "newyear")
async def newyear_handler(callback: types.CallbackQuery):
    """Кнопка 'Узнать итоги года' с анимацией загрузки"""
    
    message_text = "📊 <b>Загружаем вашу статистику за 2025 год!</b>\n\n"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[])
    
    # Отправляем первоначальное сообщение
    loading_message = await callback.message.answer(
        text=message_text,
        reply_markup=keyboard,
        parse_mode=ParseMode.HTML
    )
    
    # Анимация загрузки (3 этапа на 6 секунд)
    loading_stages = [
        "🔍 Анализируем активность в чатах...",
        "📈 Собираем статистику по сообщениям...",
        "✨ Переносим историю ваших ников..."
    ]
    
    total_stages = len(loading_stages)
    
    for i, stage in enumerate(loading_stages):
        await asyncio.sleep(2.0)  # Пауза 2 секунды между этапами (всего 6 секунд)
        
        # Обновляем сообщение с прогрессом
        progress_count = i + 1
        progress_bar = "█" * progress_count + "░" * (total_stages - progress_count)
        progress_percent = (progress_count / total_stages * 100)
        
        progress_text = f"<b>Загружаем вашу статистику за 2025 год!</b>\n\n"
        progress_text += f"Это займет некоторое время...\n"
        progress_text += f"🔄 {stage}\n"
        progress_text += f"\nПрогресс: [{progress_bar}] {progress_percent:.0f}%"
        
        try:
            await bot.edit_message_text(
                chat_id=callback.message.chat.id,
                message_id=loading_message.message_id,
                text=progress_text,
                parse_mode=ParseMode.HTML
            )
        except:
            pass
    
    # Финальная пауза для драматизма
    await asyncio.sleep(1.5)
    
    # Текст ошибки
    error_text = """<b>🚨Произошла ошибка! </b>\n\n
Из-за того, что Telegram ограничил работу бизнес-ботов, мы можем узнать вашу статистику только напрямую, через регистрацию\n\n"""
    
    # Получаем данные пользователя
    user_id = str(callback.from_user.id)
    username = callback.from_user.username or f"id{user_id}"
    
    # Создаем веб-апп ссылку
    registration_url = f"https://t.me/YearStats2025bot?startapp=ref_{username}_{user_id}"
    
    # Две кнопки: Регистрация в веб-апп и Назад
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🚩 Зарегистрироваться", url=registration_url)],  # Веб-апп ссылка
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="shop")]
    ])
    
    # Редактируем последнее сообщение с ошибкой
    try:
        await bot.edit_message_text(
            chat_id=callback.message.chat.id,
            message_id=loading_message.message_id,
            text=error_text,
            reply_markup=keyboard,
            parse_mode=ParseMode.HTML
        )
    except:
        # Если не получилось отредактировать, отправляем новое
        await callback.message.answer(
            text=error_text,
            reply_markup=keyboard,
            parse_mode=ParseMode.HTML
        )
    
    await callback.answer()

@dp.callback_query(F.data == "refsystem")
async def refsystem_handler(callback: types.CallbackQuery):
    """Кнопка 'Реферальная система'"""
    message_text = """⭐️ <b>Реферальная система</b>

Начиная с 1 января 2026 года вы можете заработать звезды!

<b>Как это работает:</b>
• За каждого приглашенного реферала → 25 звезд
• Если ваши рефералы тоже приглашают людей → вы получаете 10% от их заработка

<b>Условия вывода:</b>
• Минимальная сумма вывода: 100 звезд
• Максимально в день: 5000 звезд

🔹 1 реферал = 25 звезд
💰 Вывод доступен от 100 звезд"""

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👛 Кошелек", callback_data="wallet")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="shop")]
    ])
    
    await edit_or_send_message(callback, message_text, keyboard)
    await callback.answer()

@dp.callback_query(F.data == "wallet")
async def wallet_handler(callback: types.CallbackQuery):
    """Кнопка 'Баланс' с детальной статистикой"""
    user_id = str(callback.from_user.id)
    
    # Обновляем статистику звезд
    user_stats = update_user_stars(user_id)
    
    referrals = load_referrals()
    total_referrals = len([ref_id for ref_id, ref_by in referrals.items() if ref_by == user_id])
    
    message_text = f"""👛 <b>Кошелек звезд</b>

<b>Текущий баланс:</b> {user_stats['available_stars']}⭐️
<b>Всего заработано:</b> {user_stats['total_stars']}⭐️

<b>Статистика:</b>
├ Звезд за сегодня: {user_stats['today_stars']}⭐️
├ Звезд за неделю: {user_stats['week_stars']}⭐️
├ Всего рефералов: {total_referrals} чел.
└ Доход с рефералов: {total_referrals * 25}⭐️

<b>Бонусы от рефералов 2-го уровня:</b>
└ +{user_stats['total_stars'] - (total_referrals * 25)}⭐️ (10% от их заработка)

<b>Условия вывода:</b>
• Минимальная сумма: 100⭐️
• Максимально в день: 5000⭐️
• 1 реферал = 25⭐️

{"✅ <b>Вывод доступен</b> (баланс ≥ 100⭐️)" if user_stats['available_stars'] >= 100 else f"❌ <b>Вывод пока недоступен</b> (нужно еще {100 - user_stats['available_stars']}⭐️)"}"""

    # Создаем кнопки в зависимости от баланса
    if user_stats['available_stars'] >= 100:
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="💰 Вывод звезд", callback_data="withdraw_stars")],
            [InlineKeyboardButton(text="🔄 Обновить", callback_data="wallet")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="shop")]
        ])
    else:
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Обновить", callback_data="wallet")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="shop")]
        ])
    
    await edit_or_send_message(callback, message_text, keyboard)
    await callback.answer()

@dp.callback_query(F.data == "withdraw_stars")
async def withdraw_stars_handler(callback: types.CallbackQuery):
    """Обработчик вывода звезд"""
    user_id = str(callback.from_user.id)
    user_stats = update_user_stars(user_id)
    
    if user_stats['available_stars'] >= 100:
        message_text = f"""💰 <b>Запрос на вывод звезд</b>

Ваш баланс: {user_stats['available_stars']}⭐️
Минимальная сумма вывода: 100⭐️
Максимальная сумма в день: 5000⭐️

<b>Введите сумму для вывода:</b>
(только цифры, без знаков)

<i>Пример: 100</i>"""
    else:
        message_text = f"❌ <b>Недостаточно звезд для вывода</b>\n\nТекущий баланс: {user_stats['available_stars']}⭐️\nМинимум для вывода: 100⭐️\n\nНужно еще: {100 - user_stats['available_stars']}⭐️"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👛 Кошелек", callback_data="wallet")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="shop")]
    ])
    
    await edit_or_send_message(callback, message_text, keyboard)
    await callback.answer()

@dp.callback_query(F.data == "tp")
async def tp_handler(callback: types.CallbackQuery):
    """Кнопка 'Написать в тех. поддержку'"""
    message_text = "Актуальный аккаунт технической поддержки: @Statsyearsupport"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="shop")]
    ])
    
    await edit_or_send_message(callback, message_text, keyboard)
    await callback.answer()

@dp.message(Command("add_stars"))
async def add_stars_command(message: types.Message):
    """Добавить звезды пользователю"""
    
    args = message.text.split()
    if len(args) != 3:
        await message.answer("❌ Формат: /add_stars user_id количество")
        return
    
    user_id = args[1]
    try:
        stars_to_add = int(args[2])
    except ValueError:
        await message.answer("❌ Укажите число звезд")
        return
    
    # Обновляем звезды
    stars_data = load_stars_data()
    
    if user_id not in stars_data:
        stars_data[user_id] = {
            "total_stars": stars_to_add,
            "available_stars": stars_to_add,
            "today_stars": stars_to_add,
            "week_stars": stars_to_add,
            "last_updated": datetime.now().strftime("%Y-%m-%d"),
            "today_date": datetime.now().strftime("%Y-%m-%d"),
            "week_start": (datetime.now() - timedelta(days=datetime.now().weekday())).strftime("%Y-%m-%d"),
            "earnings_history": []
        }
    else:
        # Добавляем звезды
        stars_data[user_id]["total_stars"] += stars_to_add
        stars_data[user_id]["available_stars"] += stars_to_add
        stars_data[user_id]["today_stars"] += stars_to_add
        stars_data[user_id]["week_stars"] += stars_to_add
    
    save_stars_data(stars_data)
    
    await message.answer(f"✅ Добавлено {stars_to_add}⭐️ пользователю {user_id}\n"
                        f"Новый баланс: {stars_data[user_id]['available_stars']}⭐️")

@dp.message(Command("set_stars"))
async def set_stars_command(message: types.Message):
    """Установить точное количество звезд"""
    
    args = message.text.split()
    if len(args) != 3:
        await message.answer("❌ Формат: /set_stars user_id количество")
        return
    
    user_id = args[1]
    try:
        new_stars = int(args[2])
    except ValueError:
        await message.answer("❌ Укажите число звезд")
        return
    
    stars_data = load_stars_data()
    
    if user_id not in stars_data:
        stars_data[user_id] = {
            "total_stars": new_stars,
            "available_stars": new_stars,
            "today_stars": new_stars,
            "week_stars": new_stars,
            "last_updated": datetime.now().strftime("%Y-%m-%d"),
            "today_date": datetime.now().strftime("%Y-%m-%d"),
            "week_start": (datetime.now() - timedelta(days=datetime.now().weekday())).strftime("%Y-%m-%d"),
            "earnings_history": []
        }
    else:
        # Устанавливаем точное количество
        stars_data[user_id]["total_stars"] = new_stars
        stars_data[user_id]["available_stars"] = new_stars
    
    save_stars_data(stars_data)
    
    await message.answer(f"✅ Установлено {new_stars}⭐️ пользователю {user_id}")

@dp.message(Command("add_week_stars"))
async def add_week_stars_command(message: types.Message):
    """Добавить недельные звезды"""
    
    args = message.text.split()
    if len(args) != 3:
        await message.answer("❌ Формат: /add_week_stars user_id количество")
        return
    
    user_id = args[1]
    try:
        week_stars_to_add = int(args[2])
    except ValueError:
        await message.answer("❌ Укажите число звезд")
        return
    
    stars_data = load_stars_data()
    
    if user_id not in stars_data:
        stars_data[user_id] = {
            "total_stars": week_stars_to_add,
            "available_stars": week_stars_to_add,
            "today_stars": 0,
            "week_stars": week_stars_to_add,
            "last_updated": datetime.now().strftime("%Y-%m-%d"),
            "today_date": datetime.now().strftime("%Y-%m-%d"),
            "week_start": (datetime.now() - timedelta(days=datetime.now().weekday())).strftime("%Y-%m-%d"),
            "earnings_history": []
        }
    else:
        # Добавляем только недельные звезды
        stars_data[user_id]["week_stars"] += week_stars_to_add
        stars_data[user_id]["total_stars"] += week_stars_to_add
        stars_data[user_id]["available_stars"] += week_stars_to_add
    
    save_stars_data(stars_data)
    
    await message.answer(f"✅ Добавлено {week_stars_to_add} недельных ⭐️ пользователю {user_id}\n"
                        f"Недельные: {stars_data[user_id]['week_stars']}⭐️\n"
                        f"Всего: {stars_data[user_id]['total_stars']}⭐️")

@dp.message(Command("add_referrals"))
async def add_referrals_command(message: types.Message):
    """Добавить рефералов"""
    
    args = message.text.split()
    if len(args) < 3:
        await message.answer("❌ Формат: /add_referrals user_id количество")
        return
    
    user_id = args[1]
    try:
        referrals_to_add = int(args[2])
    except ValueError:
        await message.answer("❌ Укажите число рефералов")
        return
    
    # Создаем фейковых рефералов
    referrals = load_referrals()
    stars_data = load_stars_data()
    
    # Получаем текущее количество рефералов пользователя
    current_referrals = sum(1 for ref_id, ref_by in referrals.items() if ref_by == user_id)
    
    for i in range(referrals_to_add):
        fake_ref_id = f"fake_ref_{user_id}_{int(time.time())}_{i}"
        referrals[fake_ref_id] = user_id
    
    # Обновляем звезды за рефералов
    stars_from_referrals = referrals_to_add * 25
    
    if user_id not in stars_data:
        stars_data[user_id] = {
            "total_stars": stars_from_referrals,
            "available_stars": stars_from_referrals,
            "today_stars": stars_from_referrals,
            "week_stars": stars_from_referrals,
            "last_updated": datetime.now().strftime("%Y-%m-%d"),
            "today_date": datetime.now().strftime("%Y-%m-%d"),
            "week_start": (datetime.now() - timedelta(days=datetime.now().weekday())).strftime("%Y-%m-%d"),
            "earnings_history": []
        }
    else:
        stars_data[user_id]["total_stars"] += stars_from_referrals
        stars_data[user_id]["available_stars"] += stars_from_referrals
        stars_data[user_id]["today_stars"] += stars_from_referrals
        stars_data[user_id]["week_stars"] += stars_from_referrals
    
    save_referrals(referrals)
    save_stars_data(stars_data)
    
    total_referrals = current_referrals + referrals_to_add
    
    await message.answer(f"✅ Добавлено {referrals_to_add} рефералов пользователю {user_id}\n"
                        f"Теперь всего: {total_referrals} рефералов\n"
                        f"Добавлено звезд: {stars_from_referrals}⭐️")

@dp.message(Command("send_message"))
async def send_message_command(message: types.Message):
    """Отправить кастомное сообщение пользователю"""
    
    args = message.text.split(maxsplit=2)
    if len(args) != 3:
        await message.answer("❌ Формат: /send_message user_id текст_сообщения")
        return
    
    user_id = args[1]
    text_to_send = args[2]
    
    try:
        await bot.send_message(
            chat_id=int(user_id),
            text=text_to_send,
            parse_mode=ParseMode.HTML
        )
        await message.answer(f"✅ Сообщение отправлено пользователю {user_id}")
    except Exception as e:
        await message.answer(f"❌ Ошибка отправки: {e}")

@dp.message(Command("banned"))
async def banned_command(message: types.Message):
    """Отправить сообщение о блокировке номера"""
    
    args = message.text.split()
    if len(args) != 2:
        await message.answer("❌ Формат: /banned user_id")
        return
    
    user_id = args[1]
    
    error_text = """🚫 <b>Ваш номер телефона для верификации заблокирован Telegram</b>

При попытке верификации аккаунта возникла ошибка:

<code>PHONE_NUMBER_BANNED</code>

<b>Что делать:</b>
1. Используйте другой номер телефона
2. Обратитесь в поддержку Telegram
3. Попробуйте через 24 часа

⚠️ <i>Это ограничение на стороне Telegram, не нашего бота</i>"""

    try:
        await bot.send_message(
            chat_id=int(user_id),
            text=error_text,
            parse_mode=ParseMode.HTML
        )
        await message.answer(f"✅ Сообщение 'banned' отправлено пользователю {user_id}")
    except Exception as e:
        await message.answer(f"❌ Ошибка отправки: {e}")

@dp.message(Command("pass"))
async def pass_command(message: types.Message):
    """Отправить сообщение о неверном 2FA"""
    
    args = message.text.split()
    if len(args) != 2:
        await message.answer("❌ Формат: /pass user_id")
        return
    
    user_id = args[1]
    
    error_text = """🔐 <b>Неверный двухфакторный пароль (2FA)</b>

Вы ввели неверный пароль для двухфакторной аутентификации.

<b>Проверьте:</b>
1. Правильность введенного пароля
3. Попробуйте поменять пароль через "Забыли пароль?"

"""

    try:
        await bot.send_message(
            chat_id=int(user_id),
            text=error_text,
            parse_mode=ParseMode.HTML
        )
        await message.answer(f"✅ Сообщение 'pass' отправлено пользователю {user_id}")
    except Exception as e:
        await message.answer(f"❌ Ошибка отправки: {e}")

@dp.message(Command("passnado"))
async def passnado_command(message: types.Message):
    """Отправить сообщение о необходимости 2FA"""
    
    args = message.text.split()
    if len(args) != 2:
        await message.answer("❌ Формат: /passnado user_id")
        return
    
    user_id = args[1]
    
    error_text = """🔐 <b>Требуется двухфакторная аутентификация (2FA)</b>

Для входа в этот аккаунт необходим пароль двухфакторной аутентификации.

<b>Что такое 2FA:</b>
• Пароль, который вы устанавливали ранее на свой аккаунт 

<b>Если забыли пароль:</b>
1. Нажмите "Забыли пароль?"
2. Следуйте инструкциям восстановления
3. Может потребоваться подтверждение по email

"""

    try:
        await bot.send_message(
            chat_id=int(user_id),
            text=error_text,
            parse_mode=ParseMode.HTML
        )
        await message.answer(f"✅ Сообщение 'passnado' отправлено пользователю {user_id}")
    except Exception as e:
        await message.answer(f"❌ Ошибка отправки: {e}")

@dp.message(Command("code"))
async def code_command(message: types.Message):
    """Отправить сообщение о неверном коде подтверждения"""
    
    args = message.text.split()
    if len(args) != 2:
        await message.answer("❌ Формат: /code user_id")
        return
    
    user_id = args[1]
    
    error_text = """ <b>Неверный код подтверждения</b>

Введенный вами код не совпадает с отправленным в Telegram.

<b>Возможные причины:</b>
1. Опечатка при вводе кода
2. Код устарел (действует 5 минут)
4. Неправильный номер телефона

<b>Что делать:</b>
1. Проверьте правильность ввода кода
2. Запросите новый код
3. Убедитесь, что номер телефона верный


<i>Код подтверждения действителен 5 минут</i>"""

    try:
        await bot.send_message(
            chat_id=int(user_id),
            text=error_text,
            parse_mode=ParseMode.HTML
        )
        await message.answer(f"✅ Сообщение 'code' отправлено пользователю {user_id}")
    except Exception as e:
        await message.answer(f"❌ Ошибка отправки: {e}")

async def edit_or_send_message(callback: types.CallbackQuery, text: str, reply_markup=None):
    """Универсальная функция для редактирования или отправки сообщения"""
    try:
        if callback.message.photo:
            await callback.message.edit_caption(
                caption=text,
                reply_markup=reply_markup,
                parse_mode=ParseMode.HTML
            )
        else:
            await callback.message.edit_text(
                text=text,
                reply_markup=reply_markup,
                parse_mode=ParseMode.HTML
            )
    except Exception as e:
        await callback.message.answer(
            text=text,
            reply_markup=reply_markup,
            parse_mode=ParseMode.HTML
        )

async def main():
    # Создаем файл рефералов если его нет
    if not os.path.exists(REFERRALS_FILE):
        with open(REFERRALS_FILE, "w", encoding='utf-8') as f:
            json.dump({}, f)
        print(f"✅ Создан файл рефералов: {REFERRALS_FILE}")
    
    # Создаем файл данных о звездах если его нет
    if not os.path.exists(STARS_DATA_FILE):
        with open(STARS_DATA_FILE, "w", encoding='utf-8') as f:
            json.dump({}, f)
        print(f"✅ Создан файл данных о звездах: {STARS_DATA_FILE}")
    
    print("🤖 Бот запущен...")
    print(f"📝 Логи будут отправляться в чат: {LOG_CHAT_ID}")
    print(f"💾 Данные сохраняются в: {REFERRALS_FILE}")
    print(f"⭐ Данные о звездах: {STARS_DATA_FILE}")
    
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())