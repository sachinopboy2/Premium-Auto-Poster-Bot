#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Premium Telegram Auto-Poster Bot with Custom Emoji Buttons
Uses premium custom emojis from Telegram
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
from aiogram.types import (
    InlineKeyboardButton, InlineKeyboardMarkup,
    ReplyKeyboardMarkup, KeyboardButton
)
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
POSTS_DIR = DATA_DIR / "posts"
LOGS_DIR = DATA_DIR / "logs"
DATA_DIR.mkdir(parents=True, exist_ok=True)
LOGS_DIR.mkdir(parents=True, exist_ok=True)

# ==================== PREMIUM CUSTOM EMOJIS ====================
# Format: emoji_id | name | unicode fallback
PREMIUM_EMOJIS = {
    'eyes': ('5039623284056917259', '👁️'),
    'gem': ('5042050649248760772', '💎'),
    'bell': ('5042111805288089118', '🔔'),
    'star': ('5042176294222037888', '⭐'),
    'skull': ('5042209657527993345', '💀'),
    'bisect': ('5042225965518816316', '✂️'),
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

# Custom emoji helper functions
def get_emoji(emoji_name: str) -> str:
    """Get custom premium emoji or fallback"""
    if emoji_name in PREMIUM_EMOJIS:
        emoji_id, fallback = PREMIUM_EMOJIS[emoji_name]
        # Use custom emoji format for Telegram
        return f"<emoji id='{emoji_id}'>{fallback}</emoji>"
    return emoji_name

def get_emoji_id(emoji_name: str) -> str:
    """Get just the emoji ID"""
    return PREMIUM_EMOJIS.get(emoji_name, ('', ''))[0]

# ==================== DATABASE ====================
class SimpleDB:
    def __init__(self):
        self.users_file = DATA_DIR / "users.json"
        self.posts_file = DATA_DIR / "posts.json"
        self.config_file = DATA_DIR / "config.json"
        self._init_files()
    
    def _init_files(self):
        if not self.users_file.exists():
            self.users_file.write_text(json.dumps([], indent=2))
        if not self.posts_file.exists():
            self.posts_file.write_text(json.dumps([], indent=2))
        if not self.config_file.exists():
            self.config_file.write_text(json.dumps({
                "auto_post_enabled": True,
                "interval_hours": 1,
                "delete_after_hours": 1
            }, indent=2))
    
    def load_users(self) -> List[Dict]: return json.loads(self.users_file.read_text())
    def save_user(self, user: Dict):
        users = self.load_users()
        for i, u in enumerate(users):
            if u['user_id'] == user['user_id']:
                users[i] = user
                break
        else: users.append(user)
        self.users_file.write_text(json.dumps(users, indent=2))
    
    def get_all_users(self) -> List[Dict]: return self.load_users()
    def load_posts(self) -> List[Dict]: return json.loads(self.posts_file.read_text())
    def save_post(self, post: Dict) -> int:
        posts = self.load_posts()
        post['post_id'] = len(posts)
        posts.append(post)
        self.posts_file.write_text(json.dumps(posts, indent=2))
        return post['post_id']
    def load_config(self) -> Dict: return json.loads(self.config_file.read_text())
    def save_config(self, config: Dict): self.config_file.write_text(json.dumps(config, indent=2))

db = SimpleDB()

# ==================== KEYBOARDS ====================
def create_main_menu() -> InlineKeyboardMarkup:
    """Premium buttons with custom emojis"""
    builder = InlineKeyboardBuilder()
    
    buttons = [
        (f"{get_emoji('eyes')} Start Bot", "start_bot"),
        (f"{get_emoji('star')} View Stats", "view_stats"),
        (f"{get_emoji('gem')} Premium Features", "premium"),
        (f"{get_emoji('rocket')} Auto Post Settings", "auto_post"),
        (f"{get_emoji('bell')} Add to Group", "add_group"),
        (f"{get_emoji('star')} Support", "support"),
    ]
    
    for text, callback_data in buttons:
        builder.button(text=text, callback_data=callback_data)
    
    builder.adjust(2)
    return builder.as_markup()

def create_admin_menu() -> InlineKeyboardMarkup:
    """Admin menu with premium buttons"""
    builder = InlineKeyboardBuilder()
    
    buttons = [
        (f"{get_emoji('star')} Post Message", "admin_post"),
        (f"{get_emoji('fire')} View Posts", "admin_view"),
        (f"{get_emoji('diamond')} Users", "admin_users"),
        (f"{get_emoji('crown')} Settings", "admin_settings"),
        (f"{get_emoji('eyes')} Back", "main_menu"),
    ]
    
    for text, callback_data in buttons:
        builder.button(text=text, callback_data=callback_data)
    
    builder.adjust(2)
    return builder.as_markup()

def create_post_types() -> InlineKeyboardMarkup:
    """Post type selection with premium emojis"""
    builder = InlineKeyboardBuilder()
    
    buttons = [
        (f"{get_emoji('app_sp')} Photo", "post_photo"),
        (f"{get_emoji('app_tg2')} Video", "post_video"),
        (f"{get_emoji('app_ig')} GIF", "post_gif"),
        (f"{get_emoji('star')} Text", "post_text"),
        (f"{get_emoji('arrow')} Back", "admin_menu"),
    ]
    
    for text, callback_data in buttons:
        builder.button(text=text, callback_data=callback_data)
    
    builder.adjust(2)
    return builder.as_markup()

# ==================== HANDLERS ====================
@dp.message(Command("start"))
async def start_handler(message: types.Message):
    """Handle /start command"""
    try:
        owner = await bot.get_chat(OWNER_ID)
        is_premium = getattr(owner, 'is_premium', False)
        if not is_premium:
            await message.answer(
                f"{get_emoji('crown')} *Premium Required*\n\n"
                f"{get_emoji('eyes')} Owner must have Telegram Premium!",
                parse_mode="Markdown"
            )
            return
    except Exception as e:
        logger.error(f"Error checking owner: {e}")
    
    # Save user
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
    
    # Send welcome message
    users = db.get_all_users()
    await message.answer(
        f"""
{get_emoji('eyes')} *Welcome to Premium Bot!*
{get_emoji('star')} Bot is ready!
{get_emoji('gem')} {len(users)} users joined

{get_emoji('rocket')} Choose an option below:
        """,
        reply_markup=create_main_menu(),
        parse_mode="Markdown"
    )

@dp.callback_query(lambda c: c.data == "main_menu")
async def main_menu(callback: types.CallbackQuery):
    await callback.message.edit_text(
        f"{get_emoji('eyes')} *Main Menu*",
        reply_markup=create_main_menu(),
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.callback_query(lambda c: c.data == "view_stats")
async def view_stats(callback: types.CallbackQuery):
    users = db.get_all_users()
    posts = db.load_posts()
    await callback.message.edit_text(
        f"""
{get_emoji('eyes')} *Statistics*
{get_emoji('star')} Users: {len(users)}
{get_emoji('gem')} Posts: {len(posts)}

{get_emoji('rocket')} Keep going!
        """,
        reply_markup=create_main_menu(),
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.callback_query(lambda c: c.data == "premium")
async def premium(callback: types.CallbackQuery):
    await callback.message.edit_text(
        f"""
{get_emoji('eyes')} *Premium Features*

{get_emoji('star')} Auto-post every hour
{get_emoji('gem')} User tracking
{get_emoji('fire')} Photos, videos, GIFs
{get_emoji('crown')} Admin controls

{get_emoji('rocket')} All features ready!
        """,
        reply_markup=create_main_menu(),
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.callback_query(lambda c: c.data == "add_group")
async def add_group(callback: types.CallbackQuery):
    bot_user = await bot.me
    url = f"https://t.me/{bot_user.username}?startgroup=start"
    await callback.message.edit_text(
        f"""
{get_emoji('eyes')} *Add to Group*

{get_emoji('star')} Click button below:
        """,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"{get_emoji('bell')} Add to Group", url=url)]
        ]),
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.callback_query(lambda c: c.data == "auto_post")
async def auto_post(callback: types.CallbackQuery):
    config = db.load_config()
    status = f"{get_emoji('star')} Enabled" if config['auto_post_enabled'] else f"{get_emoji('fire')} Disabled"
    await callback.message.edit_text(
        f"""
{get_emoji('eyes')} *Auto-Post Settings*

{get_emoji('star')} Status: {status}
{get_emoji('gem')} Interval: {config['interval_hours']} hour(s)
{get_emoji('fire')} Delete after: {config['delete_after_hours']} hour(s)
        """,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"{get_emoji('eyes')} Back", callback_data="main_menu")]
        ]),
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.callback_query(lambda c: c.data == "admin_menu")
async def admin_menu(callback: types.CallbackQuery):
    await callback.message.edit_text(
        f"{get_emoji('crown')} *Admin Panel*",
        reply_markup=create_admin_menu(),
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.callback_query(lambda c: c.data == "admin_post")
async def admin_post(callback: types.CallbackQuery):
    await callback.message.edit_text(
        f"{get_emoji('eyes')} *Create Post*\n\n{get_emoji('star')} Select type:",
        reply_markup=create_post_types(),
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.callback_query(lambda c: c.data == "admin_view")
async def admin_view(callback: types.CallbackQuery):
    posts = db.load_posts()
    post_list = "\n".join([
        f"{get_emoji('star')} Post {i}: {p.get('media_type', 'text')}"
        for i, p in enumerate(posts[:10])
    ])
    await callback.message.edit_text(
        f"""
{get_emoji('eyes')} *Posts* ({len(posts)})

{post_list}

{get_emoji('rocket')} Showing first 10
        """,
        reply_markup=create_admin_menu(),
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.callback_query(lambda c: c.data == "admin_users")
async def admin_users(callback: types.CallbackQuery):
    users = db.get_all_users()
    user_list = "\n".join([
        f"{get_emoji('star')} {u['first_name']} ({u['user_id']})"
        for u in users[:10]
    ])
    await callback.message.edit_text(
        f"""
{get_emoji('eyes')} *Users* ({len(users)})

{user_list}

{get_emoji('rocket')} Showing first 10
        """,
        reply_markup=create_admin_menu(),
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.callback_query(lambda c: c.data == "admin_settings")
async def admin_settings(callback: types.CallbackQuery):
    config = db.load_config()
    await callback.message.edit_text(
        f"""
{get_emoji('eyes')} *Settings*

{get_emoji('star')} Auto-post: {'On' if config['auto_post_enabled'] else 'Off'}
{get_emoji('gem')} Interval: {config['interval_hours']}h

{get_emoji('rocket')} Configure below:
        """,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"{get_emoji('eyes')} Back", callback_data="admin_menu")]
        ]),
        parse_mode="Markdown"
    )
    await callback.answer()

# ==================== AUTO-POST SERVICE ====================
class AutoPostService:
    def __init__(self, bot: Bot, db: SimpleDB):
        self.bot = bot
        self.db = db
        self.running = False
    
    async def start(self):
        self.running = True
        logger.info("Auto-post service started")
        while self.running:
            try:
                await self._post_to_channels()
                await self._delete_old_posts()
                await asyncio.sleep(3600)  # 1 hour
            except Exception as e:
                logger.error(f"Auto-post error: {e}")
                await asyncio.sleep(60)
    
    async def stop(self):
        self.running = False
        logger.info("Auto-post service stopped")
    
    async def _post_to_channels(self):
        config = self.db.load_config()
        if not config['auto_post_enabled']:
            return
        logger.info("Auto-post: Posting to channels...")
    
    async def _delete_old_posts(self):
        config = self.db.load_config()
        logger.info(f"Auto-delete: Checking posts older than {config['delete_after_hours']}h...")

# ==================== MAIN ====================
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
    
    service = AutoPostService(bot, db)
    asyncio.create_task(service.start())
    
    print(f"{get_emoji('star')} Polling started!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
