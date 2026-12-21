# DesvíoLab

> English summary for readers outside the project. The Spanish [`README.md`](README.md) is the main guide, and [`CLAUDE.md`](CLAUDE.md) is the single source of truth for equations, parameters and assumptions. If anything here disagrees with them, they win.

[![CI](https://github.com/ImSebass/DesvioLab/actions/workflows/ci.yml/badge.svg)](https://github.com/ImSebass/DesvioLab/actions/workflows/ci.yml)

**Live site:** https://imsebass.github.io/DesvioLab/ · **API health:** https://desviolab-api.onrender.com/api/salud (free Render plan; the first request can take up to a minute while it wakes up)

## Problem

Road closures on mountain corridors stretch the transit time of perishable food and can get a load rejected at destination. When a refrigerated truck on the Cúcuta → Pamplona → Bucaramanga corridor (200 km, Colombia) hits a disruption, the carrier can wait or divert to a secondary market (Pamplona) that pays less.

DesvíoLab is a simulation model that asks **when diverting pays off, and for which products**, and separates two effects that are usually mixed up: the value of the *information* a decision uses and the value of the *human* who makes it. It is a research project at Universidad de Pamplona, with a paper draft in `docs/04_resultados_articulo/`.

## What it compares

| Strategy | Decision rule |
|---|---|
| E1 · rigid | Never diverts |
| E2 · rules (Industry 4.0) | Diverts when estimated quality drops below 0.75 |
| E2R · rules + road report | Same automation, using the reported closure duration and the agent's expected-value rule, no human |
| E3 · human–AI (Industry 5.0) | An agent recommends, an operator decides, with a dynamic trust model |

Products: strawberry, lettuce, beef and chicken. Scenarios D0–D4 (road disruptions and cold-chain failure).

## Architecture

```mermaid
flowchart LR
    subgraph core["sim_core (Python)"]
        M[System dynamics model<br/>RK4 integrator + events] --> S[Strategies E1 · E2 · E2R · E3]
        S --> A[Agents: rule-based surrogate<br/>optional LLM]
        S --> MC[Monte Carlo + statistics<br/>Friedman, Wilcoxon-Holm]
    end
    MC --> X[scripts/correr_experimentos.py<br/>factorial design, figures]
    X --> D[(web/public/data<br/>exported JSON)]
    core --> API[FastAPI · sim_core.api]
    API -->|/api/*| W[React + TypeScript + Vite<br/>Panel · Seguimiento · Experimentos · Sala IA · Modelo]
    D -->|fallback when the API sleeps| W
    W --> P[GitHub Pages]
    API --> R[Render free plan]
```

## Technical decisions

- **Reproducibility first.** Base seed 42, replicate `r` uses seed `42 + r` across all strategies (common random numbers). `requirements.lock` pins the reference environment, and `docs/04_resultados_articulo/datos/metadatos.json` records the commit and library versions used for each result set.
- **The AI explains, it does not decide.** The Sala IA assistant only sees what the operator knows at the moment of the pending decision, and falls back to templates when no provider is configured. Monte Carlo runs always use the rule-based surrogate agent.
- **Guardrails on every LLM answer.** The decision agent (`sim_core/agent_llm.py`) runs at temperature 0 with a SHA-256 cache, validates the JSON output against a typed contract, retries once and then falls back to the rule-based surrogate, logging each call as JSONL. The assistant (`sim_core/asistente.py`) neutralizes prompt delimiters in the user question and checks each reply deterministically before showing it: every cited field must exist in the context, every number must match a context value at its displayed precision, and any stated recommendation must match the agent's. A reply that fails is replaced by a template. Covered by `tests/test_asistente.py`, `tests/test_agente.py` and `tests/test_sala_ia_cl.py`.
- **Honest calibration reporting.** The surrogate agent was checked against a real LLM (T-49) and agreed on 7 of 15 cases (κ = 0), below the 80 % bar, so it is *not* validated as a replacement for that LLM. The README says so.
- **Safe public API.** No authentication, so the server rejects `usar_llm=true` unless explicitly enabled, limits request rate (429), body size (413) and concurrent simulations (503), and requires a server-issued session for decisions.
- **Privacy by default.** Chat logs store SHA-256 fingerprints and lengths, not the text, unless research mode is turned on. API keys never reach the code, logs or exported JSON.

## Project structure

| Folder | Contents |
|---|---|
| `sim_core/` | Simulator: model, integrator, strategies, agents, Monte Carlo, statistics, FastAPI app |
| `tests/` | pytest verification and validation suite (mass balance, convergence, extremes, API, contracts) |
| `scripts/` | Experiment runner, decision-frontier explorer, `simulink/` block-diagram script (MATLAB, not yet run) |
| `web/frontend/` | Vite + React + TypeScript site, Vitest unit tests, E2E scripts in `e2e/` |
| `docs/` | PRISMA review, mathematical model, HITL architecture, results and paper draft; Linux setup guide in `GUIA_LINUX.md` |
| `auditoria/` | Audits, backlog, QA plan and conventions |

## Run it locally

Requires Python 3.11+ and Node.js 22.12+.

```bash
./scripts/preparar_linux.sh              # Linux, macOS, WSL: .venv, Python and web dependencies, .env
source .venv/bin/activate
python -m pytest -q

uvicorn sim_core.api:app --reload --port 8000   # terminal 1
npm --prefix web run dev                        # terminal 2: http://127.0.0.1:5173, proxies /api to :8000
```

One run from Python:

```python
from sim_core.contracts import ConfigCorrida
from sim_core.simulate import simular

r = simular(ConfigCorrida(producto="fresa", escenario="D3", estrategia="E3", semilla=42, replica=0))
print(r.estado, r.indicadores.valor_recuperado_pct, r.indicadores.desperdicio_pct)
```

Reproduce the report: `python scripts/correr_experimentos.py` (factorial 4 strategies × 5 scenarios × 4 products × 30 replicates, about 25 minutes).

## Quality

- CI on every push and pull request: Python (ruff, ruff format, pytest without slow tests, result comparison) and web (typecheck, lint, Vitest, build). A manual “scientific validation” workflow runs the full convergence grid.
- External audit merged on 2026-12-12 (PR #1): 770 pytest cases passing, 9 skipped; 86/86 Vitest; regression fingerprints unchanged. Details in `auditoria/integral_duet/`.

## Results

See `docs/04_resultados_articulo/informe_final.md` and the paper draft for the measured results and their limits. This summary intentionally does not restate figures so it never drifts from the source.

## Stack

Python 3.11 · NumPy · SciPy · pandas · statsmodels · matplotlib · FastAPI · Uvicorn · React · TypeScript · Vite · Vitest · GitHub Actions · GitHub Pages · Render
