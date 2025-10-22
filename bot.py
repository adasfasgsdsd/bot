import asyncio
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.types import Message
from aiogram.filters import Command
from datetime import datetime, time, timedelta
import pytz

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Токен вашего бота
BOT_TOKEN = "8498111382:AAE2RgNgtQAL-U5LEEg-qFclVRHDeJvzn3s"

# Инициализация бота и диспетчера
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# ID чата где находится бот (замените на реальный ID вашего чата)
GROUP_CHAT_ID = -1003095575471  # Замените на реальный ID чата

# Список chat_id для отправки напоминаний (личные сообщения)
chat_ids = set()
# Пользователи, которые подтвердили участие (только на сегодняшнюю тренировку)
confirmed_users = set()
# Специальный пользователь для спама
SPECIAL_USER_ID = 8116285727

def is_training_day():
    """Проверяет, сегодня ли день тренировки (суббота)"""
    tz = pytz.timezone('Asia/Novosibirsk')
    now = datetime.now(tz)
    return now.weekday() == 5  # 5 = суббота

def get_next_training_date():
    """Возвращает дату следующей тренировки"""
    tz = pytz.timezone('Asia/Novosibirsk')
    now = datetime.now(tz)
    
    days_ahead = 5 - now.weekday()  # 5 = суббота
    if days_ahead < 0 or (days_ahead == 0 and now.time() >= time(11, 0)):
        days_ahead += 7
    
    next_training = now + timedelta(days=days_ahead)
    return next_training.date()

def is_confirmation_valid():
    """Проверяет, можно ли подтверждать участие (только в день тренировки до 11:00)"""
    if not is_training_day():
        return False
    
    tz = pytz.timezone('Asia/Novosibirsk')
    now = datetime.now(tz)
    return now.time() < time(11, 0)  # Можно подтверждать только до 11:00

@dp.message(Command("start"))
async def cmd_start(message: Message):
    """Обработчик команды /start в личных сообщениях"""
    if message.chat.type == "private":
        chat_ids.add(message.chat.id)
        await message.answer(
            "Привет! Я бот для напоминаний о тренировках. \n"
            "Каждую субботу в 11:00 по времени Прокопьевска я буду напоминать о тренировке у Чайки!\n\n"
            "📅 Расписание напоминаний:\n"
            "• За 2 часа до тренировки\n"
            "• За 1 час до тренировки\n" 
            "• За 30 минут до тренировки\n"
            "• Время тренировки!\n\n"
            "✅ Подтвердить участие можно только в день тренировки (суббота) до 11:00!\n\n"
            "📋 Доступные команды:\n"
            "/status - статус тренировки\n"
            "/confirm - подтвердить участие\n"
            "/unconfirm - отменить участие\n"
            "/list - список участников\n"
            "/info - информация о тренировке\n"
            "/help - помощь"
        )
        logger.info(f"Новый пользователь в ЛС: {message.chat.id}")

@dp.message(Command("help"))
async def cmd_help(message: Message):
    """Помощь по командам"""
    help_text = """
🤖 Бот-напоминалка о тренировках

📋 Доступные команды:
/start - начать работу с ботом (в ЛС)
/status - статус следующей тренировки
/confirm - подтвердить участие (только в субботу до 11:00)
/unconfirm - отменить участие  
/list - список подтвердивших участников
/info - информация о тренировке
/help - эта справка

⏰ Напоминания приходят:
• За 2 часа до тренировки
• За 1 час до тренировки
• За 30 минут до тренировки
• В время тренировки

📍 Место: Чайка
🕚 Время: Суббота 11:00
✅ Подтверждение: Только в день тренировки!
    """
    await message.answer(help_text)

@dp.message(Command("status"))
async def cmd_status(message: Message):
    """Показывает статус напоминаний"""
    tz = pytz.timezone('Asia/Novosibirsk')
    next_training = get_next_saturday_11am()
    now = datetime.now(tz)
    
    time_until = next_training - now
    days = time_until.days
    hours = time_until.seconds // 3600
    minutes = (time_until.seconds % 3600) // 60
    
    reminders = [
        f"• За 2 часа: {(next_training - timedelta(hours=2)).strftime('%H:%M')}",
        f"• За 1 час: {(next_training - timedelta(hours=1)).strftime('%H:%M')}",
        f"• За 30 мин: {(next_training - timedelta(minutes=30)).strftime('%H:%M')}",
        f"• Начало: {next_training.strftime('%H:%M')}"
    ]
    
    confirmation_status = "✅ Можно подтвердить участие" if is_confirmation_valid() else "❌ Подтверждение недоступно"
    
    status_text = (
        f"📊 Статус тренировки:\n"
        f"Следующая тренировка: {next_training.strftime('%d.%m.%Y')}\n"
        f"Осталось: {days} дн. {hours} ч. {minutes} мин.\n"
        f"Статус подтверждения: {confirmation_status}\n\n"
        f"⏰ Расписание напоминаний:\n" + "\n".join(reminders) + f"\n\n"
        f"👥 Участники:\n"
        f"Подписчиков: {len(chat_ids)}\n"
        f"Подтвердили сегодня: {len(confirmed_users)}"
    )
    
    await message.answer(status_text)

@dp.message(Command("confirm"))
async def cmd_confirm(message: Message):
    """Подтвердить участие в тренировке (только в день тренировки)"""
    user_id = message.from_user.id
    username = message.from_user.username or message.from_user.first_name
    
    # Проверяем, можно ли подтверждать
    if not is_confirmation_valid():
        next_training = get_next_saturday_11am()
        error_text = (
            f"❌ Подтвердить участие можно только в день тренировки (суббота) до 11:00!\n\n"
            f"Следующая тренировка: {next_training.strftime('%d.%m.%Y')}\n"
            f"Напоминание придет утром в субботу!"
        )
        
        if message.chat.type != "private":
            await message.reply(error_text)
        else:
            await message.answer(error_text)
        return
    
    if user_id in confirmed_users:
        confirm_text = "✅ Ты уже подтвердил участие в сегодняшней тренировке!"
    else:
        confirmed_users.add(user_id)
        confirm_text = (
            f"🎉 Отлично, {username}! Ты подтвердил участие в сегодняшней тренировке!\n\n"
            f"Ждем тебя сегодня в 11:00 у Чайки! 🏐\n\n"
            f"Не забудь:\n"
            f"• Спортивная форма\n"
            f"• Сменная обувь\n"
            f"• Вода\n"
            f"• Хорошее настроение! 😊"
        )
        
        logger.info(f"Пользователь {user_id} подтвердил участие на сегодня")
        
        # Если это специальный пользователь - отправляем благодарность
        if user_id == SPECIAL_USER_ID:
            special_text = "🔥 Особое спасибо за подтверждение! Ты самый ответственный! 💪"
            if message.chat.type != "private":
                await message.reply(special_text)
            else:
                await message.answer(special_text)
    
    if message.chat.type != "private":
        await message.reply(confirm_text)
        # Также отправляем в личные сообщения если есть подписка
        if user_id in chat_ids and user_id not in confirmed_users:
            await bot.send_message(user_id, confirm_text)
    else:
        await message.answer(confirm_text)

@dp.message(Command("unconfirm"))
async def cmd_unconfirm(message: Message):
    """Отменить участие в тренировке"""
    user_id = message.from_user.id
    username = message.from_user.username or message.from_user.first_name
    
    if not is_confirmation_valid():
        error_text = "❌ Отменить участие можно только в день тренировки до 11:00!"
        if message.chat.type != "private":
            await message.reply(error_text)
        else:
            await message.answer(error_text)
        return
    
    if user_id in confirmed_users:
        confirmed_users.discard(user_id)
        unconfirm_text = (
            f"😔 Жаль, {username}! Ты отменил участие в сегодняшней тренировке.\n"
            f"Надеемся увидеть тебя в следующий раз! 🤗"
        )
        
        if message.chat.type != "private":
            await message.reply(unconfirm_text)
        else:
            await message.answer(unconfirm_text)
            
        logger.info(f"Пользователь {user_id} отменил участие")
    else:
        if message.chat.type != "private":
            await message.reply("Ты еще не подтверждал участие в сегодняшней тренировке.")
        else:
            await message.answer("Ты еще не подтверждал участие в сегодняшней тренировке.")

@dp.message(Command("list"))
async def cmd_list(message: Message):
    """Показать список подтвердивших участников на сегодня"""
    if not is_training_day():
        if message.chat.type != "private":
            await message.reply("📝 Список участников доступен только в день тренировки (суббота).")
        else:
            await message.answer("📝 Список участников доступен только в день тренировки (суббота).")
        return
    
    if not confirmed_users:
        if message.chat.type != "private":
            await message.reply("📝 Пока никто не подтвердил участие в сегодняшней тренировке.")
        else:
            await message.answer("📝 Пока никто не подтвердил участие в сегодняшней тренировке.")
        return
    
    users_list = "📋 Список участников на сегодня:\n"
    for i, user_id in enumerate(confirmed_users, 1):
        try:
            user = await bot.get_chat(user_id)
            username = f"@{user.username}" if user.username else user.first_name
            users_list += f"{i}. {username}\n"
        except:
            users_list += f"{i}. Пользователь {user_id}\n"
    
    users_list += f"\nВсего: {len(confirmed_users)} человек"
    
    if message.chat.type != "private":
        await message.reply(users_list)
    else:
        await message.answer(users_list)

async def clear_daily_confirmation():
    """Очищает подтверждения каждый день после тренировки"""
    while True:
        tz = pytz.timezone('Asia/Novosibirsk')
        now = datetime.now(tz)
        
        # Очищаем подтверждения каждый день в 12:00 (после тренировки)
        clear_time = now.replace(hour=12, minute=0, second=0, microsecond=0)
        if now > clear_time:
            clear_time += timedelta(days=1)
        
        wait_seconds = (clear_time - now).total_seconds()
        logger.info(f"Очистка подтверждений через: {wait_seconds:.0f} секунд")
        
        await asyncio.sleep(wait_seconds)
        
        # Очищаем подтверждения
        if confirmed_users:
            logger.info(f"Очищено подтверждений: {len(confirmed_users)}")
            confirmed_users.clear()
        
        # Ждем 1 минуту перед следующей проверкой
        await asyncio.sleep(60)

async def send_reminder(reminder_type: str):
    """Отправка напоминаний всем пользователям"""
    if reminder_type == "2_hours":
        message_text = (
            "⏰ НАПОМИНАНИЕ О ТРЕНИРОВКЕ!\n\n"
            "До тренировки осталось 2 часа! ⏳\n"
            "Место: Чайка\n"
            "Время: 11:00\n\n"
            "Начинай собираться! 🏐\n"
            "Подтверди участие: /confirm\n\n"
            "✅ Подтвердить можно только сегодня до 11:00!"
        )
    elif reminder_type == "1_hour":
        message_text = (
            "⏰ НАПОМИНАНИЕ О ТРЕНИРОВКЕ!\n\n"
            "До тренировки остался 1 час! ⏳\n"
            "Место: Чайка\n"
            "Время: 11:00\n\n"
            "Пора выходить! 🚗\n"
            "Подтверди участие: /confirm\n\n"
            "✅ Подтвердить можно только сегодня до 11:00!"
        )
    elif reminder_type == "30_min":
        message_text = (
            "⏰ НАПОМИНАНИЕ О ТРЕНИРОВКЕ!\n\n"
            "До тренировки осталось 30 минут! ⏳\n"
            "Место: Чайка\n"
            "Время: 11:00\n\n"
            "Скоро начинаем! 💪\n"
            "Подтверди участие: /confirm\n\n"
            "✅ Подтвердить можно только сегодня до 11:00!"
        )
    elif reminder_type == "start":
        message_text = (
            "🏐 ТРЕНИРОВКА НАЧИНАЕТСЯ!\n\n"
            "Тренировка у Чайки прямо сейчас!\n"
            "Время: 11:00\n\n"
            "Ждем тебя! 🏐\n\n"
            "Список участников: /list"
        )
    else:
        return
    
    # Отправляем в личные сообщения
    success_count = 0
    for chat_id in chat_ids.copy():
        try:
            await bot.send_message(chat_id, message_text)
            success_count += 1
            logger.info(f"Напоминание '{reminder_type}' отправлено в ЛС {chat_id}")
        except Exception as e:
            logger.error(f"Ошибка отправки в ЛС {chat_id}: {e}")
            chat_ids.discard(chat_id)
    
    # Отправляем в групповой чат
    try:
        await bot.send_message(GROUP_CHAT_ID, message_text)
        success_count += 1
        logger.info(f"Напоминание '{reminder_type}' отправлено в группу")
    except Exception as e:
        logger.error(f"Ошибка отправки в группу: {e}")
    
    logger.info(f"Успешно отправлено напоминаний '{reminder_type}': {success_count}")
    
    # Проверяем подтверждение у специального пользователя и спамим если не подтвердил
    if reminder_type in ["2_hours", "1_hour"] and SPECIAL_USER_ID in chat_ids and SPECIAL_USER_ID not in confirmed_users:
        await spam_special_user(reminder_type)

async def spam_special_user(reminder_type: str):
    """Спамит специальному пользователю если он не подтвердил участие"""
    if not is_confirmation_valid():
        return  # Не спамим если нельзя подтверждать
    
    try:
        spam_messages = [
            "🔔 Эй! Ты еще не подтвердил участие на сегодня! /confirm",
            "🏐 Не забудь подтвердить сегодняшнюю тренировку! /confirm", 
            "📝 Ждем твоего подтверждения на сегодня! /confirm",
            "💪 Ты идешь на тренировку сегодня? Подтверди! /confirm"
        ]
        
        for i, spam_msg in enumerate(spam_messages):
            await asyncio.sleep(10)  # Ждем 10 секунд между сообщениями
            await bot.send_message(SPECIAL_USER_ID, spam_msg)
            logger.info(f"Спам сообщение {i+1} отправлено {SPECIAL_USER_ID}")
            
    except Exception as e:
        logger.error(f"Ошибка спама {SPECIAL_USER_ID}: {e}")

def get_next_saturday_11am():
    """Вычисляет следующую субботу 11:00 по времени Прокопьевска"""
    tz = pytz.timezone('Asia/Novosibirsk')
    now = datetime.now(tz)
    
    days_ahead = 5 - now.weekday()  # 5 = суббота
    if days_ahead < 0 or (days_ahead == 0 and now.time() >= time(11, 0)):
        days_ahead += 7
    
    next_saturday = now + timedelta(days=days_ahead)
    next_saturday = next_saturday.replace(hour=11, minute=0, second=0, microsecond=0)
    
    return next_saturday

async def schedule_reminder(reminder_type: str, delay: float):
    """Планирует одно напоминание"""
    await asyncio.sleep(delay)
    await send_reminder(reminder_type)

async def schedule_all_reminders():
    """Планирует все напоминания на следующую субботу"""
    next_training = get_next_saturday_11am()
    tz = pytz.timezone('Asia/Novosibirsk')
    now = datetime.now(tz)
    
    # Время до каждого напоминания
    time_2_hours = (next_training - timedelta(hours=2) - now).total_seconds()
    time_1_hour = (next_training - timedelta(hours=1) - now).total_seconds()
    time_30_min = (next_training - timedelta(minutes=30) - now).total_seconds()
    time_start = (next_training - now).total_seconds()
    
    # Планируем только будущие напоминания
    reminders = [
        ("2_hours", time_2_hours),
        ("1_hour", time_1_hour),
        ("30_min", time_30_min),
        ("start", time_start)
    ]
    
    for reminder_type, reminder_time in reminders:
        if reminder_time > 0:
            asyncio.create_task(schedule_reminder(reminder_type, reminder_time))
            logger.info(f"Запланировано напоминание '{reminder_type}' через {reminder_time:.0f} сек.")
        else:
            logger.info(f"Напоминание '{reminder_type}' пропущено (уже прошло)")

async def scheduler():
    """Основной планировщик напоминаний"""
    while True:
        next_training = get_next_saturday_11am()
        tz = pytz.timezone('Asia/Novosibirsk')
        now = datetime.now(tz)
        
        # Время до следующей субботы 00:00 (для перепланирования)
        next_saturday_midnight = next_training.replace(hour=0, minute=0, second=0)
        if next_saturday_midnight < now:
            next_saturday_midnight += timedelta(days=7)
        
        wait_until_planning = (next_saturday_midnight - now).total_seconds()
        
        logger.info(f"Следующая тренировка: {next_training}")
        logger.info(f"Планирование напоминаний через: {wait_until_planning:.0f} сек.")
        
        # Планируем напоминания для следующей тренировки
        await schedule_all_reminders()
        
        # Ждем до следующего планирования (следующая суббота в 00:00)
        await asyncio.sleep(max(wait_until_planning, 60))

async def main():
    """Основная функция"""
    # Запускаем планировщик напоминаний
    asyncio.create_task(scheduler())
    
    # Запускаем очистку подтверждений
    asyncio.create_task(clear_daily_confirmation())
    
    # Запускаем бота
    logger.info("Бот запущен...")
    logger.info(f"Специальный пользователь для спама: {SPECIAL_USER_ID}")
    logger.info(f"ID группового чата: {GROUP_CHAT_ID}")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
