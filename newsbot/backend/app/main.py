from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import auth, articles

app = FastAPI(
    title="文章审核系统 API",
    description="Backend API for news article review and management system",
    version="1.0.0"
)

# Configure CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://frontend",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(auth.router, prefix="/api/auth", tags=["authentication"])
app.include_router(articles.router, prefix="/api/articles", tags=["articles"])


@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "newsbot-backend"}
