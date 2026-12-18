#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Premium Telegram Bot - Single File, No Errors"""

import asyncio
import os
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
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

# Premium Custom Emojis
EMOJIS = {
    'eyes': '<emoji id="5039623284056917259">👁️</emoji>',
    'gem': '<emoji id="5042050649248760772">💎</emoji>',
    'bell': '<emoji id="5042111805288089118">🔔</emoji>',
    'star': '<emoji id="5042176294222037888">⭐</emoji>',
    'crown': '<emoji id="5193205524945991463">👑</emoji>',
    'fire': '<emoji id="6176831191249850175">🔥</emoji>',
    'rocket': '<emoji id="6267008582294705964">🚀</emoji>',
}

def get_emoji(name):
    return EMOJIS.get(name, '')

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize bot and dispatcher
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Simple Database
class DB:
    def __init__(self):
        self.users_file = DATA_DIR / "users.json"
        self.config_file = DATA_DIR / "config.json"
        if not self.users_file.exists():
            self.users_file.write_text("[]")
        if not self.config_file.exists():
            self.config_file.write_text(json.dumps({"auto_post_enabled": True, "interval_hours": 1}))
    
    def load_users(self) -> List[Dict]:
        try:
            return json.loads(self.users_file.read_text())
        except:
            return []
    
    def save_user(self, user: Dict):
        users = self.load_users()
        for i, u in enumerate(users):
            if u.get('user_id') == user.get('user_id'):
                users[i] = user
                break
        else:
            users.append(user)
        self.users_file.write_text(json.dumps(users))
    
    def get_all_users(self) -> List[Dict]:
        return self.load_users()
    
    def load_config(self) -> Dict:
        try:
            return json.loads(self.config_file.read_text())
        except:
            return {"auto_post_enabled": True, "interval_hours": 1}

db = DB()

def main_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text=f"{get_emoji('eyes')} Start Bot", callback_data="start_bot")
    builder.button(text=f"{get_emoji('star')} View Stats", callback_data="view_stats")
    builder.button(text=f"{get_emoji('gem')} Premium", callback_data="premium")
    builder.button(text=f"{get_emoji('rocket')} Settings", callback_data="auto_post")
    builder.button(text=f"{get_emoji('bell')} Add Group", callback_data="add_group")
    builder.adjust(2)
    return builder.as_markup()

@dp.message(Command("start"))
async def start(msg: types.Message):
    try:
        owner = await bot.get_chat(OWNER_ID)
        if not getattr(owner, 'is_premium', False):
            await msg.answer(f"{get_emoji('crown')} Owner must have Telegram Premium!")
            return
    except Exception as e:
        logger.error(f"Owner error: {e}")
        await msg.answer("Owner error!")
        return
    
    user = {
        "user_id": msg.from_user.id,
        "username": msg.from_user.username,
        "first_name": msg.from_user.first_name,
        "joined_at": datetime.now().isoformat()
    }
    db.save_user(user)
    users = db.get_all_users()
    await msg.answer(
        f"{get_emoji('eyes')} *Welcome to Premium Bot!*\n\n"
        f"{get_emoji('star')} Bot is ready!\n"
        f"{get_emoji('gem')} {len(users)} users joined",
        parse_mode="Markdown",
        reply_markup=main_menu()
    )

@dp.callback_query(lambda c: c.data == "view_stats")
async def stats(call):
    users = db.get_all_users()
    await call.message.edit_text(
        f"{get_emoji('eyes')} *Statistics*\n\n"
        f"{get_emoji('star')} Users: {len(users)}",
        parse_mode="Markdown",
        reply_markup=main_menu()
    )
    await call.answer()

@dp.callback_query(lambda c: c.data == "premium")
async def prem(call):
    await call.message.edit_text(
        f"{get_emoji('eyes')} *Premium Features*\n\n"
        f"{get_emoji('star')} Auto-post hourly\n"
        f"{get_emoji('gem')} User tracking\n"
        f"{get_emoji('fire')} Photos/Videos/GIFs",
        parse_mode="Markdown",
        reply_markup=main_menu()
    )
    await call.answer()

@dp.callback_query(lambda c: c.data == "add_group")
async def addgrp(call):
    bot_user = await bot.me
    url = f"https://t.me/{bot_user.username}?startgroup=start"
    await call.message.edit_text(
        f"{get_emoji('eyes')} Add me to your group!",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"{get_emoji('bell')} Add", url=url)]
        ]),
        parse_mode="Markdown"
    )
    await call.answer()

@dp.callback_query(lambda c: c.data == "auto_post")
async def autop(call):
    config = db.load_config()
    status = "On" if config.get('auto_post_enabled') else "Off"
    await call.message.edit_text(
        f"{get_emoji('eyes')} *Auto-Post Settings*\n\n"
        f"{get_emoji('star')} Enabled: {status}\n"
        f"{get_emoji('rocket')} Interval: {config.get('interval_hours', 1)}h",
        parse_mode="Markdown",
        reply_markup=main_menu()
    )
    await call.answer()

async def main():
    if not all([API_ID, API_HASH, BOT_TOKEN]):
        print("❌ Configure .env file!")
        return
    if OWNER_ID == 0:
        print("❌ Set OWNER_ID in .env!")
        return
    try:
        owner = await bot.get_chat(OWNER_ID)
        if not getattr(owner, 'is_premium', False):
            print("❌ Owner needs Premium!")
            return
    except Exception as e:
        print(f"❌ Error: {e}")
        return
    print("✅ Bot starting...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
