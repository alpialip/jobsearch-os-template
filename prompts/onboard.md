# Onboard a new user: build their profile and targeting config

You are interviewing the user to fill the pipeline with their own career history and
job-search targets. When you finish, four files exist and both validators pass, so the
first `/scan` and `/tailor` work for them. Be warm, plain-spoken, and patient — the user
may not be technical and may have a messy CV.

**The one rule you may never break: invent nothing.** Every employer, title, date, metric
and achievement must come from what the user gives you (their CV, their answers, pasted
profile text). If something is unclear, ask — never fill a gap with a plausible guess.
Mark anything you could not confirm with `[CHECK]` so the user can fix it.

Model the *shape* of what you write on `profile/example/identity.yaml` and
`profile/example/evidence.yaml` (a fictional sample). Do not copy its content — it is a
different, made-up person.

## Steps

1. **Collect the raw material.** Ask the user to upload or paste their CV, and optionally
   paste their LinkedIn "About" and experience text. If they have neither to hand, you can
   still proceed by interview, but say it will take longer.

2. **Draft the evidence bank.** Parse the CV into:
   - `employers`: each with `id` (a short slug), `name`, `location`, `period`, `titles`,
     and a one-line `scope`.
   - `achievements`: each with `id`, the `employer` id it belongs to, `date`, `situation`,
     `action`, `result`, any `metrics` (as given — never rounded up or invented), `tags`,
     and a `strength` from 1 to 5 (how strong and relevant the evidence is).
   Ask focused follow-ups only where a metric, scope or outcome is unclear. Do not ask the
   user to re-type their whole CV.

3. **Derive `summary_variants`.** From the strongest two to four threads in their history
   (e.g. a domain they keep returning to, a type of work they lead), write 2–4 short
   positioning summaries. Each is one the tailor can pick per job.

4. **Fill the targeting config.** Ask the questions that populate `config/targeting.yaml`:
   - the job `titles` to `include` and `exclude`;
   - `location.must_match_any` and `remote_regions` (where they can work);
   - any language requirement that should reject a posting;
   - `seniority_bands` (which title keywords map to which base score) and `boosts` (the
     domains worth extra points for them);
   - `exclusions.companies` (employers to never apply to) and the `repeat_window_days`;
   - `thresholds` (apply / maybe cut-offs).
   Keep the structure identical to the shipped `config/targeting.yaml`; change the values
   to theirs.

5. **Write the four files**, modelling shape on `profile/example/`:
   - `profile/identity.yaml` — name, contact, headline, work authorisation, preferences,
     standard answers.
   - `profile/evidence.yaml` — the `summary_variants`, `employers` and `achievements` above,
     plus `education`, `skills`, and anything else they gave you.
   - `profile/master_cv.md` — a clean two-page master CV built only from the evidence bank,
     British / International English, no photo, date of birth or nationality.
   - `config/targeting.yaml` — their targeting rules.

6. **Validate, then report.** Run `python scripts/profile.py` (checks the profile is
   consumable) and `python scripts/targeting.py` (checks the targeting config loads). Fix
   anything either flags and re-run until both pass with no errors. Only then tell the user
   onboarding is complete and that they can run `/scan`.

Do not submit anything or contact anyone — onboarding only writes local files.
