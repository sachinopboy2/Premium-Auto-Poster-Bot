# 📝 How to Setup Posts for Your Bot

## Method 1: Using @RawBot (Recommended)

1. Open Telegram and search for **@RawBot**
2. Send your photo/video/GIF to @RawBot
3. Copy the **file_id** from the response
4. Update `data/posts.json` with the file_id

Example posts.json format:
```json
[
  {
    "post_id": 0,
    "chat_id": "@your_channel_username",
    "media_type": "photo",
    "media_file_id": "AgACAgUAAx0ETtLwXQ...",
    "caption": "✨ Welcome to our channel!",
    "created_at": "2024-01-01 00:00:00"
  }
]
```

## Method 2: Using Your Bot

1. Start your bot
2. Use admin panel to post a message
3. The bot will save the file_id automatically

## 📂 File Locations

- Posts data: `data/posts.json`
- Logs: `data/logs/bot.log`

## 🎯 Post Types

- **photo**: Regular photos
- **video**: Video files
- **gif**: Animated GIFs
- **text**: Text-only posts

## ⚙️ Auto-Post Settings

Edit `data/config.json`:
```json
{
  "auto_post_enabled": true,
  "interval_hours": 1,
  "delete_after_hours": 1
}
```
