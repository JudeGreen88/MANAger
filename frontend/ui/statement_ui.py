"""The accessibility statement (US23) and the link to it on every screen.

It may say only what docs/accessibility_check.md records as tested. Update both
together, with the date. The team's shared mailbox is the only contact detail:
no names or phone numbers of people (team decision, 2026-12-27).
"""
from datetime import date

import streamlit as st

from ui import public_ui
from ui.accessibility import AccessibilityStatement, InaccessiblePart, render_statement
from ui.i18n import language, tr

VIEW = "accessibility"
CONTACT_EMAIL = "team6aipro@gmail.com"
LAST_CHECKED = date(2026, 12, 27)


def title() -> str:
    return tr("Accessibility statement", "הצהרת נגישות")


def statement() -> AccessibilityStatement:
    return AccessibilityStatement(
        intro=tr(
            "We want everyone to be able to use ManaGer, including people with disabilities. We are building it to "
            "Israeli Standard 5568, level AA (WCAG 2.0). The work is not finished, so we do not claim that the app "
            "fully meets the standard. We did the checks below ourselves; no outside expert has checked the app.",
            "חשוב לנו שכל אחד ואחת יוכלו להשתמש ב־ManaGer, גם אנשים עם מוגבלות. אנחנו בונים את האפליקציה לפי תקן "
            "ישראלי 5568 ברמה AA (WCAG 2.0). העבודה עוד לא הסתיימה, ולכן איננו מצהירים שהאפליקציה עומדת בתקן "
            "במלואו. את הבדיקות שלמטה עשינו בעצמנו, והאפליקציה לא נבדקה על ידי מומחה חיצוני."),
        adjustments=(
            tr("The app works in Hebrew and in English, and tells screen readers the language and direction of the page.",
               "האפליקציה פועלת בעברית ובאנגלית, ומוסרת לקוראי מסך את שפת הדף ואת כיוון הקריאה."),
            tr("Buttons, links and fields have a name in text, and each screen has its own title.",
               "לכפתורים, לקישורים ולשדות יש שם כתוב, ולכל מסך יש כותרת משלו."),
            tr("Text has a contrast of at least 4.5:1 with its background.",
               "ניגודיות הטקסט מול הרקע היא לפחות 4.5:1."),
            tr("Buttons, fields and check boxes are at least 44 pixels high, so they are easier to tap.",
               "גובה הכפתורים, השדות ותיבות הסימון הוא לפחות 44 פיקסלים, כדי שיהיה קל ללחוץ עליהם."),
            tr("Text can be enlarged to 200% on a phone. We checked this on the questionnaire, weekly plan, shopping "
               "list and profile.",
               "אפשר להגדיל את הטקסט בטלפון עד 200%. בדקנו זאת בשאלון, בתפריט השבועי, ברשימת הקניות ובפרופיל."),
            tr("You can sign in and swap a meal with the keyboard only, and the selected control has a visible frame.",
               "אפשר להתחבר ולהחליף ארוחה במקלדת בלבד, וסביב הרכיב שנבחר מופיעה מסגרת בולטת."),
            tr("You choose your area from a list, so there is no need to share your location.",
               "בוחרים את אזור המגורים מרשימה, ואין צורך לשתף מיקום."),
        ),
        how_to_use=tr(
            "Change the language in the menu at the top of the page. To enlarge the text, use the settings of your "
            "browser or phone. On a keyboard, move with Tab, press with Enter or Space, and choose from a list with the "
            "arrow keys.",
            "את השפה מחליפים בתפריט שבראש העמוד. את הטקסט מגדילים בהגדרות הדפדפן או הטלפון. במקלדת עוברים בין "
            "הרכיבים עם Tab, לוחצים עם Enter או רווח, ובוחרים מתוך רשימה עם מקשי החיצים."),
        inaccessible=(
            InaccessiblePart(
                tr("We have not yet checked the app with a screen reader, or the whole app with a keyboard only",
                   "עוד לא בדקנו את האפליקציה עם קורא מסך, ולא את כולה במקלדת בלבד"),
                tr("write to us and we will help you get the information in another way.",
                   "אפשר לכתוב לנו, ונעזור לקבל את המידע בדרך אחרת.")),
            InaccessiblePart(
                tr("In Hebrew, a few controls have only an English name for screen readers, such as show password and "
                   "the plus and minus buttons",
                   "בעברית, לכמה רכיבים יש שם באנגלית בלבד עבור קוראי מסך, למשל הצגת הסיסמה וכפתורי הפלוס והמינוס"),
                tr("type the number in the field, or switch the app to English.",
                   "אפשר להקליד את המספר בשדה, או לעבור לאנגלית.")),
            InaccessiblePart(
                tr("Errors in the questionnaire are listed together below it, and not next to each field",
                   "שגיאות בשאלון מוצגות יחד מתחתיו, ולא ליד כל שדה"),
                tr("each error starts with the name of its field.", "כל שגיאה מתחילה בשם השדה שלה.")),
        ),
        contact_name=tr("The ManaGer team", "צוות ManaGer"),
        contact_email=CONTACT_EMAIL,
        last_checked=LAST_CHECKED,
    )


def screen() -> None:
    st.title(title())
    st.markdown(render_statement(statement(), hebrew=language() == "he"))
    st.button(tr("Back to home", "חזרה לעמוד הבית"), on_click=public_ui.open_view, args=("home",))


def link() -> None:
    """A new tab, because a link in the same tab would sign the user out and drop unsaved answers."""
    with st.container(key="footer"):
        st.link_button(tr("Accessibility statement (new tab)", "הצהרת נגישות (לשונית חדשה)"),
                       f"?view={VIEW}&lang={language()}", type="tertiary")
