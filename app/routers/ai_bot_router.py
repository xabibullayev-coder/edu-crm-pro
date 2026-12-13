from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, UserRole
from app.schemas import AIChatRequest
from app.auth import require_roles
from app.services.gemini_ai import ask_crm_ai
from app.services.telegram_bot import send_telegram_notification

router = APIRouter(prefix="/api/ai", tags=["AI & Telegram"])
admin_or_director = require_roles([UserRole.DIRECTOR, UserRole.ADMIN])


@router.post("/chat")
def chat_with_ai(data: AIChatRequest, db: Session = Depends(get_db), current_user: User = Depends(admin_or_director)):
    reply = ask_crm_ai(db, data.message, data.language)
    return {"reply": reply}


@router.post("/notify-debtors")
async def notify_all_debtors(db: Session = Depends(get_db), current_user: User = Depends(admin_or_director)):
    debtors = db.query(User).filter(
        User.role == UserRole.STUDENT,
        User.balance < 0,
        User.telegram_chat_id.isnot(None)
    ).all()

    sent_count = 0
    for d in debtors:
        msg = (
            f"🔔 <b>To'lov eslatmasi (EduCRM Pro)</b>\n"
            f"Hurmatli ota-ona, farzandingiz <b>{d.full_name}</b>ning kurs to'lovi bo'yicha "
            f"<b>{abs(d.balance):,.0f} so'm</b> qarzdorligi mavjud.\n"
            f"Iltimos, to'lovni o'z vaqtida amalga oshiring!"
        )
        ok = await send_telegram_notification(d.telegram_chat_id, msg)
        if ok:
            sent_count += 1

    return {"message": f"{sent_count} ta qarzdor ota-onasiga Telegram xabarnoma yuborildi."}