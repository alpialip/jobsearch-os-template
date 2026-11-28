Prepare the application for `$ARGUMENTS` — never submit it.

First read the feature toggles: run `python scripts/settings.py` and note `apply.browser_prefill`.

Preconditions (abort with a one-line reason if any fails): `applications/$ARGUMENTS/screen.md` exists with Integrity: PASS; `applications/$ARGUMENTS/cv.pdf` exists; tracker status is `screened` or `ready`; `python scripts/tracker.py already-applied "<company>"` returns none.

**If `apply.browser_prefill` is false (the default) — prepare the package, do not touch the form.** This is the zero-config path, and the only path on Codex (no reliable browser control).
1. Open the job URL from `jobs/$ARGUMENTS.json` so the human can review and apply themselves.
2. Show the ready package: `applications/$ARGUMENTS/cv.pdf`, `answers.md`, and — if `cover.md` exists — the "Form field" version to paste. For any question `answers.md` does not cover, draft a suggested answer from the evidence bank and mark it [NEW].
3. `python scripts/tracker.py set-status $ARGUMENTS ready`. STOP. The human fills and submits the form.

**If `apply.browser_prefill` is true (Claude Code only) — pre-fill the form, then stop before submitting.**
1. Open the job URL from `jobs/$ARGUMENTS.json` and go to the application form.
2. Fill every field from `profile/identity.yaml` and `applications/$ARGUMENTS/answers.md`. Upload `applications/$ARGUMENTS/cv.pdf`. If the form has a cover-letter field and `cover.md` exists, paste the "Form field" version. Leave optional demographic questions as "prefer not to say".
3. If a field is unexpected (a question `answers.md` does not cover), draft an answer from the evidence bank, mark it [NEW], and include it in your report.
4. Take a screenshot of the completed form. `python scripts/tracker.py set-status $ARGUMENTS ready`.
5. STOP. Show the screenshot and the [NEW]/[CHECK] items and ask for approval.

Only after the human replies "approve $ARGUMENTS" (or "approve all"): submit the form, confirm the success page with another screenshot, `python scripts/tracker.py set-status $ARGUMENTS submitted`, and save the confirmation under `applications/$ARGUMENTS/status.md`.

Never submit without that explicit approval in the current session, even if the human approved a different job.
