from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Course, Lead, LeadStatus, User, UserRole
from app.schemas import LeadCreate
from app.services.telegram_bot import send_telegram_notification

router = APIRouter(prefix="/api/public", tags=["Public Lead Form"])


@router.get("/courses")
def get_public_courses(db: Session = Depends(get_db)):
    courses = db.query(Course).filter(Course.is_active == True).all()
    return [
        {
            "id": c.id,
            "name": c.name,
            "monthly_fee": c.monthly_fee,
            "duration_months": c.duration_months
        }
        for c in courses
    ]


@router.post("/apply")
async def submit_public_lead(data: LeadCreate, db: Session = Depends(get_db)):
    lead = Lead(
        full_name=data.full_name,
        phone=data.phone,
        interested_course=data.interested_course,
        source=data.source or "Web-Anketa (/apply)",
        status=LeadStatus.NEW,
        notes=data.notes
    )
    db.add(lead)
    db.commit()
    db.refresh(lead)

    admins = db.query(User).filter(
        User.role.in_([UserRole.DIRECTOR, UserRole.ADMIN]),
        User.telegram_chat_id.isnot(None)
    ).all()
    for adm in admins:
        msg = (
            f"🔥 <b>Yangi Lid (Ariza) keldi!</b>\n"
            f"👤 Ism: <b>{lead.full_name}</b>\n"
            f"📞 Tel: <code>{lead.phone}</code>\n"
            f"📚 Kurs: {lead.interested_course or 'Tanlanmagan'}\n"
            f"🌐 Manba: {lead.source}"
        )
        await send_telegram_notification(adm.telegram_chat_id, msg)

    return {"message": "Arizangiz qabul qilindi! Tez orada administratorimiz bog'lanadi."}