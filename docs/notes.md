# Retrieval Evaluation Notes

Evaluated against 6 made-up company policy documents (`vpn.md`, `leave.md`, `payroll.md`, `laptop.md`, `password.md`, `expenses.md`) uploaded to organization `1`, using 20 employee-phrased queries in `ai/scripts/eval_retrieval.py`.

## Baseline (`size=800, overlap=150`)

- **top-1:** `18/20`
- **top-3:** `20/20`

### Misses and Why They Happened

1. **`"I forgot my login phrase and can't open my email"`** -> returned `['leave.md', 'password.md', 'vpn.md']` (expected `password.md`)
   - Top chunk (`score=0.5815`) was the short 257-character tail chunk of `leave.md` (`"advance approval. If you wake up unwell... message your manager..."`).
   - Meanwhile, the relevant `password.md` chunk (`score=0.5528`) was 800 characters covering three separate topics (SSO/passphrase policy, account lockouts/inbox access, and YubiKey setup), which diluted the signal for the middle paragraph about being unable to open an inbox.
2. **`"Do I need manager sign-off before booking an expensive flight?"`** -> returned `['leave.md', 'expenses.md', 'leave.md']` (expected `expenses.md`)
   - The same 257-character tail chunk of `leave.md` scored `0.6496` because it repeated `"approval"` and `"manager"`, narrowly beating the 800-character `expenses.md` chunk (`score=0.6487`) whose travel-approval rule was mixed with meal per-diem and missing-receipt rules.

## Experiment: Smaller Chunk Size (`size=400, overlap=80`)

Changed `chunk_text` defaults in `ai/app/embeddings.py` from `size=800, overlap=150` to `size=400, overlap=80`, cleared organization `1` documents, and re-uploaded the same 6 `.md` files.

- **top-1:** `20/20`
- **top-3:** `20/20`

### Takeaway

Reducing chunk size from `800` to `400` kept each chunk focused on a single sub-topic instead of blending three unrelated paragraphs into one vector, eliminating both top-1 misses (`+2/20` on top-1).

## Vector Store (`pgvector` & `qdrant`)

Swappable `VectorStore` abstraction in `ai/app/vector_store.py` (`VECTOR_STORE=pgvector|qdrant`), using one shared `QdrantStore` initialized in FastAPI `lifespan` and read-time verification against Postgres `chunks` so deleted documents can never leak from Qdrant if a delete sync failed while Qdrant was down (`ai/scripts/rebuild_qdrant.py` heals stale/missing points). Note: with only 18 chunks locally, eval timings mainly reflect network/query overhead rather than vector search quality.

## Known Gaps / Future Improvements

- **Ticket SLA deadline on priority change:** When a ticket is created, `due_at` is computed from its initial `priority` (`RESPONSE_TIME`). If an agent or owner later updates the ticket's `priority` via `PATCH`, `due_at` is not recalculated.
- **Stale pending S3 attachments:** Added `tickets.tasks.cleanup_stale_pending_attachments` on an hourly Celery Beat schedule (`3600.0s`) to delete `pending` `Attachment` records (and any orphaned S3 object) older than 24 hours.
- **Billing & subscriptions:** Plan limits (such as a member cap on the free plan) are not enforced yet, refunds are not handled yet, and the frontend will also need a client-side payment verification step for an instant "success" screen alongside the authoritative webhook.
- **Realtime notifications & outbox housekeeping:** Staff WebSocket notifications are org-wide rather than scoped by agent team; add `AllowedHostsOriginValidator` before deploying; `OutboxEvent` grows without bound, so add a Celery Beat cleanup task for old published rows; and WebSockets do not replay missed messages while offline, so the React app should refetch after reconnecting.
- **Frontend auth & workspace UX (`web/`):** Concurrent 401 responses can trigger multiple `/auth/refresh/` calls (needs RTK Query's mutex pattern); the refresh token is currently stored in `localStorage` and should move to an `httpOnly` cookie before production; and there is no organization switcher UI yet.





- **Ticket detail & comments (`web/`):** Comments show `"User #n"` instead of display names (add a display-name field to users later); comments are not paginated yet; and the assignee list only works for roles allowed to call the members endpoint.
- **Live updates & invites (`web/`):** There is no ping/heartbeat, so proxies may drop idle sockets (handle in Phase 7 with Nginx timeouts); add `AllowedHostsOriginValidator` before deployment; removed users keep their socket until it disconnects; and the invite page cannot show who was invited.
- **Ticket filters & frontend tests (`web/`):** If the last ticket on a page disappears, the API returns 404 for the old page number (handle later by resetting to page 1); the real login flow isn't tested in Vitest yet (needs MSW to mock at the network layer); and ticket filters live only in memory.
- **Containerized full stack (`compose.yaml`):** The `.env` file's secrets are passed to every container, so a real deployment should give each service only what it needs; `uv:latest` and `nginx:stable-alpine` should be pinned to fixed tags; there is no TLS yet; the AI service's HTTP API is not routed through Nginx; and Django admin is not exposed because there is no static-file serving.
- **GitHub Actions CI (`.github/workflows/ci.yml`):** No job boots the full Compose stack and checks a ticket round-trip; images are not pushed to a registry yet (Phase 8); there is no dependency or secret scanning yet; `core` has no Mypy yet (needs `django-stubs`); and nothing reports test coverage.
- **Kubernetes data layer (`k8s/`):** Postgres only reads the password on its first start, so changing the Secret later does not update an existing volume's password; Redis has no persistence, so queued Celery tasks are lost if it restarts; one replica of each service means no high availability; and the Service for the StatefulSets is not headless (`clusterIP: None`), which works for one replica but must change once scaled.
- **Kubernetes app workloads (`k8s/`):** No Ingress yet because `kind` maps `NodePort` `30080` directly to `localhost:8082`; no `NetworkPolicy` yet, so any pod in the cluster can reach Postgres; `:dev` images live only inside the `kind` node; each AI pod uses `emptyDir` for `/models` and re-downloads its embedding model on startup; worker and consumer pods have no health probes; and `readOnlyRootFilesystem` is not enabled yet.
- **Kubernetes rollouts & autoscaling (`k8s/`):** No multi-node `PodDisruptionBudget` eviction test yet; the HPA only scales `core` on CPU utilization (a WebSocket-heavy deployment may also need connection count or memory metrics); and Celery worker/Kafka consumer deployments cannot autoscale on queue length yet (needs KEDA).
- **Documents & Ask UI (`web/` & `ai/`):** Only `.txt` and `.md` files are supported (PDF text extraction is its own task); no per-document permissions; no answer history is saved server-side; no response streaming; uploading the same filename creates a duplicate document; the embedding model re-downloads in every new pod (a persistent volume or baked-in model fixes that); and the same 401-refresh race across concurrent requests can still trigger multiple refreshes at once.
- **Teams & triage queue (`core/` & `web/`):** Tickets with no team are visible to every agent as an intentionally shared triage queue (consider later whether an owner-only triage queue fits better); teams cannot be renamed in the UI yet (the PATCH API supports it); there is no AI auto-routing of tickets to teams yet (AI already classifies `it`/`hr`/`finance`); removing a user from a company leaves team rows clean via membership deletion only when membership is deleted; and `TeamListCreateView.perform_create` catches `IntegrityError` from the DB unique constraint on simultaneous duplicate team creation and returns `400` (`PATCH` renames still lack `IntegrityError` handling).

- **Google login pre-hijacking (`core/`):** Registration (`POST /api/auth/register/`) does not verify email ownership, so an attacker could pre-register `victim@gmail.com` with their own password; when the victim later signs in with Google, matching by `email` logs them into the attacker-owned account while the attacker's password still works. Proper fix: require email verification on registration, and optionally store `(provider, sub)` on the user/social link.
- **Qdrant dual-write (`ai/`):** `upload` and `delete_document` sync to Qdrant best-effort after committing to Postgres, so Qdrant can temporarily lag behind Postgres if unreachable during writes. Read-side Postgres `Chunk.id` filtering in `ai/app/routers/search.py` prevents deleted documents from appearing in search results; `ai/scripts/rebuild_qdrant.py` heals missing/stale entries, and an outbox/retry worker would automate sync healing.
- **DynamoDB `agent_runs` logs (`ai/`):** Partitioned by `org_id` with time-sortable `run_id` (`<ISO>#<uuid>`) and GSI `ticket-runs-index` (`ticket_id` + `run_id`) with 30-day `expires_at` TTL. The read query also filters `expires_at > now` because DynamoDB TTL deletion lags asynchronously (and DynamoDB Local does not enforce TTL). Stores only IDs, timings, model name, and decisions (no prompt text/user content); `org_id` partitioning can create a hot partition if one very large tenant dominates writes (mitigate later via write sharding e.g. `org_id#shard` if needed).
- **Kubernetes AI storage init (`k8s/`):** Apply `k8s/35-qdrant.yaml` and `k8s/36-dynamodb.yaml` (and ensure `k8s/05-config.yaml` is applied so pods receive `QDRANT_URL`, `VECTOR_STORE`, `DYNAMODB_ENDPOINT_URL`, `DYNAMODB_TABLE`, and `AWS_DEFAULT_REGION`). DynamoDB Local uses `emptyDir` (`k8s/36-dynamodb.yaml`), so whenever the `dynamodb` pod is recreated, re-run table/GSI/TTL initialization (and optionally sync Qdrant from Postgres):
  - Via Job manifest (`k8s/45-ai-storage-init.yaml`): `kubectl delete job ai-storage-init -n deskpilot --ignore-not-found; kubectl apply -f k8s/45-ai-storage-init.yaml`
  - Or directly via `deploy/ai`: `kubectl exec -n deskpilot deploy/ai -- python scripts/init_dynamodb.py` and `kubectl exec -n deskpilot deploy/ai -- python scripts/rebuild_qdrant.py`
