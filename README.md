# 🧭 jobsearch-os

**Your own AI-run job-search pipeline — on your laptop, in your agent, with your data.**

Every day it scans job boards, scores new roles against *your* targets, and for the
strong matches builds a tailored CV plus drafted application answers — then runs the
*other side's* AI screener over your CV before you apply. You review and hit send.

> 🔒 **Local & private** — nothing of yours ever leaves your machine.
> 💸 **Zero AI cost** — your own coding agent does the thinking; no API keys, no bills.
> 🤖 **Bring your own agent** — works with any capable AI coding agent.

```
scan ─▶ score ─▶ tailor ─▶ screen (adversarial) ─▶ apply (you approve) ─▶ prep ─▶ follow-up
               ▲                                  │
               └────────────── fix list (≤3 loops) ◀──┘
```

---

## 🚀 Getting started

### 1 · Bring an AI coding agent

This runs inside an **AI coding agent** — any LLM-powered tool that can read your
project and run commands for you. It's agent-agnostic:

| Agent | How it works here |
|---|---|
| **Claude Code** | ✅ First-class — slash commands + `CLAUDE.md` work out of the box |
| **Codex** | ✅ First-class — reads `AGENTS.md` and the same command files |
| **Cursor · Gemini CLI · Aider · others** | ✅ Point the agent at the Markdown command files in `.claude/commands/` (or `prompts/`) and ask it to follow them |

Any agent that can read your repo and run shell commands will do — the "commands" are
just Markdown recipes, and the engine is plain Python. Installing your agent once is the
only genuinely technical step; after that, you talk to it in plain language.

### 2 · Make your copy

Click **"Use this template" → "Create a new repository"** to get your own **private**
copy, then open it in your agent.

### 3 · Run three commands

| | |
|---|---|
| 🛠️ **`/setup`** | Creates the local database and config, checks your Python. Just answer the prompts. |
| 👤 **`/onboard`** | Interviews you about your background and targets (point it at your CV), then writes your profile. *Nothing is invented — every claim traces to what you tell it.* |
| ☀️ **`/morning`** | From then on, run this to see what's new, scored, and ready to tailor. |

> 💡 Not using slash commands? Just ask your agent in plain English —
> *"follow `setup.md`"*, *"run the onboarding in `onboard.md`"*, and so on.

---

## 🧰 The full pipeline

| Command | What it does |
|---|---|
| 🔍 `/scan` | Fetch new postings → score → shortlist |
| 🧭 `/discover <company>` | Find and add a company's free job board |
| ✍️ `/tailor <job_id>` | Build a traceable CV + drafted answers from your evidence |
| 🛡️ `/screen <job_id>` | Adversarial recruiter + ATS simulation with an integrity gate |
| 💌 `/cover <job_id>` | Short cover note / outreach message |
| 📮 `/apply <job_id>` | Prepare the ready package (optionally pre-fill the form) — **never auto-submits** |
| 🎤 `/prep <job_id>` | Interview brief, likely questions, mock interview |
| 📋 `/digest` | What to do today: approvals, follow-ups, tailoring |
| 🔁 `/followup` | Draft follow-ups for applications gone quiet |
| ☀️ `/morning` | The daily run, on demand |
| 📊 `/dashboard` | Render a static HTML view of your pipeline (optional) |

---

## ⚙️ Optional features

Both are off by default (tuned for a non-technical user). Just ask your agent in plain
language — it flips the switch in `config/settings.yaml` for you:

- 🖊️ **Browser pre-fill** — `/apply` fills the application form before you submit.
  **Nothing is ever auto-submitted** — you always press the final button.
- 📊 **Dashboard** — a visual view of your pipeline. The default *static* mode is a
  self-contained HTML page (zero install); an advanced *live* mode runs a full web app.

---

## 🧱 The ground rules (always on)

- ✅ **Never invents experience** — every CV bullet traces to your evidence bank.
- ✅ **Never auto-submits** — it prepares the package; you review and apply.
- ✅ **Your data stays local** — no server, no shared store, no accounts.
- ✅ Two-page CVs · International English · no photo, date of birth, or nationality.

---

## 🗂️ Where things live

| Path | What |
|---|---|
| `profile/evidence.yaml` | **The only source of CV claims** — add achievements here, never in a CV directly |
| `profile/identity.yaml` | Contact, work authorisation, standard form answers |
| `profile/example/` | A fictional sample profile showing the expected shape |
| `config/targeting.yaml` | Your roles, locations, filters, thresholds, exclusions |
| `config/companies.yaml` | Job-board tokens to poll |
| `config/settings.yaml` | Optional feature toggles |
| `prompts/*.md` · `.claude/commands/*.md` | The recipes your agent follows |
| `tracker.db` | SQLite: jobs, applications, events |

---

<p align="center"><sub>Runs on any OS · nothing always-on · your laptop · your agent · your data</sub></p>
