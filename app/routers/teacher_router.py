from datetime import date
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, UserRole, Group, Attendance, AttendanceStatus
from app.schemas import AttendanceBulkCreate
from app.auth import require_roles
from app.services.telegram_bot import send_telegram_notification

router = APIRouter(prefix="/api/teacher", tags=["Teacher"])
teacher_only = require_roles([UserRole.TEACHER])


@router.get("/dashboard")
def teacher_dashboard(db: Session = Depends(get_db), current_user: User = Depends(teacher_only)):
    groups = db.query(Group).filter(Group.teacher_id == current_user.id, Group.is_active == True).all()
    group_list = []
    total_revenue = 0.0

    for g in groups:
        students = [
            {
                "id": e.student.id,
                "full_name": e.student.full_name,
                "phone": e.student.phone,
                "balance": e.student.balance
            }
            for e in g.enrollments if e.is_active
        ]
        rev = len(students) * g.course.monthly_fee
        total_revenue += rev
        group_list.append({
            "id": g.id,
            "name": g.name,
            "course_name": g.course.name,
            "room_name": g.room.name if g.room else "-",
            "schedule_days": g.schedule_days,
            "schedule_time": g.schedule_time,
            "students": students
        })

    estimated_salary = (total_revenue * current_user.salary_percentage) / 100.0

    return {
        "teacher_name": current_user.full_name,
        "salary_percentage": current_user.salary_percentage,
        "estimated_salary": estimated_salary,
        "groups": group_list
    }


@router.post("/attendance")
async def save_attendance(data: AttendanceBulkCreate, db: Session = Depends(get_db), current_user: User = Depends(teacher_only)):
    group = db.query(Group).filter(Group.id == data.group_id, Group.teacher_id == current_user.id).first()
    if not group:
        raise HTTPException(status_code=403, detail="Bu guruh sizga biriktirilmagan!")

    # Shu kundagi eski yozuv bo'lsa yangilaymiz
    db.query(Attendance).filter(
        Attendance.group_id == data.group_id,
        Attendance.lesson_date == data.lesson_date
    ).delete()

    for rec in data.records:
        att = Attendance(
            group_id=data.group_id,
            student_id=rec.student_id,
            lesson_date=data.lesson_date,
            status=rec.status,
            grade=rec.grade,
            comment=rec.comment
        )
        db.add(att)

        # Agar o'quvchi darsga kelmagan bo'lsa ota-onasiga Telegram xabar yuboramiz
        if rec.status == AttendanceStatus.ABSENT:
            student = db.query(User).filter(User.id == rec.student_id).first()
            if student and student.telegram_chat_id:
                msg = (
                    f"⚠️ <b>Davomat xabarnomasi</b>\n"
                    f"👤 Farzandingiz: <b>{student.full_name}</b>\n"
                    f"📚 Guruh: {group.name} ({group.course.name})\n"
                    f"📅 Sana: {data.lesson_date}\n"
                    f"❌ Holat: Bugungi darsga sababsiz kelmadi."
                )
                await send_telegram_notification(student.telegram_chat_id, msg)

    db.commit()
    return {"message": "Davomat va baholar muvaffaqiyatli saqlandi!"}


@router.get("/attendance/{group_id}")
def get_group_attendance(group_id: int, lesson_date: date, db: Session = Depends(get_db), current_user: User = Depends(teacher_only)):
    records = db.query(Attendance).filter(
        Attendance.group_id == group_id,
        Attendance.lesson_date == lesson_date
    ).all()
    return [
        {
            "student_id": r.student_id,
            "status": r.status.value,
            "grade": r.grade,
            "comment": r.comment
        }
        for r in records
    ]