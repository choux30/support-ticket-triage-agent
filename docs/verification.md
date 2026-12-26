# Verification and operator notes

## Local evidence

| Check | Result |
| --- | --- |
| Empty PostgreSQL 16 database | Applied migration twice. Loaded 1,200 reports and found groups of 40, 12 and 5. |
| Python 3.12 | 188 tests passed against disposable PostgreSQL, including the 144 labeled examples. Two dependency deprecation warnings came from AnyIO and Starlette test adapters. |
| Frontend | Five Playwright and unit tests passed on Chromium against FastAPI. Four passed on the standalone file. The server-only writer test skips offline. |
| Accessibility | Axe found zero violations on the queue, ticket detail, clusters, metrics, registries and import reader views. Checked keyboard opening, dismissal and search. Inspected 1370 × 930 and 390 × 844 layouts. |
| Static checks | Ruff, mypy, TypeScript and Prettier passed. |
| Outstanding | Manual VoiceOver, browser zoom, physical iPhone testing, independent label review, paid planner evaluation, Docker Compose execution and hosted demo deployment. Check GitHub Actions for remote verification. |

The results refer to version 1.0 and the pinned replay. Automated checks do not certify accessibility. Docker was unavailable in the build environment. The PostgreSQL, FastAPI and client processes were exercised directly.

## Native development

Use Node 22 or 24, Python 3.12 and an empty local PostgreSQL 16 database. Run these commands from the repository root with DATABASE_URL already exported for that database.

```sh
sh setup.sh
set -a
. ./.env
set +a
python3 -m venv .venv
. .venv/bin/activate
cd backend
python -m pip install -e '.[dev]'
python -m seeds.load --export
python -m app.services.evaluation
cd ../frontend
npm ci
npm run check
npm run lint
npm run build
cd ../backend
python -m uvicorn app.main:app --no-access-log
```

The default native URL is http://127.0.0.1:8000. The seed export produces a local snapshot for the frontend build. Use a fresh database, without any imports or edits, to generate the standalone HTML. The snapshot is excluded from Git. The included HTML also works directly without these steps.

For backend tests point DATABASE_URL at a **separate, empty, disposable database**. Tests persist records and promote a sample correction. Run from backend.

```sh
ruff check app seeds tests
ruff format --check app seeds tests
mypy app seeds
python -m pytest -q
```

For the full UI suite, use another terminal with WRITER_KEY exported from .env and a fresh seeded instance. The writer test records draft acceptance and imports one sample row.

```sh
cd frontend
npx playwright install chromium
DEMO_URL=http://127.0.0.1:8000 npm test
```

Omit DEMO_URL to run the offline checks after generating the standalone file. The GitHub workflow provisions separate demo and test databases.

## API and review

The interactive API reference at /docs lists endpoints and request models. Supply X-API-Key with a reader or writer key. The synthetic reader key is available through GET /session. The local writer key is only supplied through the environment. JSON and CSV imports require subject, body and created_at columns. At least one text field must contain text. Use ISO 8601 timestamps with an offset. Optional fields are channel, customer_tier, language_tag and opaque external_ref. A repeated reference is skipped even if the body differs. Without one, the canonical input determines identity.

A correction creates an override ID. Inspect the before and after values in GET /audit and the revised trace in GET /tickets/{id}. After human review, POST /overrides/{id}/promote with {"reviewed":true}. This adds a redacted example to the next API evaluation without modifying policy. Run POST /eval-runs with {"path":"baseline"} and refresh Metrics. Version and gate results are retained in eval_runs.

## Optional planner experiment

Use synthetic data only. Set PLANNER_URL to the full URL of an operator-approved chat completions endpoint supporting JSON output. Configure PLANNER_MODEL and PLANNER_KEY privately. INPUT_PER_M and OUTPUT_PER_M are optional dollar prices per million tokens. Missing prices or token usage mean cost is unavailable. Restart the process after configuration. Only a deliberately initiated planner evaluation uses the provider. The interactive queue always uses rules.

POST /eval-runs with {"path":"planner"} can make 182 calls for the base fixtures, plus one per promoted case. The 144 main examples, 24 fairness inputs and 14 duplicate inputs run serially. The cost numerator covers only the main classification set and promoted records. Pair checks are extra provider spend. Refresh Metrics to compare the latest runs. Use the same promoted set for both runs. The score report includes content-free usage events, gate outcomes and mismatched case numbers. Invalid planner outputs and unavailability fail the validity gate. No real provider call was made during verification.

## Hosted demo review

Before hosting a demo, verify CI and repeat the reader tour without a writer key. Only a clean static snapshot should be shared as a read-only demo. Inspect the hosted cold start if deploying a backend. No public deployment or résumé action is part of this local build.
