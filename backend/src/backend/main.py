from fastapi import FastAPI

from backend.core.config import settings
from backend.core.logging import setup_logging
from backend.routes import auth , admin , approvals ,  chat , db_integrations

setup_logging()

app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.DEBUG,
)

## auth routes 
app.include_router(auth.router)

## Admin routes
app.include_router(admin.router)

# chat  
app.include_router(chat.router)

# approval routes    
app.include_router(approvals.router)

app.include_router(db_integrations.router)

@app.get("/health", tags=["Health"])
def health_check() -> dict[str, str]:
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "environment": settings.ENVIRONMENT,
    }