import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.database import engine, Base, SessionLocal
from app.seed import seed_initial_data
from app.routers import (
    auth_router,
    admin_router,
    teacher_router,
    student_router,
    ai_bot_router,
    public_router
)
from app.services.telegram_bot import start_telegram_polling


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Jadvallarni yaratish va boshlang'ich demo ma'lumotlarni kiritish
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()

    # Telegram bot polling tinglovchisini orqa fonda ishga tushirish
    polling_task = asyncio.create_task(start_telegram_polling())
    yield
    polling_task.cancel()


app = FastAPI(title="EduCRM Pro API", version="1.0.0", lifespan=lifespan)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Barcha API Routerlar
app.include_router(auth_router.router)
app.include_router(admin_router.router)
app.include_router(teacher_router.router)
app.include_router(student_router.router)
app.include_router(ai_bot_router.router)
app.include_router(public_router.router)


# Cron-job uchun yengil ping endpointi (GET va HEAD)
@app.api_route("/health", methods=["GET", "HEAD"])
def health_check():
    return {"status": "ok"}


# Frontend Sahifalar (GET va HEAD)
@app.api_route("/", methods=["GET", "HEAD"])
def login_page(request: Request):
    return templates.TemplateResponse(request=request, name="login.html")


@app.get("/dashboard")
def dashboard_page(request: Request):
    return templates.TemplateResponse(request=request, name="dashboard.html")


@app.get("/apply")
def apply_page(request: Request):
    return templates.TemplateResponse(request=request, name="apply.html")