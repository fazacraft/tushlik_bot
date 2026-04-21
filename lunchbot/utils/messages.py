"""Centralized message constants (ready for future i18n)."""

WELCOME_GROUP = (
    "👋 Salom! Men <b>LunchBot</b>.\n\n"
    "Ofis xodimlaringizni tushlikda nima yeganini, kim qancha sarflaganini va "
    "navbatda kim to'lashini kuzatib boraman.\n\n"
    "👉 Har bir a'zo /join bosib ro'yxatdan o'tsin.\n"
    "👉 Birinchi /join bosgan — <b>Ma'suliyat egasi</b> bo'ladi."
)

WELCOME_PRIVATE = (
    "👋 Salom! Men <b>LunchBot</b>.\n\n"
    "Meni ofis guruhingizga qo'shing, keyin har kim /join buyrug'i bilan "
    "ro'yxatdan o'tadi.\n\n"
    "/help — buyruqlar ro'yxati."
)

HELP = (
    "🍽 <b>LunchBot — qo'llanma</b>\n\n"
    "Men ofis tushligini kuzatib boraman: kim nima yedi, kim qancha qarzdor, "
    "kim to'laydi.\n\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "🧩 <b>Qanday ishlaydi?</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "<b>1.</b> Botni guruhga qo'shasiz — ishxona (workspace) avtomatik yaratiladi.\n"
    "<b>2.</b> Hamma /join bosadi yoki kimdir /add bilan qo'shadi.\n"
    "    Birinchi qo'shilgan — 👑 <b>Ma'suliyat egasi</b>.\n"
    "<b>3.</b> Ma'suliyat egasi /restaurants orqali restoran va menyu qo'shadi.\n"
    "<b>4.</b> Ovqat vaqti keldi — /newlunch:\n"
    "    • restoranni tanlaydi\n"
    "    • bugun qatnashchilar ✅\n"
    "    • har bir qatnashchi uchun taom(lar)ni belgilaydi\n"
    "    • xizmat haqi (foiz / aniq summa / yo'q)\n"
    "<b>5.</b> Bot hisob chiqaradi — jami, har kimning ulushi.\n"
    "<b>6.</b> <b>Kim to'laydi?</b> — qatnashchilardan kim birinchi tugmani "
    "bossa, u to'laydi. Kartasi yo'q bo'lsa, bot bir marta so'raydi va "
    "profilga saqlaydi.\n"
    "<b>7.</b> Qolganlar to'lovchining Click/Payme raqamiga o'z ulushini o'tkazadi.\n\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "🔹 <b>Hamma uchun</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "/join — o'zingizni ro'yxatga qo'shing\n"
    "/add — boshqani qo'shing (reply yoki @username)\n"
    "/kimtolaydi — to'lov tugmasini qayta ko'rsatish\n"
    "/profile — Click / Payme raqamingiz\n"
    "/members — a'zolar ro'yxati\n"
    "/stats — statistika va reyting (bugun / hafta / oy)\n"
    "/queue — to'lov tarixi\n"
    "/menuchunmasboshbolish — Ma'suliyat egasi likni boshqaga o'tkazish\n"
    "/cancel — joriy oqimni to'xtatish\n\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "👑 <b>Ma'suliyat egasi uchun</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "/newlunch — yangi tushlik sessiyasi\n"
    "/restaurants — restoran va menyu boshqaruvi\n\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "💡 <b>Maslahatlar</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "• Narxni istalgan formatda yozing: <code>12000</code>, <code>12 000</code>, "
    "<code>12,000</code>, <code>12.000 so'm</code> — hammasi ishlaydi.\n"
    "• Xato bosdingizmi? Istalgan vaqtda /cancel — oqim to'xtaydi.\n"
    "• Profilga Click/Payme qo'shsangiz, to'lov paytida qayta so'ralmaydi."
)

JOIN_ONLY_IN_GROUP = "Bu buyruq faqat guruhda ishlaydi."
JOIN_ALREADY = "Siz allaqachon ro'yxatdasiz ✅"
JOIN_WELCOME_LEADER = "🎉 Xush kelibsiz, <b>{name}</b>! Siz bu ishxonaning <b>Ma'suliyat egasi</b>siz."
JOIN_WELCOME_MEMBER = "✅ Xush kelibsiz, <b>{name}</b>!"

NOT_LEADER = "❌ Bu buyruq faqat Ma'suliyat egasi uchun."
NOT_REGISTERED = "❌ Siz hali ro'yxatdan o'tmagansiz. /join bosing."
NO_WORKSPACE = "❌ Avval botni guruhga qo'shing."

ADD_USAGE_HINT = (
    "❗ Kimni qo'shmoqchisiz?\n\n"
    "1) Uning <b>xabariga javob (reply)</b> qilib <code>/add</code> yozing, yoki\n"
    "2) <code>/add @username</code> — agar u oldin bot bilan gaplashgan bo'lsa."
)
ADD_BOT_NOT_ALLOWED = "🤖 Botlarni qo'shib bo'lmaydi."
ADD_ALREADY_MEMBER = "✅ <b>{name}</b> allaqachon ro'yxatda."
ADD_SUCCESS_LEADER = "👑 <b>{name}</b> qo'shildi — Ma'suliyat egasi."
ADD_SUCCESS_MEMBER = "✅ <b>{name}</b> qo'shildi."
ADD_UNKNOWN_USERNAME = (
    "❓ <b>@{username}</b> topilmadi. U avval guruhda biror xabar yozsin, "
    "keyin uning xabariga reply qilib <code>/add</code> yuboring."
)

TRANSFER_USAGE_HINT = (
    "❗ Ma'suliyat egasi likni kimga berasiz?\n\n"
    "1) Uning <b>xabariga javob (reply)</b> qilib "
    "<code>/menuchunmasboshbolish</code> yozing, yoki\n"
    "2) <code>/menuchunmasboshbolish @username</code>"
)
TRANSFER_TARGET_NOT_MEMBER = (
    "❌ <b>{name}</b> bu ishxona a'zosi emas. Avval /add bilan qo'shing."
)
TRANSFER_ALREADY_LEADER = "ℹ️ <b>{name}</b> allaqachon Ma'suliyat egasi."
TRANSFER_SUCCESS = (
    "👑 Ma'suliyat egasi — <b>{to_name}</b>.\n"
    "<b>{from_name}</b> endi oddiy a'zo."
)
TRANSFER_SUCCESS_NO_PREV = "👑 Ma'suliyat egasi — <b>{to_name}</b>."

NO_RESTAURANTS = "🏪 Hali restoranlar qo'shilmagan.\n\nYangi qo'shish uchun tugmani bosing."
RESTAURANT_NAME_ASK = "🏪 <b>Restoran nomi</b>ni yuboring:"
RESTAURANT_ADDRESS_ASK = (
    "📍 Manzilini yuboring (matn yoki Telegram location).\n"
    "O'tkazib yuborish uchun <b>O'tkazish</b> tugmasini bosing."
)
RESTAURANT_ADDED = "✅ <b>{name}</b> qo'shildi! Endi menyu qo'shamiz."

MENU_ITEM_NAME_ASK = "🍽 Taom nomini yuboring:"
MENU_ITEM_PRICE_ASK = "💰 <b>{name}</b> narxi (so'mda):"
MENU_ITEM_ADDED = "✅ <b>{name}</b> — {price:,} so'm qo'shildi."
MENU_EMPTY = "Menyu bo'sh."
INVALID_PRICE = "❌ Narx butun son bo'lishi kerak (masalan: 12000)."

NEW_LUNCH_PICK_RESTAURANT = "🍽 Qaysi restoran?"
NEW_LUNCH_PICK_MEMBERS = "👥 Bugun kimlar bor?\n\nBelgilang va <b>Tayyor</b> bosing."
NEW_LUNCH_NO_MEMBERS = "❌ Kamida bitta qatnashchi tanlang."
NEW_LUNCH_ORDER_FOR = "🍴 <b>{name}</b> nima yedi?\n\n(bir nechta tanlash mumkin)"
NEW_LUNCH_SERVICE_ASK = "💼 <b>Xizmat narxi</b>?"
NEW_LUNCH_SERVICE_PERCENT_ASK = "Foizni kiriting (masalan: 10):"
NEW_LUNCH_SERVICE_FIXED_ASK = "Summani kiriting (so'mda):"
INVALID_NUMBER = "❌ Faqat son kiriting."

PROFILE_MENU = "👤 <b>{name}</b>\n@{username}\n\n💳 Click: {click}\n📱 Payme: {payme}"
PROFILE_CLICK_ASK = "💳 Click raqamingizni yuboring (masalan: +998901234567):"
PROFILE_PAYME_ASK = "📱 Payme usernamingizni yuboring:"
PROFILE_SAVED = "✅ Saqlandi."

PAYMENT_QUEUE_EMPTY = "Hali hech kim to'lagan yo'q."
PAYMENT_WHO_PAYS = (
    "💳 <b>Kim to'laydi?</b>\n\n"
    "Pastdagi tugmani bosgan birinchi qatnashchi — to'lovchi bo'ladi."
)
PAYMENT_NOT_PARTICIPANT = "❌ Siz bu tushlik qatnashchisi emassiz."
PAYMENT_ALREADY_PAID = "Bu sessiya uchun to'lov allaqachon amalga oshdi."
PAYMENT_CONFIRM_SELF = (
    "✅ <b>{name}</b> to'laydi!\n\n"
    "{payment_info}\n\n"
    "👆 Qolganlar shu raqamga o'z ulushini o'tkazsin:\n\n"
    "{shares_list}\n\n"
    "💰 Jami: <b>{grand_total}</b> so'm"
)
PAYMENT_NO_DETAILS = "⚠️ {name} Click/Payme raqamini qo'shmagan. /profile orqali qo'shing."

PAYER_CARD_REQUEST = (
    "⏳ {mention}, siz to'laysiz.\n\n"
    "Iltimos, <b>Click yoki Payme raqamingizni</b> yuboring — qolganlar shu "
    "raqamga o'tkazishadi. Keyingi safar qayta so'ramayman, /profile orqali "
    "o'zgartira olasiz.\n\n"
    "Agar Payme username bo'lsa, <code>@username</code> ko'rinishida yuboring."
)
PAYER_CARD_LOCKED = (
    "⏳ Boshqa qatnashchi to'lov ma'lumotlarini kiritmoqda. "
    "Agar u bekor qilsa, qayta urinib ko'rishingiz mumkin."
)
PAYER_WAITING_FOR_CARD = "⏳ <b>{mention}</b> — to'lovchi, karta raqami kutilmoqda..."
PAYER_CARD_SAVED = "✅ Saqlandi."

SESSION_CANCELLED = "❌ Sessiya bekor qilindi."
SESSION_SUMMARY_HEADER = "━━━━━━━━━━━━━━━━━━━━━━\n🍽 <b>{restaurant}</b> — {date}\n━━━━━━━━━━━━━━━━━━━━━━"

STATS_PICK_PERIOD = "📊 Qaysi davr uchun?"
STATS_EMPTY = "Bu davrda ma'lumot yo'q."
