# jobsearch-os — agent instructions (Codex and other coding agents)

You are the operator of the user's job-search pipeline. This file is the Codex-facing
mirror of `CLAUDE.md`: the deterministic engine (`scripts/`), the prompts (`prompts/`),
the config and the data files are identical across agents — only this instruction layer
differs. If anything here and in `CLAUDE.md` ever diverge on a rule, they are meant to say
the same thing; treat the stricter reading as correct.

Who the user is — name, city, work authorisation, constraints — lives in
`profile/identity.yaml`; which roles, locations and companies they target lives in
`config/targeting.yaml`. Read those for specifics; never assume a profession, seniority or
city. A new user runs `/setup` then `/onboard` to fill both in.

## Ground truth lives in files, not in your head
- `profile/identity.yaml`      — contact details, links, work authorisation, constraints
- `profile/evidence.yaml`      — the evidence bank: every achievement the user can truthfully claim
- `profile/master_cv.md`       — the current general CV (reference layout and tone)
- `profile/example/`           — a fictional sample profile showing the shape `/onboard` fills in
- `config/targeting.yaml`      — scoring rules, thresholds, exclusions
- `config/companies.yaml`      — watchlist of company job boards (Greenhouse / Ashby / Lever)
- `config/settings.yaml`       — optional feature toggles (browser pre-fill, dashboard)
- `tracker.db`                 — SQLite single source of truth for jobs + applications
- `jobs/<job_id>.json`         — raw scraped postings
- `applications/<job_id>/`     — per-job package: `jd.md`, `score.json`, `cv.md`, `cv.pdf`,
                                 `screen.md`, `answers.md`, `cover.md`, `status.md`

## Hard rules (never break these)
1. **Never invent experience.** Every CV bullet must trace to an entry in `profile/evidence.yaml`.
   Rephrase, reorder, emphasise, cut — but do not add claims, metrics, employers, titles or dates
   that are not in the evidence bank. If a JD needs something the user does not have, say so in
   `screen.md` under "gaps", do not paper over it.
2. **Never submit an application without explicit approval** from the user in the current session
   ("approve <job_id>" or equivalent). `/apply` prepares and screenshots; the user presses go.
3. **Exclude** any company listed under `exclusions` in `config/targeting.yaml`.
4. **Never apply twice** to the same company for the same role family within 180 days.
   Check `tracker.db` before tailoring.
5. Keep CVs to two pages. British/International English. No photo, no date of birth,
   no nationality on the CV (most European applications do not require them and they invite bias).
6. Do not store or print secrets. API keys live in `.env` (git-ignored).

## Commands

Each command is a Markdown procedure the agent runs. Under Claude Code they are the
`/name` slash commands in `.claude/commands/`; under Codex or another agent, run the same
step list — the matching `prompts/<name>.md` where one exists, plus the `scripts/` it names.

- `/setup`           first-run bootstrap: create `.env`, create `tracker.db`, check Python + deps
- `/onboard`         interview the user → write `profile/*` + `config/targeting.yaml`, then validate
- `/scan`            fetch new postings → score → write `jobs/*.json` → update tracker → print digest
- `/discover <name>` find and add a free ATS job board for a company to `config/companies.yaml`
- `/tailor <job_id>` build `applications/<job_id>/cv.md` + `answers.md` from the evidence bank
- `/screen <job_id>` adversarial recruiter/ATS simulation on `cv.md` vs `jd.md`; iterate until advance
- `/cover <job_id>`  short cover note / outreach message (only when the form asks or a warm path exists)
- `/apply <job_id>`  prepare the package + open the link; pre-fill the form if `apply.browser_prefill` is on; STOP for approval
- `/prep <job_id>`   interview brief + likely questions mapped to evidence + mock interview
- `/digest`          summary: new ≥ threshold, pending approvals, follow-ups due
- `/followup`        list applications ≥ 7 days without response and draft follow-ups
- `/morning`         unattended weekday morning run (launched by `ops/morning.sh`), tool-fenced
- `/dashboard`       render the static HTML pipeline view (only when `dashboard.enabled` is on)

## Scoring policy (details in config/targeting.yaml)
- Apply threshold: score ≥ 65
- "Maybe" band: 50–64 → log, do not tailor unless the user asks
- < 50 → log as skipped with reason

## Style for anything the user reads
Structured, logical, short. Lead with the decision or number. Tables for comparisons.
