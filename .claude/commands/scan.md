Run the daily scan. Steps:
1. `python scripts/scan.py $ARGUMENTS` (pass `--days 30` on the first run to clear the backlog). Capture `NEW_JOB_IDS`.
2. For each new job id, read `jobs/<id>.json`, apply `prompts/score.md` with `config/targeting.yaml` and `profile/evidence.yaml`. Before scoring, run `python scripts/tracker.py already-applied "<company>"` and treat a hit within 180 days as a reject.
3. Write `applications/<id>/score.json` and `applications/<id>/jd.md` (title, company, location, url, posted date, then the JD text) for every job with decision `apply` or `maybe`.
4. Record each score: `python scripts/tracker.py set-score <id> <score> <decision> "<why>"`.
5. Print `python scripts/tracker.py digest`.
6. If scan.py printed errors for boards, list them at the end under "Boards to fix".
Do not tailor anything in this command. Stop after the digest.
