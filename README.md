# Telegram Premium Auto-Poster Bot

A premium Telegram bot with auto-posting, user tracking, and premium UI features.

## ✨ Features

- **Auto-posting**: Posts to channels/groups every hour automatically
- **User Tracking**: Saves and tracks all users who interact with the bot
- **Premium UI**: Rich buttons with animated emojis (✨⭐💎🔥🚀👑)
- **Media Support**: Posts photos, videos, and GIFs
- **Admin Panel**: Full control over bot settings
- **Owner Verification**: Only works if owner has Telegram Premium

## 🚀 Quick Start

### 1. Install Requirements
```bash
pip install -r requirements.txt
```

### 2. Configure .env
Edit `.env` file:
```env
API_ID=your_api_id_from_my.telegram.org
API_HASH=your_api_hash_from_my.telegram.org
BOT_TOKEN=your_bot_token_from_BotFather
OWNER_ID=your_telegram_user_id
```

### 3. Run Setup
```bash
python setup.py
```

### 4. Start Bot
```bash
python bot.py
```

## 📋 Requirements

- Python 3.8+
- Telegram API credentials ([get from my.telegram.org](https://my.telegram.org))
- Telegram Bot Token ([get from @BotFather](https://t.me/BotFather))
- **Owner must have Telegram Premium**

## 🎨 Premium Features

- ✨ Sparkle emojis in buttons
- ⭐ Star ratings and indicators
- 💎 Diamond icons for premium
- 🔥 Fire animations
- 🌟 Multiple animated emoji effects

## 🛠️ Admin Panel

- `/start` - Start bot
- Navigate via inline buttons for full control

## 📂 Project Structure

```
nobita/
├── bot.py              # Main bot file
├── bot_simple.py       # Simplified version
├── setup.py           # Setup wizard
├── requirements.txt   # Dependencies
├── .env               # Environment config (EDIT THIS)
├── config.json        # Bot configuration
└── data/
    ├── posts/         # Post data
    ├── logs/          # Bot logs
    └── users.json     # User database
```

## 🔒 Security

- Never share your `.env` file
- Keep API credentials secret
- Owner premium verification ensures only authorized use

## 📞 Support

For issues, check logs in `data/logs/bot.log`.
