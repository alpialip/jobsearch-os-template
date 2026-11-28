# Cover note / outreach message

Only produce this when (a) the form has a cover-letter field, (b) the JD asks for one, or
(c) there is a named hiring manager / warm contact to message. Otherwise skip; a generic cover
letter costs more than it earns.

Inputs: `jd.md`, `score.json`, `cv.md`, `profile/evidence.yaml`, `profile/identity.yaml`.

## Shape (≤ 180 words for a form field, ≤ 90 words for a LinkedIn/email note)
1. One sentence: the specific problem this team is hiring to solve, in their words.
2. Two sentences: the one or two achievements from the evidence bank that map most directly
   to that problem, with the number. Trace with `<!-- ev: -->`.
3. One sentence: why this company, concretely (product, market, a public decision they made).
   No flattery; a fact they would recognise.
4. One sentence: availability (notice period) and a plain ask.

## Rules
- No "I am excited to apply". No adjectives about yourself. Numbers over adjectives.
- Never claim knowledge of internal details you do not have.
- British spelling. Sign with the user's name (from `profile/identity.yaml`) and LinkedIn link.

## Output
`applications/<job_id>/cover.md` with two versions: `## Form field` and `## Outreach note`.
