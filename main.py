# main.py
import asyncio
import random
import sqlite3
from datetime import datetime
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, FSInputFile
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from config import BOT_TOKEN, ADMIN_ID
from database import init_db
from keyboards import *
import texts.tj as tj
import texts.ru as ru

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())
db = init_db()
cursor = db.cursor()

# ========== FSM STATES ==========
class AddListing(StatesGroup):
    city = State()
    district = State()
    type = State()
    price = State()
    description = State()
    photos = State()
    waiting_for_photos = State()

class BroadcastState(StatesGroup):
    type = State()
    target_city = State()
    message = State()
    confirm = State()

class VerifyUserState(StatesGroup):
    user_id = State()

class SecretCodeState(StatesGroup):
    code = State()
    listing_id = State()

# ========== UTILS ==========
def get_user_lang(user_id):
    cursor.execute("SELECT language FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    return row[0] if row and row[0] else 'tj'

def get_text(user_id, key):
    lang = get_user_lang(user_id)
    return getattr(tj if lang == 'tj' else ru, key)

def ensure_user(user_id):
    cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    if not cursor.fetchone():
        cursor.execute(
            "INSERT INTO users (user_id, created_at) VALUES (?, ?)",
            (user_id, str(datetime.now()))
        )
        db.commit()

def is_admin(user_id):
    return user_id == ADMIN_ID

def is_manager(user_id):
    cursor.execute("SELECT role FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    return row and row[0] in ('manager', 'admin')

# ========== START & LANGUAGE ==========
@dp.message(Command("start"))
async def cmd_start(message: Message):
    user_id = message.from_user.id
    ensure_user(user_id)
    lang = get_user_lang(user_id)
    if lang == 'tj' and lang != 'set':
        kb = ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text=tj.LANGUAGES['tj']), KeyboardButton(text=ru.LANGUAGES['ru'])]],
            resize_keyboard=True
        )
        await message.answer(tj.CHOOSE_LANG, reply_markup=kb)
    elif lang == 'ru' and lang != 'set':
        kb = ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text=tj.LANGUAGES['tj']), KeyboardButton(text=ru.LANGUAGES['ru'])]],
            resize_keyboard=True
        )
        await message.answer(ru.CHOOSE_LANG, reply_markup=kb)
    else:
        await message.answer(get_text(user_id, 'WELCOME'), reply_markup=main_menu(lang))

@dp.message(lambda m: m.text in [tj.LANGUAGES['tj'], ru.LANGUAGES['ru']])
async def set_language(message: Message):
    user_id = message.from_user.id
    lang = 'tj' if '🇹🇯' in message.text else 'ru'
    cursor.execute("UPDATE users SET language = ?, role = 'user' WHERE user_id = ?", (lang, user_id))
    db.commit()
    await message.answer(get_text(user_id, 'WELCOME'), reply_markup=main_menu(lang))

# ========== MAIN MENU HANDLERS ==========
@dp.message(lambda m: m.text in [tj.RENT, ru.RENT_RU])
async def rent_handler(message: Message):
    lang = get_user_lang(message.from_user.id)
    await message.answer(get_text(message.from_user.id, 'CITY_PROMPT'), reply_markup=cities_inline(lang))

@dp.message(lambda m: m.text in [tj.ADD, ru.ADD_RU])
async def add_listing_start(message: Message, state: FSMContext):
    lang = get_user_lang(message.from_user.id)
    await state.set_state(AddListing.city)
    await message.answer(get_text(message.from_user.id, 'CITY_PROMPT'), reply_markup=cities_inline(lang))

@dp.message(lambda m: m.text in [tj.SETTINGS, ru.SETTINGS_RU])
async def settings_handler(message: Message):
    user_id = message.from_user.id
    lang = get_user_lang(user_id)
    btns = [
        [KeyboardButton(text=get_text(user_id, 'MANAGER_CONTACT')[:20] + "...")],
        [KeyboardButton(text=get_text(user_id, 'BACK'))]
    ]
    if is_admin(user_id):
        btns.insert(0, [KeyboardButton(text=tj.ADMIN_PANEL if lang == 'tj' else ru.ADMIN_PANEL)])
    elif is_manager(user_id):
        btns.insert(0, [KeyboardButton(text=tj.MANAGER_PANEL if lang == 'tj' else ru.MANAGER_PANEL)])
    kb = ReplyKeyboardMarkup(keyboard=btns, resize_keyboard=True)
    await message.answer("⚙️ Настройки", reply_markup=kb)

@dp.message(lambda m: tj.MANAGER_CONTACT[:20] in m.text or ru.MANAGER_CONTACT[:20] in m.text)
async def contact_manager(message: Message):
    await message.answer(tj.MANAGER_CONTACT if get_user_lang(message.from_user.id) == 'tj' else ru.MANAGER_CONTACT)

# ========== CITY SELECTION (INLINE) ==========
@dp.callback_query(lambda c: c.data.startswith("city_"))
async def process_city(callback: CallbackQuery, state: FSMContext):
    city = callback.data.replace("city_", "")
    current_state = await state.get_state()
    user_id = callback.from_user.id
    lang = get_user_lang(user_id)

    if current_state == AddListing.city.state:
        await state.update_data(city=city)
        await state.set_state(AddListing.district)
        await callback.message.answer(get_text(user_id, 'DISTRICT_PROMPT'), reply_markup=back_button(lang))
    else:
        # Показ объявлений
        cursor.execute("SELECT * FROM listings WHERE city = ? AND status = 'approved'", (city,))
        listings = cursor.fetchall()
        if not listings:
            await callback.message.answer("❌ Объявлений нет.")
            return
        for l in listings[:5]:
            owner_verified = "🛡️" if l[9] else ""
            text = f"{owner_verified} {l[3]}, {l[4]}\n{l[7]} сомони\n{l[6][:100]}..."
            kb = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="📞 Алоқа", callback_data=f"contact_{l[0]}"),
                 InlineKeyboardButton(text="👁️ Бештар", callback_data=f"detail_{l[0]}")]
            ])
            await callback.message.answer(text, reply_markup=kb)
    await callback.answer()

@dp.callback_query(lambda c: c.data == "back_main")
async def back_to_main(callback: CallbackQuery):
    lang = get_user_lang(callback.from_user.id)
    await callback.message.answer(get_text(callback.from_user.id, 'WELCOME'), reply_markup=main_menu(lang))
    await callback.answer()

# ========== ADD LISTING FLOW ==========
@dp.message(AddListing.district)
async def add_district(message: Message, state: FSMContext):
    await state.update_data(district=message.text)
    lang = get_user_lang(message.from_user.id)
    await state.set_state(AddListing.type)
    await message.answer(get_text(message.from_user.id, 'TYPE_PROMPT'), reply_markup=types_inline(lang))

@dp.callback_query(lambda c: c.data.startswith("type_"))
async def process_type(callback: CallbackQuery, state: FSMContext):
    type_ = callback.data.replace("type_", "")
    await state.update_data(type=type_)
    lang = get_user_lang(callback.from_user.id)
    await state.set_state(AddListing.price)
    await callback.message.answer(get_text(callback.from_user.id, 'PRICE_PROMPT'), reply_markup=back_button(lang))
    await callback.answer()

@dp.message(AddListing.price)
async def add_price(message: Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("❌ Фақат рақам!")
        return
    await state.update_data(price=int(message.text))
    lang = get_user_lang(message.from_user.id)
    await state.set_state(AddListing.description)
    await message.answer(get_text(message.from_user.id, 'DESC_PROMPT'), reply_markup=back_button(lang))

@dp.message(AddListing.description)
async def add_description(message: Message, state: FSMContext):
    if len(message.text) > 500:
        await message.answer("❌ Зиёда аз 500 аломат!")
        return
    await state.update_data(description=message.text)
    lang = get_user_lang(message.from_user.id)
    await state.set_state(AddListing.photos)
    await message.answer(get_text(message.from_user.id, 'PHOTO_PROMPT'), reply_markup=yes_no_inline(lang))

@dp.callback_query(lambda c: c.data == "photo_yes")
async def photo_yes(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AddListing.waiting_for_photos)
    await callback.message.answer("📸 Фото илова кунед (то 3 шт.). Пас аз иловакунии охирин фото, 'Тайёр' гӯед.")
    await callback.answer()

@dp.callback_query(lambda c: c.data == "photo_no")
async def photo_no(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    user_id = callback.from_user.id
    secret_code = str(random.randint(1000, 9999))

    cursor.execute("""
        INSERT INTO listings (owner_id, city, district, type, price, description, photo_ids, secret_code, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (user_id, data['city'], data['district'], data['type'], data['price'], data['description'], "", secret_code, str(datetime.now())))
    db.commit()

    await callback.message.answer(get_text(user_id, 'MODERATION_MSG'))
    await state.clear()
    await callback.answer()

@dp.message(AddListing.waiting_for_photos)
async def handle_photos(message: Message, state: FSMContext):
    if message.text and "тайёр" in message.text.lower():
        data = await state.get_data()
        photos = data.get('photos', [])
        photo_ids = ",".join(photos)
        user_id = message.from_user.id
        secret_code = str(random.randint(1000, 9999))

        cursor.execute("""
            INSERT INTO listings (owner_id, city, district, type, price, description, photo_ids, secret_code, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (user_id, data['city'], data['district'], data['type'], data['price'], data['description'], photo_ids, secret_code, str(datetime.now())))
        db.commit()

        await message.answer(get_text(user_id, 'MODERATION_MSG'))
        await state.clear()
        return

    if message.photo:
        file_id = message.photo[-1].file_id
        data = await state.get_data()
        photos = data.get('photos', [])
        if len(photos) < 3:
            photos.append(file_id)
            await state.update_data(photos=photos)
            await message.answer(f"Фото қабул шуд ({len(photos)}/3).")
        else:
            await message.answer("❌ Зиёда аз 3 фото!")

# ========== CONTACT WITH SECRET CODE ==========
@dp.callback_query(lambda c: c.data.startswith("contact_"))
async def request_secret_code(callback: CallbackQuery, state: FSMContext):
    listing_id = int(callback.data.split("_")[1])
    await state.set_state(SecretCodeState.code)
    await state.update_data(listing_id=listing_id)
    await callback.message.answer(get_text(callback.from_user.id, 'CONTACT_REQUEST'))
    await callback.answer()

@dp.message(SecretCodeState.code)
async def verify_secret_code(message: Message, state: FSMContext):
    code = message.text.strip()
    data = await state.get_data()
    listing_id = data['listing_id']

    cursor.execute("SELECT owner_id, secret_code FROM listings WHERE id = ?", (listing_id,))
    row = cursor.fetchone()
    if not row:
        await message.answer("❌ Хатогӣ.")
        return

    owner_id, correct_code = row
    if code == correct_code:
        # Отправляем контакт владельца
        try:
            owner = await bot.get_chat(owner_id)
            if owner.username:
                contact = f"@{owner.username}"
            else:
                contact = f"tg://user?id={owner_id}"
            await message.answer(f"✅ {get_text(message.from_user.id, 'CONTACT_SENT')}\n\n{contact}")
        except:
            await message.answer("❌ Контакт не найден.")
        await message.answer(get_text(message.from_user.id, 'SAFE_TIP'))
    else:
        await message.answer(get_text(message.from_user.id, 'WRONG_CODE'))
    await state.clear()

# ========== ADMIN & MANAGER PANELS ==========
@dp.message(lambda m: m.text in [tj.ADMIN_PANEL, ru.ADMIN_PANEL])
async def admin_panel(message: Message):
    if not is_admin(message.from_user.id):
        return
    lang = get_user_lang(message.from_user.id)
    await message.answer("Админ-панель", reply_markup=admin_panel(lang))

@dp.message(lambda m: m.text in [tj.STATS, ru.S_RU])
async def stats_handler(message: Message):
    if not (is_admin(message.from_user.id) or is_manager(message.from_user.id)):
        return
    cursor.execute("SELECT COUNT(*) FROM users")
    users = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM listings WHERE status = 'approved'")
    listings = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM users WHERE is_verified = 1")
    verified = cursor.fetchone()[0]
    await message.answer(f"📊 Статистика:\nПользователи: {users}\nОбъявления: {listings}\nВерифицированы: {verified}")

@dp.message(lambda m: m.text in [tj.BROADCAST, ru.B_RU])
async def broadcast_start(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    lang = get_user_lang(message.from_user.id)
    await state.set_state(BroadcastState.type)
    await message.answer(get_text(message.from_user.id, 'BROADCAST_TYPE'), reply_markup=broadcast_type(lang))

@dp.message(BroadcastState.type)
async def broadcast_type_handler(message: Message, state: FSMContext):
    if message.text == tj.BACK or message.text == ru.BACK_RU:
        await message.answer("Отменено.")
        await state.clear()
        return
    await state.update_data(broadcast_type=message.text)
    if message.text in [tj.BROADCAST_CITY, ru.BC_RU]:
        lang = get_user_lang(message.from_user.id)
        cities = tj.CITIES if lang == 'tj' else ru.CITIES_RU
        kb = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text=c)] for c in cities] + [[KeyboardButton(text=tj.BACK if lang == 'tj' else ru.BACK_RU)]], resize_keyboard=True)
        await state.set_state(BroadcastState.target_city)
        await message.answer("Выберите город:", reply_markup=kb)
    else:
        await state.set_state(BroadcastState.message)
        await message.answer(get_text(message.from_user.id, 'SEND_MESSAGE'))

@dp.message(BroadcastState.target_city)
async def broadcast_city_handler(message: Message, state: FSMContext):
    if message.text in tj.CITIES or message.text in ru.CITIES_RU:
        await state.update_data(target_city=message.text)
        await state.set_state(BroadcastState.message)
        await message.answer(get_text(message.from_user.id, 'SEND_MESSAGE'))
    else:
        await message.answer("Неверный город.")

@dp.message(BroadcastState.message)
async def broadcast_message_handler(message: Message, state: FSMContext):
    await state.update_data(forwarded_message_id=message.message_id, chat_id=message.chat.id)
    await state.set_state(BroadcastState.confirm)
    await message.answer(get_text(message.from_user.id, 'CONFIRM_SEND'), reply_markup=confirm_send(get_user_lang(message.from_user.id)))

@dp.message(BroadcastState.confirm)
async def broadcast_confirm(message: Message, state: FSMContext):
    if message.text in [tj.SEND, ru.S_RU]:
        data = await state.get_data()
        broadcast_type = data['broadcast_type']
        target_city = data.get('target_city')
        msg_id = data['forwarded_message_id']
        from_chat = data['chat_id']

        # Получаем список получателей
        if broadcast_type in [tj.BROADCAST_ALL, ru.BA_RU]:
            cursor.execute("SELECT user_id FROM users")
        elif broadcast_type in [tj.BROADCAST_VERIFIED, ru.BV_RU]:
            cursor.execute("SELECT user_id FROM users WHERE is_verified = 1")
        else:
            cursor.execute("SELECT user_id FROM users WHERE user_id IN (SELECT owner_id FROM listings WHERE city = ?)", (target_city,))

        recipients = [row[0] for row in cursor.fetchall()]
        success = 0
        for uid in recipients:
            try:
                await bot.copy_message(chat_id=uid, from_chat_id=from_chat, message_id=msg_id)
                success += 1
                await asyncio.sleep(0.05)  # избегаем flood limit
            except:
                pass
        await message.answer(f"✅ Рассылка отправлена {success} пользователям.")
    else:
        await message.answer("❌ Отменено.")
    await state.clear()

# ========== МОДЕРАЦИЯ ОБЪЯВЛЕНИЙ (админ и менеджер) ==========
@dp.message(lambda m: m.text in [tj.MODERATION, ru.M_RU])
async def moderation_list(message: Message):
    if not (is_admin(message.from_user.id) or is_manager(message.from_user.id)):
        return
    cursor.execute("SELECT * FROM listings WHERE status = 'pending'")
    pending = cursor.fetchall()
    if not pending:
        await message.answer("Нет объявлений на модерации.")
        return
    for l in pending:
        text = f"ID: {l[0]}\nШаҳр: {l[2]}\nРайон: {l[3]}\nНарх: {l[5]}"
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✅ Одобрить", callback_data=f"approve_{l[0]}"),
             InlineKeyboardButton(text="❌ Отклонить", callback_data=f"reject_{l[0]}")]
        ])
        await message.answer(text, reply_markup=kb)

@dp.callback_query(lambda c: c.data.startswith("approve_"))
async def approve_listing(callback: CallbackQuery):
    if not (is_admin(callback.from_user.id) or is_manager(callback.from_user.id)):
        return
    listing_id = int(callback.data.split("_")[1])
    cursor.execute("UPDATE listings SET status = 'approved' WHERE id = ?", (listing_id,))
    db.commit()
    await callback.message.answer("✅ Одобрено.")
    await callback.answer()

@dp.callback_query(lambda c: c.data.startswith("reject_"))
async def reject_listing(callback: CallbackQuery):
    if not (is_admin(callback.from_user.id) or is_manager(callback.from_user.id)):
        return
    listing_id = int(callback.data.split("_")[1])
    cursor.execute("UPDATE listings SET status = 'rejected' WHERE id = ?", (listing_id,))
    db.commit()
    await callback.message.answer("❌ Отклонено.")
    await callback.answer()

# ========== ВЕРИФИКАЦИЯ ПОЛЬЗОВАТЕЛЯ ==========
@dp.message(lambda m: m.text in [tj.STAFF, ru.ST_RU])
async def staff_menu(message: Message):
    if not is_admin(message.from_user.id):
        return
    await message.answer("Введите user_id для верификации:")

@dp.message(VerifyUserState.user_id)
async def verify_user_id(message: Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("❌ Неверный ID.")
        return
    user_id = int(message.text)
    cursor.execute("UPDATE users SET is_verified = 1 WHERE user_id = ?", (user_id,))
    db.commit()
    await message.answer(f"✅ Пользователь {user_id} верифицирован.")
    await state.clear()

# ========== ЗАПУСК ==========
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())