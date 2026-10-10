from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from pathlib import Path

from config.database import engine
from models.db_models import Base

# Create any new tables (e.g. format_tracks added in Phase 4)
Base.metadata.create_all(bind=engine)

# Safe column migrations — version-compatible with MySQL 5.x and 8.x.
# Check INFORMATION_SCHEMA first, only ALTER if the column is missing.
def _run_migrations():
    migrations = [
        {
            "check": """
                SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
                WHERE TABLE_SCHEMA = DATABASE()
                AND TABLE_NAME = 'projects'
                AND COLUMN_NAME = 'formats'
            """,
            "alter": "ALTER TABLE projects ADD COLUMN formats TEXT DEFAULT NULL",
            "label": "projects.formats column",
        },
    ]

    with engine.connect() as conn:
        for m in migrations:
            try:
                result = conn.execute(text(m["check"]))
                count = result.scalar()
                if count == 0:
                    conn.execute(text(m["alter"]))
                    conn.commit()
                    print(f"[Migration] Applied: {m['label']}")
                else:
                    print(f"[Migration] Already exists, skipped: {m['label']}")
            except Exception as e:
                print(f"[Migration] Error on '{m['label']}': {e}")

_run_migrations()

from api.routes.project_routes import router as project_router
from api.routes.auth_routes import router as auth_router
from api.routes.youtube_routes import router as youtube_router
from api.routes.voice_routes import router as voice_router
from api.routes.wordpress_routes import router as wordpress_router
from api.routes.brand_profile_routes import router as brand_profile_router

app = FastAPI(title="AI Content Factory")

STORAGE_DIR = Path(__file__).resolve().parent / "storage"

app.mount(
    "/storage",
    StaticFiles(directory=str(STORAGE_DIR)),
    name="storage",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(youtube_router)
app.include_router(wordpress_router)
app.include_router(brand_profile_router)
app.include_router(voice_router)
app.include_router(project_router)


@app.get("/")
def health_check():
    return {"status": "ok"}
