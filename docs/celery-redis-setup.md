# Phase 2 setup — Redis + Celery + SSE (Windows / local dev)

The pipeline used to run as a raw `threading.Thread` inside the FastAPI
process, and the frontend polled `GET /projects/{id}/state` on an interval.
As of Phase 2:

- Pipeline runs (`ContentWorkflow.run`) and stage regenerations execute as
  **Celery tasks**, queued through **Redis**, in a separate worker process.
- The frontend gets live updates over **SSE** (`GET /projects/{id}/events`)
  instead of polling.

You now need **three processes running simultaneously** for local dev,
all from the `backend/` directory (relative paths for `storage/` and the
continue-flag files depend on this):

1. Redis server
2. Celery worker
3. Uvicorn (FastAPI app, same as before)

## 1. Install Redis on Windows

Redis doesn't ship an official Windows build. Easiest options, pick one:

**Option A — WSL2 (recommended)**
```
wsl --install                      # if you don't already have WSL
wsl
sudo apt update && sudo apt install redis-server -y
redis-server                       # starts on 127.0.0.1:6379, reachable from Windows
```

**Option B — Memurai (native Windows, Redis-compatible)**
Download the free Developer edition from https://www.memurai.com/,
install it, and it runs as a Windows service on port 6379 automatically —
no extra terminal needed.

**Option C — Docker**
```
docker run -d --name redis -p 6379:6379 redis:7
```

Verify it's up:
```
redis-cli ping
# PONG
```

## 2. Install the new Python dependencies

From `backend/`:
```
pip install -r requirements.txt
```
`requirements.txt` was just created from what this codebase actually
imports (fastapi, sqlalchemy, pymysql, python-jose, bcrypt, celery,
redis, etc.) — it's a best-effort reconstruction since the project didn't
have one before. Diff it against what's in your `venv/` and add anything
it missed (image/video libs like Pillow, moviepy, google-api-python-client
for YouTube, etc. — whatever your agents/services actually use) before
relying on it for a fresh environment.

## 3. Start the Celery worker

From `backend/` (same working directory as uvicorn — the continue-flag
files and `storage/projects/...` are resolved via relative paths, so the
worker and the API must be launched from the same folder):

```
celery -A tasks.pipeline_tasks worker --loglevel=info --pool=solo
```

`--pool=solo` is required on Windows — Celery's default prefork pool
doesn't work there. (If you're running the worker inside WSL2 instead,
you can drop `--pool=solo` and use the default prefork pool.)

You should see the worker register two tasks on startup:
`pipeline.run` and `pipeline.regenerate_stage`.

## 4. Start the API (unchanged)

```
uvicorn main:app --reload
```

## 5. Order of operations

Start Redis first, then the Celery worker, then uvicorn. If you restart
the worker mid-pipeline, any project that was actively running will stall
until you restart the worker — Celery does not automatically re-queue a
task that was killed mid-execution unless you configure
`task_acks_late` (not enabled here, since these tasks aren't idempotent —
re-running a stage from scratch would duplicate side effects like
publishing to YouTube).

## 6. What changed under the hood

- `config/celery_app.py` — Celery app, broker/backend both point at Redis
  by default (`redis://localhost:6379/0` and `/1`). Override via
  `CELERY_BROKER_URL` / `CELERY_RESULT_BACKEND` env vars for a non-default
  Redis host/port.
- `tasks/pipeline_tasks.py` — `run_pipeline_task` (full pipeline) and
  `regenerate_stage_task` (single-stage regen), both Celery tasks.
- `services/workflow_runner_service.py` — now dispatches
  `run_pipeline_task.delay(...)` instead of spawning a thread.
- `api/routes/project_routes.py` — `/regenerate` now dispatches
  `regenerate_stage_task.delay(...)`; new `/projects/{id}/events` SSE
  endpoint.
- `api/dependencies.py` — new `get_current_user_sse`, since browser
  `EventSource` can't set an `Authorization` header. The frontend passes
  the JWT as `?token=...` on the SSE URL instead.
- `frontend/src/services/projectService.js` — new
  `subscribeToProjectEvents()` helper wrapping `EventSource`.
- `frontend/src/pages/ProjectWorkspacePage.jsx` — replaced the
  `setInterval` polling loop with an SSE subscription. Falls back on the
  browser's native EventSource auto-reconnect on transient errors.

`services/continue_flag_service.py` needed **no changes** — it was
already disk-based (touch/check/unlink files under
`storage/projects/{id}/`), which works fine across separate processes as
long as the API and worker share a working directory.
