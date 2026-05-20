from aiogram.types import KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove

MENU_SURVEY = "Начать опрос"
MENU_TRACK = "Сохранённый маршрут"
MENU_HELP = "Справка"

MENU_BUTTON_TEXTS = frozenset({MENU_SURVEY, MENU_TRACK, MENU_HELP})


def remove_menu_keyboard() -> ReplyKeyboardRemove:
    return ReplyKeyboardRemove()


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=MENU_SURVEY),
                KeyboardButton(text=MENU_TRACK),
            ],
            [KeyboardButton(text=MENU_HELP)],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )
