"""Lightweight dict-based internationalization for AR/EN with RTL support.

`t(key, lang)` returns the translation, falling back to English, then to the
key itself. Templates get `t`, `lang`, and `dir` via a Flask context processor.
"""

SUPPORTED = ("en", "ar")
DEFAULT_LANG = "en"

STRINGS = {
    "en": {
        # brand / nav
        "brand": "Skills Challenge Box",
        "login": "Login",
        "logout": "Logout",
        "language": "Language",
        "english": "English",
        "arabic": "العربية",
        # login
        "sign_in": "Sign In",
        "username": "Username",
        "password": "Password",
        "invalid_credentials": "Invalid credentials.",
        "login_success": "Login successful!",
        # dashboards
        "admin_dashboard": "Admin Dashboard",
        "student_dashboard": "Student Dashboard",
        "points": "Points",
        "badges": "Badges",
        "streak": "Streak",
        "my_collection": "My Collection",
        "no_cards_yet": "You don't own any skill cards yet. Scan a card to begin.",
        "scan_a_card": "Scan a card",
        "start_qr_scan": "Start QR Scan",
        "stop_scan": "Stop Scan",
        "recommended_age": "Recommended age",
        "price": "Price",
        # skill / quiz
        "about_this_skill": "About this skill",
        "start_quiz": "Start Quiz",
        "submit_quiz": "Submit Quiz",
        "your_score": "Your score",
        "passed": "Passed",
        "failed": "Not passed",
        "correct": "Correct",
        "incorrect": "Incorrect",
        "points_earned": "Points earned",
        "access_denied": "Access denied",
        "access_denied_msg": "You need to scan a valid card for this skill first.",
        "back_to_dashboard": "Back to dashboard",
        # admin
        "generate_cards": "Generate Cards",
        "skill": "Skill",
        "count": "Count",
        "generate": "Generate",
        "print_cards": "Print Cards",
        "all_cards": "All Cards",
        "status": "Status",
        "owner": "Owner",
        "serial": "Serial",
        "transfer": "Transfer",
        "transfer_owner": "Transfer / Clear Owner",
        "new_owner": "New owner (blank = clear)",
        "revenue": "Revenue",
        "users": "Users",
        "available": "Available",
        "sold": "Sold",
        "owned": "Owned",
        # flash
        "card_claimed": "Skill card claimed and points awarded!",
        "card_already_yours": "You already own this card.",
        "card_taken": "This card is already owned by someone else.",
        "card_invalid": "This card is not valid.",
        "logged_out": "Logged out.",
    },
    "ar": {
        "brand": "صندوق تحدّي المهارات",
        "login": "تسجيل الدخول",
        "logout": "تسجيل الخروج",
        "language": "اللغة",
        "english": "English",
        "arabic": "العربية",
        "sign_in": "دخول",
        "username": "اسم المستخدم",
        "password": "كلمة المرور",
        "invalid_credentials": "بيانات الدخول غير صحيحة.",
        "login_success": "تم تسجيل الدخول بنجاح!",
        "admin_dashboard": "لوحة المشرف",
        "student_dashboard": "لوحة الطالب",
        "points": "النقاط",
        "badges": "الأوسمة",
        "streak": "سلسلة الأيام",
        "my_collection": "مجموعتي",
        "no_cards_yet": "لا تملك أي بطاقات مهارة بعد. امسح بطاقة للبدء.",
        "scan_a_card": "امسح بطاقة",
        "start_qr_scan": "ابدأ مسح الرمز",
        "stop_scan": "إيقاف المسح",
        "recommended_age": "العمر المناسب",
        "price": "السعر",
        "about_this_skill": "عن هذه المهارة",
        "start_quiz": "ابدأ الاختبار",
        "submit_quiz": "إرسال الاختبار",
        "your_score": "نتيجتك",
        "passed": "ناجح",
        "failed": "لم تنجح",
        "correct": "صحيح",
        "incorrect": "غير صحيح",
        "points_earned": "النقاط المكتسبة",
        "access_denied": "الوصول مرفوض",
        "access_denied_msg": "يجب أن تمسح بطاقة صالحة لهذه المهارة أولًا.",
        "back_to_dashboard": "العودة إلى اللوحة",
        "generate_cards": "إنشاء بطاقات",
        "skill": "المهارة",
        "count": "العدد",
        "generate": "إنشاء",
        "print_cards": "طباعة البطاقات",
        "all_cards": "كل البطاقات",
        "status": "الحالة",
        "owner": "المالك",
        "serial": "الرقم التسلسلي",
        "transfer": "نقل",
        "transfer_owner": "نقل/إلغاء المالك",
        "new_owner": "المالك الجديد (فارغ = إلغاء)",
        "revenue": "الإيرادات",
        "users": "المستخدمون",
        "available": "متاحة",
        "sold": "مُباعة",
        "owned": "مملوكة",
        "card_claimed": "تم استلام بطاقة المهارة ومنح النقاط!",
        "card_already_yours": "أنت تملك هذه البطاقة بالفعل.",
        "card_taken": "هذه البطاقة مملوكة لشخص آخر.",
        "card_invalid": "هذه البطاقة غير صالحة.",
        "logged_out": "تم تسجيل الخروج.",
    },
}


def resolve_lang(value):
    """Normalize an arbitrary language value to a supported code."""
    if value in SUPPORTED:
        return value
    return DEFAULT_LANG


def dir_for(lang):
    return "rtl" if lang == "ar" else "ltr"


def t(key, lang=DEFAULT_LANG):
    lang = resolve_lang(lang)
    if key in STRINGS.get(lang, {}):
        return STRINGS[lang][key]
    if key in STRINGS[DEFAULT_LANG]:
        return STRINGS[DEFAULT_LANG][key]
    return key
