from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from bot.api_client import ApiError
from bot.formatters.track import (
    format_track_header,
    format_track_single_message,
)
from bot.keyboards.inline import track_nav_keyboard, track_step_keyboard
from bot.schemas import TrackResponse
from bot.storage import resolve_track, save_track
from bot.survey_flow import restore_reply_keyboard

router = Router()
_current_step_index: dict[int, int] = {}
_track_header_msg_id: dict[int, int] = {}
_track_step_msg_id: dict[int, int] = {}

_NO_TRACK_TEXT = (
    "У вас ещё нет сохранённого маршрута. Пройдите опрос: /survey"
)


async def send_track_to_user(
    message: Message,
    user_id: int,
    track: TrackResponse,
    *,
    restore_menu: bool = False,
) -> None:
    save_track(user_id, track)
    step_index = 0
    _current_step_index[user_id] = step_index
    _track_header_msg_id.pop(user_id, None)
    _track_step_msg_id.pop(user_id, None)
    if track.steps:
        reply_markup = track_step_keyboard(
            step_number=track.steps[step_index].step_number,
            step_index=step_index,
            total_steps=len(track.steps),
        )
    else:
        reply_markup = track_nav_keyboard(False)

    header_msg = await message.answer(
        format_track_header(track),
        parse_mode="HTML",
        disable_web_page_preview=True,
    )
    _track_header_msg_id[user_id] = header_msg.message_id

    step_msg = await message.answer(
        format_track_single_message(track, step_index),
        parse_mode="HTML",
        disable_web_page_preview=False,
        reply_markup=reply_markup,
    )
    _track_step_msg_id[user_id] = step_msg.message_id
    if restore_menu:
        await restore_reply_keyboard(message.bot, message.chat.id)


async def _load_track_for_user(user_id: int) -> TrackResponse | None:
    return await resolve_track(user_id)


@router.message(Command("track"))
async def cmd_track(message: Message) -> None:
    user_id = message.from_user.id
    try:
        track = await _load_track_for_user(user_id)
    except ApiError as e:
        await message.answer(
            f"<b>❌ Не удалось загрузить маршрут с сервера</b>\n\n{e}",
            parse_mode="HTML",
        )
        return
    if not track:
        await message.answer(_NO_TRACK_TEXT, parse_mode="HTML")
        return
    await send_track_to_user(message, user_id, track, restore_menu=True)


@router.callback_query(F.data == "track:show")
async def cb_show_track(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.message:
        return
    user_id = callback.from_user.id
    try:
        track = await _load_track_for_user(user_id)
    except ApiError:
        await callback.answer("Не удалось загрузить маршрут с сервера", show_alert=True)
        return
    if not track:
        await callback.message.answer("Маршрут не найден. Пройдите /survey")
        return
    await send_track_to_user(callback.message, user_id, track)


@router.callback_query(F.data == "trk:noop")
async def cb_noop(callback: CallbackQuery) -> None:
    await callback.answer()


@router.callback_query(F.data.startswith("trk:nav:"))
async def cb_track_nav(callback: CallbackQuery) -> None:
    if not callback.message:
        return
    user_id = callback.from_user.id
    try:
        track = await _load_track_for_user(user_id)
    except ApiError:
        await callback.answer("Не удалось загрузить маршрут с сервера", show_alert=True)
        return
    if not track or not track.steps:
        await callback.answer("Маршрут не найден", show_alert=True)
        return

    await callback.answer()
    try:
        step_index = int(callback.data.split(":")[2])
    except (ValueError, IndexError):
        return
    step_index = min(max(step_index, 0), len(track.steps) - 1)
    _current_step_index[user_id] = step_index
    step = track.steps[step_index]
    step_message_id = _track_step_msg_id.get(user_id, callback.message.message_id)
    try:
        await callback.bot.edit_message_text(
            chat_id=callback.message.chat.id,
            message_id=step_message_id,
            text=format_track_single_message(track, step_index),
            parse_mode="HTML",
            reply_markup=track_step_keyboard(
                step_number=step.step_number,
                step_index=step_index,
                total_steps=len(track.steps),
            ),
        )
    except Exception:
        await callback.message.edit_text(
            format_track_single_message(track, step_index),
            parse_mode="HTML",
            reply_markup=track_step_keyboard(
                step_number=step.step_number,
                step_index=step_index,
                total_steps=len(track.steps),
            ),
        )
