from fastapi import FastAPI
from app.routes import auth
from app.routes import candidates
from app.routes import companies
from app.routes import admin
from app.routes import jobs
from app.routes import services
from app.routes import applications

app = FastAPI(
    title="KING HEART TalentBridge API",
    description="Job Board and Applicant Tracking API",
    version="1.0.0"
)


# Authentication routes
app.include_router(auth.router, prefix="/api/v1")

# Candidate routes
app.include_router(candidates.router, prefix="/api/v1")

# Company routes
app.include_router(companies.router, prefix="/api/v1")

# Administration routes
app.include_router(admin.router, prefix="/api/v1")

#Job routes
app.include_router(jobs.router, prefix="/api/v1")

#Service opportunity routes
app.include_router(services.router, prefix="/api/v1")

#Application routes
app.include_router(applications.router, prefix="/api/v1")


@app.get("/health", tags=["General"])
def health_check():
    return {
        "status": "healthy",
        "application": "TalentBridge API"
    }