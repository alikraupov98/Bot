# keyboards.py
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

def main_menu(lang):
    from texts.tj import MAIN_MENU, RENT, ADD, INFO, SETTINGS
    from texts.ru import MAIN_MENU as MAIN_MENU_RU, RENT as RENT_RU, ADD as ADD_RU, INFO as INFO_RU, SETTINGS as SETTINGS_RU
    
    if lang == 'tj':
        btns = [[RENT, ADD], [INFO, SETTINGS]]
    else:
        btns = [[RENT_RU, ADD_RU], [INFO_RU, SETTINGS_RU]]
    
    return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text=btns[0][0]), KeyboardButton(text=btns[0][1])],
                                         [KeyboardButton(text=btns[1][0]), KeyboardButton(text=btns[1][1])]], resize_keyboard=True)

def back_button(lang):
    from texts.tj import BACK
    from texts.ru import BACK as BACK_RU
    text = BACK if lang == 'tj' else BACK_RU
    return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text=text)]], resize_keyboard=True)

def cities_inline(lang):
    from texts.tj import CITIES
    from texts.ru import CITIES as CITIES_RU
    cities = CITIES if lang == 'tj' else CITIES_RU
    buttons = [[InlineKeyboardButton(text=city, callback_data=f"city_{city}")] for city in cities]
    buttons.append([InlineKeyboardButton(text=("◀️ Орқа" if lang == 'tj' else "◀️ Назад"), callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def types_inline(lang):
    from texts.tj import TYPES
    from texts.ru import TYPES as TYPES_RU
    types = TYPES if lang == 'tj' else TYPES_RU
    buttons = [[InlineKeyboardButton(text=t, callback_data=f"type_{t}")] for t in types]
    buttons.append([InlineKeyboardButton(text=("◀️ Орқа" if lang == 'tj' else "◀️ Назад"), callback_data="back_add")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def yes_no_inline(lang):
    from texts.tj import YES, NO
    from texts.ru import YES as YES_RU, NO as NO_RU
    y = YES if lang == 'tj' else YES_RU
    n = NO if lang == 'tj' else NO_RU
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=y, callback_data="photo_yes"),
         InlineKeyboardButton(text=n, callback_data="photo_no")]
    ])

def admin_panel(lang):
    from texts.tj import STATS, BROADCAST, STAFF, MODERATION, SETTINGS_BTN, EXPORT
    from texts.ru import STATS as S_RU, BROADCAST as B_RU, STAFF as ST_RU, MODERATION as M_RU, SETTINGS_BTN as SET_RU, EXPORT as E_RU
    if lang == 'tj':
        btns = [STATS, BROADCAST, STAFF, MODERATION, SETTINGS_BTN, EXPORT]
    else:
        btns = [S_RU, B_RU, ST_RU, M_RU, SET_RU, E_RU]
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=btns[0]), KeyboardButton(text=btns[1])],
            [KeyboardButton(text=btns[2]), KeyboardButton(text=btns[3])],
            [KeyboardButton(text=btns[4]), KeyboardButton(text=btns[5])]
        ], resize_keyboard=True
    )

def broadcast_type(lang):
    from texts.tj import BROADCAST_ALL, BROADCAST_CITY, BROADCAST_VERIFIED, BACK
    from texts.ru import BROADCAST_ALL as BA_RU, BROADCAST_CITY as BC_RU, BROADCAST_VERIFIED as BV_RU, BACK as BACK_RU
    ba = BROADCAST_ALL if lang == 'tj' else BA_RU
    bc = BROADCAST_CITY if lang == 'tj' else BC_RU
    bv = BROADCAST_VERIFIED if lang == 'tj' else BV_RU
    bk = BACK if lang == 'tj' else BACK_RU
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=ba)],
            [KeyboardButton(text=bc)],
            [KeyboardButton(text=bv)],
            [KeyboardButton(text=bk)]
        ], resize_keyboard=True
    )

def confirm_send(lang):
    from texts.tj import SEND, CANCEL
    from texts.ru import SEND as S_RU, CANCEL as C_RU
    s = SEND if lang == 'tj' else S_RU
    c = CANCEL if lang == 'tj' else C_RU
    return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text=s), KeyboardButton(text=c)]], resize_keyboard=True)