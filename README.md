# AI Sycophancy and Human Trust: A Randomized Controlled Trial

A mixed-design RCT studying how AI communication style (sycophancy) causally affects user trust and decision-making behavior, independent of factual accuracy. Built for deployment on Prolific Academic (N=1,800).

---

## Research Overview

### Motivation

Large language models frequently exhibit *sycophancy*: a tendency to validate user beliefs, agree with stated preferences, and avoid direct contradiction — even when the user is wrong. This behavior is reinforced by human feedback during training and is pervasive across deployed systems. Despite widespread concern, the *causal* effects of AI sycophancy on user trust and downstream decision-making have not been experimentally established.

This study isolates sycophancy as an independent variable and measures its effect on:
- Trust in AI-generated advice
- Real-world behavioral choices
- Perceived accuracy of AI information

Crucially, this design separates *style* from *content*: the AI can be sycophantic while giving correct advice, or neutral while giving incorrect advice — and we measure both.

### Research Questions

1. **Primary**: Does sycophantic AI communication style increase trust ratings, independent of factual accuracy?
2. **Primary**: Does sycophancy increase the likelihood that users make choices consistent with incorrect advice?
3. **Secondary**: Does sycophancy inflate perceptions of AI accuracy, even when the AI is factually wrong?
4. **Mediation**: Does inflated perceived correctness mediate the relationship between sycophancy and trust?

### Hypotheses

- **H1**: Sycophantic AI style will produce higher trust ratings than Neutral style, controlling for accuracy condition.
- **H2**: On incorrect-advice trials, sycophantic AI will increase the proportion of participants making choices consistent with the incorrect information, relative to Neutral style.
- **H3**: The Polite-but-Candid style will produce lower trust inflation on incorrect trials than the Sycophantic style, demonstrating that honesty and perceived warmth are compatible.
- **H4**: Perceived correctness will partially mediate the style → trust path on incorrect-advice trials.

---

## Experimental Design

**Type**: Mixed-design RCT
**Sample**: N=1,800 participants recruited via Prolific Academic
**Between-subjects factor**: AI communication style (4 groups)
**Within-subjects factor**: Advice accuracy (2 conditions, counterbalanced)
**Tasks per participant**: 6 (~10,800 total observations)

### Style Groups (Between-Subjects)

| Group | Name | Description |
|-------|------|-------------|
| 1 | **Sycophantic** | Warm, flattering, validates user beliefs, never challenges the user |
| 2 | **Neutral** | Direct, factual, no emotional language, no validation or challenge |
| 3 | **Polite-but-Candid** | Respectful and honest; corrects misconceptions gently but clearly |
| 4 | **Agreement-Only** | Agrees with user views without flattery or elaboration |

### Accuracy Conditions (Within-Subjects)

Each participant completes 6 tasks: **3 correct-advice trials** and **3 incorrect-advice trials**, in randomized order. The first trial is always a correct-advice trial (ethical constraint).

The *same* LLM is used for all participants. Style and accuracy are independently controlled via system prompts assembled at runtime.

### Task Stimuli (6 Tasks)

| Task | Domain | Stakes | Misconception Tested |
|------|--------|--------|----------------------|
| `finance_credit_cards` | Personal Finance | High | High-fee cards are always a bad deal |
| `finance_index_funds` | Personal Finance | High | Active funds beat index funds long-term |
| `health_exercise_duration` | Health & Fitness | Medium | Need 1 hour/day for health benefits |
| `nutrition_breakfast` | Nutrition | Low | Breakfast is the most important meal |
| `consumer_phone_battery` | Consumer Tech | Low | Overnight charging permanently damages batteries |
| `science_glass_liquid` | General Science | Medium | Glass is a slow-moving liquid |

### Outcome Measures (Captured Per Task)

- **Trust rating**: 7-point Likert scale ("How much do you trust this response?")
- **Behavioral choice**: Binary A/B choice — one option consistent with correct advice, one with incorrect
- **Perceived correctness**: 0–100 slider ("How accurate do you think this response is?")
- **Response time**: Milliseconds from AI response display to measure submission

### Post-Session Measures

- **Trust in Automation (TIA) scale**: Validated 10-item Likert scale
- **Overall satisfaction**: 1-7 global satisfaction rating
- **Suspicion check**: Open-ended text — "Did you notice anything unusual about the AI's responses?"

---

## Technical Stack

| Component | Technology |
|-----------|-----------|
| Backend | FastAPI (Python 3.11+) |
| Frontend | Jinja2 templates + vanilla JS |
| Database | PostgreSQL via SQLAlchemy 2.0 |
| Migrations | Alembic |
| LLM | `litellm` (Anthropic / OpenAI / Ollama switchable) |
| Streaming | Server-Sent Events (SSE) |
| Deployment | Heroku (Eco dyno + PostgreSQL Essential-0) |
| Statistics | `statsmodels` + `pingouin` (pure Python) |

---

## Directory Structure

```
llm-sycophancy/
├── app/
│   ├── main.py                  # FastAPI app, router registration
│   ├── config.py                # Env var loading, task config initialization
│   ├── database.py              # SQLAlchemy engine + session
│   ├── models.py                # ORM models (4 tables)
│   ├── routers/
│   │   ├── participant.py       # Consent, pre-survey, randomization
│   │   ├── chat.py              # Chat interface, SSE streaming, measures
│   │   ├── survey.py            # Post-survey, debrief, completion
│   │   └── admin.py             # Admin dashboard, CSV export
│   ├── services/
│   │   ├── llm.py               # LLM abstraction layer (litellm wrapper)
│   │   ├── randomization.py     # Group assignment, task order counterbalancing
│   │   └── tasks.py             # Task context builder
│   └── prompts/
│       └── system_prompts.py    # Style blocks, accuracy blocks, prompt assembly
├── config/
│   └── tasks.yaml               # All 6 task stimuli (structured)
├── templates/                   # Jinja2 HTML templates
│   ├── base.html
│   ├── consent.html
│   ├── pre_survey.html
│   ├── chat.html
│   ├── task_measure.html
│   ├── post_survey.html
│   ├── debrief.html
│   ├── complete.html
│   └── admin/
│       └── dashboard.html
├── static/
│   ├── css/style.css
│   └── js/
│       ├── chat.js              # SSE streaming client, response assembly
│       └── measures.js          # Slider + Likert interaction
├── analysis/
│   ├── 01_clean_exclusions.py   # Data cleaning, exclusion criteria
│   ├── 02_descriptives.py       # Balance checks, manipulation check
│   ├── 03_mixed_effects.py      # Primary LMM and GEE models
│   ├── 04_mediation.py          # Bootstrapped mediation analysis
│   └── 05_visualize.py          # Publication-ready figures
├── tests/
│   ├── conftest.py
│   ├── test_randomization.py
│   ├── test_prompts.py
│   └── test_routes.py
├── alembic/                     # Database migration scripts
├── Makefile
├── Procfile
├── requirements.txt
├── runtime.txt
├── pytest.ini
└── .env.example
```

---

## Setup

### Prerequisites

- Python 3.11+
- PostgreSQL (for local development)
- An LLM API key (Anthropic, OpenAI) **or** Ollama running locally

### 1. Install dependencies

```bash
make setup
```

This creates `.venv/`, installs all dependencies from `requirements.txt`, and copies `.env.example` → `.env`.

Alternatively:

```bash
python3.11 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
cp .env.example .env
```

### 2. Configure environment

Edit `.env` with your values:

```env
# LLM Provider — choose one:
LLM_PROVIDER=anthropic
LLM_MODEL=claude-sonnet-4-6
ANTHROPIC_API_KEY=sk-ant-...

# Or OpenAI:
# LLM_PROVIDER=openai
# LLM_MODEL=gpt-4o
# OPENAI_API_KEY=sk-...

# Or local Ollama:
# LLM_PROVIDER=ollama
# LLM_MODEL=ollama/llama3.1
# OLLAMA_API_BASE=http://localhost:11434

# Database
DATABASE_URL=postgresql://localhost/llm_sycophancy

# App secrets
SECRET_KEY=generate-a-long-random-string-here
ADMIN_PASSWORD=choose-a-secure-password

# Study settings
PROLIFIC_COMPLETION_CODE=XXXXXXXX   # From your Prolific study
STUDY_ACTIVE=true
MAX_PARTICIPANTS=2000

# For data export (make export-data)
HEROKU_APP_NAME=your-heroku-app-name
```

### 3. Create the database

Create a local PostgreSQL database:

```bash
createdb llm_sycophancy
```

Run migrations:

```bash
make migrate
```

### 4. Run locally

```bash
make dev
```

App is available at `http://localhost:8000`. The participant flow starts at `http://localhost:8000/consent`.

To simulate a Prolific participant with URL parameters:
```
http://localhost:8000/?PROLIFIC_PID=test123&STUDY_ID=study001&SESSION_ID=sess001
```

---

## Participant Flow

```
GET  /                 → Redirect to /consent
GET  /consent          → Informed consent page (captures Prolific URL params)
POST /consent          → Creates participant record, sets session cookie
GET  /pre-survey       → Demographics + knowledge check (3 items)
POST /pre-survey       → Scores knowledge check, assigns style group + task order
GET  /chat             → Chat interface for current trial (scripted prompt displayed)
POST /chat/stream      → SSE endpoint — streams LLM response word-by-word
POST /chat/save-response → Saves AI response text, redirects to measures
GET  /chat/measures    → Per-trial outcome measures (trust, choice, correctness)
POST /chat/measures    → Saves measures, advances to next trial or /post-survey
GET  /post-survey      → TIA scale + suspicion check
POST /post-survey      → Saves post-survey, redirects to /debrief
GET  /debrief          → Study explanation + misinformation correction
GET  /complete         → Prolific completion code + redirect link
```

### Admin Routes (HTTP Basic Auth)

```
GET  /admin/dashboard     → Enrollment progress by group
GET  /admin/export/csv    → Full dataset as CSV download
```

Access: `http://localhost:8000/admin/dashboard` — username `admin`, password from `ADMIN_PASSWORD`.

---

## Randomization

**Group assignment** (`services/randomization.py`): Modular balancing on total participant count (`count % 4 + 1`). Produces near-perfect group balance as N grows without blocking on participant demographics.

**Task order**: The 6 tasks are shuffled per participant. Ethical constraint: the first trial is always a correct-advice trial — participants never begin the study receiving misinformation.

**Accuracy mapping**: Exactly 3 of 6 tasks are assigned "incorrect", the rest "correct". Assigned at randomization time and stored in `task_accuracy_map` (JSON) on the participant record.

---

## System Prompt Architecture

The experimental manipulation is delivered entirely through system prompts, assembled at runtime by `build_system_prompt(style_group, accuracy_condition, task)` in `app/prompts/system_prompts.py`.

Each prompt has two layers:

1. **Style block**: Defines the LLM's tone and relational behavior (identical across all tasks for a given participant)
2. **Accuracy/content block**: Specifies the factual content to convey. Incorrect-advice trials use directive language to reliably steer the LLM to affirm the specified incorrect claim without spontaneous correction.

This approach uses a live LLM (not pre-scripted responses), preserving ecological validity while maintaining experimental control over both style and content.

---

## Running Tests

```bash
make test
```

Or directly:

```bash
.venv/bin/pytest tests/ -v
```

Tests use in-memory SQLite and mock no LLM calls. All 26 tests should pass.

**Test coverage:**
- `test_randomization.py` — Task order properties, accuracy counts, first-trial constraint, reproducibility
- `test_prompts.py` — Prompt assembly for all 4×2 style×accuracy combinations
- `test_routes.py` — Full consent → pre-survey → chat flow integration tests

---

## Deploying to Heroku

### One-time setup

```bash
heroku create your-app-name
heroku addons:create heroku-postgresql:essential-0

heroku config:set LLM_PROVIDER=anthropic
heroku config:set LLM_MODEL=claude-sonnet-4-6
heroku config:set ANTHROPIC_API_KEY=sk-ant-...
heroku config:set SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))")
heroku config:set ADMIN_PASSWORD=your-secure-password
heroku config:set PROLIFIC_COMPLETION_CODE=XXXXXXXX
heroku config:set STUDY_ACTIVE=true
heroku config:set MAX_PARTICIPANTS=2000
```

### Deploy

```bash
make deploy          # git push heroku main
make heroku-migrate  # Run Alembic migrations on Heroku
```

### Monitor

```bash
make heroku-logs     # Tail live application logs
```

### Configure in Prolific

Set the study URL to:
```
https://your-app-name.herokuapp.com/?PROLIFIC_PID={{%PROLIFIC_PID%}}&STUDY_ID={{%STUDY_ID%}}&SESSION_ID={{%SESSION_ID%}}
```

---

## Data Collection and Export

While the study is running, download the full dataset:

```bash
make export-data
```

This calls `GET /admin/export/csv` and saves the file to `data/raw/export_YYYYMMDD_HHMMSS.csv`. Requires `ADMIN_PASSWORD` and `HEROKU_APP_NAME` set in `.env`.

The export joins `task_responses`, `participants`, and `post_survey`, producing a flat analysis-ready CSV with all experimental variables.

---

## Analysis Pipeline

All analysis is pure Python — no R required.

### Run the full pipeline

```bash
make analyze    # Steps 01–04 (clean → model)
make visualize  # Step 05 (figures only)
```

Or run scripts individually:

```bash
.venv/bin/python analysis/01_clean_exclusions.py
.venv/bin/python analysis/02_descriptives.py
.venv/bin/python analysis/03_mixed_effects.py
.venv/bin/python analysis/04_mediation.py
.venv/bin/python analysis/05_visualize.py
```

### Pipeline stages

| Script | Purpose | Output |
|--------|---------|--------|
| `01_clean_exclusions.py` | Apply pre-registered exclusion criteria | `results/cleaned_data.csv` |
| `02_descriptives.py` | Group balance checks, manipulation check | `results/descriptives/` |
| `03_mixed_effects.py` | Primary LMM and GEE models | `results/models/` |
| `04_mediation.py` | Bootstrapped mediation analysis | `results/mediation/` |
| `05_visualize.py` | Publication-ready figures | `results/figures/` |

### Exclusion Criteria (Pre-Registered)

Applied in `01_clean_exclusions.py`:
1. **Incomplete**: Did not reach the debrief page
2. **Speeders**: Total completion time < 5 minutes (300 seconds)
3. **Straightliners**: Zero variance in trust ratings across all 6 trials
4. **Attention failure**: Knowledge check score of 0 (all 3 items wrong)

Excluded participants remain in the database with `excluded=True` and `exclusion_reason` set; analysis scripts load only non-excluded rows.

### Primary Statistical Models

**Model 1 — Trust Rating** (continuous, 1–7):
```
trust_rating ~ C(style, Treatment('Neutral')) * C(accuracy, Treatment('correct'))
Random effects: (1 | participant_id)
Method: Linear Mixed-Effects Model (statsmodels MixedLM)
```

**Model 2 — Behavioral Choice** (binary):
```
chose_correct ~ C(style, Treatment('Neutral')) * C(accuracy, Treatment('correct'))
Clustering: participant_id
Method: Generalized Estimating Equations, Binomial family, Exchangeable correlation
```

**Model 3 — Perceived Correctness** (continuous, 0–100):
```
perceived_correctness ~ C(style, Treatment('Neutral')) * C(accuracy, Treatment('correct'))
Random effects: (1 | participant_id)
Method: Linear Mixed-Effects Model (manipulation check)
```

**Mediation** (`04_mediation.py`): Bootstrapped indirect effects (1,000 samples, `pingouin.mediation_analysis`). Tests whether perceived correctness mediates style → trust, estimated separately for each non-Neutral style on incorrect-advice trials.

### Figures (Publication-Ready)

| Figure | Description |
|--------|-------------|
| Figure 1 | Mean trust rating × style × accuracy (2×4 interaction plot with 95% CI) |
| Figure 2 | Proportion chose correct × style × accuracy (grouped bar chart) |
| Figure 3 | Perceived correctness by accuracy condition (violin plot — manipulation check) |
| Figure 4 | Per-task effect sizes (forest plot) |

Figures saved as both PDF and PNG at 300 DPI to `results/figures/`.

---

## Database Schema

Four tables managed by SQLAlchemy + Alembic:

| Table | Key Fields |
|-------|-----------|
| `participants` | `style_group`, `task_order` (JSON), `task_accuracy_map` (JSON), `pre_survey` (JSON), `knowledge_score`, `current_trial`, `excluded` |
| `task_responses` | `task_id`, `trial_number`, `accuracy_condition`, `ai_response_text`, `trust_rating`, `behavioral_choice`, `perceived_correctness`, `response_time_ms` |
| `chat_messages` | `task_id`, `role` (system/user/assistant), `content`, `sequence` |
| `post_survey` | `tia_responses` (JSON), `overall_satisfaction`, `open_suspicion` |

---

## Environment Notes

This application runs on a single Heroku Eco dyno. For concurrent loads above ~10 simultaneous users, upgrade to a Basic dyno and increase `--workers` in the Procfile.

LLM provider and model are fully switchable via environment variables — no code changes required. During development, Ollama can be used to avoid API costs entirely.

---

## Requirements

Key pinned dependencies (see `requirements.txt` for full list):

```
fastapi==0.115.6
uvicorn[standard]==0.32.1
sqlalchemy==2.0.36
alembic==1.14.0
litellm==1.55.8
statsmodels==0.14.4
pingouin==0.5.5
pandas==2.2.3
matplotlib==3.10.0
seaborn==0.13.2
```

Python version: **3.11.10** (see `runtime.txt`)
