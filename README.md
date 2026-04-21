from pypandoc import convert_text

content = """# 🍽 LunchBot

**LunchBot** — bu ofis tushligini avtomatlashtiruvchi Telegram bot.  
Kim nima yedi, kim qancha qarzdor va kim to‘laydi — hammasi avtomatik hisoblanadi.

---

## 🚀 Asosiy imkoniyatlar

- 👥 Ishtirokchilarni boshqarish
- 🍔 Restoran va menyu qo‘shish
- 🧾 Avtomatik hisob-kitob
- 💳 Click / Payme orqali to‘lov koordinatsiyasi
- 📊 Statistika va reyting
- 🔁 To‘lov navbati (queue)

---

## ⚙️ Qanday ishlaydi?

1. **Botni guruhga qo‘shing**  
   → Workspace avtomatik yaratiladi

2. **Ishtirokchilar qo‘shiladi**
   - `/join` — o‘zingiz qo‘shilasiz  
   - `/add` — boshqani qo‘shasiz  
   - Birinchi qo‘shilgan user → 👑 *Ma’suliyat egasi*

3. **Restoran va menyu sozlanadi**
   - `/restaurants` orqali

4. **Tushlik boshlanadi**
   - `/newlunch`
   - Restoran tanlanadi
   - Qatnashchilar belgilanadi
   - Har bir user uchun taomlar tanlanadi
   - Xizmat haqi qo‘shiladi (foiz / summa / yo‘q)

5. **Bot hisob-kitob qiladi**
   - Jami summa
   - Har bir user ulushi

6. **Kim to‘laydi?**
   - Tugmani birinchi bosgan user → 💳 to‘lovchi
   - Agar karta yo‘q bo‘lsa → bir marta so‘raladi va saqlanadi

7. **Qolganlar to‘laydi**
   - Click / Payme orqali to‘lovchiga o‘tkazadi

---

## 👥 Foydalanuvchi komandalar

| Command | Tavsif |
|--------|--------|
| `/join` | O‘zingizni qo‘shish |
| `/add` | Boshqa user qo‘shish |
| `/kimtolaydi` | To‘lov tugmasini qayta chiqarish |
| `/profile` | Click / Payme raqamingiz |
| `/members` | A’zolar ro‘yxati |
| `/stats` | Statistika (kun / hafta / oy) |
| `/queue` | To‘lov tarixi |
| `/menuchunmasboshbolish` | Ownership berish |
| `/cancel` | Joriy flow’ni bekor qilish |

---

## 👑 Ma’suliyat egasi uchun

| Command | Tavsif |
|--------|--------|
| `/newlunch` | Yangi tushlik sessiyasi |
| `/restaurants` | Restoran va menyu boshqaruvi |

---

## 💡 Maslahatlar

- 💰 Narxni istalgan formatda yozishingiz mumkin:  
  `12000`, `12 000`, `12,000`, `12.000 so‘m`
- ❌ Xato qildingizmi? → `/cancel`
- 💳 Profilga Click/Payme qo‘shsangiz — qayta so‘ralmaydi

---

## 🧠 Idea

LunchBot — bu oddiy “kim to‘laydi?” muammosini  
**fair, avtomatik va stresssiz** hal qilish uchun yaratilgan.
"""

convert_text(content, 'md', format='md', outputfile='/mnt/data/README.md', extra_args=['--standalone'])

"/mnt/data/README.md"
