from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from routers import (
    auth,
    departments,
    courses,
    academic_years,
    semesters,
    sections,
    subjects,
    students,
    faculty,
    faculty_subjects,
    attendance
)

from database import Base, engine
from config import settings

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.APP_NAME,
    description="College Student Management and Attendance Portal API",
    version="1.0.0"
)

# Frontend development origins
origins = [
    "http://localhost:5500",
    "http://127.0.0.1:5500",
    "http://localhost:5501",
    "http://127.0.0.1:5501",
    "http://localhost:3000",
    "http://127.0.0.1:3000"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# Register API routers
app.include_router(auth.router)
app.include_router(departments.router)
app.include_router(courses.router)
app.include_router(academic_years.router)
app.include_router(semesters.router)
app.include_router(sections.router)
app.include_router(subjects.router)
app.include_router(students.router)
app.include_router(faculty.router)
app.include_router(faculty_subjects.router)
app.include_router(attendance.router)


@app.get("/api/info")
def home():
    return {
        "application": settings.APP_NAME,
        "status": "running",
        "version": "1.0.0"
    }


@app.get("/health")
def health_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "healthy",
            "database": "connected"
        }

    except SQLAlchemyError:
        return {
            "status": "unhealthy",
            "database": "disconnected"
        }
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from portal import router,seed
app.include_router(router)
seed()
app.mount("/",StaticFiles(directory=Path(__file__).resolve().parents[1]/"frontend",html=True),name="web")
if __name__=="__main__":
    import uvicorn
    uvicorn.run(app,host="127.0.0.1",port=8001)
