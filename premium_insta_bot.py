#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Premium Instagram Downloader Bot
Fixed: ffmpeg not required + animated emojis via MessageEntity
"""

import asyncio
import os
import sqlite3
import logging
import re
from pathlib import Path
from typing import List, Dict, Optional

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import (
    InlineKeyboardMarkup,
    MessageEntity,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.exceptions import TelegramBadRequest

from dotenv import load_dotenv
import yt_dlp

load_dotenv()

# ==================== CONFIG ====================
BOT_TOKEN   = os.getenv('BOT_TOKEN', '')
OWNER_ID    = int(os.getenv('OWNER_ID', '0'))
COOKIE_FILE = os.getenv('COOKIE_FILE', 'cookies.txt')

DATA_DIR     = Path("data")
DOWNLOAD_DIR = Path("downloads")
DATA_DIR.mkdir(parents=True, exist_ok=True)
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

# ==================== ANIMATED EMOJI IDs ====================
# Ye IDs Telegram Premium animated emojis hain
# MessageEntity ke through bheje jaate hain - HTML nahi
EMOJI_IDS = {
    'eyes':       5039623284056917259,
    'gem':        5042050649248760772,
    'bell':       5042111805288089118,
    'star':       5042176294222037888,
    'skull':      5042209657527993345,
    'crystal':    5042302287087666158,
    'bolt':       5042334757040423886,
    'arrow':      5042341817966658405,
    'crown':      5193205524945991463,
    'india':      5291933173674957761,
    'app_ig':     5319160079465857105,
    'app_sp':     5321403907820240828,
    'app_fb':     5323261730283863478,
    'tg':         5323379047315555501,
    'app_sc':     5323687726615119535,
    'app_tw':     5325726234057915652,
    'app_tt':     5327982530702359565,
    'app_tg':     5330237710655306682,
    'app_yt':     5334807822146225472,
    'coin':       5368324170671202286,
    'nft_magic':  5411210419849163902,
    'nft_star':   5411218262459445111,
    'nft_flower': 5411249589950902826,
    'nft_candy':  5411311574918919629,
    'chart':      5431815452437257407,
    'share':      5471952986970267163,
    'king':       6118200816030453230,
    'verify':     6118312180237472069,
    'cool':       6118528371711286858,
    'fire':       6176831191249850175,
    'diamond':    6176831826905010126,
    'rocket':     6267008582294705964,
}

# Unicode fallbacks (for non-premium users)
E = {
    'eyes':       '👁',
    'gem':        '💎',
    'bell':       '🔔',
    'star':       '⭐',
    'skull':      '💀',
    'crystal':    '🔮',
    'bolt':       '⚡',
    'arrow':      '➡',
    'crown':      '👑',
    'india':      '🇮🇳',
    'app_ig':     '📸',
    'app_sp':     '🎵',
    'app_fb':     '📘',
    'tg':         '💬',
    'app_sc':     '👻',
    'app_tw':     '🐦',
    'app_tt':     '🎵',
    'app_tg':     '📲',
    'app_yt':     '▶',
    'coin':       '💰',
    'nft_magic':  '✨',
    'nft_star':   '⭐',
    'nft_flower': '🌸',
    'nft_candy':  '🍬',
    'chart':      '📊',
    'share':      '📤',
    'king':       '👑',
    'verify':     '✅',
    'cool':       '😎',
    'fire':       '🔥',
    'diamond':    '💎',
    'rocket':     '🚀',
}


def build_animated_msg(lines: List[tuple]) -> tuple:
    """
    Build message text + entities for animated emojis.
    
    lines = list of tuples:
      ('text', None)         -> plain text
      ('emoji_key', 'emoji') -> animated emoji
    
    Returns (text, entities)
    """
    text = ''
    entities = []

    for content, emoji_key in lines:
        if emoji_key and emoji_key in EMOJI_IDS:
            # Animated custom emoji entity
            offset = len(text.encode('utf-16-le')) // 2
            text += content
            length = len(content.encode('utf-16-le')) // 2
            entities.append(MessageEntity(
                type='custom_emoji',
                offset=offset,
                length=length,
                custom_emoji_id=str(EMOJI_IDS[emoji_key])
            ))
        else:
            text += content

    return text, entities


# ==================== LOGGING ====================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ==================== BOT INIT ====================
bot = Bot(token=BOT_TOKEN)
dp  = Dispatcher()

# ==================== DATABASE ====================
class DB:
    def __init__(self):
        self.path = DATA_DIR / "users.db"
        with sqlite3.connect(self.path) as c:
            c.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    user_id    INTEGER PRIMARY KEY,
                    username   TEXT,
                    first_name TEXT,
                    last_name  TEXT,
                    joined_at  TEXT DEFAULT (datetime('now')),
                    last_seen  TEXT DEFAULT (datetime('now')),
                    is_blocked INTEGER DEFAULT 0,
                    is_admin   INTEGER DEFAULT 0
                )
            ''')
            c.commit()

    def upsert(self, user_id: int, username=None, first_name=None, last_name=None):
        with sqlite3.connect(self.path) as c:
            c.execute('''
                INSERT INTO users (user_id, username, first_name, last_name)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    username   = excluded.username,
                    first_name = excluded.first_name,
                    last_name  = excluded.last_name,
                    last_seen  = datetime('now')
            ''', (user_id, username, first_name, last_name))
            c.commit()

    def all_active(self) -> List[Dict]:
        with sqlite3.connect(self.path) as c:
            rows = c.execute(
                'SELECT user_id, username, first_name FROM users WHERE is_blocked = 0'
            ).fetchall()
        return [{'user_id': r[0], 'username': r[1], 'first_name': r[2]} for r in rows]

    def total(self) -> int:
        with sqlite3.connect(self.path) as c:
            return c.execute('SELECT COUNT(*) FROM users').fetchone()[0]

    def block(self, uid: int):
        with sqlite3.connect(self.path) as c:
            c.execute('UPDATE users SET is_blocked = 1 WHERE user_id = ?', (uid,))
            c.commit()

    def unblock(self, uid: int):
        with sqlite3.connect(self.path) as c:
            c.execute('UPDATE users SET is_blocked = 0 WHERE user_id = ?', (uid,))
            c.commit()

    def is_admin(self, uid: int) -> bool:
        with sqlite3.connect(self.path) as c:
            row = c.execute(
                'SELECT is_admin FROM users WHERE user_id = ?', (uid,)
            ).fetchone()
        return bool(row and row[0])

db = DB()

# ==================== HELPERS ====================
def is_owner(uid: int) -> bool:
    return uid == OWNER_ID

def is_staff(uid: int) -> bool:
    return is_owner(uid) or db.is_admin(uid)

# ==================== KEYBOARDS ====================
def kb_start() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="📸 Download Video",  callback_data="how")
    b.button(text="🔮 How to Use",      callback_data="help_cb")
    b.button(text="📊 Stats",           callback_data="stats")
    b.button(text="⭐ Features",        callback_data="features")
    b.button(text="👑 Admin Panel",     callback_data="admin")
    b.button(text="💬 Support",         callback_data="support")
    b.button(text="📤 Share Bot",       callback_data="share_bot")
    b.adjust(2, 2, 2, 1)
    return b.as_markup()

def kb_help() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="📸 Video",          callback_data="help_video")
    b.button(text="🎬 Reel",           callback_data="help_reel")
    b.button(text="📖 Story",          callback_data="help_story")
    b.button(text="⚡ Quick Start",    callback_data="how")
    b.button(text="🏠 Back",           callback_data="back_main")
    b.adjust(2, 2, 1)
    return b.as_markup()

def kb_admin() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="⭐ Users List",     callback_data="a_users")
    b.button(text="🚀 Broadcast",      callback_data="a_broadcast")
    b.button(text="💀 Block User",     callback_data="a_block")
    b.button(text="✅ Unblock User",   callback_data="a_unblock")
    b.button(text="🏠 Back",           callback_data="back_main")
    b.adjust(2, 2, 1)
    return b.as_markup()

def kb_back() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="🏠 Back to Start", callback_data="back_main")
    return b.as_markup()

# ==================== DOWNLOADER ====================
INSTA_RE = re.compile(
    r'https?://(?:www\.)?instagram\.com/'
    r'(?:p|reel|tv|stories/[^/?#\s]+)/([A-Za-z0-9_-]+)'
)

def build_ydl_opts(out_tmpl: str) -> dict:
    import shutil
    ffmpeg_ok = shutil.which('ffmpeg') is not None

    opts = {
        'outtmpl':          out_tmpl,
        'format':           'best[ext=mp4]/best[height<=720]/best',
        'noplaylist':       True,
        'quiet':            True,
        'no_warnings':      True,
        'socket_timeout':   30,
        'retries':          5,
        'fragment_retries': 5,
        # Instagram ke liye zaroori headers
        'http_headers': {
            'User-Agent': (
                'Instagram 219.0.0.12.117 Android '
                '(28/9; 320dpi; 720x1402; Xiaomi; Redmi Note 7; lavender; qcom; en_IN; 301521089)'
            ),
            'Accept':          '*/*',
            'Accept-Language': 'en-IN,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate',
            'X-IG-App-ID':     '936619743392459',
        },
        # Extractor args for Instagram
        'extractor_args': {
            'instagram': {
                'username': '',
                'password': '',
            }
        },
    }

    if ffmpeg_ok:
        opts['format']               = 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best'
        opts['merge_output_format']  = 'mp4'
        opts['concurrent_fragment_downloads'] = 4

    if Path(COOKIE_FILE).exists():
        opts['cookiefile'] = COOKIE_FILE

    return opts

def download_video(url: str) -> Optional[Dict]:
    out_tmpl = str(DOWNLOAD_DIR / '%(id)s.%(ext)s')

    # Method 1: Instagram mobile app headers
    opts = build_ydl_opts(out_tmpl)
    result = _try_download(url, opts)
    if result:
        return result

    # Method 2: Browser headers fallback
    opts2 = build_ydl_opts(out_tmpl)
    opts2['http_headers'] = {
        'User-Agent': (
            'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) '
            'AppleWebKit/605.1.15 (KHTML, like Gecko) '
            'Version/17.0 Mobile/15E148 Safari/604.1'
        ),
        'Accept': '*/*',
        'Accept-Language': 'en-US,en;q=0.9',
        'Referer': 'https://www.instagram.com/',
    }
    result = _try_download(url, opts2)
    if result:
        return result

    return None


def _try_download(url: str, opts: dict) -> Optional[Dict]:
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
        video_id = info.get('id', '')
        for f in DOWNLOAD_DIR.glob(f"{video_id}.*"):
            if f.suffix.lower() in ('.mp4', '.mov', '.webm', '.mkv'):
                return {
                    'path':     str(f),
                    'title':    info.get('title') or 'Instagram Video',
                    'uploader': info.get('uploader') or info.get('channel') or 'Unknown',
                    'duration': int(info.get('duration') or 0),
                }
    except yt_dlp.utils.DownloadError as e:
        logger.warning(f"yt-dlp attempt failed: {e}")
    except Exception as e:
        logger.error(f"download unexpected: {e}")
    return None

# ==================== HANDLERS ====================

@dp.message(Command("start"))
async def cmd_start(msg: types.Message):
    db.upsert(msg.from_user.id, msg.from_user.username,
              msg.from_user.first_name, msg.from_user.last_name)
    name  = msg.from_user.first_name or "Friend"
    total = db.total()

    text, entities = build_animated_msg([
        (E['nft_magic'], 'nft_magic'), (f' Welcome, {name}!\n', None),
        ('━━━━━━━━━━━━━━━━━━━━━━━━━\n\n', None),
        (E['app_ig'], 'app_ig'), (' Instagram Downloader Bot\n\n', None),
        (E['bolt'], 'bolt'), (' Download any Instagram content:\n', None),
        ('  ', None), (E['nft_star'], 'nft_star'), (' Videos\n', None),
        ('  ', None), (E['nft_star'], 'nft_star'), (' Reels\n', None),
        ('  ', None), (E['nft_star'], 'nft_star'), (' Stories\n', None),
        ('  ', None), (E['nft_star'], 'nft_star'), (' Posts\n\n', None),
        (E['fire'], 'fire'), (' Free · Fast · No login needed\n\n', None),
        (E['chart'], 'chart'), (f' {total} users have used this bot\n\n', None),
        ('━━━━━━━━━━━━━━━━━━━━━━━━━\n', None),
        (E['india'], 'india'), (' Made with ❤️ in India', None),
    ])
    await msg.answer(text, entities=entities, reply_markup=kb_start())


@dp.message(Command("help"))
async def cmd_help(msg: types.Message):
    text, entities = build_animated_msg([
        (E['crystal'], 'crystal'), (' Help & Guide\n', None),
        ('━━━━━━━━━━━━━━━━━━━━━━━━━\n\n', None),
        (E['bolt'], 'bolt'), (' How to download:\n\n', None),
        ('1️⃣ Open Instagram app\n', None),
        ('2️⃣ Open any video / reel / story\n', None),
        ('3️⃣ Tap Share → Copy Link\n', None),
        ('4️⃣ Paste link here\n', None),
        ('5️⃣ Done! ', None), (E['rocket'], 'rocket'), ('\n\n', None),
        ('━━━━━━━━━━━━━━━━━━━━━━━━━\n', None),
        (E['nft_star'], 'nft_star'), (' Supported:\n', None),
        ('  • instagram.com/p/...\n', None),
        ('  • instagram.com/reel/...\n', None),
        ('  • instagram.com/stories/...\n', None),
        ('  • instagram.com/tv/...\n\n', None),
        (E['skull'], 'skull'), (' Not supported: Private accounts', None),
    ])
    await msg.answer(text, entities=entities, reply_markup=kb_help())


@dp.message(Command("stats"))
async def cmd_stats(msg: types.Message):
    if not is_staff(msg.from_user.id):
        return
    text, entities = build_animated_msg([
        (E['chart'], 'chart'), (' Bot Statistics\n\n', None),
        (E['star'], 'star'), (f' Total users: {db.total()}', None),
    ])
    await msg.answer(text, entities=entities)


@dp.message(Command("broadcast"))
async def cmd_broadcast(msg: types.Message):
    if not is_staff(msg.from_user.id):
        return await msg.answer(f"{E['skull']} Not authorised!")
    text = msg.text.partition(' ')[2].strip()
    if not text:
        return await msg.answer(
            f"{E['bell']} Usage:\n/broadcast Your message here"
        )
    users  = db.all_active()
    ok = fail = blocked = 0
    status = await msg.answer(f"{E['rocket']} Broadcasting to {len(users)} users...")
    for u in users:
        try:
            await bot.send_message(u['user_id'], text)
            ok += 1
        except TelegramBadRequest as e:
            if 'blocked' in str(e).lower():
                db.block(u['user_id'])
                blocked += 1
            else:
                fail += 1
        except Exception:
            fail += 1
        await asyncio.sleep(0.05)
    await status.edit_text(
        f"{E['verify']} Broadcast done!\n\n"
        f"{E['star']} Sent: {ok}\n"
        f"{E['skull']} Blocked: {blocked}\n"
        f"{E['bolt']} Failed: {fail}"
    )


@dp.message(Command("block"))
async def cmd_block(msg: types.Message):
    if not is_owner(msg.from_user.id):
        return
    uid = msg.text.partition(' ')[2].strip()
    if uid.isdigit():
        db.block(int(uid))
        await msg.answer(f"{E['skull']} User {uid} blocked.")


@dp.message(Command("unblock"))
async def cmd_unblock(msg: types.Message):
    if not is_owner(msg.from_user.id):
        return
    uid = msg.text.partition(' ')[2].strip()
    if uid.isdigit():
        db.unblock(int(uid))
        await msg.answer(f"{E['verify']} User {uid} unblocked.")


# ---- Callbacks ----

@dp.callback_query(lambda c: c.data == "back_main")
async def cb_back(call: types.CallbackQuery):
    db.upsert(call.from_user.id, call.from_user.username,
              call.from_user.first_name, call.from_user.last_name)
    name  = call.from_user.first_name or "Friend"
    total = db.total()
    text, entities = build_animated_msg([
        (E['nft_magic'], 'nft_magic'), (f' Welcome, {name}!\n', None),
        ('━━━━━━━━━━━━━━━━━━━━━━━━━\n\n', None),
        (E['app_ig'], 'app_ig'), (' Instagram Downloader Bot\n\n', None),
        (E['bolt'], 'bolt'), (' Download any Instagram content:\n', None),
        ('  ', None), (E['nft_star'], 'nft_star'), (' Videos\n', None),
        ('  ', None), (E['nft_star'], 'nft_star'), (' Reels\n', None),
        ('  ', None), (E['nft_star'], 'nft_star'), (' Stories\n', None),
        ('  ', None), (E['nft_star'], 'nft_star'), (' Posts\n\n', None),
        (E['fire'], 'fire'), (' Free · Fast · No login needed\n\n', None),
        (E['chart'], 'chart'), (f' {total} users have used this bot\n\n', None),
        ('━━━━━━━━━━━━━━━━━━━━━━━━━\n', None),
        (E['india'], 'india'), (' Made with ❤️ in India', None),
    ])
    await call.message.edit_text(text, entities=entities, reply_markup=kb_start())
    await call.answer()


@dp.callback_query(lambda c: c.data == "stats")
async def cb_stats(call: types.CallbackQuery):
    text, entities = build_animated_msg([
        (E['chart'], 'chart'), (' Bot Statistics\n', None),
        ('━━━━━━━━━━━━━━━━━━━━━━━━━\n\n', None),
        (E['star'], 'star'), (f' Total users: {db.total()}\n', None),
        (E['fire'], 'fire'), (' Bot running 24/7', None),
    ])
    await call.message.edit_text(text, entities=entities, reply_markup=kb_back())
    await call.answer()


@dp.callback_query(lambda c: c.data == "features")
async def cb_features(call: types.CallbackQuery):
    text, entities = build_animated_msg([
        (E['nft_magic'], 'nft_magic'), (' Bot Features\n', None),
        ('━━━━━━━━━━━━━━━━━━━━━━━━━\n\n', None),
        (E['app_ig'], 'app_ig'), (' Instagram Video / Reel / Story\n', None),
        (E['rocket'], 'rocket'), (' Super Fast Downloads\n', None),
        (E['fire'], 'fire'), (' 100% Free\n', None),
        (E['verify'], 'verify'), (' No Login Required\n', None),
        (E['crown'], 'crown'), (' Admin Panel\n', None),
        (E['chart'], 'chart'), (' User Statistics\n', None),
        (E['bell'], 'bell'), (' Broadcast System', None),
    ])
    await call.message.edit_text(text, entities=entities, reply_markup=kb_back())
    await call.answer()


@dp.callback_query(lambda c: c.data == "support")
async def cb_support(call: types.CallbackQuery):
    text, entities = build_animated_msg([
        (E['tg'], 'tg'), (' Support\n', None),
        ('━━━━━━━━━━━━━━━━━━━━━━━━━\n\n', None),
        (E['star'], 'star'), (' Need help? Use /help command\n', None),
        (E['bell'], 'bell'), (' Contact bot owner for issues', None),
    ])
    await call.message.edit_text(text, entities=entities, reply_markup=kb_back())
    await call.answer()


@dp.callback_query(lambda c: c.data == "share_bot")
async def cb_share(call: types.CallbackQuery):
    me = await bot.get_me()
    text, entities = build_animated_msg([
        (E['share'], 'share'), (' Share this Bot!\n', None),
        ('━━━━━━━━━━━━━━━━━━━━━━━━━\n\n', None),
        (E['rocket'], 'rocket'), (f' https://t.me/{me.username}\n\n', None),
        (E['nft_magic'], 'nft_magic'), (' Download Instagram videos free!', None),
    ])
    await call.message.edit_text(text, entities=entities, reply_markup=kb_back())
    await call.answer()


@dp.callback_query(lambda c: c.data == "how")
async def cb_how(call: types.CallbackQuery):
    text, entities = build_animated_msg([
        (E['app_ig'], 'app_ig'), (' How to Download\n', None),
        ('━━━━━━━━━━━━━━━━━━━━━━━━━\n\n', None),
        ('1️⃣ Open Instagram app\n', None),
        ('2️⃣ Open any video / reel / story\n', None),
        ('3️⃣ Tap Share → Copy Link\n', None),
        ('4️⃣ Paste link here\n', None),
        ('5️⃣ Receive your video! ', None), (E['rocket'], 'rocket'), ('\n\n', None),
        ('━━━━━━━━━━━━━━━━━━━━━━━━━\n', None),
        (E['bolt'], 'bolt'), (' Example:\nhttps://www.instagram.com/reel/XXXXX', None),
    ])
    await call.message.edit_text(text, entities=entities, reply_markup=kb_back())
    await call.answer()


@dp.callback_query(lambda c: c.data == "help_cb")
async def cb_help_cb(call: types.CallbackQuery):
    text, entities = build_animated_msg([
        (E['crystal'], 'crystal'), (' Help & Guide\n', None),
        ('━━━━━━━━━━━━━━━━━━━━━━━━━\n\n', None),
        (E['bolt'], 'bolt'), (' Steps:\n\n', None),
        ('1️⃣ Copy Instagram link\n', None),
        ('2️⃣ Paste here\n', None),
        ('3️⃣ Done! ', None), (E['rocket'], 'rocket'), ('\n\n', None),
        (E['nft_star'], 'nft_star'), (' Supported: Videos · Reels · Stories\n\n', None),
        (E['skull'], 'skull'), (' Not supported: Private accounts', None),
    ])
    await call.message.edit_text(text, entities=entities, reply_markup=kb_help())
    await call.answer()


@dp.callback_query(lambda c: c.data in ("help_video", "help_reel", "help_story"))
async def cb_help_types(call: types.CallbackQuery):
    tips = {
        "help_video": ("📸 Instagram Video", "instagram.com/p/XXXXX\ninstagram.com/tv/XXXXX"),
        "help_reel":  ("🎬 Instagram Reel",  "instagram.com/reel/XXXXX"),
        "help_story": ("📖 Instagram Story", "instagram.com/stories/username/XXXXX"),
    }
    title, example = tips[call.data]
    text, entities = build_animated_msg([
        (title + '\n', None),
        ('━━━━━━━━━━━━━━━━━━━━━━━━━\n\n', None),
        (E['bolt'], 'bolt'), (f' Link format:\n{example}\n\n', None),
        ('1️⃣ Copy the link\n2️⃣ Paste here\n3️⃣ Receive your video! ', None),
        (E['rocket'], 'rocket'), ('', None),
    ])
    await call.message.edit_text(text, entities=entities, reply_markup=kb_back())
    await call.answer()


@dp.callback_query(lambda c: c.data == "admin")
async def cb_admin(call: types.CallbackQuery):
    if not is_staff(call.from_user.id):
        return await call.answer("Not authorised!", show_alert=True)
    text, entities = build_animated_msg([
        (E['crown'], 'crown'), (' Admin Panel\n', None),
        ('━━━━━━━━━━━━━━━━━━━━━━━━━\n\n', None),
        (E['star'], 'star'), (f' Total users: {db.total()}', None),
    ])
    await call.message.edit_text(text, entities=entities, reply_markup=kb_admin())
    await call.answer()


@dp.callback_query(lambda c: c.data == "a_users")
async def cb_a_users(call: types.CallbackQuery):
    if not is_staff(call.from_user.id):
        return await call.answer("Not authorised!", show_alert=True)
    users = db.all_active()
    lines = "\n".join([
        f"{E['star']} {u['first_name'] or 'Unknown'} — {u['user_id']}"
        for u in users[:15]
    ])
    text, entities = build_animated_msg([
        (E['crown'], 'crown'), (f' Users ({db.total()} total)\n\n', None),
        (lines if lines else 'No users yet', None),
    ])
    await call.message.edit_text(text, entities=entities, reply_markup=kb_back())
    await call.answer()


@dp.callback_query(lambda c: c.data == "a_broadcast")
async def cb_a_broadcast(call: types.CallbackQuery):
    if not is_staff(call.from_user.id):
        return await call.answer("Not authorised!", show_alert=True)
    text, entities = build_animated_msg([
        (E['rocket'], 'rocket'), (' Broadcast\n\n', None),
        ('Use command:\n/broadcast Your message here', None),
    ])
    await call.message.edit_text(text, entities=entities, reply_markup=kb_back())
    await call.answer()


@dp.callback_query(lambda c: c.data in ("a_block", "a_unblock"))
async def cb_a_blockuser(call: types.CallbackQuery):
    if not is_staff(call.from_user.id):
        return await call.answer("Not authorised!", show_alert=True)
    action = "block" if call.data == "a_block" else "unblock"
    text, entities = build_animated_msg([
        (E['skull'], 'skull'), (f' {action.capitalize()} User\n\n', None),
        (f'Use command:\n/{action} USER_ID', None),
    ])
    await call.message.edit_text(text, entities=entities, reply_markup=kb_back())
    await call.answer()


# ---- Instagram link handler ----
@dp.message(lambda m: m.text and bool(INSTA_RE.search(m.text)))
async def handle_insta_link(msg: types.Message):
    db.upsert(msg.from_user.id, msg.from_user.username,
              msg.from_user.first_name, msg.from_user.last_name)

    full_url = msg.text.strip().split('?')[0]

    wait_text, wait_ent = build_animated_msg([
        (E['bolt'], 'bolt'), (' Downloading... please wait ⏳', None),
    ])
    wait = await msg.answer(wait_text, entities=wait_ent)

    loop = asyncio.get_event_loop()
    info = await loop.run_in_executor(None, download_video, full_url)

    if not info:
        fail_text, fail_ent = build_animated_msg([
            (E['skull'], 'skull'), (' Download failed!\n\n', None),
            ('Reasons:\n• Private account\n• Deleted post\n• Instagram rate limit\n\n', None),
            ('Try again after a few seconds.', None),
        ])
        await wait.edit_text(fail_text, entities=fail_ent)
        return

    cap_text, cap_ent = build_animated_msg([
        (E['app_ig'], 'app_ig'), (f" {info['title'][:80]}\n", None),
        (E['star'], 'star'), (f" By: {info['uploader']}\n", None),
        (E['rocket'], 'rocket'), (' Downloaded via Premium Bot', None),
    ])

    try:
        with open(info['path'], 'rb') as vf:
            await msg.answer_video(
                video=vf,
                caption=cap_text,
                caption_entities=cap_ent,
                duration=info['duration'],
                supports_streaming=True,
            )
        await wait.delete()
    except Exception as e:
        logger.error(f"send_video error: {e}")
        await wait.edit_text(f"{E['skull']} Failed to send: {e}")
    finally:
        try:
            Path(info['path']).unlink(missing_ok=True)
        except Exception:
            pass


# ==================== MAIN ====================
async def main():
    import shutil
    if not BOT_TOKEN:
        print("BOT_TOKEN missing in .env")
        return
    if OWNER_ID == 0:
        print("OWNER_ID missing in .env")
        return

    ffmpeg = shutil.which('ffmpeg')

    try:
        me = await bot.get_me()
    except Exception as e:
        print(f"Cannot connect to Telegram: {e}")
        return

    print(f"Bot started : @{me.username}")
    print(f"Owner ID    : {OWNER_ID}")
    print(f"ffmpeg      : {'YES - best quality' if ffmpeg else 'NO - install with: apt install ffmpeg -y'}")
    print(f"Cookies     : {'YES - ' + COOKIE_FILE if Path(COOKIE_FILE).exists() else 'NO (optional)'}")
    print(f"Polling...\n")

    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Bot stopped.")
