from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
from datetime import datetime
import json
import os

# ================= CONFIG =================
TOKEN = "8843786887:AAEyYxgzG-CepWOmQ1mouLQwIgP5WkrB51U"
ADMIN_ID = 8670966151
DATA_FILE = "data.json"

players = {}
taken = set()
used = set()

# ================= LOAD / SAVE =================
def load():
    global players, taken, used

    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            data = json.load(f)

        players = {int(k): v for k, v in data.get("players", {}).items()}
        taken = set(data.get("taken", []))
        used = set(data.get("used", []))


def save():
    with open(DATA_FILE, "w") as f:
        json.dump({
            "players": players,
            "taken": list(taken),
            "used": list(used)
        }, f)

load()

# ================= DIPLOMACY MENU =================
def diplomacy_menu():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📜 بیانیه", callback_data="dip|statement"),
            InlineKeyboardButton("🖼 تصویر بیانیه", callback_data="dip|image")
        ],
        [
            InlineKeyboardButton("🤝 اتحاد", callback_data="dip|alliance"),
            InlineKeyboardButton("🏛 حکومت", callback_data="dip|gov")
        ],
        [
            InlineKeyboardButton("☪ دین", callback_data="dip|religion"),
            InlineKeyboardButton("🕊 صلح", callback_data="dip|peace")
        ],
        [
            InlineKeyboardButton("⚔ جنگ", callback_data="dip|war"),
            InlineKeyboardButton("🚚 کمک", callback_data="dip|aid")
        ],
        [
            InlineKeyboardButton("🚫 تحریم", callback_data="dip|sanction")
        ]
    ])

# ================= START =================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user = update.effective_user

    if user.id in players:

        country = players[user.id]
        now = datetime.now()

        keyboard = [
            [InlineKeyboardButton("🕊 دیپلماسی", callback_data="menu|diplomacy")]
        ]

        await update.message.reply_text(
            f"👑 رهبر {country}\n"
            f"🕰 {now.strftime('%H:%M')}",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return

    if user.id in used:
        await update.message.reply_text("⛔ فقط یک بار")
        return

    countries = [
        ("🇮🇷 ایران", "ایران"),
        ("🇺🇸 آمریکا", "آمریکا"),
        ("🇷🇺 روسیه", "روسیه"),
        ("🇨🇳 چین", "چین")
    ]

    keyboard = [
        [InlineKeyboardButton(f"{c[0]}", callback_data=f"country|{c[1]}")]
        for c in countries if c[1] not in taken
    ]

    await update.message.reply_text(
        "🌍 انتخاب کشور:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

# ================= COUNTRY =================
async def country(update: Update, context: ContextTypes.DEFAULT_TYPE):

    q = update.callback_query
    await q.answer()

    user = q.from_user
    c = q.data.split("|")[1]

    if user.id in used:
        await q.edit_message_text("⛔ قبلاً درخواست دادی")
        return

    used.add(user.id)

    keyboard = [
        [
            InlineKeyboardButton("✅ تایید", callback_data=f"approve|{user.id}|{c}"),
            InlineKeyboardButton("❌ رد", callback_data=f"reject|{user.id}|{c}")
        ]
    ]

    await context.bot.send_message(
        ADMIN_ID,
        f"درخواست کشور:\n{user.first_name}\n{c}",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

    await q.edit_message_text("⏳ ارسال شد")

    save()

# ================= ADMIN =================
async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE):

    q = update.callback_query
    await q.answer()

    action, uid, c = q.data.split("|")
    uid = int(uid)

    if action == "approve":
        players[uid] = c
        taken.add(c)
        await context.bot.send_message(uid, f"🎉 کشور {c} تایید شد")
        await q.edit_message_text("✔ تایید شد")
    else:
        await context.bot.send_message(uid, "❌ رد شد")
        await q.edit_message_text("✖ رد شد")

    save()

# ================= DIPLOMACY =================
async def dip(update: Update, context: ContextTypes.DEFAULT_TYPE):

    q = update.callback_query
    await q.answer()

    await q.edit_message_text(
        "🕊 دیپلماسی",
        reply_markup=diplomacy_menu()
    )

# ================= RUN =================
app = Application.builder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(CallbackQueryHandler(country, pattern="^country\\|"))
app.add_handler(CallbackQueryHandler(admin, pattern="^(approve|reject)\\|"))
app.add_handler(CallbackQueryHandler(dip, pattern="^menu\\|diplomacy"))

print("bot running...")
app.run_polling()