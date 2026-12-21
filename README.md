# FMScouter

Based on the python evaluation script created by https://www.youtube.com/@squirrel_plays_fof4318

Requires **Python 3.12**. Create/activate the venv, then install deps:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Tests

```bash
pip install -r requirements-dev.txt
python scripts/run_coverage.py
```

Prints a package coverage table for `scoring`, `services`, and `config` (Dash `pages/` and `components/` are omitted) and writes `htmlcov/index.html`. GitHub Actions runs the same command on push/PR, posts the table on the job summary, and uploads the HTML report as an artifact.

How the scorer, role groups, packs, and naming are wired: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

Code layout: `pages/` (routes), `components/` (shared UI), `scoring/` (parse/score), `services/` (packs/settings), `config/` (data).

If you publish the site, the in-app legal pages are `/privacy`, `/terms`, `/cookies`, and `/disclaimer` (index at `/legal`). They describe host-side upload storage, session browser storage, and third-party font/CSS/icon requests.

## Role scores

FM26 roles, with each role tagged IP, OOP, or GK.

1. Run the app: `python app.py`
2. Open http://127.0.0.1:8050
3. Upload an FM **attribute** CSV (semicolon or comma). A stats-only export will be rejected.
4. Pick roles to score. Reset defaults loads SKP, BCB, WB, CM, CHM, IF.
5. Filter with position cards, foot, eligible, age, and min score, then download a scored CSV.
6. Open **Role configs** to view and edit each role’s key (×5), preferred (×3), and useful (×1) attributes. Clicks cycle Off → Key → Preferred → Useful. **Clear this role** blanks its attributes. **Reset** reloads the role from the selected config. **Save** writes a named config (Built-in is read-only). **New config** creates a file that is either a copy of the selected config or a blank slate. Use **Positions** chips to assign a role to multiple buckets (Inside Winger is Wide midfielders and Wingers by default). Pick the same config file on Role scores to score with it.
