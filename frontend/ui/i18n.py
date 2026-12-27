"""Locale selection and shared translations for the Streamlit interface."""
import re

import streamlit as st

LANGUAGES = {"en": "English", "he": "עברית"}
OPTION_LABELS = {
    "female": ("Female", "נקבה"), "male": ("Male", "זכר"),
    "strength": ("Strength", "אימוני כוח"), "cardio": ("Cardio", "אימון אירובי"),
    "lose": ("Lose weight", "ירידה במשקל"), "maintain": ("Keep my weight", "שמירה על המשקל"),
    "gain": ("Gain muscle", "עלייה במסת שריר"),
    "healthy": ("Healthy", "בריא"), "relaxed": ("Relaxed", "גמיש"),
    "breakfast": ("Breakfast", "ארוחת בוקר"), "lunch": ("Lunch", "ארוחת צהריים"),
    "dinner": ("Dinner", "ארוחת ערב"), "gluten": ("Gluten", "גלוטן"),
    "dairy": ("Dairy (lactose)", "מוצרי חלב (לקטוז)"), "nuts": ("Nuts and peanuts", "אגוזים ובוטנים"),
    "eggs": ("Eggs", "ביצים"), "soy": ("Soy", "סויה"),
    "fish": ("Fish", "דגים"), "sesame": ("Sesame", "שומשום"),
    "keep": ("I keep kashrut", "שמירה על כשרות"),
    "not_a_factor": ("Kashrut is not a factor for me", "כשרות אינה שיקול עבורי"),
    "none": ("No special diet", "ללא תזונה מיוחדת"),
    "vegetarian": ("Vegetarian", "צמחוני"), "vegan": ("Vegan", "טבעוני"),
    0: ("Strict: never over", "תקציב קשיח, ללא חריגה"),
    10: ("Flexible: up to 10% over", "תקציב גמיש, עד 10% חריגה"),
}
FIELD_NAMES_HE = {
    "Age": "גיל", "Height (cm)": "גובה (ס״מ)", "Weight (kg)": "משקל (ק״ג)",
    "Training sessions per week": "מספר אימונים בשבוע",
    "What you spend on food per week today (₪)": "הוצאות המזון השבועיות כיום (₪)",
    "What you want to spend per week (₪)": "תקציב מזון שבועי רצוי (₪)",
    "How many people you cook for": "מספר הסועדים",
    "Sex": "מין", "Training goal": "מטרת האימון", "Eating style": "סגנון אכילה",
    "Diet": "סוג תזונה", "Kashrut": "כשרות", "Budget flexibility": "גמישות התקציב",
    "Meals": "ארוחות", "Type of training": "סוג האימון", "Sensitivities": "רגישויות", "Foods": "מזונות",
    "Neighbourhood": "שכונה",
}
VALIDATION_HE = {
    "choose one of the options.": "יש לבחור אחת מהאפשרויות.",
    "choose at least one meal to plan.": "יש לבחור לפחות ארוחה אחת לתכנון.",
    "choose from the options.": "יש לבחור מתוך האפשרויות.",
    "the same food is both liked and disliked. Remove it from one list.": "יש להסיר את המזון הכפול מאחת הרשימות.",
}
ERRORS_HE = {
    "Invalid email or password": "כתובת הדוא״ל או הסיסמה שגויות.",
    "Your session has ended. Sign in again.": "החיבור הסתיים. יש להתחבר שוב.",
    "Sign in again.": "יש להתחבר שוב.",
    "Enter your name and email.": "יש להזין שם וכתובת דוא״ל.",
    "Enter your email and password.": "יש להזין כתובת דוא״ל וסיסמה.",
    "Sign-in did not complete. Try again.": "ההתחברות לא הושלמה. אפשר לנסות שוב.",
    "Could not reach the sign-in service. Try again.": "שירות ההתחברות לא זמין. אפשר לנסות שוב.",
    "The sign-in service had a problem. Try again.": "אירעה תקלה בשירות ההתחברות. אפשר לנסות שוב.",
    "The service is not available. Try again.": "השירות אינו זמין. אפשר לנסות שוב.",
    "Too many attempts. Wait a minute and try again.": "בוצעו יותר מדי ניסיונות. יש להמתין דקה ולנסות שוב.",
    "Could not reach the database.": "מסד הנתונים אינו זמין כרגע.",
    "This meal is not in your plan.": "הארוחה הזו אינה בתפריט שלך. יש לרענן את הדף.",
    "This recipe cannot be used for this meal.": "המתכון הזה לא מתאים לארוחה. יש לבחור אחת מההצעות.",
    "Complete your profile first.": "יש להשלים תחילה את הפרופיל.",
}


def language() -> str:
    value = st.query_params.get("lang", "en")
    return value if value in LANGUAGES else "en"


def tr(english: str, hebrew: str) -> str:
    return hebrew if language() == "he" else english


def localized(data: dict, field: str = "name") -> str:
    if language() == "he":
        return data.get(f"{field}_he") or data[field]
    return data[field]


def option(value) -> str:
    return tr(*OPTION_LABELS.get(value, (str(value), str(value))))


def field_label(label: str) -> str:
    return tr(label, FIELD_NAMES_HE.get(label, label))


def unit_label(unit: str) -> str:
    return tr(unit, {"g": "גרם", "ml": "מ״ל", "unit": "יח׳"}.get(unit, unit))


def price(amount: float) -> str:
    # Isolate shekel amounts from surrounding right-to-left prose.
    return tr(f"₪{amount:,.2f}", f"\u2066₪{amount:,.2f}\u2069")


def validation_error(message: str) -> str:
    if language() == "en":
        return message
    field, _, detail = message.partition(": ")
    if field not in FIELD_NAMES_HE:
        return "יש לבדוק את הערכים שהוזנו."
    bounds = re.fullmatch(r"enter a number from (\d+) to (\d+)\.", detail)
    translated = f"יש להזין מספר בין {bounds[1]} ל־{bounds[2]}." if bounds else VALIDATION_HE.get(
        detail, "יש לבדוק את הערך שהוזן."
    )
    return f"{field_label(field)}: {translated}"


def api_error(message: str) -> str:
    if language() == "en":
        return f"Error: {message}"
    length = re.fullmatch(r"The password needs at least (\d+) characters\.", message)
    if length:
        return f"הסיסמה חייבת לכלול לפחות {length[1]} תווים."
    return ERRORS_HE.get(message, "אירעה שגיאה. אפשר לנסות שוב.")
