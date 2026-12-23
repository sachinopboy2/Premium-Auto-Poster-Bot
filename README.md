# Instagram Downloader Bot

Download Instagram videos, reels and stories instantly via Telegram.

## Setup

1. Clone repo
```bash
git clone https://github.com/sachinopboy2/Premium-Auto-Poster-Bot.git
cd Premium-Auto-Poster-Bot
```

2. Install dependencies
```bash
pip install aiogram python-dotenv yt-dlp
```

3. Configure `.env`
```env
BOT_TOKEN=your_bot_token
OWNER_ID=your_telegram_id
```

4. Run
```bash
python3 premium_insta_bot.py
```

## Commands

| Command | Access | Description |
|---------|--------|-------------|
| `/start` | All | Start bot |
| `/help` | All | Help guide |
| `/stats` | Admin | User stats |
| `/broadcast` | Admin | Send to all users |
| `/block USER_ID` | Owner | Block user |
| `/unblock USER_ID` | Owner | Unblock user |

## Supported Links
- `instagram.com/p/...` — Posts
- `instagram.com/reel/...` — Reels
- `instagram.com/stories/...` — Stories
- `instagram.com/tv/...` — IGTV
