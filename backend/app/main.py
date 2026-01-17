
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.routes import users, datasets, train_model, test_model, dashboard
from app.database.connection import engine, Base
from app.routes.train_model import router as train_router

app = FastAPI(title="Image Classifier API")
# app.include_router(train_router)

from app.routes.train_model import router as train_router

app.include_router(train_router, prefix="/train")
#---------------
app.include_router(users.router, prefix="/auth", tags=["auth"])
app.include_router(datasets.router, prefix="/datasets", tags=["datasets"])
app.include_router(train_model.router, prefix="/train", tags=["train"])
app.include_router(test_model.router, prefix="/predict", tags=["predict"])
app.include_router(dashboard.router, prefix="/dashboard", tags=["dashboard"])

# Create DB tables if not exist (SQLAlchemy)
Base.metadata.create_all(bind=engine)

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="app/static"), name="static")

# Register routes
app.include_router(users.router, prefix="/auth", tags=["auth"])
app.include_router(datasets.router, prefix="/datasets", tags=["datasets"])
app.include_router(train_model.router, prefix="/train", tags=["train"])
app.include_router(test_model.router, prefix="/predict", tags=["predict"])
app.include_router(dashboard.router, prefix="/dashboard", tags=["dashboard"])

@app.get("/")
def home():
    return {"message": "Welcome to Image Classifier API"}
