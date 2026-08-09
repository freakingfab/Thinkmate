# ThinkMate Backend

The ThinkMate backend is a Python 3.11+ FastAPI service split into two cleanly
separated concerns:

- **`app/learning_engine`** — the deterministic pedagogical core (the product).
  Owns all learning strategy: users, the learning loop, hint selection, and
  answer evaluation. Pure, testable Python with no dependency on the AI Module.
- **`app/ai_module`** — the isolated, provider-agnostic natural-language layer.
  Intent detection, safety filtering, hint phrasing, open-ended/explanation
  evaluation, and output validation. Reaches the LLM only through the
  `LlmProvider` protocol so the model is replaceable.

Shared enums and (later) domain models live in **`app/domain`**.

## Project layout

```
backend/
  pyproject.toml            # dependencies + pytest/hypothesis/ruff config
  app/
    main.py                 # FastAPI app factory + entry point
    config.py               # Pydantic settings (DB URL, LLM timeout, auth)
    domain/
      enums.py              # HintLevel, LearningMode, SessionResult, ...
    learning_engine/
      user/                 # parent auth + child profiles
      learning/             # session/attempt orchestration
      hint_engine/          # deterministic hint-level selection
      evaluation/           # deterministic-first answer evaluation
    ai_module/              # isolated, provider-agnostic AI layer
  tests/                    # pytest + Hypothesis
```

## Setup

Requires Python 3.11 or newer.

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Running

```bash
# Development server (http://127.0.0.1:8000, health at /health)
thinkmate
# or
uvicorn app.main:app --reload
```

Configuration is read from environment variables prefixed with `THINKMATE_`
(optionally a local `.env` file). See `app/config.py` for available settings.

## Testing

```bash
cd backend
pytest
```

Hypothesis profiles are registered in `tests/conftest.py`. Select one with:

```bash
HYPOTHESIS_PROFILE=ci pytest
```
