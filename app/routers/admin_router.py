import uuid
from datetime import datetime
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models import (
    User, UserRole, Course, Room, Group, Enrollment,
    Lead, Payment, Expense, LeadStatus
)
from app.schemas import (
    UserCreate, UserOut, CourseCreate, CourseOut,
    RoomCreate, RoomOut, GroupCreate, EnrollCreate,
    LeadCreate, LeadStatusUpdate, LeadOut,
    PaymentCreate, ExpenseCreate
)
from app.auth import require_roles, get_password_hash
from app.services.telegram_bot import send_telegram_notification

router = APIRouter(prefix="/api/admin", tags=["Admin & Director"])

admin_or_director = require_roles([UserRole.DIRECTOR, UserRole.ADMIN])
only_director = require_roles([UserRole.DIRECTOR])


@router.get("/dashboard")
def get_dashboard_stats(db: Session = Depends(get_db), current_user: User = Depends(admin_or_director)):
    total_students = db.query(User).filter(User.role == UserRole.STUDENT, User.is_active == True).count()
    total_teachers = db.query(User).filter(User.role == UserRole.TEACHER, User.is_active == True).count()
    active_groups = db.query(Group).filter(Group.is_active == True).count()
    total_leads = db.query(Lead).count()

    total_income = db.query(func.sum(Payment.amount)).scalar() or 0.0
    total_expense = db.query(func.sum(Expense.amount)).scalar() or 0.0

    # Qarzdorlar ro'yxati
    debtors = db.query(User).filter(User.role == UserRole.STUDENT, User.balance < 0).all()
    debtors_data = [
        {"id": d.id, "full_name": d.full_name, "phone": d.phone, "balance": d.balance}
        for d in debtors
    ]

    # O'qituvchilar oylik hisob-kitobi (guruhlaridagi o'quvchilarning kurs to'lovi * foiz)
    teachers = db.query(User).filter(User.role == UserRole.TEACHER, User.is_active == True).all()
    teacher_salaries = []
    for t in teachers:
        group_revenue = 0.0
        for g in t.teaching_groups:
            if g.is_active:
                active_count = len([e for e in g.enrollments if e.is_active])
                group_revenue += active_count * g.course.monthly_fee
        calculated_salary = (group_revenue * t.salary_percentage) / 100.0
        teacher_salaries.append({
            "teacher_id": t.id,
            "full_name": t.full_name,
            "percentage": t.salary_percentage,
            "group_revenue": group_revenue,
            "calculated_salary": calculated_salary
        })

    # Lidlar statistikasi
    lead_stats = {}
    for st in LeadStatus:
        lead_stats[st.value] = db.query(Lead).filter(Lead.status == st).count()

    return {
        "total_students": total_students,
        "total_teachers": total_teachers,
        "active_groups": active_groups,
        "total_leads": total_leads,
        "total_income": total_income,
        "total_expense": total_expense,
        "net_profit": total_income - total_expense,
        "debtors": debtors_data,
        "teacher_salaries": teacher_salaries,
        "lead_stats": lead_stats
    }


# --- FOYDALANUVCHILAR (O'quvchi, O'qituvchi, Admin) ---
@router.get("/users", response_model=List[UserOut])
def list_users(role: str = None, db: Session = Depends(get_db), current_user: User = Depends(admin_or_director)):
    query = db.query(User)
    if role:
        query = query.filter(User.role == role)
    return query.order_by(User.id.desc()).all()


@router.post("/users", response_model=UserOut)
def create_user(data: UserCreate, db: Session = Depends(get_db), current_user: User = Depends(admin_or_director)):
    if data.role == UserRole.DIRECTOR and current_user.role != UserRole.DIRECTOR:
        raise HTTPException(status_code=403, detail="Faqat Direktor yangi direktor qo'sha oladi")
    if db.query(User).filter(User.username == data.username).first():
        raise HTTPException(status_code=400, detail="Bu username band!")

    new_user = User(
        full_name=data.full_name,
        username=data.username,
        hashed_password=get_password_hash(data.password),
        phone=data.phone,
        role=data.role,
        parent_phone=data.parent_phone,
        telegram_chat_id=data.telegram_chat_id,
        salary_percentage=data.salary_percentage or 40.0
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


# --- LIDLAR VORONKASI ---
@router.get("/leads", response_model=List[LeadOut])
def get_leads(db: Session = Depends(get_db), current_user: User = Depends(admin_or_director)):
    return db.query(Lead).order_by(Lead.created_at.desc()).all()


@router.post("/leads", response_model=LeadOut)
def create_lead(data: LeadCreate, db: Session = Depends(get_db), current_user: User = Depends(admin_or_director)):
    lead = Lead(**data.model_dump())
    db.add(lead)
    db.commit()
    db.refresh(lead)
    return lead


@router.patch("/leads/{lead_id}/status", response_model=LeadOut)
def update_lead_status(lead_id: int, data: LeadStatusUpdate, db: Session = Depends(get_db), current_user: User = Depends(admin_or_director)):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lid topilmadi")
    lead.status = data.status
    db.commit()
    db.refresh(lead)
    return lead


# --- KURSLAR, XONALAR VA GURUHLAR ---
@router.get("/courses", response_model=List[CourseOut])
def get_courses(db: Session = Depends(get_db), current_user: User = Depends(admin_or_director)):
    return db.query(Course).all()


@router.post("/courses", response_model=CourseOut)
def create_course(data: CourseCreate, db: Session = Depends(get_db), current_user: User = Depends(admin_or_director)):
    course = Course(**data.model_dump())
    db.add(course)
    db.commit()
    db.refresh(course)
    return course


@router.get("/rooms", response_model=List[RoomOut])
def get_rooms(db: Session = Depends(get_db), current_user: User = Depends(admin_or_director)):
    return db.query(Room).all()


@router.post("/rooms", response_model=RoomOut)
def create_room(data: RoomCreate, db: Session = Depends(get_db), current_user: User = Depends(admin_or_director)):
    room = Room(**data.model_dump())
    db.add(room)
    db.commit()
    db.refresh(room)
    return room


@router.get("/groups")
def get_groups(db: Session = Depends(get_db), current_user: User = Depends(admin_or_director)):
    groups = db.query(Group).all()
    result = []
    for g in groups:
        students = [
            {"id": e.student.id, "full_name": e.student.full_name, "balance": e.student.balance}
            for e in g.enrollments if e.is_active
        ]
        result.append({
            "id": g.id,
            "name": g.name,
            "course_name": g.course.name,
            "monthly_fee": g.course.monthly_fee,
            "teacher_name": g.teacher.full_name,
            "room_name": g.room.name if g.room else "-",
            "schedule_days": g.schedule_days,
            "schedule_time": g.schedule_time,
            "student_count": len(students),
            "students": students
        })
    return result


@router.post("/groups")
def create_group(data: GroupCreate, db: Session = Depends(get_db), current_user: User = Depends(admin_or_director)):
    grp = Group(**data.model_dump())
    db.add(grp)
    db.commit()
    db.refresh(grp)
    return {"message": "Guruh yaratildi", "id": grp.id}


@router.post("/enroll")
def enroll_student(data: EnrollCreate, db: Session = Depends(get_db), current_user: User = Depends(admin_or_director)):
    exists = db.query(Enrollment).filter(
        Enrollment.student_id == data.student_id,
        Enrollment.group_id == data.group_id,
        Enrollment.is_active == True
    ).first()
    if exists:
        raise HTTPException(status_code=400, detail="O'quvchi allaqachon bu guruhda bor!")

    group = db.query(Group).filter(Group.id == data.group_id).first()
    student = db.query(User).filter(User.id == data.student_id).first()
    if not group or not student:
        raise HTTPException(status_code=404, detail="Guruh yoki o'quvchi topilmadi")

    enrollment = Enrollment(student_id=data.student_id, group_id=data.group_id)
    # O'quvchi balansidan 1 oylik kurs narxini yechamiz
    student.balance -= group.course.monthly_fee

    db.add(enrollment)
    db.commit()
    return {"message": "O'quvchi guruhga qo'shildi va oylik to'lov hisoblandi"}


# --- MOLIYA: TO'LOVLAR VA XARAJATLAR ---
@router.get("/payments")
def get_payments(db: Session = Depends(get_db), current_user: User = Depends(admin_or_director)):
    payments = db.query(Payment).order_by(Payment.payment_date.desc()).all()
    return [
        {
            "id": p.id,
            "receipt_number": p.receipt_number,
            "student_name": p.student.full_name,
            "group_name": p.group.name if p.group else "-",
            "amount": p.amount,
            "payment_method": p.payment_method.value,
            "payment_date": p.payment_date.strftime("%Y-%m-%d %H:%M"),
            "note": p.note
        }
        for p in payments
    ]


@router.post("/payments")
async def create_payment(data: PaymentCreate, db: Session = Depends(get_db), current_user: User = Depends(admin_or_director)):
    student = db.query(User).filter(User.id == data.student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="O'quvchi topilmadi")

    receipt = f"CHK-{datetime.now().strftime('%Y%m')}-{str(uuid.uuid4())[:6].upper()}"
    payment = Payment(
        student_id=data.student_id,
        group_id=data.group_id,
        amount=data.amount,
        payment_method=data.payment_method,
        receipt_number=receipt,
        note=data.note
    )
    student.balance += data.amount
    db.add(payment)
    db.commit()

    # Agar ota-ona Telegram ID kiritilgan bo'lsa chek yuboramiz
    if student.telegram_chat_id:
        msg = (
            f"✅ <b>To'lov qabul qilindi!</b>\n"
            f"👤 O'quvchi: {student.full_name}\n"
            f"💵 Summa: {data.amount:,.0f} so'm\n"
            f"🧾 Kvitansiya: <code>{receipt}</code>\n"
            f"💰 Joriy balans: {student.balance:,.0f} so'm"
        )
        await send_telegram_notification(student.telegram_chat_id, msg)

    return {"message": "To'lov qabul qilindi", "receipt_number": receipt, "new_balance": student.balance}


@router.get("/expenses")
def get_expenses(db: Session = Depends(get_db), current_user: User = Depends(only_director)):
    return db.query(Expense).order_by(Expense.expense_date.desc()).all()


@router.post("/expenses")
def create_expense(data: ExpenseCreate, db: Session = Depends(get_db), current_user: User = Depends(only_director)):
    exp = Expense(**data.model_dump())
    db.add(exp)
    db.commit()
    db.refresh(exp)
    return exp