from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from config.database import engine
from models.db_models import Base

# Create all MySQL tables on startup
Base.metadata.create_all(bind=engine)

from api.routes.project_routes import router as project_router
from api.routes.auth_routes import router as auth_router
from api.routes.youtube_routes import router as youtube_router
from api.routes.voice_routes import router as voice_router

app = FastAPI(title="AI Content Factory")

app.mount(
    "/storage",
    StaticFiles(directory="storage"),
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
app.include_router(voice_router)
app.include_router(project_router)


@app.get("/")
def health_check():
    return {"status": "ok"}
