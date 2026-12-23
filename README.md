# 📸 Instagram Downloader Bot

Telegram bot jo Instagram ke videos, reels aur stories download karke turant bhejta hai.

---

## ✨ Features

- 📸 Instagram Video / Reel / Story download
- ⚡ Fast & Free — koi login nahi chahiye
- 💾 SQLite database — sare users save hote hain
- 📢 Broadcast — sare users ko ek saath message bhejo
- 👑 Admin panel — block/unblock users
- 🔥 Premium animated emojis

---

## 📋 Requirements

- Python 3.8+
- VPS (Ubuntu/Debian recommended)
- Telegram Bot Token
- Telegram API ID & Hash

---

## 🚀 VPS Pe Setup (Step by Step)

### Step 1 — Python install karo
```bash
apt update && apt install python3 python3-pip git -y
```

### Step 2 — Repo clone karo
```bash
git clone https://github.com/sachinopboy2/Premium-Auto-Poster-Bot.git
cd Premium-Auto-Poster-Bot
```

### Step 3 — Dependencies install karo
```bash
pip3 install aiogram python-dotenv yt-dlp
```

### Step 4 — .env file configure karo
```bash
nano .env
```
Ye values daalo:
```
BOT_TOKEN=your_bot_token_here
OWNER_ID=your_telegram_user_id_here
```
Save karo: `Ctrl+O` → `Enter` → `Ctrl+X`

### Step 5 — Bot start karo
```bash
python3 premium_insta_bot.py
```

---

## 🔑 Credentials Kaise Milenge

### Bot Token
1. Telegram me `@BotFather` open karo
2. `/newbot` type karo
3. Bot ka naam aur username dalo
4. Token copy karo

### Owner ID
1. Telegram me `@userinfobot` open karo
2. `/start` bhejo
3. Apna ID copy karo

---

## 💾 Database

Bot **SQLite** use karta hai — koi extra setup nahi chahiye.

Data automatically `data/users.db` file me save hota hai jisme:
- User ID
- Username
- First name / Last name
- Join date
- Last seen
- Block status
- Admin status

---

## 📢 Broadcast Kaise Karein

```
/broadcast Yahan apna message likho
```

Ye message **sare users** ko automatically bhej dega.

---

## 🛠️ Commands

| Command | Kaun Use Kar Sakta Hai | Kaam |
|---------|------------------------|------|
| `/start` | Sabhi | Bot start karo |
| `/help` | Sabhi | Help guide dekho |
| `/stats` | Owner/Admin | Total users dekho |
| `/broadcast message` | Owner/Admin | Sab users ko message bhejo |
| `/block USER_ID` | Owner | User ko block karo |
| `/unblock USER_ID` | Owner | User ko unblock karo |

---

## 🔄 24/7 Run Karne Ke Liye (Systemd)

```bash
nano /etc/systemd/system/instabot.service
```

Ye content paste karo:
```ini
[Unit]
Description=Instagram Downloader Bot
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/root/Premium-Auto-Poster-Bot
ExecStart=/usr/bin/python3 /root/Premium-Auto-Poster-Bot/premium_insta_bot.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Enable aur start karo:
```bash
systemctl daemon-reload
systemctl enable instabot
systemctl start instabot
systemctl status instabot
```

---

## 📊 Logs Dekhne Ke Liye

```bash
journalctl -u instabot -f
```

---

## 🍪 Optional — Instagram Cookies (Rate Limit Fix)

Agar bot download fail kare:
1. Chrome me `Get cookies.txt LOCALLY` extension install karo
2. Instagram.com pe login karo
3. Extension se cookies export karo as `cookies.txt`
4. File ko bot folder me rakho

---

## 📁 Project Structure

```
Premium-Auto-Poster-Bot/
├── premium_insta_bot.py     # Main bot file
├── requirements_premium.txt # Dependencies
├── .env                     # Config (apni values daalo)
├── README.md                # Ye file
├── data/
│   └── users.db             # SQLite database (auto create)
└── downloads/               # Temp folder (auto create + auto delete)
```

---

## ⚠️ Important Notes

- Sirf **public** Instagram accounts kaam karte hain
- Private accounts supported nahi hain
- Badi videos download hone me thoda waqt lagta hai
- Downloaded files automatically delete ho jaate hain

---

## 🆘 Troubleshooting

| Problem | Solution |
|---------|----------|
| Bot start nahi ho raha | `.env` file check karo |
| Download fail ho raha | Cookies.txt add karo |
| Bot crash ho raha | `journalctl -u instabot -f` se logs dekho |
| Private account error | Sirf public links support hain |
