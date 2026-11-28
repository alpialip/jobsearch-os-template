Find and add a free ATS job board for `$ARGUMENTS` (a company name or a careers-page URL), following `prompts/discover.md`.

Short version:
1. Infer the likely vendor + token (from the careers URL, or by web search).
2. **Verify before writing** — run:
   `python -c "import sys;sys.path.insert(0,'scripts');from vendors import verify_board;print(verify_board('<vendor>','<token>'))"`
   Only proceed if it prints `ok=True`.
3. On success, append `- {company: "<Name>", token: "<token>"}` to the matching vendor section of `config/companies.yaml`.
4. Report what you added (vendor, token, posting count), or that no public board was found.

Never add a token `verify_board` did not confirm.
