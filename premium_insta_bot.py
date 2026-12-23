#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Premium Instagram Downloader Bot with Broadcast
Uses ALL custom animated emojis and SQLite for user management
"""

import asyncio
import os
import json
import sqlite3
import logging
import re
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.exceptions import TelegramBadRequest

from dotenv import load_dotenv
import requests
import yt_dlp

load_dotenv()

# Configuration
API_ID = os.getenv('API_ID')
API_HASH = os.getenv('API_HASH')
BOT_TOKEN = os.getenv('BOT_TOKEN')
OWNER_ID = int(os.getenv('OWNER_ID', '0'))

# ==================== ALL PREMIUM CUSTOM EMOJIS ====================
PREMIUM_EMOJIS = {
    # Basic Emojis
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
    'coin': ('5368324170671202286', '💰'),
    
    # App Icons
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
    'app_tg': ('5330237710655306682', 'Telegram'),
    'app_yt': ('5334807822146225472', '▶️'),
    
    # NFT Emojis
    'nft_gem': ('5408854995359524419', '💎'),
    'nft_magic': ('5411210419849163902', '✨'),
    'nft_star': ('5411218262459445111', '⭐'),
    'nft_hat': ('5411218404193363520', '🎩'),
    'nft_flower': ('5411249589950902826', '🌸'),
    'nft_candy': ('5411311574918919629', '🍬'),
    'nft_candle': ('5411448605850496427', '🕯️'),
    
    # Additional Premium
    'king': ('6118200816030453230', '👑'),
    'verify': ('6118312180237472069', '✔️'),
    'cool': ('6118528371711286858', '😎'),
    'fire': ('6176831191249850175', '🔥'),
    'diamond': ('6176831826905010126', '💎'),
    'rocket': ('6267008582294705964', '🚀'),
    
    # Special
    'chart': ('5431815452437257407', '📊'),
    'share': ('5471952986970267163', '📤'),
    'bisect': ('5042225965518816316', '✂️'),
}

def get_emoji(emoji_name: str) -> str:
    """Get premium custom emoji with format for Telegram"""
    if emoji_name in PREMIUM_EMOJIS:
        emoji_id, fallback = PREMIUM_EMOJIS[emoji_name]
        return f"<emoji id='{emoji_id}'>{fallback}</emoji>"
    return emoji_name

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Directories
DATA_DIR = Path("data")
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Bot initialization
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# ==================== DATABASE ====================
class UserDatabase:
    """SQLite database for user management and broadcast"""
    
    def __init__(self, db_path: Path = DATA_DIR / "users.db"):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize database schema"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    first_name TEXT,
                    last_name TEXT,
                    joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_blocked BOOLEAN DEFAULT 0,
                    is_admin BOOLEAN DEFAULT 0
                )
            ''')
            conn.commit()
    
    def add_user(self, user_id: int, username: str = None, 
                 first_name: str = None, last_name: str = None) -> bool:
        """Add or update user"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO users (user_id, username, first_name, last_name, last_seen)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            ''', (user_id, username, first_name, last_name))
            conn.commit()
            return True
    
    def update_user(self, user_id: int, **kwargs):
        """Update user data"""
        updates = ', '.join(f"{k} = ?" for k in kwargs.keys())
        values = list(kwargs.values()) + [user_id]
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(f'UPDATE users SET {updates}, last_seen = CURRENT_TIMESTAMP WHERE user_id = ?', values)
            conn.commit()
    
    def get_all_users(self) -> List[Dict]:
        """Get all users for broadcast"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT user_id, username, first_name, last_name FROM users WHERE is_blocked = 0')
            rows = cursor.fetchall()
            return [{'user_id': row[0], 'username': row[1], 'first_name': row[2], 'last_name': row[3]} for row in rows]
    
    def get_user(self, user_id: int) -> Optional[Dict]:
        """Get user by ID"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
            row = cursor.fetchone()
            if row:
                return {'user_id': row[0], 'username': row[1], 'first_name': row[2], 
                       'last_name': row[3], 'joined_at': row[4], 'last_seen': row[5], 'is_blocked': row[6], 'is_admin': row[7]}
        return None
    
    def block_user(self, user_id: int):
        """Block user"""
        self.update_user(user_id, is_blocked=1)
    
    def unblock_user(self, user_id: int):
        """Unblock user"""
        self.update_user(user_id, is_blocked=0)
    
    def is_admin(self, user_id: int) -> bool:
        """Check if user is admin"""
        user = self.get_user(user_id)
        return user and user.get('is_admin', 0) == 1
    
    def promote_admin(self, user_id: int):
        """Promote user to admin"""
        self.update_user(user_id, is_admin=1)
    
    def demote_admin(self, user_id: int):
        """Demote user from admin"""
        self.update_user(user_id, is_admin=0)

db = UserDatabase()

# ==================== KEYBOARDS ====================
def create_main_menu() -> InlineKeyboardMarkup:
    """Premium main menu with blur red buttons"""
    builder = InlineKeyboardBuilder()
    
    buttons = [
        (f"{get_emoji('eyes')} ✨ Start Bot", "start_bot"),
        (f"{get_emoji('star')} 📊 View Stats", "view_stats"),
        (f"{get_emoji('gem')} 💎 Premium Features", "premium"),
        (f"{get_emoji('rocket')} 📢 Broadcast", "broadcast"),
        (f"{get_emoji('bell')} 🔔 Support", "support"),
    ]
    
    for text, callback_data in buttons:
        builder.button(text=text, callback_data=callback_data)
    
    builder.adjust(2)
    return builder.as_markup()

def create_admin_menu() -> InlineKeyboardMarkup:
    """Admin menu with premium buttons"""
    builder = InlineKeyboardBuilder()
    
    buttons = [
        (f"{get_emoji('star')} 👥 Users", "admin_users"),
        (f"{get_emoji('fire')} 🔥 Block User", "admin_block"),
        (f"{get_emoji('diamond')} 💎 Unblock", "admin_unblock"),
        (f"{get_emoji('rocket')} 📢 Manual Broadcast", "admin_broadcast"),
        (f"{get_emoji('crown')} 👑 Owner Panel", "owner_panel"),
        (f"{get_emoji('arrow')} ↩️ Back", "main_menu"),
    ]
    
    for text, callback_data in buttons:
        builder.button(text=text, callback_data=callback_data)
    
    builder.adjust(2)
    return builder.as_markup()

def create_broadcast_menu() -> InlineKeyboardMarkup:
    """Broadcast action menu"""
    builder = InlineKeyboardBuilder()
    
    builder.button(text=f"{get_emoji('star')} 📝 Text Broadcast", callback_data="broadcast_text")
    builder.button(text=f"{get_emoji('gem')} 🖼️ Photo Broadcast", callback_data="broadcast_photo")
    builder.button(text=f"{get_emoji('rocket')} 📹 Video Broadcast", callback_data="broadcast_video")
    builder.button(text=f"{get_emoji('arrow')} ↩️ Back", callback_data="main_menu")
    
    builder.adjust(2)
    return builder.as_markup()

# ==================== INSTAGRAM DOWNLOADER ====================
def extract_instagram_url(text: str) -> Optional[str]:
    """Extract Instagram URL from text"""
    patterns = [
        r'https?://(?:www\.)?instagram\.com/p/([a-zA-Z0-9_-]+)',
        r'https?://(?:www\.)?instagram\.com/reel/([a-zA-Z0-9_-]+)',
        r'https?://(?:www\.)?instagram\.com/stories/([a-zA-Z0-9_-]+)',
        r'https?://instagram\.com/p/([a-zA-Z0-9_-]+)',
        r'https?://(?:www\.)?instagram\.com/tv/([a-zA-Z0-9_-]+)',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return f"https://www.instagram.com/p/{match.group(1)}"
    return None

def download_instagram_content(url: str, output_dir: Path = Path("downloads")) -> Optional[dict]:
    """Download Instagram video/reel"""
    output_dir.mkdir(exist_ok=True)
    
    ydl_opts = {
        'outtmpl': str(output_dir / '%(id)s.%(ext)s'),
        'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
        'noplaylist': True,
        'quiet': True,
        'no_warnings': True,
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            
            video_file = None
            for file in output_dir.glob(f"{info['id']}.*"):
                if file.suffix in ['.mp4', '.mov']:
                    video_file = str(file)
                    break
            
            if video_file:
                return {
                    'file': video_file,
                    'title': info.get('title', 'Instagram Video'),
                    'duration': info.get('duration', 0),
                    'uploader': info.get('uploader', 'Unknown'),
                }
    except Exception as e:
        logger.error(f"Download error: {e}")
    
    return None

async def send_instagram_content(chat_id: int, video_info: dict, caption: str):
    """Send downloaded content to Telegram"""
    try:
        with open(video_info['file'], 'rb') as video:
            await bot.send_video(
                chat_id=chat_id,
                video=video,
                caption=caption,
                duration=video_info.get('duration', 0),
                supports_streaming=True
            )
    except Exception as e:
        logger.error(f"Send error: {e}")
    finally:
        try:
            Path(video_info['file']).unlink()
        except:
            pass

# ==================== BROADCAST ====================
async def broadcast_message(bot: Bot, message: str, users: List[Dict], 
                           media_path: str = None, media_type: str = 'text') -> Dict:
    """Broadcast message to all users"""
    success = 0
    failed = 0
    skipped = 0
    
    for user in users:
        try:
            if media_type == 'text':
                await bot.send_message(user['user_id'], message)
            elif media_type == 'photo':
                await bot.send_photo(user['user_id'], media_path, caption=message)
            elif media_type == 'video':
                await bot.send_video(user['user_id'], media_path, caption=message)
            
            success += 1
        except TelegramBadRequest as e:
            if 'blocked by the user' in str(e):
                skipped += 1
            else:
                failed += 1
        except Exception as e:
            failed += 1
        
        await asyncio.sleep(0.1)
    
    return {'success': success, 'failed': failed, 'skipped': skipped}

# ==================== HANDLERS ====================
@dp.message(Command("start"))
async def start_handler(message: types.Message):
    db.add_user(
        user_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
        last_name=message.from_user.last_name
    )
    
    await message.answer(
        f"""
{get_emoji('eyes')} *✨ Welcome to Premium Instagram Bot!*
{get_emoji('star')} 🚀 Download Instagram videos instantly
{get_emoji('gem')} 💎 Premium features enabled
{get_emoji('rocket')} 📢 Broadcast support available

{get_emoji('bell')} Send me any Instagram link:
- Videos
- Reels  
- Stories
- Posts
        """,
        reply_markup=create_main_menu(),
        parse_mode="Markdown"
    )

@dp.callback_query(lambda c: c.data == "main_menu")
async def main_menu(callback: types.CallbackQuery):
    await callback.message.edit_text(
        f"{get_emoji('eyes')} *✨ Premium Instagram Bot*",
        reply_markup=create_main_menu(),
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.callback_query(lambda c: c.data == "start_bot")
async def start_bot(callback: types.CallbackQuery):
    await callback.message.edit_text(
        f"{get_emoji('star')} *Bot Started!*\n\n{get_emoji('rocket')} Ready to download Instagram content!",
        reply_markup=create_main_menu(),
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.callback_query(lambda c: c.data == "view_stats")
async def view_stats(callback: types.CallbackQuery):
    users = db.get_all_users()
    await callback.message.edit_text(
        f"""
{get_emoji('eyes')} *📊 Statistics*
{get_emoji('star')} 👥 Total Users: {len(users)}
{get_emoji('gem')} 💎 Active: {len([u for u in users if not u.get('is_blocked')])}

{get_emoji('rocket')} Keep engaging!
        """,
        reply_markup=create_main_menu(),
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.callback_query(lambda c: c.data == "premium")
async def premium(callback: types.CallbackQuery):
    await callback.message.edit_text(
        f"""
{get_emoji('eyes')} *💎 Premium Features*
{get_emoji('star')} ✨ Fast Instagram downloads
{get_emoji('gem')} 📊 User tracking
{get_emoji('fire')} 🔊 Broadcast support
{get_emoji('crown')} 👑 Admin controls
{get_emoji('rocket')} 🚀 Auto-updates

{get_emoji('sparkle')} All features ready!
        """,
        reply_markup=create_main_menu(),
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.callback_query(lambda c: c.data == "broadcast")
async def broadcast(callback: types.CallbackQuery):
    users = db.get_all_users()
    await callback.message.edit_text(
        f"""
{get_emoji('eyes')} *📢 Broadcast Feature*
{get_emoji('star')} Users available: {len(users)}
{get_emoji('gem')} Broadcast to all users instantly

{get_emoji('rocket')} Use admin panel to broadcast!
        """,
        reply_markup=create_admin_menu(),
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.callback_query(lambda c: c.data == "admin_menu")
async def admin_menu(callback: types.CallbackQuery):
    await callback.message.edit_text(
        f"{get_emoji('crown')} *👑 Admin Panel*",
        reply_markup=create_admin_menu(),
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.callback_query(lambda c: c.data == "admin_users")
async def admin_users(callback: types.CallbackQuery):
    users = db.get_all_users()
    user_list = "\n".join([f"{get_emoji('star')} {u['first_name']} ({u['user_id']})" for u in users[:10]])
    await callback.message.edit_text(
        f"""
{get_emoji('eyes')} *👥 Users* ({len(users)})
{user_list}

{get_emoji('rocket')} Showing first 10 users
        """,
        reply_markup=create_admin_menu(),
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.callback_query(lambda c: c.data == "admin_broadcast")
async def admin_broadcast(callback: types.CallbackQuery):
    await callback.message.edit_text(
        f"{get_emoji('eyes')} *📢 Broadcast Menu*\n\n{get_emoji('star')} Select broadcast type:",
        reply_markup=create_broadcast_menu(),
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.callback_query(lambda c: c.data == "owner_panel")
async def owner_panel(callback: types.CallbackQuery):
    await callback.message.edit_text(
        f"{get_emoji('crown')} *👑 Owner Panel*\n\n{get_emoji('rocket')} Full control panel",
        reply_markup=create_admin_menu(),
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.message(lambda message: message.text and ('instagram.com' in message.text.lower()))
async def instagram_link_handler(message: types.Message):
    url = extract_instagram_url(message.text)
    
    if not url:
        await message.answer(f"{get_emoji('skull')} ❌ Invalid Instagram link!")
        return
    
    processing_msg = await message.answer(f"{get_emoji('eyes')} ⏳ Downloading... Please wait!")
    
    try:
        video_info = download_instagram_content(url)
        
        if not video_info:
            await bot.edit_message_text(
                f"{get_emoji('skull')} ❌ Failed to download video!",
                chat_id=message.chat.id,
                message_id=processing_msg.message_id
            )
            return
        
        caption = f"{get_emoji('star')} {video_info['title']}\n\n"
        caption += f"{get_emoji('gem')} Uploaded by: {video_info.get('uploader', 'Unknown')}\n"
        caption += f"{get_emoji('eyes')} Downloaded by Premium Bot\n"
        
        await send_instagram_content(message.chat.id, video_info, caption)
        
        await bot.edit_message_text(
            f"{get_emoji('verify')} ✅ Video downloaded successfully!",
            chat_id=message.chat.id,
            message_id=processing_msg.message_id
        )
        
    except Exception as e:
        logger.error(f"Handler error: {e}")
        await bot.edit_message_text(
            f"{get_emoji('skull')} ❌ Error: {str(e)}",
            chat_id=message.chat.id,
            message_id=processing_msg.message_id
        )

@dp.message(Command("help"))
async def help_handler(message: types.Message):
    await message.answer(
        f"""
{get_emoji('eyes')} *💡 How to use:*
1. Send Instagram link
2. Wait for download
3. Receive your video!

{get_emoji('star')} Supports: Videos, Reels, Stories, Posts
{get_emoji('rocket')} Broadcast available for admins
        """,
        parse_mode="Markdown"
    )

# ==================== MAIN ====================
async def main():
    if not all([API_ID, API_HASH, BOT_TOKEN]):
        print(f"{get_emoji('eyes')} ❌ Please configure .env file!")
        return
    
    if OWNER_ID == 0:
        print(f"{get_emoji('eyes')} ❌ Please set OWNER_ID in .env!")
        return
    
    try:
        owner = await bot.get_chat(OWNER_ID)
        if not getattr(owner, 'is_premium', False):
            print(f"{get_emoji('crown')} ❌ Owner must have Telegram Premium!")
            return
    except Exception as e:
        print(f"{get_emoji('eyes')} ❌ Error checking owner: {e}")
        return
    
    print(f"{get_emoji('eyes')} ✅ Premium Instagram Bot Starting...")
    print(f"{get_emoji('rocket')} 🔥 Ready to download videos!")
    print(f"{get_emoji('star')} 📢 Broadcast feature enabled!")
    
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print(f"{get_emoji('eyes')} ❌ Bot stopped!")
