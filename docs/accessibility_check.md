# Accessibility check (completion criterion 8)

**Criterion 8: not passed yet.** The screens were checked and fixed on 2026-12-27 and the statement is linked on every
screen, but a run with a standard checker, a run with a real screen reader and a full keyboard run are still missing.
Requirements: spec, "Accessibility (V1 core)".

## Checked on 2026-12-27
In a browser, in Hebrew, with a test account and our own script (not axe): home, sample week, sign-in,
questionnaire, weekly plan, meal swap, shopping list and profile. Contrast and touch size were measured
again after the fixes on the weekly plan, shopping list and profile.

| Requirement | Result |
|---|---|
| Names of buttons, links and fields (1.3.1, 4.1.2) | Every visible control has one |
| Page language and direction (3.1.1) | Declared, Hebrew and English |
| Images (1.1.1) | All have alt text; recipe photos are decorative, next to the written name |
| Text contrast (1.4.3) | **Fixed:** captions were 3.9:1, now at least 4.5:1 |
| Page title (2.4.2) | **Fixed:** each screen has its own title |
| Touch size, 44 px (team choice) | **Fixed:** check boxes, radio buttons and the map link were 21 to 40 px |
| Keyboard (2.1.1, 2.4.3, 2.4.7) | Sign-in and meal swap done by keyboard only, with a visible focus mark. **Fixed:** the focus was lost after a swap. The rest of the flow was not run by keyboard |
| Text at 200% on a phone (1.4.4) | **Fixed:** button text and the language menu were cut off. Checked on the weekly plan, shopping list, profile and questionnaire |
| Status messages | The message after a swap has the status role |

Automated tests (`frontend/tests/test_accessibility.py`) cover the theme's colour pairs, Hebrew markup and
that an incomplete statement cannot be shown. They do not check the drawn screens.

## Known gaps
- Streamlit names a few of its own controls only in English, also on the Hebrew screens: show password,
  increase and decrease, clear all, the progress bar.
- Form errors are listed together below the form, by field name, not next to each field.

## To do
- [x] Accessibility statement in Hebrew and English (`frontend/ui/statement_ui.py`), with a link on every screen. The
      contact is the team and its shared mailbox, without names or a phone number (team decision, 2026-12-27). The
      specification asks for a contact name and phone too; whether the mailbox is enough under the regulation is not
      verified. **After every check, update the statement together with this file.**
- [ ] Someone in the team reads the mailbox regularly and answers accessibility requests.
- [ ] Automated check of every screen with a standard tool such as axe: no serious or critical finding.
- [ ] Full flow with VoiceOver or TalkBack, and the full flow by keyboard only.
- [ ] Legal and standard items: spec, "To verify".
