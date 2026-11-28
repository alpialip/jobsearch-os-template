Show the pipeline dashboard. (`$ARGUMENTS` is ignored.)

First read the feature toggles: run `python scripts/settings.py` and note `dashboard.enabled` and `dashboard.mode`.

- **`dashboard.enabled` is false (the default):** tell the user the dashboard is off and that they can turn it on by asking you to "turn on the dashboard" — you then set `dashboard.enabled: true` in `config/settings.yaml`. Do nothing else.
- **`dashboard.enabled` is true and `dashboard.mode` is `static`:** run `python scripts/render_dashboard.py`. It writes `dashboard.html` — a self-contained page they open in any browser (zero install, works offline). Tell them where it is.
- **`dashboard.enabled` is true and `dashboard.mode` is `live`:** the full web app lives in `dashboard/` and needs a Node/Bun install; point the user there. This is the advanced option.

This only renders a local file — never submit or send anything.
