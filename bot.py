
import asyncio
import logging
import json
import os
from datetime import datetime
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.enums import ParseMode
from aiogram.utils.markdown import hlink

API_TOKEN = "8701996934:AAEJ3kYLneoNN_73HhsgSc40_XMchWHegs8"
ADMIN_ID = 8221890080
BANLIST_FILE = "banlist.json"


bot = Bot(token=API_TOKEN)
dp = Dispatcher()


def load_banlist():
    if os.path.exists(BANLIST_FILE):
        try:
            with open(BANLIST_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return {}
    return {}


def save_banlist(banlist):
    with open(BANLIST_FILE, 'w', encoding='utf-8') as f:
        json.dump(banlist, f, ensure_ascii=False, indent=2)


banlist = load_banlist()


def get_user_mention(user: types.User) -> str:
    if user.username:
        return f"@{user.username}"
    else:
        return hlink(user.full_name, f"tg://user?id={user.id}")


def get_user_info_string(user: types.User) -> str:
    mention = get_user_mention(user)
    return f"Сообщение от {user.full_name} {mention} (ID: {user.id})"


def is_banned(user_id: int) -> bool:
    return str(user_id) in banlist


def get_ban_info(user_id: int) -> dict:
    return banlist.get(str(user_id), {})


@dp.message(Command("ban"))
async def ban_cmd(message: Message):
    if message.from_user.id != ADMIN_ID:
        await message.reply("⛔ У вас нет прав для выполнения этой команды.")
        return

    if message.reply_to_message:
        reply_text = message.reply_to_message.caption or message.reply_to_message.text or ""
        if "ID: " in reply_text:
            user_id = reply_text.split("ID: ")[1].split(")")[0].strip()
            reason = message.text.replace('/ban', '').strip() or "Без причины"

            name_part = reply_text.split("Сообщение от ")[1].split(" (ID:")[
                0] if "Сообщение от " in reply_text else "Unknown"

            banlist[str(user_id)] = {
                "name": name_part,
                "reason": reason,
                "banned_at": datetime.now().isoformat(),
                "banned_by": message.from_user.id
            }
            save_banlist(banlist)

            await message.reply(
                f"Пользователь {name_part} (ID: {user_id}) забанен.\n"
                f"Причина: {reason}"
            )
        else:
            await message.reply("Ответьте на пересланное сообщение от бота, чтобы забанить пользователя.")

    else:
        # Баним по ID
        parts = message.text.split(maxsplit=2)
        if len(parts) < 2:
            await message.reply(
                "  Использование:\n"
                "  Ответом на сообщение: /ban [причина]\n"
                "  По ID: /ban ID [причина]"
            )
            return

        try:
            user_id = int(parts[1])
            reason = parts[2] if len(parts) > 2 else "Без причины"

            try:
                user_info = await bot.get_chat(user_id)
                user_name = user_info.full_name
            except:
                user_name = f"User {user_id}"

            banlist[str(user_id)] = {
                "name": user_name,
                "reason": reason,
                "banned_at": datetime.now().isoformat(),
                "banned_by": message.from_user.id
            }
            save_banlist(banlist)

            await message.reply(
                f"Пользователь {user_name} (ID: {user_id}) забанен.\n"
                f"Причина: {reason}"
            )
        except ValueError:
            await message.reply("Неверный формат ID. ID должен быть числом.")
        except Exception as e:
            await message.reply(f"Ошибка при бане: {e}")


@dp.message(Command("unban"))
async def unban_cmd(message: Message):
    if message.from_user.id != ADMIN_ID:
        await message.reply("У вас нет прав для выполнения этой команды.")
        return

    if message.reply_to_message:
        reply_text = message.reply_to_message.caption or message.reply_to_message.text or ""
        if "ID: " in reply_text:
            user_id = reply_text.split("ID: ")[1].split(")")[0].strip()

            if str(user_id) in banlist:
                user_info = banlist.pop(str(user_id))
                save_banlist(banlist)
                await message.reply(f"Пользователь {user_info['name']} (ID: {user_id}) разбанен.")
            else:
                await message.reply(f"Пользователь с ID {user_id} не в бан-листе.")
        else:
            await message.reply("Ответьте на пересланное сообщение от бота, чтобы разбанить пользователя.")

    else:
        parts = message.text.split()
        if len(parts) < 2:
            await message.reply("Использование: /unban ID")
            return

        try:
            user_id = int(parts[1])

            if str(user_id) in banlist:
                user_info = banlist.pop(str(user_id))
                save_banlist(banlist)
                await message.reply(f"Пользователь {user_info['name']} (ID: {user_id}) разбанен.")
            else:
                await message.reply(f"Пользователь с ID {user_id} не в бан-листе.")
        except ValueError:
            await message.reply("ID должен быть числом.")


@dp.message(Command("banlist"))
async def banlist_cmd(message: Message):
    if message.from_user.id != ADMIN_ID:
        await message.reply("У вас нет прав для выполнения этой команды.")
        return

    if not banlist:
        await message.reply("Бан-лист пуст.")
        return

    text = "**Список забаненных пользователей:**\n\n"
    for user_id, info in banlist.items():
        banned_at = datetime.fromisoformat(info['banned_at']).strftime("%d.%m.%Y %H:%M")
        text += (
            f"**{info['name']}**\n"
            f"ID: `{user_id}`\n"
            f"Причина: {info['reason']}\n"
            f"Забанен: {banned_at}\n\n"
        )

    if len(text) > 4000:
        parts = [text[i:i + 4000] for i in range(0, len(text), 4000)]
        for part in parts:
            await message.reply(part, parse_mode=ParseMode.MARKDOWN)
    else:
        await message.reply(text, parse_mode=ParseMode.MARKDOWN)


@dp.message(Command("baninfo"))
async def baninfo_cmd(message: Message):
    if message.from_user.id != ADMIN_ID:
        await message.reply("У вас нет прав для выполнения этой команды.")
        return

    if message.reply_to_message:
        reply_text = message.reply_to_message.caption or message.reply_to_message.text or ""
        if "ID: " in reply_text:
            user_id = reply_text.split("ID: ")[1].split(")")[0].strip()
        else:
            await message.reply("Ответьте на сообщение от пользователя.")
            return
    else:
        parts = message.text.split()
        if len(parts) < 2:
            await message.reply("Использование: /baninfo ID")
            return
        user_id = parts[1]

    if str(user_id) in banlist:
        info = banlist[str(user_id)]
        banned_at = datetime.fromisoformat(info['banned_at']).strftime("%d.%m.%Y %H:%M")
        text = (
            f"**Информация о бане:**\n"
            f"Пользователь: {info['name']}\n"
            f"ID: `{user_id}`\n"
            f"Причина: {info['reason']}\n"
            f"Забанен: {banned_at}"
        )
        await message.reply(text, parse_mode=ParseMode.MARKDOWN)
    else:
        await message.reply(f"Пользователь с ID {user_id} не забанен.")



@dp.message(Command("start"))
async def start_cmd(message: Message):
    if is_banned(message.from_user.id):
        ban_info = get_ban_info(message.from_user.id)
        await message.reply(
            f"Вы заблокированы в этом боте.\n"
            f"Причина: {ban_info.get('reason', 'Не указана')}"
        )
        return

    await message.answer(
        "👋 Привет! Напиши сюда сообщение, и @Vitilek свяжется с тобой.\n"
    )


@dp.message(Command("id"))
async def id_cmd(message: Message):
    if is_banned(message.from_user.id):
        return

    await message.answer(f"Твой Telegram ID: `{message.from_user.id}`", parse_mode=ParseMode.MARKDOWN)


@dp.message()
async def handle_user_message(message: Message):
    if message.text and message.text.startswith('/'):
        return

    if message.from_user.id != ADMIN_ID and is_banned(message.from_user.id):
        ban_info = get_ban_info(message.from_user.id)
        await message.reply(
            f"Вы заблокированы в этом боте.\n"
            f"Причина: {ban_info.get('reason', 'Не указана')}"
        )
        return

    if message.from_user.id == ADMIN_ID and message.reply_to_message:
        try:
            reply_content = message.reply_to_message.caption or message.reply_to_message.text or ""

            if "ID: " in reply_content:
                user_id = int(reply_content.split("ID: ")[1].split(")")[0].strip())

                if is_banned(user_id):
                    await message.reply("⚠Этот пользователь забанен. Сначала разбаньте его командой /unban")
                    return


                if message.text:
                    await bot.send_message(user_id, f"Ответ от поддержки:\n\n{message.text}")
                elif message.photo:
                    await bot.send_photo(user_id, message.photo[-1].file_id,
                                         caption=message.caption or "Ответ от поддержки")
                elif message.voice:
                    await bot.send_voice(user_id, message.voice.file_id,
                                         caption=message.caption or "Ответ")
                elif message.video:
                    await bot.send_video(user_id, message.video.file_id,
                                         caption=message.caption or "Ответ")
                elif message.document:
                    await bot.send_document(user_id, message.document.file_id,
                                            caption=message.caption or "Ответ")
                elif message.sticker:
                    await bot.send_sticker(user_id, message.sticker.file_id)
                else:
                    await bot.copy_message(user_id, message.chat.id, message.message_id)

                await message.reply("Ответ успешно доставлен пользователю!")
            else:
                await message.reply("Не могу найти ID пользователя в сообщении.")
        except Exception as e:
            logging.error(f"Error sending reply: {e}")
            await message.reply(f"Ошибка при отправке: {str(e)}")
        return


    if message.from_user.id != ADMIN_ID:
        user = message.from_user
        user_info = get_user_info_string(user)


        if is_banned(user.id):
            ban_info = get_ban_info(user.id)
            user_info += f"\n[ЗАБАНЕН] Причина: {ban_info.get('reason', 'Не указана')}"

        try:
            if message.text:
                await bot.send_message(ADMIN_ID, f"{user_info}\n\n{message.text}", parse_mode=ParseMode.HTML)
            elif message.photo:
                await bot.send_photo(ADMIN_ID, message.photo[-1].file_id,
                                     caption=user_info, parse_mode=ParseMode.HTML)
            elif message.voice:
                await bot.send_voice(ADMIN_ID, message.voice.file_id,
                                     caption=user_info, parse_mode=ParseMode.HTML)
            elif message.video:
                await bot.send_video(ADMIN_ID, message.video.file_id,
                                     caption=user_info, parse_mode=ParseMode.HTML)
            elif message.document:
                await bot.send_document(ADMIN_ID, message.document.file_id,
                                        caption=user_info, parse_mode=ParseMode.HTML)
            elif message.sticker:
                await bot.send_message(ADMIN_ID, f"{user_info}\n[Стикер ниже]", parse_mode=ParseMode.HTML)
                await bot.send_sticker(ADMIN_ID, message.sticker.file_id)
            elif message.animation:
                await bot.send_animation(ADMIN_ID, message.animation.file_id,
                                         caption=user_info, parse_mode=ParseMode.HTML)
            else:
                await bot.send_message(ADMIN_ID, f"{user_info}\n[Неподдерживаемый тип сообщения]",
                                       parse_mode=ParseMode.HTML)

            await message.answer("Ваше сообщение доставлено. Пожалуйста, ожидайте ответа.")

        except Exception as e:
            logging.error(f"Error forwarding to admin: {e}")
            await message.answer("Произошла ошибка. Попробуйте позже.")


async def main():
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    logger = logging.getLogger(__name__)
    logger.info("Bot started!")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())