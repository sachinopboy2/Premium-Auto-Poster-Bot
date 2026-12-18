#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Premium Telegram Auto-Poster Bot - FIXED VERSION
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

# Configuration
API_ID = os.getenv('API_ID')
API_HASH = os.getenv('API_HASH')
BOT_TOKEN = os.getenv('BOT_TOKEN')
OWNER_ID = int(os.getenv('OWNER_ID', '0'))

# Directories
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

# Bot instances - DEFINED BEFORE HANDLERS
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

class SimpleDB:
    def __init__(self):
        self.users_file = DATA_DIR / "users.json"
        self.config_file = DATA_DIR / "config.json"
        if not self.users_file.exists():
            self.users_file.write_text(json.dumps([]))
        if not self.config_file.exists():
            self.config_file.write_text(json.dumps({"auto_post_enabled": True, "interval_hours": 1}))

    def load_users(self) -> List[Dict]:
        return json.loads(self.users_file.read_text())

    def save_user(self, user: Dict):
        users = self.load_users()
        for i, u in enumerate(users):
            if u['user_id'] == user['user_id']:
                users[i] = user
                break
        else:
            users.append(user)
        self.users_file.write_text(json.dumps(users))

    def get_all_users(self) -> List[Dict]:
        return self.load_users()

    def load_config(self) -> Dict:
        return json.loads(self.config_file.read_text())

db = SimpleDB()

def create_main_menu() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text=f"{get_emoji('eyes')} Start Bot", callback_data="start_bot")
    builder.button(text=f"{get_emoji('star')} View Stats", callback_data="view_stats")
    builder.button(text=f"{get_emoji('gem')} Premium Features", callback_data="premium")
    builder.button(text=f"{get_emoji('rocket')} Auto Post Settings", callback_data="auto_post")
    builder.button(text=f"{get_emoji('bell')} Add to Group", callback_data="add_group")
    builder.adjust(2)
    return builder.as_markup()

@dp.message(Command("start"))
async def start_handler(message: types.Message):
    try:
        owner = await bot.get_chat(OWNER_ID)
        is_premium = getattr(owner, 'is_premium', False)
        if not is_premium:
            await message.answer(f"{get_emoji('crown')} *Premium Required*\n\n{get_emoji('eyes')} Owner must have Telegram Premium!", parse_mode="Markdown")
            return
    except Exception as e:
        logger.error(f"Error checking owner: {e}")
    
    user_data = {
        "user_id": message.from_user.id,
        "username": message.from_user.username,
        "first_name": message.from_user.first_name,
        "last_name": message.from_user.last_name,
        "is_premium": getattr(message.from_user, 'is_premium', False),
        "joined_at": datetime.now().isoformat(),
        "last_seen": datetime.now().isoformat(),
        "posts_count": 0
    }
    db.save_user(user_data)
    
    users = db.get_all_users()
    await message.answer(f"{get_emoji('eyes')} *Welcome to Premium Bot!*\n\n{get_emoji('star')} Bot is ready!\n{get_emoji('gem')} {len(users)} users joined\n\n{get_emoji('rocket')} Choose an option below:", reply_markup=create_main_menu(), parse_mode="Markdown")

@dp.callback_query(lambda c: c.data == "main_menu")
async def main_menu(callback: types.CallbackQuery):
    await callback.message.edit_text(f"{get_emoji('eyes')} *Main Menu*", reply_markup=create_main_menu(), parse_mode="Markdown")
    await callback.answer()

@dp.callback_query(lambda c: c.data == "view_stats")
async def view_stats(callback: types.CallbackQuery):
    users = db.get_all_users()
    await callback.message.edit_text(f"{get_emoji('eyes')} *Statistics*\n\n{get_emoji('star')} Users: {len(users)}\n\n{get_emoji('rocket')} Keep going!", reply_markup=create_main_menu(), parse_mode="Markdown")
    await callback.answer()

@dp.callback_query(lambda c: c.data == "premium")
async def premium(callback: types.CallbackQuery):
    await callback.message.edit_text(f"{get_emoji('eyes')} *Premium Features*\n\n{get_emoji('star')} Auto-post every hour\n{get_emoji('gem')} User tracking\n{get_emoji('fire')} Photos, videos, GIFs\n{get_emoji('crown')} Admin controls", reply_markup=create_main_menu(), parse_mode="Markdown")
    await callback.answer()

@dp.callback_query(lambda c: c.data == "add_group")
async def add_group(callback: types.CallbackQuery):
    bot_user = await bot.me
    url = f"https://t.me/{bot_user.username}?startgroup=start"
    await callback.message.edit_text(f"{get_emoji('eyes')} *Add to Group*\n\nClick button below:", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=f"{get_emoji('bell')} Add to Group", url=url)]]), parse_mode="Markdown")
    await callback.answer()

@dp.callback_query(lambda c: c.data == "auto_post")
async def auto_post(callback: types.CallbackQuery):
    config = db.load_config()
    status = f"{get_emoji('star')} Enabled" if config['auto_post_enabled'] else f"{get_emoji('fire')} Disabled"
    await callback.message.edit_text(f"{get_emoji('eyes')} *Auto-Post Settings*\n\n{get_emoji('star')} Status: {status}\n{get_emoji('gem')} Interval: {config['interval_hours']} hour(s)", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=f"{get_emoji('eyes')} Back", callback_data="main_menu")]]), parse_mode="Markdown")
    await callback.answer()

@dp.callback_query(lambda c: c.data == "admin_menu")
async def admin_menu(callback: types.CallbackQuery):
    await callback.message.edit_text(f"{get_emoji('crown')} *Admin Panel*", reply_markup=create_main_menu(), parse_mode="Markdown")
    await callback.answer()

async def main():
    if not all([API_ID, API_HASH, BOT_TOKEN]):
        print(f"{get_emoji('eyes')} Please configure .env file")
        return
    if OWNER_ID == 0:
        print(f"{get_emoji('eyes')} Please set OWNER_ID in .env")
        return
    try:
        owner = await bot.get_chat(OWNER_ID)
        is_premium = getattr(owner, 'is_premium', False)
        if not is_premium:
            print(f"{get_emoji('crown')} Owner must have Telegram Premium!")
            return
    except Exception as e:
        print(f"{get_emoji('eyes')} Error checking owner: {e}")
        return
    print(f"{get_emoji('eyes')} Bot starting... Owner: {owner.first_name} (Premium: {is_premium})")
    print(f"{get_emoji('star')} Polling started!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
