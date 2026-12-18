# Telegram Premium Auto-Poster Bot - Complete Guide

## 🚀 Quick Setup (5 Minutes)

### Step 1: Get Telegram API Credentials
1. Go to https://my.telegram.org
2. Login with your Telegram account
3. Go to "API development tools"
4. Create a new application
5. Copy **API_ID** and **API_HASH**

### Step 2: Create Bot & Get Token
1. Open Telegram and search for **@BotFather**
2. Type `/newbot`
3. Give your bot a name and username
4. Copy the **BOT_TOKEN**

### Step 3: Get Your User ID
1. Search for **@userinfobot** on Telegram
2. Start the bot
3. Your user ID is displayed

### Step 4: Configure .env
Edit the `.env` file:
```env
API_ID=your_api_id_here
API_HASH=your_api_hash_here
BOT_TOKEN=your_bot_token_here
OWNER_ID=your_user_id_from_userinfobot
```

### Step 5: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 6: Run Setup
```bash
python setup.py
```

### Step 7: Start Bot
```bash
python bot.py
```

## ✨ Features

- ✨ **Auto-posting**: Posts every hour automatically
- ⭐ **User Tracking**: Saves all user data
- 💎 **Premium UI**: Rich buttons with animated emojis
- 🎥 **Media Support**: Photos, videos, GIFs
- 🔥 **Admin Panel**: Full control via inline buttons
- 👑 **Owner Premium Check**: Only works if owner has Premium

## 📱 How to Use

### For Users
1. Start bot with `/start`
2. Use inline buttons to navigate
3. View statistics
4. Add bot to your group/channel

### For Admins
1. Bot will auto-assign admin if owner is premium
2. Use `/start` then navigate to Admin Panel
3. Create posts (photo/video/GIF/text)
4. View user statistics
5. Configure auto-post settings

## ⚙️ Configuration

Edit `data/config.json`:
```json
{
  "auto_post_enabled": true,
  "interval_hours": 1,
  "delete_after_hours": 1
}
```

## 🆘 Troubleshooting

### Bot won't start
- Check `.env` file for correct values
- Make sure API_ID, API_HASH, BOT_TOKEN are set
- Verify OWNER_ID is correct

### Auto-post not working
- Check `data/config.json` - `auto_post_enabled` should be true

## 🎉 Done!

Your premium bot is now ready to use! 🚀
