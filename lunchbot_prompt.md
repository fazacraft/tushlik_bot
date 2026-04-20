# LunchBot — To'liq Loyiha Spetsifikatsiyasi

## Loyiha haqida

Telegram bot bo'lib, ofis xodimlari tushlikda nima yeganini, qancha sarflaganini kuzatib boradi. Bir nechta ishxona (workspace) ishlatishi mumkin — ya'ni SaaS model. Har bir Telegram guruh = bitta workspace.

---

## Tech Stack

- **Bot framework**: Aiogram 3 (async, FSM with Redis)
- **Backend**: FastAPI
- **Database**: PostgreSQL (asyncpg + SQLAlchemy async)
- **Cache / FSM storage**: Redis (Upstash)
- **Deploy**: Railway
- **Payments display**: Click / Payme raqamlarini ko'rsatish (integratsiya yo'q, faqat ko'rsatish)

---

## Database Schema

### `workspaces`
```sql
id               SERIAL PRIMARY KEY
telegram_chat_id BIGINT UNIQUE NOT NULL
name             VARCHAR(255)
created_at       TIMESTAMP DEFAULT NOW()
```

### `users`
```sql
id               SERIAL PRIMARY KEY
telegram_user_id BIGINT UNIQUE NOT NULL
username         VARCHAR(255)
full_name        VARCHAR(255)
click_number     VARCHAR(50)   -- ixtiyoriy, to'lov uchun
payme_username   VARCHAR(50)   -- ixtiyoriy, to'lov uchun
created_at       TIMESTAMP DEFAULT NOW()
```

### `workspace_members`
```sql
id           SERIAL PRIMARY KEY
workspace_id INTEGER REFERENCES workspaces(id)
user_id      INTEGER REFERENCES users(id)
role         VARCHAR(20) DEFAULT 'member'  -- 'leader' yoki 'member'
pay_count    INTEGER DEFAULT 0             -- necha marta to'lagan (navbat uchun)
last_paid    DATE                          -- oxirgi to'lagan sana
joined_at    TIMESTAMP DEFAULT NOW()
UNIQUE(workspace_id, user_id)
```

### `restaurants`
```sql
id           SERIAL PRIMARY KEY
workspace_id INTEGER REFERENCES workspaces(id)
name         VARCHAR(255) NOT NULL
address      VARCHAR(500)
latitude     DECIMAL(9,6)   -- Telegram location dan
longitude    DECIMAL(9,6)   -- Telegram location dan
created_at   TIMESTAMP DEFAULT NOW()
```

### `menu_items`
```sql
id            SERIAL PRIMARY KEY
restaurant_id INTEGER REFERENCES restaurants(id)
name          VARCHAR(255) NOT NULL
price         INTEGER NOT NULL  -- so'mda
is_available  BOOLEAN DEFAULT TRUE
created_at    TIMESTAMP DEFAULT NOW()
```

### `sessions`
```sql
id               SERIAL PRIMARY KEY
workspace_id     INTEGER REFERENCES workspaces(id)
restaurant_id    INTEGER REFERENCES restaurants(id)
leader_id        INTEGER REFERENCES users(id)
date             DATE DEFAULT CURRENT_DATE
service_charge   INTEGER DEFAULT 0   -- so'mda yoki foizda
service_type     VARCHAR(10) DEFAULT 'fixed'  -- 'fixed' yoki 'percent'
status           VARCHAR(20) DEFAULT 'open'   -- 'open', 'closed', 'paid'
created_at       TIMESTAMP DEFAULT NOW()
```

### `orders`
```sql
id           SERIAL PRIMARY KEY
session_id   INTEGER REFERENCES sessions(id)
user_id      INTEGER REFERENCES users(id)
total_price  INTEGER DEFAULT 0   -- xizmatsiz, faqat taomlar
created_at   TIMESTAMP DEFAULT NOW()
UNIQUE(session_id, user_id)
```

### `order_items`
```sql
id           SERIAL PRIMARY KEY
order_id     INTEGER REFERENCES orders(id)
menu_item_id INTEGER REFERENCES menu_items(id)
name         VARCHAR(255)  -- snapshot (narx o'zgarsa tarix saqlansin)
price        INTEGER       -- snapshot
quantity     INTEGER DEFAULT 1
```

### `payments`
```sql
id         SERIAL PRIMARY KEY
session_id INTEGER REFERENCES sessions(id)
payer_id   INTEGER REFERENCES users(id)
amount     INTEGER
paid_at    TIMESTAMP DEFAULT NOW()
```

---

## Bot Oqimlari (Flows)

### 1. Onboarding

```
Bot guruhga qo'shiladi
    ↓
Workspace avtomatik yaratiladi (telegram_chat_id bilan)
    ↓
Bot xabar yuboradi:
"Salom! Men LunchBot. /join yozib ro'yxatdan o'ting."
    ↓
Har bir a'zo /join bosadi
    ↓
User yaratiladi + workspace_member qo'shiladi
    ↓
Birinchi /join bosgan = leader bo'ladi
```

### 2. Sessiya oqimi (asosiy)

```
Leader /newlunch yozadi
    ↓
Bot so'raydi: "Qaysi restoran?"
[Restoran 1] [Restoran 2] [+ Yangi restoran]
    ↓
Restoran tanlanadi
    ↓
Bot so'raydi: "Bugun kimlar bor?"
(workspace_members ro'yxati checkbox ko'rinishida)
[✅ Sardor] [✅ Malika] [☐ Jasur] [☐ Nodira]
[Tayyor ✓]
    ↓
Leader har bir qatnashchi uchun taom tanlaydi:
"Sardor nima yedi?"
[Lag'mon 12,000] [Shashlik 22,000] [Osh 15,000] [Somsa 3,000]
(bir nechta tanlash mumkin, "Tayyor" tugmasi bilan yakunlash)
    ↓
Har bir qatnashchi uchun takrorlanadi
    ↓
Bot so'raydi: "Xizmat narxi?"
[Foizda] [Aniq summa] [Yo'q]
    ↓
Foiz yoki summa kiritiladi
    ↓
Bot hisob-kitob chiqaradi:
━━━━━━━━━━━━━━━━━━━━━━
🍽 Evos — 20 Aprel 2026
━━━━━━━━━━━━━━━━━━━━━━
👤 Sardor   — Lag'mon           12,000
👤 Malika   — Shashlik          22,000
👤 Jasur    — Osh, Somsa        18,000
👤 Nodira   — Lag'mon           12,000
━━━━━━━━━━━━━━━━━━━━━━
Taomlar:                        64,000
Xizmat (10%):                    6,400
━━━━━━━━━━━━━━━━━━━━━━
Jami:                           70,400

Har kim ulushi:
Sardor  → 13,600 so'm
Malika  → 23,600 so'm
Jasur   → 19,600 so'm
Nodira  → 13,600 so'm
    ↓
"Navbat bo'yicha to'lovchi: Sardor (2 marta to'lagan)"
[✅ Ha, men to'layman] [❌ Yo'q, boshqasi to'lasin]
    ↓
"Ha" bossa:
✅ Sardor to'laydi!
💳 Click: +998 90 123 45 67
Qolganlar shu raqamga o'z ulushini o'tkazsin.
    ↓
"Yo'q" bossa:
Navbatdagi odamga o'tadi (pay_count bo'yicha)
    ↓
To'lov tasdiqlangach session status = 'paid'
pay_count++ payer uchun
```

### 3. Restoran va menyu boshqaruvi

```
/restaurants — restoran ro'yxati
    ↓
[+ Yangi restoran] tugmasi
    ↓
Nom kiritiladi
    ↓
Manzil (ixtiyoriy) — matn yoki Telegram location
    ↓
Menyu qo'shish:
"Taom nomi?" → kiritiladi
"Narxi?" → kiritiladi
[+ Yana taom] [Tayyor]
    ↓
Tahrirlash:
Taom tanlanadi → [Narxni o'zgartir] [O'chir] [Mavjud emas]
```

### 4. Profil sozlamalari

```
/profile
    ↓
Ismi, username ko'rinadi
[💳 Click raqam qo'sh]
[📱 Payme username qo'sh]
    ↓
Raqam kiritiladi → saqlanadi
```

### 5. Statistika va reyting

```
/stats
    ↓
[📅 Bugun] [📆 Hafta] [🗓 Oy]
    ↓
Tanlangan davr uchun:

🏆 Reyting — Bu hafta
━━━━━━━━━━━━━━━━━━━━
🍖 Ochofat:    Sardor (19 taom)
💸 Harajatchi: Malika (112,000 so'm)
🥦 Tejamkor:   Jasur  (18,500 so'm)
🐦 Ishtahasiz: Kamola (6 taom)
━━━━━━━━━━━━━━━━━━━━
📋 Batafsil:
🥇 Malika  — 112,000 so'm (15 taom)
🥈 Sardor  —  98,000 so'm (19 taom)
🥉 Bobur   —  75,000 so'm (12 taom)
4. Nodira  —  67,500 so'm (10 taom)
5. Kamola  —  43,000 so'm  (6 taom)
6. Jasur   —  18,500 so'm  (8 taom)
━━━━━━━━━━━━━━━━━━━━
💰 Jami: 414,500 so'm
```

---

## Buyruqlar ro'yxati

| Buyruq | Kim ishlatadi | Vazifasi |
|--------|--------------|---------|
| `/start` | Hammasi | Boshlash, guruhga qo'shilish taklifi |
| `/join` | Hammasi | Workspace ga ro'yxatdan o'tish |
| `/newlunch` | Leader | Yangi sessiya boshlash |
| `/restaurants` | Leader | Restoran va menyu boshqaruvi |
| `/profile` | Hammasi | Click/Payme raqam saqlash |
| `/stats` | Hammasi | Statistika va reyting |
| `/queue` | Hammasi | To'lov navbatini ko'rish |
| `/members` | Leader | A'zolar ro'yxati |
| `/help` | Hammasa | Buyruqlar ro'yxati |

---

## Texnik talablar

### Loyiha strukturasi
```
lunchbot/
├── bot.py                  # Entry point
├── config.py               # Settings (pydantic-settings)
├── database/
│   ├── models.py           # SQLAlchemy models
│   ├── crud.py             # DB operatsiyalar
│   └── connection.py       # Async engine
├── handlers/
│   ├── onboarding.py       # /start, /join
│   ├── lunch.py            # /newlunch — asosiy oqim
│   ├── restaurant.py       # /restaurants
│   ├── profile.py          # /profile
│   ├── stats.py            # /stats, /queue
│   └── admin.py            # /members
├── services/
│   ├── calculator.py       # Xizmat narxi hisoblash, ulush bo'lish
│   ├── leaderboard.py      # Reyting hisoblash
│   └── payment_queue.py    # Navbat logikasi
├── keyboards/
│   ├── inline.py           # Inline tugmalar
│   └── reply.py            # Reply tugmalar
├── middlewares/
│   ├── auth.py             # User va workspace mavjudligini tekshirish
│   └── throttle.py         # Rate limiting
├── utils/
│   └── formatters.py       # Xabar formatlash
├── requirements.txt
├── .env.example
├── Dockerfile
├── docker-compose.yml
└── alembic/                # Migrations
```

### Muhim texnik nuanslar

1. **FSM storage** — Redis ishlatilsin (MemoryStorage production uchun emas)

2. **Middleware** — Har bir xabar kelganda:
   - User bazada bormi? Yo'q bo'lsa yaratilsin
   - Workspace bormi? Yo'q bo'lsa yaratilsin
   - Bu user shu workspaceda a'zomi?

3. **Callback query** — Inline tugmalar uchun aniq naming:
   ```
   restaurant:select:{id}
   member:toggle:{user_id}
   order:item:{menu_item_id}
   payment:confirm:{session_id}
   payment:decline:{session_id}
   ```

4. **Snapshot pattern** — `order_items` da `name` va `price` saqlansin. Menyu narxi o'zgarganda eski buyurtmalar buzilmasin.

5. **Xizmat narxi hisoblash**:
   ```python
   # Foizda
   service_amount = total_food * (service_charge / 100)
   
   # Aniq summa — teng bo'linadi
   service_per_person = service_charge / participants_count
   
   # Har kishining ulushi
   person_share = person_food_total + service_per_person
   ```

6. **Navbat logikasi** — `pay_count` eng kam bo'lgan, lekin bugungi sessiyada qatnashgan odam birinchi bo'ladi. Teng bo'lsa `last_paid` eng eski bo'lgan.

7. **Alembic** — migration lar alembic bilan boshqarilsin

8. **Environment variables**:
   ```
   BOT_TOKEN=
   DATABASE_URL=postgresql+asyncpg://...
   REDIS_URL=redis://...
   ```

---

## Kodlash uslubi

- Async/await hamma joyda
- Type hints majburiy
- Pydantic schemas for validation
- Repository pattern for DB operations
- Har bir handler o'z faylida
- Xabarlar alohida constants faylida (keyinchalik i18n uchun tayyor)
- Error handling — foydalanuvchiga tushunarli xabar

---

## Birinchi yaratilishi kerak bo'lgan narsa

1. Database models va migrations
2. Bot entry point va middleware
3. Onboarding flow (/start, /join)
4. Restaurant va menyu CRUD
5. Asosiy sessiya oqimi (/newlunch)
6. Statistika (/stats)

Har bir qadamni to'liq yozib, test qilib, keyin keyingisiga o'ting.
