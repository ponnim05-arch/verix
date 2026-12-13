PY := . .venv/bin/activate &&
.PHONY: up down check check-api check-web contract e2e shots eval-pilot eval-full eval-ablation figures setup episodes learn

setup:
	python3 -m venv .venv && $(PY) pip install -e "apps/api[dev]" && cd apps/web && npm ci

up:
	docker compose up --build

down:
	docker compose down

check: check-api check-web

check-api:
	$(PY) cd apps/api && ruff check . ../../eval && PYTHONPATH=../.. mypy app ../../eval && pytest -q

check-web:
	cd apps/web && npm run typecheck && npm run lint && npm test

contract:
	$(PY) cd apps/api && python -m app.contract_export
	cd apps/web && npx openapi-typescript ../../packages/contract/openapi.json -o ../../packages/contract/types.ts
	@git diff --exit-code packages/contract || (echo "Contract drift: commit regenerated files" && exit 1)

e2e:
	cd apps/web && npm run e2e

shots:
	cd apps/web && npx playwright test tests/e2e/shots.spec.ts --trace off

eval-pilot:
	$(PY) cd apps/api && PYTHONPATH=../.. python -m eval.runners.pilot

eval-full:
	$(PY) cd apps/api && PYTHONPATH=../.. python -m eval.runners.full

eval-ablation:
	$(PY) cd apps/api && PYTHONPATH=../.. python -m eval.runners.ablation

figures:
	$(PY) cd apps/api && PYTHONPATH=../.. python -m eval.runners.figures

episodes:  # recovery episodes on the train and dev splits (never test) for the System D models
	$(PY) cd apps/api && PYTHONPATH=../.. python -m eval.learning.episodes --split train && PYTHONPATH=../.. python -m eval.learning.episodes --split dev

learn:  # train the diagnosis classifier and the bandit policy on train; check on dev; writes eval/models/
	$(PY) cd apps/api && PYTHONPATH=../.. python -m eval.learning.learn
