import sqlite3
import re
from datetime import datetime
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
import os

BOT_TOKEN = os.getenv("8810605261:AAGq6SuHkFbWs2csSRMpkz2aXmKvjpJlyrM")

conn = sqlite3.connect("expenses.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    amount REAL,
    description TEXT,
    date TEXT
)
""")
conn.commit()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "💰 Expense Tracker\n\n"
        "Example:\n"
        "100 chai\n"
        "250 petrol\n\n"
        "/total - Current month total\n"
        "/list - Current month expenses\n"
        "/month - All month totals\n"
        "/reset - Delete all expenses"
    )

async def total(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    month = datetime.now().strftime("%Y-%m")

    cursor.execute(
        "SELECT SUM(amount) FROM expenses WHERE user_id=? AND substr(date,1,7)=?",
        (user_id, month)
    )

    result = cursor.fetchone()[0] or 0

    await update.message.reply_text(
        f"💰 {month} Total: ₹{result}"
    )

async def list_expenses(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    month = datetime.now().strftime("%Y-%m")

    cursor.execute(
        "SELECT amount, description FROM expenses WHERE user_id=? AND substr(date,1,7)=?",
        (user_id, month)
    )

    rows = cursor.fetchall()

    if not rows:
        await update.message.reply_text("No expenses found.")
        return

    msg = f"📋 Expenses ({month})\n\n"

    for amount, desc in rows:
        msg += f"₹{amount} - {desc}\n"

    await update.message.reply_text(msg)

async def month(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    cursor.execute("""
        SELECT substr(date,1,7), SUM(amount)
        FROM expenses
        WHERE user_id=?
        GROUP BY substr(date,1,7)
        ORDER BY substr(date,1,7) DESC
    """, (user_id,))

    rows = cursor.fetchall()

    if not rows:
        await update.message.reply_text("No data found.")
        return

    msg = "📊 Monthly Totals\n\n"

    for m, total in rows:
        msg += f"{m}: ₹{total}\n"

    await update.message.reply_text(msg)

async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    cursor.execute(
        "DELETE FROM expenses WHERE user_id=?",
        (user_id,)
    )
    conn.commit()

    await update.message.reply_text("🗑 All expenses deleted.")

async def add_expense(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()

    match = re.match(r"^(\d+)\s+(.+)$", text)

    if not match:
        return

    amount = float(match.group(1))
    description = match.group(2)

    cursor.execute(
        "INSERT INTO expenses (user_id, amount, description, date) VALUES (?, ?, ?, ?)",
        (
            update.effective_user.id,
            amount,
            description,
            datetime.now().strftime("%Y-%m-%d")
        )
    )

    conn.commit()

    await update.message.reply_text(
        f"✅ Added ₹{amount} - {description}"
    )

def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("total", total))
    app.add_handler(CommandHandler("list", list_expenses))
    app.add_handler(CommandHandler("month", month))
    app.add_handler(CommandHandler("reset", reset))

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            add_expense
        )
    )

    print("Bot Running...")
    app.run_polling()

if __name__ == "__main__":
    main()
