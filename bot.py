import os
import json
import asyncio
from datetime import datetime, timedelta
from telegram import Update, ChatMember
from telegram.ext import (
    Application, CommandHandler, ChatMemberHandler,
    ContextTypes, JobQueue
)

# ─── Config ───────────────────────────────────────────────────────────────────
BOT_TOKEN = os.environ.get("BOT_TOKEN")
CHANNEL_ID = int(os.environ.get("CHANNEL_ID", "0"))   # e.g. -1001234567890
ADMIN_ID   = int(os.environ.get("ADMIN_ID",   "0"))   # your Telegram user ID
DATA_FILE  = "members.json"
DAYS_LIMIT = 31
# ──────────────────────────────────────────────────────────────────────────────


# ─── Helpers ──────────────────────────────────────────────────────────────────
def load_members() -> dict:
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return {}


def save_members(data: dict):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)


def is_admin(user_id: int) -> bool:
    return user_id == ADMIN_ID
# ──────────────────────────────────────────────────────────────────────────────


# ─── Track new members ────────────────────────────────────────────────────────
async def track_member(update: Update, context: ContextTypes.DEFAULT_TYPE):
    result = update.chat_member
    if result is None:
        return

    new_status = result.new_chat_member.status
    old_status = result.old_chat_member.status
    user       = result.new_chat_member.user
    chat_id    = result.chat.id

    # Someone joined
    if (new_status in (ChatMember.MEMBER, ChatMember.ADMINISTRATOR)
            and old_status not in (ChatMember.MEMBER, ChatMember.ADMINISTRATOR)):

        members = load_members()
        uid = str(user.id)

        if uid not in members:
            members[uid] = {
                "name":      user.full_name,
                "username":  user.username or "",
                "joined":    datetime.utcnow().isoformat(),
                "chat_id":   chat_id,
                "notified":  False
            }
            save_members(members)
            print(f"[+] Tracked: {user.full_name} ({user.id})")

    # Someone left / was removed — clean up record
    elif new_status in (ChatMember.LEFT, ChatMember.BANNED):
        members = load_members()
        uid = str(user.id)
        if uid in members:
            del members[uid]
            save_members(members)
            print(f"[-] Removed record: {user.full_name} ({user.id})")
# ──────────────────────────────────────────────────────────────────────────────


# ─── Daily expiry check ───────────────────────────────────────────────────────
async def check_expiry(context: ContextTypes.DEFAULT_TYPE):
    members  = load_members()
    now      = datetime.utcnow()
    expired  = []

    for uid, info in members.items():
        joined   = datetime.fromisoformat(info["joined"])
        deadline = joined + timedelta(days=DAYS_LIMIT)

        # 1-day warning
        if not info.get("notified") and now >= deadline - timedelta(days=1):
            try:
                await context.bot.send_message(
                    chat_id=int(uid),
                    text=(
                        "⚠️ *Subscription Expiry Notice*\n\n"
                        "Ungal 31-day signals subscription *naalai* expire aagum.\n"
                        "Renew pannida admin-ai contact pannungal. 🙏"
                    ),
                    parse_mode="Markdown"
                )
                members[uid]["notified"] = True
                save_members(members)
            except Exception as e:
                print(f"[warn] Could not DM {uid}: {e}")

        # Kick
        if now >= deadline:
            expired.append((uid, info))

    for uid, info in expired:
        try:
            await context.bot.ban_chat_member(
                chat_id=info["chat_id"],
                user_id=int(uid)
            )
            # Unban immediately so they can re-join later if they renew
            await context.bot.unban_chat_member(
                chat_id=info["chat_id"],
                user_id=int(uid)
            )
            print(f"[kick] {info['name']} ({uid}) — 31 days over")

            # Notify admin
            await context.bot.send_message(
                chat_id=ADMIN_ID,
                text=(
                    f"✅ *Auto-removed*\n"
                    f"Name: {info['name']}\n"
                    f"Username: @{info['username']}\n"
                    f"Joined: {info['joined'][:10]}"
                ),
                parse_mode="Markdown"
            )
        except Exception as e:
            print(f"[error] Could not kick {uid}: {e}")
        finally:
            members_now = load_members()
            if uid in members_now:
                del members_now[uid]
                save_members(members_now)
# ──────────────────────────────────────────────────────────────────────────────


# ─── Admin commands ───────────────────────────────────────────────────────────
async def cmd_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return

    members = load_members()
    if not members:
        await update.message.reply_text("No active members.")
        return

    now  = datetime.utcnow()
    text = "📋 *Active Members*\n\n"

    for uid, info in members.items():
        joined   = datetime.fromisoformat(info["joined"])
        deadline = joined + timedelta(days=DAYS_LIMIT)
        days_left = (deadline - now).days
        text += (
            f"• {info['name']} (@{info['username']})\n"
            f"  Joined: {info['joined'][:10]} | "
            f"Days left: {max(days_left, 0)}\n\n"
        )

    await update.message.reply_text(text, parse_mode="Markdown")


async def cmd_remove(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Manual remove: /remove <user_id>"""
    if not is_admin(update.effective_user.id):
        return

    if not context.args:
        await update.message.reply_text("Usage: /remove <user_id>")
        return

    uid     = context.args[0]
    members = load_members()

    if uid not in members:
        await update.message.reply_text("Member not found.")
        return

    info = members[uid]
    try:
        await context.bot.ban_chat_member(chat_id=info["chat_id"], user_id=int(uid))
        await context.bot.unban_chat_member(chat_id=info["chat_id"], user_id=int(uid))
        del members[uid]
        save_members(members)
        await update.message.reply_text(f"✅ Removed {info['name']} from group.")
    except Exception as e:
        await update.message.reply_text(f"Error: {e}")


async def cmd_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return

    members = load_members()
    now     = datetime.utcnow()
    expiring_soon = sum(
        1 for info in members.values()
        if (datetime.fromisoformat(info["joined"]) + timedelta(days=DAYS_LIMIT) - now).days <= 3
    )

    await update.message.reply_text(
        f"📊 *Stats*\n\n"
        f"Total active members: *{len(members)}*\n"
        f"Expiring within 3 days: *{expiring_soon}*",
        parse_mode="Markdown"
    )
# ──────────────────────────────────────────────────────────────────────────────


# ─── Main ─────────────────────────────────────────────────────────────────────
def main():
    app = Application.builder().token(BOT_TOKEN).build()

    # Track join / leave events
    app.add_handler(ChatMemberHandler(track_member, ChatMemberHandler.CHAT_MEMBER))

    # Admin commands
    app.add_handler(CommandHandler("list",   cmd_list))
    app.add_handler(CommandHandler("remove", cmd_remove))
    app.add_handler(CommandHandler("stats",  cmd_stats))

    # Run expiry check every hour
    app.job_queue.run_repeating(check_expiry, interval=3600, first=10)

    print("🤖 Bot started...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
