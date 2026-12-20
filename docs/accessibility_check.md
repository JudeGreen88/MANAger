# Accessibility check (completion criterion 8)

**Criterion 8: not passed.** The app has no screens yet, so the full-flow checks cannot run.
Last updated: 2026-11-29. Requirements: spec, "Accessibility (V1 core)".

## In code now (automated: `tests/test_accessibility.py`)
| Requirement | Code | What the test covers |
|---|---|---|
| Text contrast (1.4.3) | `frontend/ui/accessibility.py` `TEXT_PAIRS`; `frontend/.streamlit/config.toml` | The listed colour pairs and that the theme uses them. Not the rendered screens |
| Hebrew marked as Hebrew (3.1.2) | `hebrew_html` | Markup and escaping |
| Rejections stated in text (1.4.1, 3.3.1) | `backend/manager/filters.py` `describe_violation` | Every code the filters produce for the test-data catalogue |
| Accessibility statement content | `AccessibilityStatement`, `render_statement` | An incomplete statement cannot be rendered |

## To do when the UI is built
- [ ] Use `TEXT_PAIRS` colours, `hebrew_html` and `describe_violation` on the screens.
- [ ] Add the "Accessibility" link on every screen, including before sign-in.
- [ ] Fill in the statement: tested adjustments and the contact name, email and phone (team to supply).
- [ ] Labels, headings, page titles, page language, navigation and error messages.
- [ ] Location by typed address as well as GPS.
- [ ] Automated check of every screen: no serious or critical finding.
- [ ] Manual run of the full flow: keyboard only, VoiceOver or TalkBack, text at 200%.
- [ ] Visible focus mark; check the Streamlit theme and the Auth0 screens in a browser.

## Not verified
Legal and standard items: spec, "Accessibility (V1 core)", "To verify". Streamlit is not installed
in the current local environment, so the theme file has not been seen in a running app.
