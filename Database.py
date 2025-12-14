#!/usr/bin/env python3
# Python script

import time
import aiosqlite
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes
)

# ========== CONFIG ==========
TOKEN = "8512832035:AAFpdGekKsF-84X9aYN--UfZJcLEnrFBLQw"

ADMIN_IDS = [5969790197]          # Your Telegram ID(s)
ADMIN_USERNAME = "KEVIN_0x4B65696E"  # Without @

SOURCE_CHANNEL_ID = -1003628968742  # Default source channel

CHANNEL_IDS = [
    -1003289625198,
    -1002577192949,
    -1002877416641,
    -1002747511841
]
GROUP_ID = -1002298111362

DB_NAME = "vault.db"
# ============================

# ========== DATABASE ==========
async def init_db(app):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS sources (
                name TEXT PRIMARY KEY,
                chat_id INTEGER,
                message_id INTEGER,
                url TEXT
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS premium_requests (
                user_id INTEGER,
                source_name TEXT,
                status TEXT,
                request_time INTEGER,
                PRIMARY KEY (user_id, source_name)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS user_activity (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                source_name TEXT,
                action TEXT,
                timestamp INTEGER
            )
        """)
        await db.commit()

# ========== JOIN CHECK ==========
async def is_fully_joined(bot, user_id):
    try:
        for ch in CHANNEL_IDS:
            m = await bot.get_chat_member(ch, user_id)
            if m.status not in ["member", "administrator", "creator"]:
                return False
        g = await bot.get_chat_member(GROUP_ID, user_id)
        return g.status in ["member", "administrator", "creator"]
    except:
        return False

JOIN_TEXT = (
    "🚫 𝗔𝗖𝗖𝗘𝗦𝗦 𝗗𝗘𝗡𝗜𝗘𝗗\n"
    "━━━━━━━━━━━━━━━━━━\n"
    "🔐 Mandatory Join Required\n\n"
    "📢 Channels:\n• @KEVINCODERMAFIA\n• @teachingchecker\n• @ethicalhackingkevin\n• @BUGBOUNTY37\n\n"
    "👥 Group:\n• @YourGroup\n\n"
    f"👑 Admin: @{ADMIN_USERNAME}\n\n"
    "⚡ Join ALL → Send /start"
)

# ========== PREMIUM CHECK ==========
async def has_source_access(user_id, source_name):
    async with aiosqlite.connect(DB_NAME) as db:
        cur = await db.execute(
            "SELECT 1 FROM premium_requests WHERE user_id=? AND source_name=? AND status='active'",
            (user_id, source_name)
        )
        return await cur.fetchone() is not None

# ========== COMMANDS ==========
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_fully_joined(context.bot, update.effective_user.id):
        await update.message.reply_text(JOIN_TEXT)
        return

    await update.message.reply_text(
        "🧠 𝗦𝗢𝗨𝗥𝗖𝗘 𝗩𝗔𝗨𝗟𝗧\n━━━━━━━━━━━━━━━━━━\n"
        "🛡 Status : Verified\n⚡ Mode : Secure\n\n"
        "📦 /list — Available Sources\n💎 /buy <name> — Purchase Source\n📩 /contact — Admin\n📊 /dashboard — Admin Dashboard\n➕ /newsource — Add Source Dynamically"
    )

async def contact(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"📩 𝗔𝗗𝗠𝗜𝗡 𝗖𝗢𝗡𝗧𝗔𝗖𝗧\n━━━━━━━━━━━━━━\n@{ADMIN_USERNAME}")

# ========== INLINE BUY MENU ==========
async def list_sources_inline(update: Update, context: ContextTypes.DEFAULT_TYPE):
    async with aiosqlite.connect(DB_NAME) as db:
        cur = await db.execute("SELECT name FROM sources")
        rows = await cur.fetchall()

    if not rows:
        await update.message.reply_text("📭 No sources available")
        return

    keyboard = []
    for r in rows:
        keyboard.append([InlineKeyboardButton(f"💎 Buy {r[0]}", callback_data=f"buy:{r[0]}")])

    markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "📦 𝗔𝗩𝗔𝗜𝗟𝗔𝗕𝗟𝗘 𝗦𝗢𝗨𝗥𝗖𝗘𝗦\n━━━━━━━━━━━━━━",
        reply_markup=markup
    )

async def inline_buy_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    source_name = query.data.split(":")[1]

    now = int(time.time())
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "INSERT OR REPLACE INTO premium_requests VALUES (?, ?, ?, ?)",
            (user_id, source_name, "pending", now)
        )
        # Log user request
        await db.execute(
            "INSERT INTO user_activity (user_id, source_name, action, timestamp) VALUES (?, ?, ?, ?)",
            (user_id, source_name, "requested", now)
        )
        await db.commit()

    await query.edit_message_text(
        f"💳 Payment requested for '{source_name}'\n"
        "⏳ Wait 1 hour for admin verification\n"
        f"📩 Send TXID to @{ADMIN_USERNAME}"
    )

# ========== GET SOURCE ==========
async def get_source(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /get <source_name>")
        return

    source_name = " ".join(context.args)
    user_id = update.effective_user.id

    if not await has_source_access(user_id, source_name):
        await update.message.reply_text("🔒 Access denied • You have not purchased this source")
        return

    async with aiosqlite.connect(DB_NAME) as db:
        cur = await db.execute("SELECT chat_id, message_id, url FROM sources WHERE name=?", (source_name,))
        row = await cur.fetchone()

    if row:
        chat_id, message_id, url = row
        if message_id:
            await context.bot.forward_message(chat_id=user_id, from_chat_id=chat_id, message_id=message_id)
        elif url:
            await context.bot.send_message(chat_id=user_id, text=f"📦 Here is your source: {url}")

# ========== ADMIN COMMANDS ==========
async def add_source(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return
    if len(context.args) < 2:
        await update.message.reply_text("Usage: /addsource <name> <message_id_or_URL>")
        return

    name = context.args[0]
    content = context.args[1]
    chat_id = None
    message_id = None
    url = None

    if content.isdigit():
        message_id = int(content)
        chat_id = SOURCE_CHANNEL_ID
    else:
        url = content

    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "INSERT OR REPLACE INTO sources (name, chat_id, message_id, url) VALUES (?, ?, ?, ?)",
            (name, chat_id, message_id, url)
        )
        await db.commit()

    await update.message.reply_text(f"✅ Source '{name}' added successfully")

# ========== DYNAMIC SOURCE ADDITION ==========
async def new_source(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return await update.message.reply_text("❌ You are not an admin")

    if not context.args:
        return await update.message.reply_text("Usage:\nForward message + /newsource <name>\nOr /newsource <name> <URL>")

    source_name = context.args[0]
    chat_id = None
    message_id = None
    url = None

    if update.message.forward_from_chat:  # Forwarded message
        chat_id = update.message.forward_from_chat.id
        message_id = update.message.forward_from_message_id
    elif len(context.args) > 1:  # URL provided
        url = context.args[1]
    else:
        return await update.message.reply_text("❌ Error: You must forward a message or provide a URL")

    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "INSERT OR REPLACE INTO sources (name, chat_id, message_id, url) VALUES (?, ?, ?, ?)",
            (source_name, chat_id, message_id, url)
        )
        await db.commit()

    await update.message.reply_text(f"✅ Source '{source_name}' added successfully dynamically")

async def addpending(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return
    if len(context.args) < 2:
        await update.message.reply_text("Usage: /addpending <user_id> <source_name>")
        return

    user_id = int(context.args[0])
    source_name = " ".join(context.args[1:])
    now = int(time.time())

    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "INSERT OR REPLACE INTO premium_requests VALUES (?, ?, ?, ?)",
            (user_id, source_name, "pending", now)
        )
        await db.execute(
            "INSERT INTO user_activity (user_id, source_name, action, timestamp) VALUES (?, ?, ?, ?)",
            (user_id, source_name, "requested", now)
        )
        await db.commit()

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Approve", callback_data=f"approve:{user_id}:{source_name}")],
        [InlineKeyboardButton("❌ Reject", callback_data=f"reject:{user_id}:{source_name}")]
    ])
    await update.message.reply_text(
        f"⏳ Pending payment\n👤 User: {user_id}\n📦 Source: {source_name}\n⏱ Wait 1 hour",
        parse_mode="Markdown",
        reply_markup=keyboard
    )

# ========== ADMIN APPROVE/REJECT ==========
async def approve_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.from_user.id not in ADMIN_IDS:
        return

    action, uid, source = query.data.split(":", 2)
    uid = int(uid)

    async with aiosqlite.connect(DB_NAME) as db:
        cur = await db.execute(
            "SELECT request_time FROM premium_requests WHERE user_id=? AND source_name=? AND status='pending'",
            (uid, source)
        )
        row = await cur.fetchone()
        if not row:
            await query.edit_message_text("❌ No pending request")
            return

        if int(time.time()) - row[0] < 3600:
            await query.edit_message_text("⏳ 1 hour not completed")
            return

        if action == "approve":
            await db.execute(
                "UPDATE premium_requests SET status='active' WHERE user_id=? AND source_name=?",
                (uid, source)
            )
            # Log activity
            await db.execute(
                "INSERT INTO user_activity (user_id, source_name, action, timestamp) VALUES (?, ?, ?, ?)",
                (uid, source, "approved", int(time.time()))
            )
            await db.commit()

            # Deliver source
            cur = await db.execute("SELECT chat_id, message_id, url FROM sources WHERE name=?", (source,))
            src = await cur.fetchone()
            if src:
                chat_id, message_id, url = src
                if message_id:
                    await context.bot.forward_message(chat_id=uid, from_chat_id=chat_id, message_id=message_id)
                elif url:
                    await context.bot.send_message(chat_id=uid, text=f"📦 Here is your source: {url}")

            await query.edit_message_text(f"✅ '{source}' delivered to user")
        else:
            await db.execute("DELETE FROM premium_requests WHERE user_id=? AND source_name=?", (uid, source))
            await db.execute(
                "INSERT INTO user_activity (user_id, source_name, action, timestamp) VALUES (?, ?, ?, ?)",
                (uid, source, "rejected", int(time.time()))
            )
            await db.commit()
            await query.edit_message_text(f"❌ '{source}' rejected")

# ========== ADMIN DASHBOARD ==========
async def admin_dashboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return

    text = "📊 𝗔𝗗𝗠𝗜𝗡 𝗗𝗔𝗦𝗛𝗕𝗢𝗔𝗥𝗗\n━━━━━━━━━━━━━━\n"

    async with aiosqlite.connect(DB_NAME) as db:
        # Pending
        cur = await db.execute("SELECT user_id, source_name, request_time FROM premium_requests WHERE status='pending'")
        pending = await cur.fetchall()
        if pending:
            text += "⏳ Pending Requests:\n"
            for p in pending:
                uid, src, ts = p
                text += f"• User: {uid} | Source: {src} | Requested: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(ts))}\n"
        else:
            text += "⏳ Pending Requests: None\n"

        # Active
        cur = await db.execute("SELECT user_id, source_name, request_time FROM premium_requests WHERE status='active'")
        active = await cur.fetchall()
        if active:
            text += "\n💎 Active Users:\n"
            for a in active:
                uid, src, ts = a
                text += f"• User: {uid} | Source: {src} | Approved: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(ts))}\n"
        else:
            text += "\n💎 Active Users: None\n"

        # Recent activity
        cur = await db.execute("SELECT user_id, source_name, action, timestamp FROM user_activity ORDER BY timestamp DESC LIMIT 10")
        activity = await cur.fetchall()
        if activity:
            text += "\n📜 Recent Activity:\n"
            for act in activity:
                uid, src, act_type, ts = act
                text += f"• User: {uid} | Source: {src} | Action: {act_type} | {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(ts))}\n"
        else:
            text += "\n📜 Recent Activity: None\n"

    await update.message.reply_text(text)

# ========== RUN BOT ==========
app = ApplicationBuilder().token(TOKEN).post_init(init_db).build()

# User commands
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("contact", contact))
app.add_handler(CommandHandler("get", get_source))
app.add_handler(CommandHandler("list", list_sources_inline))

# Admin commands
app.add_handler(CommandHandler("addsource", add_source))
app.add_handler(CommandHandler("addpending", addpending))
app.add_handler(CommandHandler("dashboard", admin_dashboard))
app.add_handler(CommandHandler("newsource", new_source))

# Callback handlers
app.add_handler(CallbackQueryHandler(inline_buy_handler, pattern=r'^buy:'))
app.add_handler(CallbackQueryHandler(approve_handler, pattern=r'^(approve|reject):'))

print("⚡ Source Vault Bot Running")
app.run_polling()
