from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from pymongo import MongoClient
import os

load_dotenv()

app = FastAPI(
    title="NarcoShield API",
    description="AI-Powered Drug Trafficking Detection System",
    version="1.0.0"
)

# CORS middleware - must be added before routes
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

MONGO_URL = os.getenv("MONGO_URL")
client = MongoClient(MONGO_URL)
db = client[os.getenv("DATABASE_NAME")]

def get_database():
    return db

from routes.auth import router as auth_router
from routes.analysis import router as analysis_router
from routes.dashboard import router as dashboard_router

app.include_router(auth_router, prefix="/auth", tags=["Authentication"])
app.include_router(analysis_router, prefix="/analysis", tags=["Analysis"])
app.include_router(dashboard_router, prefix="/dashboard", tags=["Dashboard"])

@app.get("/")
def home():
    return {
        "message": "NarcoShield API is running!",
        "status": "online",
        "version": "1.0.0"
    }

@app.get("/health")
def health_check():
    return {"status": "healthy"}