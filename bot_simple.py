#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Premium Telegram Auto-Poster Bot - Simple Version with Custom Emojis
"""

import asyncio
import os
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from dotenv import load_dotenv
load_dotenv()

API_ID = os.getenv('API_ID')
API_HASH = os.getenv('API_HASH')
BOT_TOKEN = os.getenv('BOT_TOKEN')
OWNER_ID = int(os.getenv('OWNER_ID', '0'))

DATA_DIR = Path("data")
DATA_DIR.mkdir(parents=True, exist_ok=True)

# ==================== PREMIUM CUSTOM EMOJIS ====================
PREMIUM_EMOJIS = {
    'eyes': ('5039623284056917259', '👁️'),
    'gem': ('5042050649248760772', '💎'),
    'bell': ('5042111805288089118', '🔔'),
    'star': ('5042176294222037888', '⭐'),
    'skull': ('5042209657527993345', '💀'),
    'crystal': ('5042302287087666158', '🔮'),
    'bolt': ('5042334757040423886', '⚡'),
    'arrow': ('5042341817966658405', '➡️'),
    'crown': ('5193205524945991463', '👑'),
    'india': ('5291933173674957761', '🇮🇳'),
    'app_ig': ('5319160079465857105', '📸'),
    'app_sp': ('5321403907820240828', '🎵'),
    'app_vk': ('5321447183910716259', 'VK'),
    'app_fb': ('5323261730283863478', '📘'),
    'tg': ('5323379047315555501', '💬'),
    'app_dc': ('5323608076446613036', '💬'),
    'app_sc': ('5323687726615119535', '👻'),
    'app_tw': ('5325726234057915652', '🐦'),
    'app_kick': ('5325742125436910868', '一脚'),
    'app_snd': ('5327959866159938948', '🔊'),
    'app_tt': ('5327982530702359565', '🎵'),
    'app_th': ('5328064671951896068', '📱'),
    'app_tg2': ('5330237710655306682', 'Telegram'),
    'app_yt': ('5334807822146225472', '▶️'),
    'coin': ('5368324170671202286', '💰'),
    'nft_gem': ('5408854995359524419', '💎'),
    'nft_magic': ('5411210419849163902', '✨'),
    'nft_star': ('5411218262459445111', '⭐'),
    'nft_hat': ('5411218404193363520', '🎩'),
    'nft_flower': ('5411249589950902826', '🌸'),
    'nft_candy': ('5411311574918919629', '🍬'),
    'nft_candle': ('5429571366384842791', '🕯️'),
    'king': ('6118200816030453230', '👑'),
    'verify': ('6118312180237472069', '✔️'),
    'cool': ('6118528371711286858', '😎'),
    'fire': ('6176831191249850175', '🔥'),
    'diamond': ('6176831826905010126', '💎'),
    'rocket': ('6267008582294705964', '🚀'),
}

def get_emoji(emoji_name: str) -> str:
    if emoji_name in PREMIUM_EMOJIS:
        return f"<emoji id='{PREMIUM_EMOJIS[emoji_name][0]}'>{PREMIUM_EMOJIS[emoji_name][1]}</emoji>"
    return emoji_name

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

class SimpleDB:
    def __init__(self):
        self.users_file = DATA_DIR / "users.json"
        self.config_file = DATA_DIR / "config.json"
        if not self.users_file.exists(): self.users_file.write_text(json.dumps([]))
        if not self.config_file.exists():
            self.config_file.write_text(json.dumps({"auto_post_enabled": True, "interval_hours": 1}))
    
    def load_users(self): return json.loads(self.users_file.read_text())
    def save_user(self, user):
        users = self.load_users()
        for i, u in enumerate(users):
            if u['user_id'] == user['user_id']:
                users[i] = user
                break
        else: users.append(user)
        self.users_file.write_text(json.dumps(users))
    
    def get_all_users(self): return self.load_users()
    def load_config(self): return json.loads(self.config_file.read_text())
    def save_config(self, config): self.config_file.write_text(json.dumps(config))

db = SimpleDB()

def create_main_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text=f"{get_emoji('eyes')} Start", callback_data="start_bot")
    builder.button(text=f"{get_emoji('star')} Stats", callback_data="view_stats")
    builder.button(text=f"{get_emoji('gem')} Premium", callback_data="premium")
    builder.button(text=f"{get_emoji('rocket')} Settings", callback_data="auto_post")
    builder.button(text=f"{get_emoji('bell')} Add Group", callback_data="add_group")
    builder.adjust(2)
    return builder.as_markup()

@dp.message(Command("start"))
async def start(message: types.Message):
    try:
        owner = await bot.get_chat(OWNER_ID)
        if not getattr(owner, 'is_premium', False):
            await message.answer(f"{get_emoji('crown')} Owner must have Telegram Premium!", parse_mode="Markdown")
            return
    except Exception as e:
        logger.error(f"Owner check error: {e}")
    
    user_data = {
        "user_id": message.from_user.id,
        "username": message.from_user.username,
        "first_name": message.from_user.first_name,
        "joined_at": datetime.now().isoformat()
    }
    db.save_user(user_data)
    
    await message.answer(
        f"{get_emoji('eyes')} *Premium Bot Ready!*\n\n"
        f"{get_emoji('star')} Users: {len(db.get_all_users())}",
        reply_markup=create_main_menu(),
        parse_mode="Markdown"
    )

@dp.callback_query(lambda c: c.data == "view_stats")
async def stats(callback: types.CallbackQuery):
    await callback.message.edit_text(
        f"{get_emoji('eyes')} Stats\nUsers: {len(db.get_all_users())}\nPosts: 0",
        reply_markup=create_main_menu(),
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.callback_query(lambda c: c.data == "premium")
async def prem(callback: types.CallbackQuery):
    await callback.message.edit_text(
        f"{get_emoji('eyes')} Premium Features:\n"
        f"{get_emoji('star')} Auto-post hourly\n"
        f"{get_emoji('gem')} User tracking\n"
        f"{get_emoji('fire')} Photos/Videos/GIFs",
        reply_markup=create_main_menu(),
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.callback_query(lambda c: c.data == "add_group")
async def addgroup(callback: types.CallbackQuery):
    bot_user = await bot.me
    await callback.message.edit_text(
        f"{get_emoji('eyes')} Add me to your group!",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"{get_emoji('bell')} Add", url=f"https://t.me/{bot_user.username}?startgroup=start")]
        ]),
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.callback_query(lambda c: c.data == "auto_post")
async def autopost(callback: types.CallbackQuery):
    config = db.load_config()
    await callback.message.edit_text(
        f"{get_emoji('eyes')} Auto-Post:\n"
        f"{get_emoji('star')} Enabled: {config['auto_post_enabled']}\n"
        f"{get_emoji('rocket')} Interval: {config['interval_hours']}h",
        reply_markup=create_main_menu(),
        parse_mode="Markdown"
    )
    await callback.answer()

async def main():
    if not all([API_ID, API_HASH, BOT_TOKEN, OWNER_ID]):
        print(f"{get_emoji('eyes')} Configure .env first!")
        return
    
    try:
        owner = await bot.get_chat(OWNER_ID)
        if not getattr(owner, 'is_premium', False):
            print(f"{get_emoji('crown')} Owner needs Premium!")
            return
    except Exception as e:
        print(f"{get_emoji('eyes')} Error: {e}")
        return
    
    print(f"{get_emoji('eyes')} Bot starting... Owner: {owner.first_name}")
    print(f"{get_emoji('star')} Polling started!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
