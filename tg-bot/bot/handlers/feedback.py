from aiogram import F, Router
from aiogram.types import CallbackQuery

from bot.api_client import ApiError, api
from bot.handlers.track import send_track_to_user
from bot.schemas import FeedbackAction, StepFeedbackRequest

router = Router()


@router.callback_query(F.data.startswith("fb:"))
@router.callback_query(F.data.startswith("trk:fb:"))
async def process_feedback(callback: CallbackQuery) -> None:
    parts = callback.data.split(":")
    if parts[0] == "trk":
        # trk:fb:{step_number}:{action}
        if len(parts) != 4:
            await callback.answer("Некорректные данные", show_alert=True)
            return
        step_number = int(parts[2])
        action = FeedbackAction(parts[3])
    else:
        # fb:{step_number}:{action}
        if len(parts) != 3:
            await callback.answer("Некорректные данные", show_alert=True)
            return
        step_number = int(parts[1])
        action = FeedbackAction(parts[2])
    if step_number < 1:
        await callback.answer("Некорректные данные", show_alert=True)
        return
    user_id = callback.from_user.id

    await callback.answer("Отправляю отзыв…")

    feedback = StepFeedbackRequest(
        user_id=user_id,
        step_number=step_number,
        action=action,
    )

    try:
        response = await api.send_feedback(feedback)
    except ApiError as e:
        if callback.message:
            await callback.message.answer(f"❌ Ошибка при отправке отзыва: {e}")
        return

    emoji = {
        FeedbackAction.COMPLETED: "✅",
        FeedbackAction.TOO_HARD: "😰",
        FeedbackAction.TOO_EASY: "😴",
        FeedbackAction.NEW_TRACK: "🔄",
    }.get(action, "📝")

    if callback.message:
        await callback.message.answer(
            f"{emoji} <b>Шаг {step_number}</b>\n\n{response.message}",
            parse_mode="HTML",
        )

    if response.is_track_updated and response.new_track and callback.message:
        await callback.message.answer(
            "<b>🔄 Маршрут обновлён</b>",
            parse_mode="HTML",
        )
        await send_track_to_user(
            callback.message, user_id, response.new_track, restore_menu=True
        )
