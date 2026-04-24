import os
import random
import time
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

TOKEN = os.environ.get("BOT_TOKEN")

# ─── Game state per user ───────────────────────────────────────────────────────

user_sessions = {}

def new_session(mode):
    cards = list(range(60))
    random.shuffle(cards)
    return {
        "mode": mode,          # "25", "35", "mix"
        "cards": cards,
        "index": 0,
        "correct": 0,
        "wrong": 0,
        "errors": [],
        "start_time": time.time(),
        "waiting_answer": True,
    }

def get_card(session):
    pickup = session["cards"][session["index"]]
    if session["mode"] == "mix":
        offset = 25 if random.random() > 0.5 else 35
    else:
        offset = int(session["mode"])
    respawn = (pickup + offset) % 60
    item = "RA/YA" if offset == 25 else "Mega Health"
    return pickup, respawn, offset, item

def fmt(sec):
    return f":{str(sec).zfill(2)}"

# ─── Handlers ──────────────────────────────────────────────────────────────────

async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [
            InlineKeyboardButton("⚡ +25  RA/YA", callback_data="mode_25"),
            InlineKeyboardButton("💚 +35  Mega", callback_data="mode_35"),
        ],
        [InlineKeyboardButton("🎲 MIX  (всё вместе)", callback_data="mode_mix")],
    ]
    await update.message.reply_text(
        "⚡ *Quake Timing Trainer*\n\n"
        "Выбери режим:\n\n"
        "• *+25* — Red Armor / Yellow Armor\n"
        "• *+35* — Mega Health\n"
        "• *MIX* — всё вместе\n\n"
        "Цель: 60 карточек за 3 минуты",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )

async def mode_selected(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    mode = query.data.split("_")[1]  # "25", "35", "mix"

    uid = query.from_user.id
    user_sessions[uid] = new_session(mode)

    await send_card(query.message, uid, edit=True)

async def send_card(message, uid, edit=False):
    session = user_sessions[uid]
    pickup, respawn, offset, item = get_card(session)

    # Store answer for this card
    session["current_answer"] = respawn
    session["current_pickup"] = pickup
    session["current_item"] = item

    total = 60
    done = session["index"]
    progress = "▓" * (done // 5) + "░" * (12 - done // 5)

    text = (
        f"{progress}  {done}/{total}\n"
        f"✅ {session['correct']}   ❌ {session['wrong']}\n\n"
        f"*{item}* подобран в\n\n"
        f"⏱ `{fmt(pickup)}`\n\n"
        f"Когда респавн? Введи число (например `07`)"
    )

    if edit:
        await message.edit_text(text, parse_mode="Markdown")
    else:
        await message.reply_text(text, parse_mode="Markdown")

async def handle_answer(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if uid not in user_sessions:
        await update.message.reply_text("Напиши /start чтобы начать")
        return

    session = user_sessions[uid]
    if not session.get("waiting_answer"):
        return

    raw = update.message.text.strip().replace(":", "")
    if not raw.isdigit():
        await update.message.reply_text("Введи число, например `07`", parse_mode="Markdown")
        return

    user_ans = int(raw)
    correct_ans = session["current_answer"]
    pickup = session["current_pickup"]
    item = session["current_item"]

    if user_ans == correct_ans:
        session["correct"] += 1
        result = f"✅ Верно! `{fmt(correct_ans)}`"
    else:
        session["wrong"] += 1
        session["errors"].append({
            "pickup": pickup,
            "user": user_ans,
            "correct": correct_ans,
            "item": item,
        })
        result = (
            f"❌ Нет. `{fmt(pickup)}` → `{fmt(correct_ans)}`\n"
            f"Твой ответ: `{fmt(user_ans)}`"
        )

    session["index"] += 1

    # End of session
    if session["index"] >= 60:
        await update.message.reply_text(result, parse_mode="Markdown")
        await show_results(update, session)
        del user_sessions[uid]
        return

    # Next card
    await update.message.reply_text(result, parse_mode="Markdown")
    await send_card(update.message, uid)

async def show_results(update: Update, session):
    elapsed = time.time() - session["start_time"]
    mins = int(elapsed // 60)
    secs = int(elapsed % 60)
    avg = elapsed / 60

    correct = session["correct"]
    wrong = session["wrong"]
    accuracy = correct / 60 * 100

    if accuracy >= 95 and elapsed <= 180:
        grade = "🏆 Интернализировано!"
        comment = "Тайминги в автомате. Переходи к вербализации в игре."
    elif accuracy >= 90:
        grade = "🎯 Отлично!"
        comment = "Ещё пару дней — будет автомат."
    elif accuracy >= 80:
        grade = "💪 Хорошо!"
        comment = "Фокус на скорость."
    elif accuracy >= 60:
        grade = "📈 Прогресс!"
        comment = "Повтори карточки с ошибками отдельно."
    else:
        grade = "🔄 Нужно больше практики"
        comment = "Начни с одной зоны: сначала :00-:34, потом :35-:59"

    text = (
        f"*{grade}*\n\n"
        f"✅ Верно: {correct}/60\n"
        f"❌ Ошибок: {wrong}\n"
        f"⏱ Время: {mins}:{str(secs).zfill(2)}\n"
        f"⚡ Среднее: {avg:.1f}с/карточка\n\n"
        f"_{comment}_"
    )

    # Add errors
    if session["errors"]:
        text += "\n\n*❌ Ошибки:*\n"
        for e in session["errors"]:
            text += f"`{fmt(e['pickup'])}` → ~~`{fmt(e['user'])}`~~ → `{fmt(e['correct'])}`\n"

    keyboard = [
        [
            InlineKeyboardButton("🔄 Ещё раз", callback_data=f"mode_{session['mode']}"),
            InlineKeyboardButton("🏠 Меню", callback_data="menu"),
        ]
    ]

    await update.message.reply_text(
        text,
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )

async def menu(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    keyboard = [
        [
            InlineKeyboardButton("⚡ +25  RA/YA", callback_data="mode_25"),
            InlineKeyboardButton("💚 +35  Mega", callback_data="mode_35"),
        ],
        [InlineKeyboardButton("🎲 MIX  (всё вместе)", callback_data="mode_mix")],
    ]
    await query.message.edit_text(
        "⚡ *Quake Timing Trainer*\n\nВыбери режим:",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )

# ─── Main ──────────────────────────────────────────────────────────────────────

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(mode_selected, pattern="^mode_"))
    app.add_handler(CallbackQueryHandler(menu, pattern="^menu$"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_answer))
    print("Bot started...")
    app.run_polling()

if __name__ == "__main__":
    main()
