"""Telegram grup moderasyon ve karşılama botu."""
import html
import logging
import os
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv
from telegram import ChatPermissions, Update
from telegram.constants import ChatMemberStatus, ChatType, MessageEntityType, ParseMode
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from db import Database

load_dotenv()
logging.basicConfig(format="%(asctime)s %(levelname)s %(name)s: %(message)s", level=logging.INFO)
log = logging.getLogger("modbot")

MAX_WARNS = int(os.getenv("MAX_WARNS", "3"))
db = Database(os.getenv("DB_PATH", "bot.db"))

ALL_PERMS = ChatPermissions(
    can_send_messages=True, can_send_audios=True, can_send_documents=True, can_send_photos=True,
    can_send_videos=True, can_send_video_notes=True, can_send_voice_notes=True, can_send_polls=True,
    can_send_other_messages=True, can_add_web_page_previews=True, can_invite_users=True,
)
NO_PERMS = ChatPermissions(can_send_messages=False)

HELP = (
    "<b>🤖 Moderasyon Botu</b>\n\n"
    "<b>Herkes:</b>\n"
    "/kurallar - grup kurallarını göster\n"
    "/uyarilar - uyarı sayını gör (yanıtlarsan o kişininki)\n"
    "/id - kullanıcı ve grup ID'si\n\n"
    "<b>Yöneticiler (bir mesajı yanıtlayarak):</b>\n"
    "/uyar [sebep] - uyar ({max} uyarıda gruptan atılır)\n"
    "/uyarisil - uyarıları sıfırla\n"
    "/sustur [dakika] - sustur (boşsa süresiz)\n"
    "/susturkaldir - susturmayı kaldır\n"
    "/at - gruptan at (tekrar katılabilir)\n"
    "/ban - kalıcı yasakla\n\n"
    "<b>Ayarlar (yönetici):</b>\n"
    "/kurallarayarla metin\n"
    "/hosgeldin metin - <code>{{isim}}</code> ve <code>{{grup}}</code> kullanılabilir\n"
    "/linkengel acik|kapali - yönetici olmayanların link atmasını engelle"
)


def mention(user) -> str:
    return f'<a href="tg://user?id={user.id}">{html.escape(user.full_name)}</a>'


async def is_admin(update: Update, user_id: int) -> bool:
    member = await update.effective_chat.get_member(user_id)
    return member.status in (ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER)


async def require_admin(update: Update) -> bool:
    """Komutu gönderen yönetici değilse uyarır ve False döner."""
    if update.effective_chat.type == ChatType.PRIVATE:
        await update.message.reply_text("Bu komut yalnızca gruplarda çalışır.")
        return False
    if not await is_admin(update, update.effective_user.id):
        await update.message.reply_text("⛔ Bu komut yalnızca yöneticiler içindir.")
        return False
    return True


async def get_target(update: Update):
    """Yanıtlanan mesajın sahibini döner; geçersizse None ve açıklama gönderir."""
    reply = update.message.reply_to_message
    if not reply:
        await update.message.reply_text("Bir kullanıcının mesajını yanıtlayarak kullan.")
        return None
    target = reply.from_user
    me = await update.get_bot().get_me()
    if target.id == me.id:
        await update.message.reply_text("Bunu bana yapamazsın 🙂")
        return None
    if await is_admin(update, target.id):
        await update.message.reply_text("Yöneticilere işlem yapamam.")
        return None
    return target


# ---------- genel ----------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(HELP.format(max=MAX_WARNS), parse_mode=ParseMode.HTML)


async def show_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"Kullanıcı ID: {update.effective_user.id}\nSohbet ID: {update.effective_chat.id}")


async def rules(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"📜 Kurallar:\n\n{db.rules(update.effective_chat.id)}")


async def welcome_new(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    template = html.escape(db.welcome(chat.id))
    for user in update.message.new_chat_members:
        if user.is_bot:
            continue
        text = template.replace("{isim}", mention(user)).replace("{grup}", html.escape(chat.title or "grup"))
        await update.message.reply_text(text, parse_mode=ParseMode.HTML)


# ---------- ayarlar ----------
async def set_rules(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await require_admin(update):
        return
    text = " ".join(context.args).strip()
    if not text:
        return await update.message.reply_text("Kullanım: /kurallarayarla kural metni")
    db.set_setting(update.effective_chat.id, "rules", text)
    await update.message.reply_text("✅ Kurallar güncellendi.")


async def set_welcome(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await require_admin(update):
        return
    text = " ".join(context.args).strip()
    if not text:
        return await update.message.reply_text("Kullanım: /hosgeldin Hoş geldin {isim}! ({grup})")
    db.set_setting(update.effective_chat.id, "welcome", text)
    await update.message.reply_text("✅ Karşılama mesajı güncellendi.")


async def antilink_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await require_admin(update):
        return
    arg = (context.args[0].lower() if context.args else "")
    if arg not in ("acik", "açık", "kapali", "kapalı"):
        return await update.message.reply_text("Kullanım: /linkengel acik veya /linkengel kapali")
    on = arg.startswith("a")
    db.set_setting(update.effective_chat.id, "antilink", int(on))
    await update.message.reply_text("🔗 Link engelleme " + ("açıldı." if on else "kapatıldı."))


# ---------- moderasyon ----------
async def punish_warn(update, context, chat_id, target, reason):
    """Uyarı ekler; limit dolarsa gruptan atar. Mesaj metnini döner."""
    count = db.add_warn(chat_id, target.id)
    text = f"⚠️ {mention(target)} uyarıldı ({count}/{MAX_WARNS})."
    if reason:
        text += f"\nSebep: {html.escape(reason)}"
    if count >= MAX_WARNS:
        await context.bot.ban_chat_member(chat_id, target.id)
        await context.bot.unban_chat_member(chat_id, target.id, only_if_banned=True)
        db.reset_warns(chat_id, target.id)
        text += "\n🚪 Uyarı limiti doldu, gruptan atıldı."
    return text


async def warn(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await require_admin(update):
        return
    target = await get_target(update)
    if target:
        text = await punish_warn(update, context, update.effective_chat.id, target, " ".join(context.args))
        await update.message.reply_text(text, parse_mode=ParseMode.HTML)


async def my_warns(update: Update, context: ContextTypes.DEFAULT_TYPE):
    reply = update.message.reply_to_message
    user = reply.from_user if reply else update.effective_user
    count = db.get_warns(update.effective_chat.id, user.id)
    await update.message.reply_text(f"{mention(user)}: {count}/{MAX_WARNS} uyarı", parse_mode=ParseMode.HTML)


async def reset_warns(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await require_admin(update):
        return
    reply = update.message.reply_to_message
    if not reply:
        return await update.message.reply_text("Bir kullanıcının mesajını yanıtla.")
    db.reset_warns(update.effective_chat.id, reply.from_user.id)
    await update.message.reply_text("✅ Uyarılar sıfırlandı.")


async def mute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await require_admin(update):
        return
    target = await get_target(update)
    if not target:
        return
    until, label = None, "süresiz"
    if context.args:
        try:
            minutes = int(context.args[0])
            if minutes <= 0:
                raise ValueError
            until = datetime.now(timezone.utc) + timedelta(minutes=minutes)
            label = f"{minutes} dakika"
        except ValueError:
            return await update.message.reply_text("Süre pozitif bir sayı (dakika) olmalı. Örn: /sustur 30")
    await context.bot.restrict_chat_member(update.effective_chat.id, target.id, NO_PERMS, until_date=until)
    await update.message.reply_text(f"🔇 {mention(target)} susturuldu ({label}).", parse_mode=ParseMode.HTML)


async def unmute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await require_admin(update):
        return
    reply = update.message.reply_to_message
    if not reply:
        return await update.message.reply_text("Bir kullanıcının mesajını yanıtla.")
    await context.bot.restrict_chat_member(update.effective_chat.id, reply.from_user.id, ALL_PERMS)
    await update.message.reply_text(f"🔊 {mention(reply.from_user)} artık konuşabilir.", parse_mode=ParseMode.HTML)


async def kick(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await require_admin(update):
        return
    target = await get_target(update)
    if target:
        chat_id = update.effective_chat.id
        await context.bot.ban_chat_member(chat_id, target.id)
        await context.bot.unban_chat_member(chat_id, target.id, only_if_banned=True)
        await update.message.reply_text(f"🚪 {mention(target)} gruptan atıldı.", parse_mode=ParseMode.HTML)


async def ban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await require_admin(update):
        return
    target = await get_target(update)
    if target:
        await context.bot.ban_chat_member(update.effective_chat.id, target.id)
        await update.message.reply_text(f"🔨 {mention(target)} yasaklandı.", parse_mode=ParseMode.HTML)


LINK_TYPES = {MessageEntityType.URL, MessageEntityType.TEXT_LINK}


async def link_filter(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.effective_message
    if not msg or not msg.from_user or not db.antilink(update.effective_chat.id):
        return
    entities = list(msg.entities or []) + list(msg.caption_entities or [])
    if not any(e.type in LINK_TYPES for e in entities):
        return
    if await is_admin(update, msg.from_user.id):
        return
    await msg.delete()
    text = await punish_warn(update, context, update.effective_chat.id, msg.from_user, "Link paylaşımı yasak")
    await context.bot.send_message(update.effective_chat.id, text, parse_mode=ParseMode.HTML)


async def on_error(update, context: ContextTypes.DEFAULT_TYPE):
    log.error("Hata: %s", context.error, exc_info=context.error)
    if isinstance(update, Update) and update.effective_message:
        try:
            await update.effective_message.reply_text("⚠️ İşlem başarısız. Botun yönetici ve gerekli yetkilere sahip olduğundan emin ol.")
        except Exception:
            pass


def build_app(token: str) -> Application:
    app = Application.builder().token(token).build()
    groups = filters.ChatType.GROUPS
    commands = {
        "start": start, "yardim": start, "id": show_id, "kurallar": rules,
        "kurallarayarla": set_rules, "hosgeldin": set_welcome, "linkengel": antilink_cmd,
        "uyar": warn, "uyarilar": my_warns, "uyarisil": reset_warns,
        "sustur": mute, "susturkaldir": unmute, "at": kick, "ban": ban,
    }
    for name, fn in commands.items():
        app.add_handler(CommandHandler(name, fn))
    app.add_handler(MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS & groups, welcome_new))
    app.add_handler(MessageHandler(groups & ~filters.COMMAND & (filters.Entity("url") | filters.Entity("text_link") | filters.CaptionEntity("url") | filters.CaptionEntity("text_link")), link_filter))
    app.add_error_handler(on_error)
    return app


def main():
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise SystemExit("BOT_TOKEN bulunamadı. .env dosyasına BOT_TOKEN=... ekleyin (bkz. .env.example).")
    log.info("Bot başlıyor...")
    build_app(token).run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
