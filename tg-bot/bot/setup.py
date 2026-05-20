from aiogram import Bot
from aiogram.types import BotCommand, MenuButtonCommands

BOT_COMMANDS = [
    BotCommand(command="survey", description="Начать опрос"),
    BotCommand(command="track", description="Сохранённый маршрут"),
    BotCommand(command="help", description="Справка"),
]


async def setup_bot_menu(bot: Bot) -> None:
    await bot.set_my_commands(BOT_COMMANDS)
    await bot.set_chat_menu_button(menu_button=MenuButtonCommands())
