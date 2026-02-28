.PHONY: setup dev test migrate deploy export-data analyze visualize clean

# ── Local setup ───────────────────────────────────────────────────────────────

setup:
	python3.11 -m venv .venv
	.venv/bin/pip install --upgrade pip
	.venv/bin/pip install -r requirements.txt
	cp -n .env.example .env || true
	@echo "Setup complete. Edit .env before running."

dev:
	.venv/bin/uvicorn app.main:app --reload --port 8000

# ── Database ──────────────────────────────────────────────────────────────────

migrate:
	.venv/bin/alembic upgrade head

migrate-create:
	@read -p "Migration name: " name; \
	.venv/bin/alembic revision --autogenerate -m "$$name"

# ── Testing ───────────────────────────────────────────────────────────────────

test:
	.venv/bin/pytest tests/ -v

# ── Heroku deployment ─────────────────────────────────────────────────────────

deploy:
	git push heroku main

heroku-migrate:
	heroku run alembic upgrade head

heroku-logs:
	heroku logs --tail

# ── Data export ───────────────────────────────────────────────────────────────

export-data:
	@echo "Downloading data from admin endpoint..."
	curl -u admin:$${ADMIN_PASSWORD} https://$${HEROKU_APP_NAME}.herokuapp.com/admin/export/csv \
		-o data/raw/export_$$(date +%Y%m%d_%H%M%S).csv
	@echo "Done."

# ── Analysis ──────────────────────────────────────────────────────────────────

analyze:
	.venv/bin/python analysis/01_clean_exclusions.py
	.venv/bin/python analysis/02_descriptives.py
	.venv/bin/python analysis/03_mixed_effects.py
	.venv/bin/python analysis/04_mediation.py

visualize:
	.venv/bin/python analysis/05_visualize.py

# ── Cleanup ───────────────────────────────────────────────────────────────────

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete 2>/dev/null || true
	find . -name ".DS_Store" -delete 2>/dev/null || true
