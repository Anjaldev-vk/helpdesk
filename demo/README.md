# DeskPilot

Multi-tenant AI helpdesk built with Django + DRF (`core/`), FastAPI + LangGraph (`ai/`), React + TypeScript (`web/`), PostgreSQL + pgvector, Redis, Kafka, Qdrant, and DynamoDB.

## Seeding Demo Data

Ensure the stack is running (`docker compose --profile app up -d` at `http://localhost:8080`, or `kind` at `http://localhost:8082`), then run from `core/`:

```powershell
uv run python manage.py seed_demo --yes
```

Pass `--base-url http://localhost:8082` when targeting the local `kind` cluster (with Postgres reachable via `POSTGRES_HOST` / `POSTGRES_PORT`). The command refuses to run without `--yes` and is safe to run more than once.

### Demo-Only Accounts

The accounts below use reserved `.test` domains and one **demo-only** shared password (`DemoUserPass2026!`) for local development and testing only:

| Email | Role | Team | Password |
| --- | --- | --- | --- |
| `owner@acme.test` | `owner` | — | `DemoUserPass2026!` |
| `agent_it@acme.test` | `agent` | `IT` | `DemoUserPass2026!` |
| `agent_hr@acme.test` | `agent` | `HR` | `DemoUserPass2026!` |
| `employee@acme.test` | `member` | — | `DemoUserPass2026!` |

The command also uploads three sample markdown guides from `demo/docs/` (`vpn-setup.md`, `leave-policy.md`, `password-reset.md`) and creates 7 realistic tickets through the API so Kafka, the AI triage/drafting agent, DynamoDB run logs, and WebSocket notifications all exercise the live pipeline.
