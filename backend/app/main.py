from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api import admin, analytics, auth
from app.core.config import settings
from app.schemas.common import err, ok
from app.seed import init_and_seed


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_and_seed()
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(HTTPException)
async def http_exception_handler(_request: Request, exc: HTTPException):
    if isinstance(exc.detail, dict) and "code" in exc.detail and "message" in exc.detail:
        payload = err(exc.detail["code"], exc.detail["message"])
    else:
        payload = err("HTTP_ERROR", str(exc.detail))
    return JSONResponse(status_code=exc.status_code, content=payload)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError):
    first = exc.errors()[0] if exc.errors() else {}
    msg = first.get("msg", "Invalid request payload.")
    return JSONResponse(status_code=422, content=err("VALIDATION_ERROR", msg))


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, _exc: Exception):
    # Never expose internal stack traces or credentials to the browser
    return JSONResponse(
        status_code=500,
        content=err("INTERNAL_ERROR", "An unexpected error occurred while processing your request."),
    )


@app.get("/api/health")
def health_check():
    return ok({"service": "dlite-api", "status": "healthy"})


app.include_router(auth.router, prefix=settings.API_PREFIX)
app.include_router(analytics.router, prefix=settings.API_PREFIX)
app.include_router(admin.router, prefix=settings.API_PREFIX)

# Serve built React frontend from the same FastAPI origin (single unified link)
FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if (FRONTEND_DIST / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="frontend-assets")


@app.get("/{full_path:path}", include_in_schema=False)
def serve_spa(full_path: str):
    if full_path == "api" or full_path.startswith("api/"):
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": "API endpoint not found."},
        )
    if not FRONTEND_DIST.is_dir():
        return JSONResponse(
            status_code=404,
            content=err("FRONTEND_NOT_BUILT", "Frontend bundle not found. Run 'npm run build' in frontend/."),
        )
    candidate = (FRONTEND_DIST / full_path).resolve()
    if full_path and candidate.is_file() and candidate.is_relative_to(FRONTEND_DIST.resolve()):
        return FileResponse(candidate)
    return FileResponse(FRONTEND_DIST / "index.html")
