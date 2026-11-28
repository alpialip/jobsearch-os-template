Onboard the user: build their profile and targeting config by following `prompts/onboard.md`.

Interview the user about their career history and job-search targets, then write
`profile/identity.yaml`, `profile/evidence.yaml`, `profile/master_cv.md`, and
`config/targeting.yaml` — modelling the shape on `profile/example/`. Invent nothing:
every claim must trace to what the user actually gives you.

When the files are written, validate them with `python scripts/profile.py` and
`python scripts/targeting.py`, fix anything they flag, and re-run until both report no
errors. Only then tell the user onboarding is complete and that they can run `/scan`.

Do not submit or send anything — onboarding only writes local files.
