from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List

app = FastAPI(
    title="AI Job Agent API",
    description="Backend API for AI-powered job search and matching",
    version="1.0.0"
)

# Allow frontend connections
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict this in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# -----------------------------
# Request Models
# -----------------------------

class JobSearchRequest(BaseModel):
    role: str
    location: Optional[str] = "India"
    experience: Optional[str] = "Fresher"
    skills: Optional[List[str]] = []


class JobFeedback(BaseModel):
    job_id: str
    feedback: str  # positive / negative


# -----------------------------
# API Routes
# -----------------------------

@app.get("/")
def home():
    return {
        "message": "AI Job Agent API is running",
        "status": "success"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "AI Job Agent"
    }


@app.post("/jobs/search")
def search_jobs(request: JobSearchRequest):

    try:
        # Replace this section with your existing job-search function
        jobs = []

        return {
            "success": True,
            "search_role": request.role,
            "location": request.location,
            "total_jobs": len(jobs),
            "jobs": jobs
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/jobs/feedback")
def submit_feedback(request: JobFeedback):

    if request.feedback not in ["positive", "negative"]:
        raise HTTPException(
            status_code=400,
            detail="Feedback must be positive or negative"
        )

    # Connect this with your existing ML feedback system
    return {
        "success": True,
        "job_id": request.job_id,
        "feedback": request.feedback,
        "message": "Feedback received"
    }


@app.get("/jobs")
def get_jobs():
    return {
        "success": True,
        "jobs": []
    }