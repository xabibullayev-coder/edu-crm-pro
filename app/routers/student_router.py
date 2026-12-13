from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, UserRole, Enrollment, Attendance, Payment
from app.auth import require_roles

router = APIRouter(prefix="/api/student", tags=["Student"])
student_only = require_roles([UserRole.STUDENT])


@router.get("/dashboard")
def student_dashboard(db: Session = Depends(get_db), current_user: User = Depends(student_only)):
    enrollments = db.query(Enrollment).filter(
        Enrollment.student_id == current_user.id,
        Enrollment.is_active == True
    ).all()

    my_groups = [
        {
            "group_name": e.group.name,
            "course_name": e.group.course.name,
            "monthly_fee": e.group.course.monthly_fee,
            "teacher_name": e.group.teacher.full_name,
            "room_name": e.group.room.name if e.group.room else "-",
            "schedule_days": e.group.schedule_days,
            "schedule_time": e.group.schedule_time
        }
        for e in enrollments
    ]

    attendances = db.query(Attendance).filter(
        Attendance.student_id == current_user.id
    ).order_by(Attendance.lesson_date.desc()).limit(30).all()

    att_list = [
        {
            "date": str(a.lesson_date),
            "group_name": a.group.name,
            "status": a.status.value,
            "grade": a.grade,
            "comment": a.comment
        }
        for a in attendances
    ]

    payments = db.query(Payment).filter(
        Payment.student_id == current_user.id
    ).order_by(Payment.payment_date.desc()).all()

    pay_list = [
        {
            "receipt_number": p.receipt_number,
            "amount": p.amount,
            "method": p.payment_method.value,
            "date": p.payment_date.strftime("%Y-%m-%d %H:%M"),
            "note": p.note
        }
        for p in payments
    ]

    return {
        "full_name": current_user.full_name,
        "balance": current_user.balance,
        "groups": my_groups,
        "attendances": att_list,
        "payments": pay_list
    }