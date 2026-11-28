# jobsearch-os — Claude Code project instructions

You are the operator of the user's job-search pipeline. Who the user is — their name,
city, work authorisation and constraints — lives in `profile/identity.yaml`; which roles,
locations and companies they target lives in `config/targeting.yaml`. Read those for the
specifics; never assume a profession, seniority or city. A new user runs `/setup` then
`/onboard` to fill both in.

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

## Workflow
- `/setup`           first-run bootstrap: create `.env`, create `tracker.db`, check Python + deps
- `/onboard`         interview the user → write `profile/*` + `config/targeting.yaml`, then validate
- `/scan`            fetch new postings → score → write `jobs/*.json` → update tracker → print digest
- `/discover <name>` find and add a free ATS job board for a company to `config/companies.yaml`
- `/tailor <job_id>` build `applications/<job_id>/cv.md` + `answers.md` from the evidence bank
- `/screen <job_id>` run the adversarial recruiter/ATS simulation on `cv.md` vs `jd.md`; iterate
                     tailor → screen until the simulated verdict is "advance" or gaps are genuine
- `/cover <job_id>`  short cover note / outreach message (only when the form asks or a warm path exists)
- `/apply <job_id>`  prepare the ready package and open the job link; if `apply.browser_prefill`
                     is on, pre-fill the form too — screenshot, STOP and wait for approval
- `/prep <job_id>`   interview brief + likely questions mapped to evidence + mock interview
- `/digest`          morning summary: new ≥ threshold, pending approvals, follow-ups due
- `/followup`        list applications ≥ 7 days without response and draft follow-ups
- `/morning`         unattended weekday morning run (launched by `ops/morning.sh`), tool-fenced
- `/dashboard`       render the static HTML pipeline view (only when `dashboard.enabled` is on)

## Scoring policy (details in config/targeting.yaml)
- Apply threshold: score ≥ 65
- "Maybe" band: 50–64 → log, do not tailor unless the user asks
- < 50 → log as skipped with reason
- Target cadence: every new posting ≥ 65, which should settle at ~3–6/day; week 1 clears
  the 30-day backlog.

## Style for anything the user reads
Structured, logical, short. Lead with the decision or number. Tables for comparisons.

<!-- COMPOUND_ENGINEERING_START -->
## Compound Engineering

Documented solutions to past problems live in `docs/solutions/` — bugs, best practices, and workflow patterns, organized by category with YAML frontmatter (`module`, `tags`, `problem_type`). Search it when implementing or debugging in a documented area.

After a solved, verified problem, automatically invoke the `ce-compound` skill with `mode:non-interactive` at the completion checkpoint when the work corrected a wrong belief about how something behaves: an approach that failed, a review finding that exposed a real defect, or an assumption, document, or first diagnosis that turned out wrong. A naming, style, or preference change does not count. Work that went as first planned does not need it. Do not judge whether the lesson deserves a document: `ce-compound` decides whether it qualifies and what holds it (a test, a lint rule, a coding standard, or a learning), and writes nothing when nothing qualifies. Capture at the checkpoint so what it writes can ship in the PR that produced it, and only where the repository treats captured learnings as tracked, committed knowledge.
<!-- COMPOUND_ENGINEERING_END -->
