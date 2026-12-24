"""Minimal translation helper supporting Uzbek, Russian and English.

Only the strings used by the bot are kept here. The dashboard is localized with
its own small dictionaries in the templates.
"""

from __future__ import annotations

SUPPORTED_LANGUAGES: tuple[str, ...] = ("uz", "ru", "en")
DEFAULT_LANGUAGE = "uz"

TRANSLATIONS: dict[str, dict[str, str]] = {
    "uz": {
        "welcome": "🔥 <b>Reaksiyachi Bot</b>ga xush kelibsiz!",
        "welcome_body": (
            "Bu bot ruxsat berilgan kanallar va guruhlardagi postlarga rasmiy "
            "Telegram Bot API orqali reaksiya bildiradi."
        ),
        "register_bot_title": "🤖 Qaysi botni kanalga qo‘shmoqchisiz?\nYoki @username yuboring.",
        "my_channels_title": "📢 Mening kanallarim ({count} ta):",
        "no_my_channels": "Sizda kanal yo‘q. Avval /register orqali qo‘shing.",
        "bot_channel_added": "✅ @{bot} <b>{chat}</b> kanaliga qo‘shildi.",
        "bot_not_available": "❌ Bu bot topilmadi yoki sozlanmagan.",
        "menu_hint": "Quyidagi menyudan kerakli bo‘limni tanlang.",
        "help": (
            "<b>Yordam</b>\n\n"
            "/start — bosh menyu\n"
            "/help — yordam\n"
            "/settings — sozlamalar\n"
            "/register — kanal yoki guruhni ulash\n"
            "/react EMOJI — javobdagi xabarga reaksiya\n"
            "/chats, /chat — chatlarni boshqarish (admin)\n"
            "/logs, /users, /user — tarix va foydalanuvchilar (admin)\n"
            "/config, /configdel — sozlamalar (admin)\n"
            "/stats, /history — statistika va tarix\n\n"
            "Bot faqat o‘z nomidan, ruxsat berilgan chatlarda ishlaydi."
        ),
        "settings": "<b>Sozlamalar</b>\nTilni tanlang:",
        "language_changed": "Til o‘zgartirildi: O‘zbekcha 🇺🇿",
        "admin_only": "⛔ Bu buyruq faqat administratorlar uchun.",
        "btn_dashboard": "📊 Dashboard",
        "btn_channels": "📢 Kanallarim",
        "btn_groups": "👥 Guruhlarim",
        "btn_reactions": "😀 Reaksiya sozlamalari",
        "btn_stats": "📈 Statistika",
        "btn_history": "📜 Reaksiya tarixi",
        "btn_settings": "⚙️ Sozlamalar",
        "btn_help": "❓ Yordam",
        "btn_back": "⬅️ Orqaga",
        "btn_web": "🌐 Veb-panel",
        "btn_admin": "🛠 Admin panel",
        "btn_users": "👥 Foydalanuvchilar",
        "btn_admin_commands": "📋 Buyruqlar",
        "btn_approval": "🔄 Reaksiyalar",
        "btn_add_to_channel": "? Kanalga qo?shish",
        "add_channel_hint": "Botni kanalga qo?shish uchun tugmani bosing. Telegram kanalni tanlash oynasini ochadi.",
        "add_channel_bots_hint": "Kanalga quyidagi 10 ta botni qo?shing (1-bot ? asosiy bot, kanal avtomatik ulanadi):",
        "channel_added": "? <b>{chat}</b> ulandi. Bot kanal admini sifatida tekshirildi.",
        "channel_add_failed": "? Kanalni ulab bo?lmadi: {reason}",
        "admin_menu_title": "🛠 <b>Admin sozlamalari</b>\n\nQuyidagi buyruqlar faqat adminlar uchun:",
        "admin_menu_body": "/chats — barcha chatlar\n/chat ID mode|monitor|active|reactions VALUE\n/logs [status] — oxirgi reaksiyalar\n/users, /user ID admin|active on|off\n/config KEY VALUE, /configdel KEY\n/approve|reject|retry LOG_ID",
        "dashboard_title": "📊 <b>Dashboard</b>",
        "no_chats": "Hozircha chatlar ulanmagan. /register orqali qo‘shing.",
        "chats_title": "BDagi chatlar:",
        "register_usage": (
            "Chatni ulash uchun kanal/guruh ID raqamini yoki @username yuboring.\n"
            "Misol: <code>-1001234567890</code> yoki <code>@mychannel</code>\n\n"
            "Bot avval o‘sha chatga admin qilib qo‘shilishi kerak."
        ),
        "register_add_bots": "Quyidagi @username’larni bosing (nusxalanadi) va har birini kanal/guruhingizga admin qilib qo‘shing:",
        "register_ok": "✅ Chat muvaffaqiyatli ulandi va ruxsatlar tekshirildi.",
        "reactions_all_bots": "{count} ta bot biriktirildi — har bir postga {count} tagacha reaksiya qo‘yiladi (har bot bitta).",
        "register_failed": "❌ Chatni ulashning imkoni bo‘lmadi: {reason}",
        "not_admin_chat": "Bot bu chatda administrator emas yoki reaksiya huquqi yo‘q.",
        "stats_title": "📈 <b>Statistika</b>",
        "history_title": "📜 <b>So‘nggi reaksiyalar</b>",
        "history_empty": "Tarix bo‘sh.",
        "unknown_command": "Buyruq tanilmadi. /help dan foydalaning.",
        "rate_limited": "⏳ Juda ko‘p so‘rov. Birozdan keyin urinib ko‘ring.",
        "cancelled": "Bekor qilindi.",
        "web_not_ready": "Veb-panel manzili sozlanmagan.",
        "stat_users": "👥 Foydalanuvchilar",
        "stat_channels": "📢 Kanallar",
        "stat_groups": "👥 Guruhlar",
        "stat_reactions": "😀 Reaksiyalar",
        "stat_success": "✅ Muvaffaqiyat",
        "stat_failed": "❌ Xato",
        "stat_pending": "⏳ Kutilmoqda",
        "stat_success_rate": "📈 Muvaffaqiyat darajasi",
        "status_success": "muvaffaqiyatli",
        "status_failed": "xato",
        "status_pending": "kutilmoqda",
        "status_skipped": "o‘tkazib yuborilgan",
        "invalid_identifier": "noto‘g‘ri identifikator",
        "approval_not_found": "⏳ Topilmadi yoki allaqachon ko‘rib chiqilgan.",
        "approval_success": "✅ Reaksiya yuborildi",
        "reactions_sent": "✅ {successes}/{total} reaksiya qo‘yildi",
        "approval_rejected": "🚫 Rad etildi",
        "reaction_failed": "❌ {error}",
        "unknown_error": "Xato",
        "react_usage": "Javob sifatida xabarga /react 🔥 yuboring.",
        "invalid_reaction": "❌ Bu emoji reaksiya sifatida qo‘llab-quvvatlanmaydi.",
        "chat_not_registered": "❌ Bu chat ulanmagan. Avval /register dan foydalaning.",
        "already_reacted": "⏳ Bu xabarga allaqachon reaksiya yuborilgan.",
        "new_post": "🆕 <b>Yangi post aniqlandi</b>",
        "suggested_reaction": "😀 Taklif etilgan reaksiya: {emoji}",
        "approve_question": "Tasdiqlaysizmi?",
        "btn_approve": "✅ Tasdiqlash",
        "btn_reject": "🚫 Rad etish",
        "btn_retry": "🔄 Qayta urinish",
        "manage_chat_usage": "Foydalanish: /chat ID mode|monitor|active|reactions VALUE",
        "manage_user_usage": "Foydalanish: /user ID admin|active on|off",
        "manage_config_usage": "Foydalanish: /config KEY VALUE yoki /configdel KEY",
        "manage_reaction_usage": "Foydalanish: /approve|reject|retry LOG_ID",
        "not_found": "⛔ Topilmadi.",
        "invalid_argument": "❌ Noto‘g‘ri qiymat.",
        "chat_updated": "✅ Saqlandi.",
        "config_saved": "✅ Sozlama saqlandi.",
        "config_deleted": "✅ Sozlama o‘chirildi.",
        "users_empty": "Foydalanuvchilar yo‘q.",
        "logs_empty": "Reaksiyalar tarixi bo‘sh.",
    },
    "ru": {
        "welcome": "🔥 Добро пожаловать в <b>Reaksiyachi Bot</b>!",
        "welcome_body": (
            "Этот бот ставит реакции на посты в разрешённых каналах и группах "
            "через официальный Telegram Bot API."
        ),
        "register_bot_title": "🤖 Какого бота добавить в канал?\nИли отправьте @username.",
        "my_channels_title": "📢 Мои каналы ({count}):",
        "no_my_channels": "У вас нет каналов. Сначала добавьте их через /register.",
        "bot_channel_added": "✅ @{bot} добавлен в канал <b>{chat}</b>.",
        "bot_not_available": "❌ Этот бот не найден или не настроен.",
        "menu_hint": "Выберите нужный раздел в меню ниже.",
        "help": (
            "<b>Помощь</b>\n\n"
            "/start — главное меню\n"
            "/help — помощь\n"
            "/settings — настройки\n"
            "/register — подключить канал или группу\n"
            "/react EMOJI — реакция на сообщение-ответ\n"
            "/chats, /chat — управление чатами (админ)\n"
            "/logs, /users, /user — история и пользователи (админ)\n"
            "/config, /configdel — настройки (админ)\n"
            "/stats, /history — статистика и история\n\n"
            "Бот работает только от своего имени и только в разрешённых чатах."
        ),
        "settings": "<b>Настройки</b>\nВыберите язык:",
        "language_changed": "Язык изменён: Русский 🇷🇺",
        "admin_only": "⛔ Эта команда доступна только администраторам.",
        "btn_dashboard": "📊 Dashboard",
        "btn_channels": "📢 Мои каналы",
        "btn_groups": "👥 Мои группы",
        "btn_reactions": "😀 Настройки реакций",
        "btn_stats": "📈 Статистика",
        "btn_history": "📜 История реакций",
        "btn_settings": "⚙️ Настройки",
        "btn_help": "❓ Помощь",
        "btn_back": "⬅️ Назад",
        "btn_web": "🌐 Веб-панель",
        "btn_admin": "🛠 Админ-панель",
        "btn_users": "👥 Пользователи",
        "btn_admin_commands": "📋 Команды",
        "btn_approval": "🔄 Реакции",
        "btn_add_to_channel": "? ???????? ? ?????",
        "add_channel_hint": "??????? ??????, ????? ???????? ???? ? ?????. Telegram ??????? ????? ??????.",
        "add_channel_bots_hint": "???????? ? ????? ???? 10 ????? (1-bot ? ????????, ????? ??????????? ?????????????):",
        "channel_added": "? <b>{chat}</b> ?????????. ????? ?????????????? ?????????.",
        "channel_add_failed": "? ?? ??????? ?????????? ?????: {reason}",
        "admin_menu_title": "🛠 <b>Настройки администратора</b>\n\nКоманды только для администраторов:",
        "admin_menu_body": "/chats — все чаты\n/chat ID mode|monitor|active|reactions VALUE\n/logs [status] — последние реакции\n/users, /user ID admin|active on|off\n/config KEY VALUE, /configdel KEY\n/approve|reject|retry LOG_ID",
        "dashboard_title": "📊 <b>Dashboard</b>",
        "no_chats": "Чаты пока не подключены. Добавьте через /register.",
        "chats_title": "Чаты в базе:",
        "register_usage": (
            "Отправьте ID канала/группы или @username.\n"
            "Пример: <code>-1001234567890</code> или <code>@mychannel</code>\n\n"
            "Бот должен быть добавлен администратором в этот чат."
        ),
        "register_add_bots": "Нажмите на @username ниже (скопируется) и добавьте каждого бота администратором в канал/группу:",
        "register_ok": "✅ Чат успешно подключён, права проверены.",
        "reactions_all_bots": "Привязано ботов: {count} — до {count} реакций на пост (по одной от каждого бота).",
        "register_failed": "❌ Не удалось подключить чат: {reason}",
        "not_admin_chat": "Бот не администратор или нет права ставить реакции.",
        "stats_title": "📈 <b>Статистика</b>",
        "history_title": "📜 <b>Последние реакции</b>",
        "history_empty": "История пуста.",
        "unknown_command": "Команда не распознана. Используйте /help.",
        "rate_limited": "⏳ Слишком много запросов. Попробуйте позже.",
        "cancelled": "Отменено.",
        "web_not_ready": "Адрес веб-панели не настроен.",
        "stat_users": "👥 Пользователи",
        "stat_channels": "📢 Каналы",
        "stat_groups": "👥 Группы",
        "stat_reactions": "😀 Реакции",
        "stat_success": "✅ Успешно",
        "stat_failed": "❌ Ошибки",
        "stat_pending": "⏳ Ожидают",
        "stat_success_rate": "📈 Процент успеха",
        "status_success": "успешно",
        "status_failed": "ошибка",
        "status_pending": "ожидает",
        "status_skipped": "пропущено",
        "invalid_identifier": "неверный идентификатор",
        "approval_not_found": "⏳ Не найдено или уже обработано.",
        "approval_success": "✅ Реакция отправлена",
        "reactions_sent": "✅ Реакций поставлено: {successes}/{total}",
        "approval_rejected": "🚫 Отклонено",
        "reaction_failed": "❌ {error}",
        "unknown_error": "Ошибка",
        "react_usage": "Ответьте на сообщение командой /react 🔥.",
        "invalid_reaction": "❌ Этот эмодзи не поддерживается как реакция.",
        "chat_not_registered": "❌ Чат не подключён. Сначала используйте /register.",
        "already_reacted": "⏳ На это сообщение уже отправлена реакция.",
        "new_post": "🆕 <b>Обнаружен новый пост</b>",
        "suggested_reaction": "😀 Предложенная реакция: {emoji}",
        "approve_question": "Подтвердить?",
        "btn_approve": "✅ Подтвердить",
        "btn_reject": "🚫 Отклонить",
        "btn_retry": "🔄 Повторить",
        "manage_chat_usage": "Использование: /chat ID mode|monitor|active|reactions VALUE",
        "manage_user_usage": "Использование: /user ID admin|active on|off",
        "manage_config_usage": "Использование: /config KEY VALUE или /configdel KEY",
        "manage_reaction_usage": "Использование: /approve|reject|retry LOG_ID",
        "not_found": "⛔ Не найдено.",
        "invalid_argument": "❌ Неверное значение.",
        "chat_updated": "✅ Сохранено.",
        "config_saved": "✅ Настройка сохранена.",
        "config_deleted": "✅ Настройка удалена.",
        "users_empty": "Пользователей нет.",
        "logs_empty": "История реакций пуста.",
    },
    "en": {
        "welcome": "🔥 Welcome to <b>Reaksiyachi Bot</b>!",
        "welcome_body": (
            "This bot reacts to posts in authorized channels and groups using "
            "the official Telegram Bot API."
        ),
        "register_bot_title": "🤖 Which bot should be added to a channel?\nOr send @username.",
        "my_channels_title": "📢 My channels ({count}):",
        "no_my_channels": "You have no channels. Add one with /register first.",
        "bot_channel_added": "✅ @{bot} added to channel <b>{chat}</b>.",
        "bot_not_available": "❌ This bot was not found or is not configured.",
        "menu_hint": "Pick a section from the menu below.",
        "help": (
            "<b>Help</b>\n\n"
            "/start — main menu\n"
            "/help — help\n"
            "/settings — settings\n"
            "/register — connect a channel or group\n"
            "/react EMOJI — react to a replied message\n"
            "/chats, /chat — manage chats (admin)\n"
            "/logs, /users, /user — history and users (admin)\n"
            "/config, /configdel — settings (admin)\n"
            "/stats, /history — statistics and history\n\n"
            "The bot only acts as itself and only in authorized chats."
        ),
        "settings": "<b>Settings</b>\nChoose a language:",
        "language_changed": "Language changed: English 🇬🇧",
        "admin_only": "⛔ This command is available to administrators only.",
        "btn_dashboard": "📊 Dashboard",
        "btn_channels": "📢 My Channels",
        "btn_groups": "👥 My Groups",
        "btn_reactions": "😀 Reaction Settings",
        "btn_stats": "📈 Statistics",
        "btn_history": "📜 Reaction History",
        "btn_settings": "⚙️ Settings",
        "btn_help": "❓ Help",
        "btn_back": "⬅️ Back",
        "btn_web": "🌐 Web panel",
        "btn_admin": "🛠 Admin panel",
        "btn_users": "👥 Users",
        "btn_admin_commands": "📋 Commands",
        "btn_approval": "🔄 Reactions",
        "btn_add_to_channel": "? Add to channel",
        "add_channel_hint": "Tap the button to add this bot to your channel. Telegram will open the channel picker.",
        "add_channel_bots_hint": "Add all 10 bots to your channel (1-bot is primary and auto-connects the channel):",
        "channel_added": "? <b>{chat}</b> connected. Bot admin permissions verified.",
        "channel_add_failed": "? Could not connect channel: {reason}",
        "admin_menu_title": "🛠 <b>Admin settings</b>\n\nAdmin-only commands:",
        "admin_menu_body": "/chats — all chats\n/chat ID mode|monitor|active|reactions VALUE\n/logs [status] — recent reactions\n/users, /user ID admin|active on|off\n/config KEY VALUE, /configdel KEY\n/approve|reject|retry LOG_ID",
        "dashboard_title": "📊 <b>Dashboard</b>",
        "no_chats": "No chats connected yet. Add one with /register.",
        "chats_title": "Chats in database:",
        "register_usage": (
            "Send the channel/group ID or @username.\n"
            "Example: <code>-1001234567890</code> or <code>@mychannel</code>\n\n"
            "The bot must be added as an administrator first."
        ),
        "register_add_bots": "Tap a @username below to copy it, then add each bot as admin to your channel/group:",
        "register_ok": "✅ Chat connected and permissions verified.",
        "reactions_all_bots": "{count} bots linked — up to {count} reactions per post (one per bot).",
        "register_failed": "❌ Could not connect the chat: {reason}",
        "not_admin_chat": "The bot is not an admin or cannot react in this chat.",
        "stats_title": "📈 <b>Statistics</b>",
        "history_title": "📜 <b>Recent reactions</b>",
        "history_empty": "History is empty.",
        "unknown_command": "Unknown command. Use /help.",
        "rate_limited": "⏳ Too many requests. Please try again later.",
        "cancelled": "Cancelled.",
        "web_not_ready": "Dashboard URL is not configured.",
        "stat_users": "👥 Users",
        "stat_channels": "📢 Channels",
        "stat_groups": "👥 Groups",
        "stat_reactions": "😀 Reactions",
        "stat_success": "✅ Successful",
        "stat_failed": "❌ Failed",
        "stat_pending": "⏳ Pending",
        "stat_success_rate": "📈 Success rate",
        "status_success": "success",
        "status_failed": "failed",
        "status_pending": "pending",
        "status_skipped": "skipped",
        "invalid_identifier": "invalid identifier",
        "approval_not_found": "⏳ Not found or already processed.",
        "approval_success": "✅ Reaction sent",
        "reactions_sent": "✅ Reactions set: {successes}/{total}",
        "approval_rejected": "🚫 Rejected",
        "reaction_failed": "❌ {error}",
        "unknown_error": "Failed",
        "react_usage": "Reply to a message with /react 🔥.",
        "invalid_reaction": "❌ This emoji is not a supported reaction.",
        "chat_not_registered": "❌ This chat is not registered. Use /register first.",
        "already_reacted": "⏳ A reaction was already sent to this message.",
        "new_post": "🆕 <b>New post detected</b>",
        "suggested_reaction": "😀 Suggested reaction: {emoji}",
        "approve_question": "Approve it?",
        "btn_approve": "✅ Approve",
        "btn_reject": "🚫 Reject",
        "btn_retry": "🔄 Retry",
        "manage_chat_usage": "Usage: /chat ID mode|monitor|active|reactions VALUE",
        "manage_user_usage": "Usage: /user ID admin|active on|off",
        "manage_config_usage": "Usage: /config KEY VALUE or /configdel KEY",
        "manage_reaction_usage": "Usage: /approve|reject|retry LOG_ID",
        "not_found": "⛔ Not found.",
        "invalid_argument": "❌ Invalid value.",
        "chat_updated": "✅ Saved.",
        "config_saved": "✅ Setting saved.",
        "config_deleted": "✅ Setting deleted.",
        "users_empty": "No users yet.",
        "logs_empty": "Reaction history is empty.",
    },
}


def resolve_language(language: str | None) -> str:
    if language and language in TRANSLATIONS:
        return language
    return DEFAULT_LANGUAGE


def t(key: str, language: str | None = None, **kwargs: object) -> str:
    lang = resolve_language(language)
    template = TRANSLATIONS[lang].get(key) or TRANSLATIONS[DEFAULT_LANGUAGE].get(key, key)
    if kwargs:
        try:
            return template.format(**kwargs)
        except (KeyError, IndexError):
            return template
    return template
