Tailor the CV for job `$ARGUMENTS`.
1. Read `applications/$ARGUMENTS/jd.md`, `applications/$ARGUMENTS/score.json`, `profile/evidence.yaml`, `profile/identity.yaml`, `profile/master_cv.md`, `templates/cv_template.md`.
2. Follow `prompts/tailor.md` exactly. Every bullet carries an `<!-- ev: id -->` trace.
3. Write `applications/$ARGUMENTS/cv.md` and `applications/$ARGUMENTS/answers.md`.
4. `python scripts/tracker.py set-status $ARGUMENTS tailored`.
5. Then immediately run the screen: follow `prompts/screen.md`, write `applications/$ARGUMENTS/screen.md`. If verdict ≠ ADVANCE and the fix list is non-empty, revise `cv.md` and screen again (max 3 loops).
6. When done: `python scripts/render_cv.py $ARGUMENTS`, then `python scripts/tracker.py set-status $ARGUMENTS screened`.
7. Report in ≤ 8 lines: verdict, coverage %, the three biggest changes vs master CV, remaining honest gaps, and anything marked [CHECK] in answers.md that I must confirm.
