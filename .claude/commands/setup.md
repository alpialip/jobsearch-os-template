Stand the pipeline up for the first time. You are walking a non-developer through it, so keep every instruction plain and do one thing at a time.

1. Run `python scripts/setup.py` and read its report. It creates `.env` (from `.env.example`) if missing, creates `tracker.db` with its tables, checks the Python version, and lists any missing Python packages. It never overwrites an existing `.env` or wipes the database, so it is safe to re-run.

2. If the report says Python is below 3.10, tell the user they need a newer Python before continuing, and stop.

3. The one step the script cannot do for them is the Python environment and packages. If `missing_deps` is non-empty, walk them through creating and activating a virtual environment, then installing requirements, with the commands for their OS:
   - macOS / Linux:
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     pip install -r requirements.txt
     ```
   - Windows (PowerShell):
     ```bash
     python -m venv .venv
     .venv\Scripts\Activate.ps1
     pip install -r requirements.txt
     ```
   (If they prefer `uv`, `uv venv` then `uv pip install -r requirements.txt` works too.)

4. Re-run `python scripts/setup.py` and confirm `missing_deps` is now empty. If a package still fails, read the error with them and resolve it before moving on.

5. Explain the two optional toggles in `config/settings.yaml`, both off by default and fine to leave off: `apply.browser_prefill` (whether `/apply` opens and pre-fills the application form in a browser) and `dashboard.enabled` (whether a static HTML dashboard is generated). They can turn these on later.

6. Tell them setup is done and that the next step is `/onboard`, which fills in their profile so scanning and tailoring work for them.

Do not run `/scan` or any other command here. Stop after confirming setup is clean.
