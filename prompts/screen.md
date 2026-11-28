# Adversarial screener — simulate the other side's AI

Run **three** passes over `applications/<job_id>/cv.md` against `applications/<job_id>/jd.md`.
Be harsh. The point is to find out what the company's ATS + LLM screener + hiring manager will
conclude before they do.

## Pass 1 — Dumb ATS keyword parser
- Strip formatting; pretend you only see plain text.
- Extract the JD's required and preferred keywords (skills, tools, domains, certifications,
  years of experience, languages).
- For each: `found | partial | missing` in the CV, with the matching CV phrase.
- Compute coverage % for required and for preferred separately.
- Flag parsing hazards: tables, columns, icons, headers the parser might drop, dates in odd formats.

## Pass 2 — LLM recruiter assistant (what Greenhouse/Ashby/Workday AI features or a recruiter's
Claude/GPT would output)
Use exactly this prompt on yourself:
> "You are assisting a recruiter. Given this job description and this CV, (a) summarise the
> candidate in three sentences for the hiring manager, (b) score fit 1–10 on: seniority,
> domain, technical depth, leadership, communication, (c) list the top three reasons to
> advance and the top three concerns, (d) recommend: advance / hold / reject."
Then write the output verbatim. If the three-sentence summary does not say what the user needs it to
say for this role, that is the number-one finding.

## Pass 3 — Hiring manager skim (90 seconds)
- What does the headline + first two bullets communicate? Is it the story this JD is hiring for?
- Is there a number in the first bullet of each employer block?
- Any bullet that reads as generic ("owned roadmap", "aligned stakeholders") without a result?
- Any claim a sceptical PM leader would probe hard? Note the question they'd ask.

## Integrity check
Read every `<!-- ev: … -->` trace in `cv.md`. For each bullet, open the referenced evidence entry
and confirm the bullet does not exceed it (bigger number, broader scope, extra tool, different
title). List violations. A single violation blocks `/apply`.

## Output → `applications/<job_id>/screen.md`
```
# Screen report — <company> — <title>
Verdict: ADVANCE | HOLD | REJECT   (from Pass 2)   | Required coverage: NN% | Preferred: NN%
Integrity: PASS | FAIL (n violations)

## Fix list (ordered by impact)
1. ...
## Gaps that cannot be fixed honestly
- ...
## Pass 1 table
## Pass 2 verbatim
## Pass 3 notes
```
If the verdict is not ADVANCE and the fix list is non-empty, re-run `/tailor` with the fix list,
then `/screen` again. Max three loops; after that, report to the user and stop.
