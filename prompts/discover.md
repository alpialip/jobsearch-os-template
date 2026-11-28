# Discover a company's free ATS board

Goal: given a company name or careers-page URL, find whether it publishes jobs on
one of the free ATS feeds this project reads, and if so add it to
`config/companies.yaml` — but only after verifying it.

## Supported vendors and how to spot the token

| Vendor | Public endpoint | Where the token comes from |
|---|---|---|
| greenhouse | `boards-api.greenhouse.io/v1/boards/<token>/jobs` | careers page embeds `boards.greenhouse.io/<token>` or a `greenhouse.io/embed/job_board?for=<token>` script |
| ashby | `api.ashbyhq.com/posting-api/job-board/<token>` | `jobs.ashbyhq.com/<token>` |
| lever | `api.lever.co/v0/postings/<token>?mode=json` | `jobs.lever.co/<token>` |
| workable | `apply.workable.com/api/v1/widget/accounts/<token>?details=true` | `apply.workable.com/<token>` |
| recruitee | `<token>.recruitee.com/api/offers/` | careers page on `<token>.recruitee.com` (even behind a custom domain) |
| smartrecruiters | `api.smartrecruiters.com/v1/companies/<token>/postings` | `jobs.smartrecruiters.com/<token>` |
| personio | `<token>.jobs.personio.de/xml` | careers page on `<token>.jobs.personio.de` |

## Steps

1. **Find the token.**
   - If given a careers URL: open it; inspect the page source and network requests for one of the hosts above. The path segment after the host is usually the token.
   - If given only a company name: web-search e.g. `"<company>" careers (greenhouse OR ashby OR lever OR workable OR recruitee OR smartrecruiters OR personio)` and follow the careers link.
2. **Verify — do not trust a guess.** Run:
   ```
   python -c "import sys;sys.path.insert(0,'scripts');from vendors import verify_board;print(verify_board('<vendor>','<token>'))"
   ```
   Proceed only if the result is `{'ok': True, ...}` with `count >= 1`.
3. **Add it.** Append `- {company: "<Name>", token: "<token>"}` to the `<vendor>:` section of `config/companies.yaml`. If the section does not exist yet, create it. Keep alignment tidy.
4. **Report.** State the vendor, token, and posting count added — or, if nothing verified, say no public board was found and suggest the user check the careers page host.

## Rules

- Never add a token `verify_board` did not confirm `ok=True`.
- Never invent a token or copy one from an unrelated company.
- One company per run unless the user lists several; verify each.
