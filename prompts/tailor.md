# Tailor the CV for one job

Inputs: `applications/<job_id>/jd.md`, `applications/<job_id>/score.json`,
`profile/evidence.yaml`, `profile/identity.yaml`, `profile/master_cv.md` (layout reference),
`templates/cv_template.md` (structure to fill).

## Rules
1. **Traceability.** Every bullet you write must carry a hidden trace to an evidence id, written as
   an HTML comment at the end of the line: `<!-- ev: bab-agent-gateway -->`. The renderer strips
   these; the screener uses them to verify nothing was invented. No evidence id → delete the bullet.
2. **No new facts.** You may rephrase, merge two achievements into one bullet, swap the order,
   choose which metric to lead with, and mirror the JD's vocabulary ("IAM" for identity,
   "developer platform" for platform, "LLM orchestration" for agent gateway) **only where the
   evidence supports the meaning**. You may not add tools, numbers, team sizes, budgets, or
   responsibilities that are absent from the evidence bank.
3. **Selection.** Pick the `summary_variant` from `score.json`. Allocate bullets by recency
   and JD-relevance: give the most to the one or two most recent and most relevant employers,
   tapering toward the oldest or least relevant (often 0–1 bullets each), within the two-page
   cap (step 5). Prefer `strength` 5 and 4, and bullets whose tags overlap the JD's `boosts`
   and must-haves. If the JD is about X and the evidence bank has an X achievement with
   strength ≥ 3, it must appear in the top two bullets of its employer block.
4. **Keyword coverage.** Extract the 12–20 most load-bearing nouns/phrases from the JD
   (skills, domains, methods). Each should appear naturally somewhere in the CV **if and only if**
   the user has the evidence. Put the ones you could not honestly include into
   `applications/<job_id>/screen.md` later, under "gaps". Do not keyword-stuff a skills line.
5. **Length & format.** Two pages max (≈ 650–800 words). Headline under the name may change per
   job (e.g. "{{Role}} · {{Focus}}", drawn from the JD and the user's headline in
   `identity.yaml`). Keep section order from the template. British spelling. No photo, DOB,
   nationality, marital status.
6. **Education line.** Keep the MSc as "(part-time, in progress)" unless `identity.yaml`
   says otherwise.
7. **Also produce `answers.md`**: draft answers to every free-text question in the JD/application
   form (why this company, why you, salary, notice period, work authorisation), each ≤ 120 words,
   drawn from `identity.yaml.standard_answers` and the evidence bank. Mark anything you had to
   guess with `[CHECK]`.

## Output
- `applications/<job_id>/cv.md` — the tailored CV in the template structure, with `<!-- ev: -->` traces
- `applications/<job_id>/answers.md` — form answers
- A 5-line change log at the end of `cv.md` inside `<!-- changelog ... -->`: what you emphasised,
  what you dropped, which JD terms you mirrored, which you could not.
