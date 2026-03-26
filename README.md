# 📡 Telegram Signals Bot — Auto Expiry

31 days kalinju members-ah automatic-ah group-la irunthu remove pannura bot.

---

## ✅ Step 1 — Bot Create Pannunga (@BotFather)

1. Telegram la `@BotFather` open pannunga
2. `/newbot` type pannunga
3. Bot-ku oru name kudungal → Token copy pannunga
   Example: `7123456789:AAFxxxxxxxxxxxxxxxxxxxxxxx`

---

## ✅ Step 2 — Bot-ai Group-la Admin Pannunga

1. Ungal **private group**-la bot-ai add pannunga
2. Bot-ai **Admin** pannunga
3. Admin permissions-la **"Remove members"** ✅ enable pannunga

---

## ✅ Step 3 — Ungal Details Collect Pannunga

| Variable    | Enna?                                         | Epdi kedaikum?                        |
|-------------|-----------------------------------------------|---------------------------------------|
| `BOT_TOKEN` | BotFather-la irunthu kedaitha token           | Step 1 la copy panninga               |
| `CHANNEL_ID` | Ungal group-in ID (negative number)          | `@userinfobot` group-la add pannunga  |
| `ADMIN_ID`  | Ungal personal Telegram user ID               | `@userinfobot`-ai DM pannunga         |

### CHANNEL_ID epdi kedaikum?
1. `@userinfobot` group-la add pannunga
2. Yaaravathu message pampinaal group ID tharuvaan
3. Format: `-1001234567890` (minus sign irukum)

---

## ✅ Step 4 — Railway Deploy

1. **railway.app** — sign up (GitHub account use pannunga)
2. **New Project → Deploy from GitHub repo**
   - Idha GitHub-la upload pannunga first
3. **Variables** tab-la idha add pannunga:

```
BOT_TOKEN    = 7123456789:AAFxxxxxxxxxxx
CHANNEL_ID   = -1001234567890
ADMIN_ID     = 987654321
```

4. Deploy aagum → Bot live! 🎉

---

## 📱 Admin Commands

| Command         | Enna panum?                        |
|-----------------|------------------------------------|
| `/list`         | Active members list + days left    |
| `/stats`        | Total members, expiry summary      |
| `/remove 12345` | Manual-ah member-ai kick pannunga  |

---

## ⚙️ How it Works

```
Member joins group
       ↓
Bot records: Name, Join Date, User ID
       ↓
Every 1 hour check panum
       ↓
30th day → Member-ku warning DM
       ↓
31st day → Auto kick + Admin-ku notification
       ↓
Member unban aaguvaan (renew pannina rejoin possible)
```

---

## ❓ FAQ

**Q: Member rejoin pannalama after kick?**
A: Aamam, unban aaguvaan. New payment pannina nee again invite link kudukkalaam.

**Q: Railway free plan-la work aagumaa?**
A: Aamam, Railway-la $5 free credits monthly irukku — small bots-ku enough.

**Q: Members data enga save aagum?**
A: `members.json` file-la Railway server-la save aagum.
