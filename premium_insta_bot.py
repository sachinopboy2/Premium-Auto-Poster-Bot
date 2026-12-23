#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Premium Instagram Downloader Bot
Free + Fast download using yt-dlp
"""

import asyncio
import os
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
import yt_dlp

load_dotenv()

# ==================== CONFIG ====================
BOT_TOKEN  = os.getenv('BOT_TOKEN')
OWNER_ID   = int(os.getenv('OWNER_ID', '0'))
COOKIE_FILE = os.getenv('COOKIE_FILE', 'cookies.txt')   # optional

DATA_DIR     = Path("data")
DOWNLOAD_DIR = Path("downloads")
DATA_DIR.mkdir(parents=True, exist_ok=True)
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

# ==================== ALL PREMIUM EMOJIS ====================
E = {
    'eyes':       '<emoji id="5039623284056917259">👁️</emoji>',
    'gem':        '<emoji id="5042050649248760772">💎</emoji>',
    'bell':       '<emoji id="5042111805288089118">🔔</emoji>',
    'star':       '<emoji id="5042176294222037888">⭐</emoji>',
    'skull':      '<emoji id="5042209657527993345">💀</emoji>',
    'crystal':    '<emoji id="5042302287087666158">🔮</emoji>',
    'bolt':       '<emoji id="5042334757040423886">⚡</emoji>',
    'arrow':      '<emoji id="5042341817966658405">➡️</emoji>',
    'crown':      '<emoji id="5193205524945991463">👑</emoji>',
    'india':      '<emoji id="5291933173674957761">🇮🇳</emoji>',
    'app_ig':     '<emoji id="5319160079465857105">📸</emoji>',
    'app_sp':     '<emoji id="5321403907820240828">🎵</emoji>',
    'app_vk':     '<emoji id="5321447183910716259">VK</emoji>',
    'app_fb':     '<emoji id="5323261730283863478">📘</emoji>',
    'tg':         '<emoji id="5323379047315555501">💬</emoji>',
    'app_dc':     '<emoji id="5323608076446613036">💬</emoji>',
    'app_sc':     '<emoji id="5323687726615119535">👻</emoji>',
    'app_tw':     '<emoji id="5325726234057915652">🐦</emoji>',
    'app_kick':   '<emoji id="5325742125436910868">👟</emoji>',
    'app_snd':    '<emoji id="5327959866159938948">🔊</emoji>',
    'app_tt':     '<emoji id="5327982530702359565">🎵</emoji>',
    'app_th':     '<emoji id="5328064671951896068">📱</emoji>',
    'app_tg':     '<emoji id="5330237710655306682">📲</emoji>',
    'app_yt':     '<emoji id="5334807822146225472">▶️</emoji>',
    'coin':       '<emoji id="5368324170671202286">💰</emoji>',
    'nft_gem':    '<emoji id="5408854995359524419">💎</emoji>',
    'nft_magic':  '<emoji id="5411210419849163902">✨</emoji>',
    'nft_star':   '<emoji id="5411218262459445111">⭐</emoji>',
    'nft_hat':    '<emoji id="5411218404193363520">🎩</emoji>',
    'nft_flower': '<emoji id="5411249589950902826">🌸</emoji>',
    'nft_candy':  '<emoji id="5411311574918919629">🍬</emoji>',
    'nft_candle': '<emoji id="5411448605850496427">🕯️</emoji>',
    'chart':      '<emoji id="5431815452437257407">📊</emoji>',
    'share':      '<emoji id="5471952986970267163">📤</emoji>',
    'king':       '<emoji id="6118200816030453230">👑</emoji>',
    'verify':     '<emoji id="6118312180237472069">✔️</emoji>',
    'cool':       '<emoji id="6118528371711286858">😎</emoji>',
    'fire':       '<emoji id="6176831191249850175">🔥</emoji>',
    'diamond':    '<emoji id="6176831826905010126">💎</emoji>',
    'rocket':     '<emoji id="6267008582294705964">🚀</emoji>',
}

# ==================== LOGGING ====================
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ==================== BOT ====================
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

    def upsert(self, user_id, username=None, first_name=None, last_name=None):
        with sqlite3.connect(self.path) as c:
            c.execute('''
                INSERT INTO users (user_id, username, first_name, last_name)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    username=excluded.username,
                    first_name=excluded.first_name,
                    last_name=excluded.last_name,
                    last_seen=datetime('now')
            ''', (user_id, username, first_name, last_name))
            c.commit()

    def all_users(self) -> List[Dict]:
        with sqlite3.connect(self.path) as c:
            rows = c.execute(
                'SELECT user_id, username, first_name FROM users WHERE is_blocked=0'
            ).fetchall()
        return [{'user_id': r[0], 'username': r[1], 'first_name': r[2]} for r in rows]

    def total(self) -> int:
        with sqlite3.connect(self.path) as c:
            return c.execute('SELECT COUNT(*) FROM users').fetchone()[0]

    def block(self, uid):
        with sqlite3.connect(self.path) as c:
            c.execute('UPDATE users SET is_blocked=1 WHERE user_id=?', (uid,))
            c.commit()

    def unblock(self, uid):
        with sqlite3.connect(self.path) as c:
            c.execute('UPDATE users SET is_blocked=0 WHERE user_id=?', (uid,))
            c.commit()

    def is_admin(self, uid) -> bool:
        with sqlite3.connect(self.path) as c:
            row = c.execute('SELECT is_admin FROM users WHERE user_id=?', (uid,)).fetchone()
        return bool(row and row[0])

db = DB()

# ==================== DOWNLOADER ====================
INSTA_PATTERN = re.compile(
    r'https?://(?:www\.)?instagram\.com/'
    r'(?:p|reel|tv|stories/[^/]+)/([A-Za-z0-9_-]+)'
)

def build_ydl_opts(out_tmpl: str) -> dict:
    """Build yt-dlp options - fast + free"""
    opts = {
        'outtmpl':        out_tmpl,
        'format':         'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
        'merge_output_format': 'mp4',
        'noplaylist':     True,
        'quiet':          True,
        'no_warnings':    True,
        'socket_timeout': 30,
        # Speed optimisations
        'concurrent_fragment_downloads': 4,
        'retries':        3,
        'fragment_retries': 3,
        # Spoof a browser so Instagram doesn't block
        'http_headers': {
            'User-Agent': (
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                'AppleWebKit/537.36 (KHTML, like Gecko) '
                'Chrome/120.0.0.0 Safari/537.36'
            ),
            'Accept-Language': 'en-US,en;q=0.9',
        },
    }
    # Use cookies if available (makes private/rate-limited content work)
    if Path(COOKIE_FILE).exists():
        opts['cookiefile'] = COOKIE_FILE

    return opts

def download_video(url: str) -> Optional[Dict]:
    """Download Instagram content, return file info or None"""
    out_tmpl = str(DOWNLOAD_DIR / '%(id)s.%(ext)s')
    opts = build_ydl_opts(out_tmpl)

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)

        # Find the downloaded mp4
        video_id = info.get('id', '')
        for f in DOWNLOAD_DIR.glob(f"{video_id}.*"):
            if f.suffix.lower() in ('.mp4', '.mov', '.webm'):
                return {
                    'path':     str(f),
                    'title':    info.get('title', 'Instagram Video'),
                    'uploader': info.get('uploader') or info.get('channel', 'Unknown'),
                    'duration': int(info.get('duration') or 0),
                }
    except yt_dlp.utils.DownloadError as e:
        logger.warning(f"yt-dlp error: {e}")
    except Exception as e:
        logger.error(f"Unexpected download error: {e}")

    return None

# ==================== KEYBOARDS ====================
# Buttons me plain Unicode emojis kaam karte hain
# Animated custom emojis sirf message TEXT me kaam karte hain

def kb_start() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="📸 Download Video",   callback_data="how")
    b.button(text="🔮 How to Use",       callback_data="help_cb")
    b.button(text="📊 Stats",            callback_data="stats")
    b.button(text="⭐ Features",         callback_data="features")
    b.button(text="👑 Admin Panel",      callback_data="admin")
    b.button(text="💬 Support",          callback_data="support")
    b.button(text="📤 Share Bot",        callback_data="share_bot")
# ==================== KEYBOARDS ====================
# Buttons me plain Unicode emojis kaam karte hain
# Animated custom emojis sirf message TEXT me kaam karte hain

def kb_start() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="📸 Download Video",   callback_data="how")
    b.button(text="🔮 How to Use",       callback_data="help_cb")
    b.button(text="📊 Stats",            callback_data="stats")
    b.button(text="⭐ Features",         callback_data="features")
    b.button(text="👑 Admin Panel",      callback_data="admin")
    b.button(text="💬 Support",          callback_data="support")
    b.button(text="📤 Share Bot",        callback_data="share_bot")
    b.adjust(2, 2, 2, 1)
    return b.as_markup()

def kb_help() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="📸 Instagram Video",  callback_data="help_video")
    b.button(text="🎬 Instagram Reel",   callback_data="help_reel")
    b.button(text="📖 Instagram Story",  callback_data="help_story")
    b.button(text="⚡ Quick Download",   callback_data="how")
    b.button(text="🏠 Back to Start",    callback_data="back_main")
    b.adjust(2, 2, 1)
    return b.as_markup()

def kb_admin() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="⭐ Users List",       callback_data="a_users")
    b.button(text="🚀 Broadcast",        callback_data="a_broadcast")
    b.button(text="💀 Block User",       callback_data="a_block")
    b.button(text="✔️ Unblock User",    callback_data="a_unblock")
    b.button(text="🏠 Back",             callback_data="back_main")
    b.adjust(2, 2, 1)
    return b.as_markup()

def kb_back() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="🏠 Back to Start", callback_data="back_main")
    return b.as_markup()

# ==================== HELPERS ====================
def is_owner(uid: int) -> bool:
    return uid == OWNER_ID

def is_staff(uid: int) -> bool:
    return is_owner(uid) or db.is_admin(uid)

# ==================== HANDLERS ====================

# /start
@dp.message(Command("start"))
async def cmd_start(msg: types.Message):
    db.upsert(msg.from_user.id, msg.from_user.username,
              msg.from_user.first_name, msg.from_user.last_name)

    name = msg.from_user.first_name or "Friend"
    total = db.total()

    text = (
        f"{E['nft_magic']} <b>Welcome, {name}!</b>\n"
        f"{'━' * 28}\n\n"
        f"{E['app_ig']} <b>Instagram Downloader Bot</b>\n\n"
        f"{E['bolt']} Download any Instagram content:\n"
        f"  {E['nft_star']} Videos\n"
        f"  {E['nft_star']} Reels\n"
        f"  {E['nft_star']} Stories\n"
        f"  {E['nft_star']} Posts\n\n"
        f"{E['fire']} <b>Free · Fast · No login needed</b>\n\n"
        f"{E['chart']} <b>{total}</b> users have used this bot\n\n"
        f"{'━' * 28}\n"
        f"{E['india']} Made with ❤️ in India"
    )
    await msg.answer(text, parse_mode="HTML", reply_markup=kb_start())


# /help
@dp.message(Command("help"))
async def cmd_help(msg: types.Message):
    await msg.answer(
        f"{E['crystal']} <b>Help & Guide</b>\n"
        f"{'━' * 28}\n\n"
        f"{E['bolt']} <b>How to download:</b>\n\n"
        f"1️⃣ Open Instagram app\n"
        f"2️⃣ Open any video/reel/story\n"
        f"3️⃣ Tap <b>Share</b> → <b>Copy Link</b>\n"
        f"4️⃣ Paste link here\n"
        f"5️⃣ Done! {E['rocket']}\n\n"
        f"{'━' * 28}\n"
        f"{E['nft_star']} <b>Supported links:</b>\n"
        f"  • instagram.com/p/...\n"
        f"  • instagram.com/reel/...\n"
        f"  • instagram.com/stories/...\n"
        f"  • instagram.com/tv/...\n\n"
        f"{E['skull']} <b>Not supported:</b>\n"
        f"  • Private accounts\n"
        f"  • Deleted posts",
        parse_mode="HTML",
        reply_markup=kb_help()
    )


# /broadcast (owner only)
@dp.message(Command("broadcast"))
async def cmd_broadcast(msg: types.Message):
    if not is_staff(msg.from_user.id):
        return await msg.answer(f"{E['skull']} Not authorised!")

    # Format: /broadcast Your message here
    text = msg.text.partition(' ')[2].strip()
    if not text:
        return await msg.answer(
            f"{E['bell']} Usage:\n<code>/broadcast Your message here</code>",
            parse_mode="HTML"
        )

    users   = db.all_users()
    ok = fail = blocked = 0

    status_msg = await msg.answer(f"{E['rocket']} Broadcasting to {len(users)} users…")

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
        await asyncio.sleep(0.05)   # 20 msg/s — safe rate

    await status_msg.edit_text(
        f"{E['verify']} <b>Broadcast done!</b>\n\n"
        f"{E['star']} Sent:    {ok}\n"
        f"{E['skull']} Blocked: {blocked}\n"
        f"{E['bolt']}  Failed:  {fail}",
        parse_mode="HTML"
    )


# /block & /unblock (owner only)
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


# /stats
@dp.message(Command("stats"))
async def cmd_stats(msg: types.Message):
    if not is_staff(msg.from_user.id):
        return
    await msg.answer(
        f"{E['chart']} <b>Stats</b>\n\n"
        f"{E['star']} Total users: <b>{db.total()}</b>",
        parse_mode="HTML"
    )


# ---- Callback queries ----

@dp.callback_query(lambda c: c.data == "back_main")
async def cb_back(call: types.CallbackQuery):
    db.upsert(call.from_user.id, call.from_user.username,
              call.from_user.first_name, call.from_user.last_name)
    name  = call.from_user.first_name or "Friend"
    total = db.total()
    await call.message.edit_text(
        f"{E['nft_magic']} <b>Welcome, {name}!</b>\n"
        f"{'━' * 28}\n\n"
        f"{E['app_ig']} <b>Instagram Downloader Bot</b>\n\n"
        f"{E['bolt']} Download any Instagram content:\n"
        f"  {E['nft_star']} Videos\n"
        f"  {E['nft_star']} Reels\n"
        f"  {E['nft_star']} Stories\n"
        f"  {E['nft_star']} Posts\n\n"
        f"{E['fire']} <b>Free · Fast · No login needed</b>\n\n"
        f"{E['chart']} <b>{total}</b> users have used this bot\n\n"
        f"{'━' * 28}\n"
        f"{E['india']} Made with ❤️ in India",
        parse_mode="HTML", reply_markup=kb_start()
    )
    await call.answer()

@dp.callback_query(lambda c: c.data == "stats")
async def cb_stats(call: types.CallbackQuery):
    await call.message.edit_text(
        f"{E['chart']} <b>Bot Statistics</b>\n"
        f"{'━' * 28}\n\n"
        f"{E['star']} Total users: <b>{db.total()}</b>\n"
        f"{E['fire']} Bot is running 24/7\n\n"
        f"{'━' * 28}",
        parse_mode="HTML", reply_markup=kb_back()
    )
    await call.answer()

@dp.callback_query(lambda c: c.data == "features")
async def cb_features(call: types.CallbackQuery):
    await call.message.edit_text(
        f"{E['nft_magic']} <b>Bot Features</b>\n"
        f"{'━' * 28}\n\n"
        f"{E['app_ig']} Instagram Video Download\n"
        f"{E['app_ig']} Reels Download\n"
        f"{E['app_ig']} Stories Download\n"
        f"{E['rocket']} Super Fast Downloads\n"
        f"{E['fire']} 100% Free\n"
        f"{E['verify']} No Login Required\n"
        f"{E['crown']} Admin Panel\n"
        f"{E['chart']} User Statistics\n"
        f"{E['bell']} Broadcast System\n\n"
        f"{'━' * 28}",
        parse_mode="HTML", reply_markup=kb_back()
    )
    await call.answer()

@dp.callback_query(lambda c: c.data == "support")
async def cb_support(call: types.CallbackQuery):
    await call.message.edit_text(
        f"{E['tg']} <b>Support</b>\n"
        f"{'━' * 28}\n\n"
        f"{E['star']} Need help? Contact admin\n\n"
        f"{E['bell']} Report issues via /help command",
        parse_mode="HTML", reply_markup=kb_back()
    )
    await call.answer()

@dp.callback_query(lambda c: c.data == "share_bot")
async def cb_share(call: types.CallbackQuery):
    me = await bot.get_me()
    await call.message.edit_text(
        f"{E['share']} <b>Share this Bot!</b>\n"
        f"{'━' * 28}\n\n"
        f"{E['rocket']} Share link:\n"
        f"<code>https://t.me/{me.username}</code>\n\n"
        f"{E['nft_magic']} Download Instagram videos for free!",
        parse_mode="HTML", reply_markup=kb_back()
    )
    await call.answer()

@dp.callback_query(lambda c: c.data == "how")
async def cb_how(call: types.CallbackQuery):
    await call.message.edit_text(
        f"{E['app_ig']} <b>How to Download</b>\n"
        f"{'━' * 28}\n\n"
        f"1️⃣ Open Instagram app\n"
        f"2️⃣ Open any video/reel/story\n"
        f"3️⃣ Tap <b>Share</b> → <b>Copy Link</b>\n"
        f"4️⃣ Paste link here\n"
        f"5️⃣ Done! {E['rocket']}\n\n"
        f"{'━' * 28}\n"
        f"{E['bolt']} Example:\n"
        f"<code>https://www.instagram.com/reel/XXXXX</code>",
        parse_mode="HTML", reply_markup=kb_back()
    )
    await call.answer()

@dp.callback_query(lambda c: c.data == "help_cb")
async def cb_help(call: types.CallbackQuery):
    await call.message.edit_text(
        f"{E['crystal']} <b>Help & Guide</b>\n"
        f"{'━' * 28}\n\n"
        f"{E['bolt']} <b>How to download:</b>\n\n"
        f"1️⃣ Open Instagram app\n"
        f"2️⃣ Open any video/reel/story\n"
        f"3️⃣ Tap <b>Share</b> → <b>Copy Link</b>\n"
        f"4️⃣ Paste link here\n"
        f"5️⃣ Done! {E['rocket']}\n\n"
        f"{'━' * 28}\n"
        f"{E['nft_star']} <b>Supported links:</b>\n"
        f"  • instagram.com/p/...\n"
        f"  • instagram.com/reel/...\n"
        f"  • instagram.com/stories/...\n\n"
        f"{E['skull']} <b>Not supported:</b> Private accounts",
        parse_mode="HTML", reply_markup=kb_help()
    )
    await call.answer()

@dp.callback_query(lambda c: c.data in ("help_video", "help_reel", "help_story"))
async def cb_help_types(call: types.CallbackQuery):
    tips = {
        "help_video": (f"{E['app_ig']} Instagram Video",
                       "instagram.com/p/XXXXX or instagram.com/tv/XXXXX"),
        "help_reel":  (f"{E['app_ig']} Instagram Reel",
                       "instagram.com/reel/XXXXX"),
        "help_story": (f"{E['app_ig']} Instagram Story",
                       "instagram.com/stories/username/XXXXX"),
    }
    title, example = tips[call.data]
    await call.message.edit_text(
        f"{title}\n"
        f"{'━' * 28}\n\n"
        f"{E['bolt']} Link format:\n"
        f"<code>{example}</code>\n\n"
        f"1️⃣ Copy the link\n"
        f"2️⃣ Paste here\n"
        f"3️⃣ Receive your video! {E['rocket']}",
        parse_mode="HTML", reply_markup=kb_back()
    )
    await call.answer()

@dp.callback_query(lambda c: c.data == "admin")
async def cb_admin(call: types.CallbackQuery):
    if not is_staff(call.from_user.id):
        return await call.answer("Not authorised!", show_alert=True)
    await call.message.edit_text(
        f"{E['crown']} <b>Admin Panel</b>",
        parse_mode="HTML", reply_markup=kb_admin()
    )
    await call.answer()

@dp.callback_query(lambda c: c.data == "a_users")
async def cb_a_users(call: types.CallbackQuery):
    if not is_staff(call.from_user.id):
        return await call.answer("Not authorised!", show_alert=True)
    users = db.all_users()
    lines = [
        f"{E['star']} {u['first_name'] or 'Unknown'} — <code>{u['user_id']}</code>"
        for u in users[:15]
    ]
    await call.message.edit_text(
        f"{E['crown']} <b>Users ({db.total()} total)</b>\n\n" + "\n".join(lines),
        parse_mode="HTML", reply_markup=kb_back()
    )
    await call.answer()

@dp.callback_query(lambda c: c.data == "a_broadcast")
async def cb_a_broadcast(call: types.CallbackQuery):
    if not is_staff(call.from_user.id):
        return await call.answer("Not authorised!", show_alert=True)
    await call.message.edit_text(
        f"{E['rocket']} <b>Broadcast</b>\n\n"
        f"Use this command:\n"
        f"<code>/broadcast Your message here</code>",
        parse_mode="HTML", reply_markup=kb_back()
    )
    await call.answer()

@dp.callback_query(lambda c: c.data in ("a_block", "a_unblock"))
async def cb_a_block(call: types.CallbackQuery):
    if not is_staff(call.from_user.id):
        return await call.answer("Not authorised!", show_alert=True)
    action = "block" if call.data == "a_block" else "unblock"
    await call.message.edit_text(
        f"{E['skull']} <b>{action.capitalize()} User</b>\n\n"
        f"Use command:\n<code>/{action} USER_ID</code>",
        parse_mode="HTML", reply_markup=kb_back()
    )
    await call.answer()


# ---- Instagram link handler ----
@dp.message(lambda m: m.text and bool(INSTA_PATTERN.search(m.text)))
async def handle_insta_link(msg: types.Message):
    db.upsert(msg.from_user.id, msg.from_user.username,
              msg.from_user.first_name, msg.from_user.last_name)

    url_match = INSTA_PATTERN.search(msg.text)
    if not url_match:
        return await msg.answer(f"{E['skull']} Invalid link!")

    # Reconstruct clean URL
    url = msg.text.strip().split('?')[0]  # strip query params

    wait = await msg.answer(f"{E['bolt']} Downloading… please wait ⏳")

    info = await asyncio.get_event_loop().run_in_executor(None, download_video, url)

    if not info:
        await wait.edit_text(
            f"{E['skull']} <b>Download failed!</b>\n\n"
            f"Possible reasons:\n"
            f"• Private account\n"
            f"• Deleted post\n"
            f"• Instagram rate limit\n\n"
            f"Try again in a few seconds.",
            parse_mode="HTML"
        )
        return

    caption = (
        f"{E['app_ig']} <b>{info['title'][:100]}</b>\n"
        f"{E['star']} By: {info['uploader']}\n"
        f"{E['rocket']} Downloaded via Premium Bot"
    )

    try:
        with open(info['path'], 'rb') as vf:
            await msg.answer_video(
                video=vf,
                caption=caption,
                duration=info['duration'],
                supports_streaming=True,
                parse_mode="HTML"
            )
        await wait.delete()
    except Exception as e:
        await wait.edit_text(f"{E['skull']} Send error: {e}")
    finally:
        try:
            Path(info['path']).unlink(missing_ok=True)
        except Exception:
            pass


# ==================== MAIN ====================
async def main():
    if not BOT_TOKEN:
        print("❌ BOT_TOKEN missing in .env")
        return
    if OWNER_ID == 0:
        print("❌ OWNER_ID missing in .env")
        return

    me = await bot.get_me()
    print(f"✅ Bot started: @{me.username}")
    print(f"👑 Owner ID  : {OWNER_ID}")
    print(f"🍪 Cookies   : {'YES — ' + COOKIE_FILE if Path(COOKIE_FILE).exists() else 'NO (optional)'}")
    print(f"🚀 Polling…")

    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Bot stopped.")
