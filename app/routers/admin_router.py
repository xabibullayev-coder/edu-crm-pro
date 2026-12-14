import io
import uuid
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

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

    # O'qituvchilar oylik hisob-kitobi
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


# --- EXCEL HISOBOTLARNI YUKLAB OLISH (ALOHIDA VA UMUMIY) ---
def _style_sheet(ws, headers: list):
    header_fill = PatternFill(start_color="4F46E5", end_color="4F46E5", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    ws.append(headers)
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 24


def _auto_fit_columns(ws):
    for col in ws.columns:
        max_len = 0
        col_letter = col[0].column_letter
        for cell in col:
            val = str(cell.value or "")
            if len(val) > max_len:
                max_len = len(val)
        ws.column_dimensions[col_letter].width = min(max_len + 4, 42)


@router.get("/export-excel")
def export_excel_reports(
    report_type: str = "all",          # all | students | teachers | payments | expenses
    month: Optional[str] = None,       # YYYY-MM (masalan: 2026-12) yoki bo'sh (barcha davr)
    db: Session = Depends(get_db),
    current_user: User = Depends(admin_or_director)
):
    wb = Workbook()
    wb.remove(wb.active)

    def matches_month(dt_val) -> bool:
        if not month:
            return True
        if not dt_val:
            return False
        return str(dt_val).startswith(month)

    # 1. O'QUVCHILAR
    if report_type in ("all", "students"):
        ws = wb.create_sheet(title="O'quvchilar")
        _style_sheet(ws, ["ID", "F.I.Sh", "Username", "Telefon", "Ota-ona telefoni", "Guruhlari", "Balans (so'm)", "Holati", "Qo'shilgan sana"])
        students = db.query(User).filter(User.role == UserRole.STUDENT).order_by(User.id.desc()).all()
        for s in students:
            if month and not matches_month(s.created_at):
                continue
            groups_str = ", ".join([e.group.name for e in s.enrollments if e.is_active and e.group]) or "Biriktirilmagan"
            status_str = "Qarzdor" if s.balance < 0 else "Faol"
            ws.append([
                s.id,
                s.full_name,
                s.username,
                s.phone or "-",
                s.parent_phone or "-",
                groups_str,
                s.balance,
                status_str,
                s.created_at.strftime("%Y-%m-%d") if s.created_at else "-"
            ])
        _auto_fit_columns(ws)

    # 2. O'QITUVCHILAR VA OYLIK HISOBOTI
    if report_type in ("all", "teachers"):
        ws = wb.create_sheet(title="O'qituvchilar")
        _style_sheet(ws, ["ID", "F.I.Sh", "Username", "Telefon", "Guruhlari", "Guruh tushumi (so'm)", "Ulush (%)", "Hisoblangan oylik (so'm)"])
        teachers = db.query(User).filter(User.role == UserRole.TEACHER).order_by(User.id.desc()).all()
        for t in teachers:
            active_grps = [g for g in t.teaching_groups if g.is_active]
            grp_names = ", ".join([g.name for g in active_grps]) or "-"
            revenue = sum(
                len([e for e in g.enrollments if e.is_active]) * g.course.monthly_fee
                for g in active_grps
            )
            salary = (revenue * (t.salary_percentage or 40.0)) / 100.0
            ws.append([
                t.id,
                t.full_name,
                t.username,
                t.phone or "-",
                grp_names,
                revenue,
                t.salary_percentage,
                salary
            ])
        _auto_fit_columns(ws)

    # 3. TO'LOVLAR (KIRIM)
    if report_type in ("all", "payments"):
        ws = wb.create_sheet(title="To'lovlar")
        _style_sheet(ws, ["Kvitansiya", "O'quvchi", "Guruh", "Summa (so'm)", "To'lov usuli", "Sana", "Izoh"])
        payments = db.query(Payment).order_by(Payment.payment_date.desc()).all()
        total_pay = 0.0
        for p in payments:
            if not matches_month(p.payment_date):
                continue
            total_pay += p.amount
            ws.append([
                p.receipt_number,
                p.student.full_name if p.student else "-",
                p.group.name if p.group else "-",
                p.amount,
                p.payment_method.value,
                p.payment_date.strftime("%Y-%m-%d %H:%M") if p.payment_date else "-",
                p.note or "-"
            ])
        ws.append(["", "", "JAMI KIRIM:", total_pay, "", "", ""])
        ws.cell(row=ws.max_row, column=3).font = Font(bold=True)
        ws.cell(row=ws.max_row, column=4).font = Font(bold=True)
        _auto_fit_columns(ws)

    # 4. XARAJATLAR (CHIQIM)
    if report_type in ("all", "expenses"):
        ws = wb.create_sheet(title="Xarajatlar")
        _style_sheet(ws, ["ID", "Xarajat nomi", "Kategoriya", "Summa (so'm)", "Sana", "Izoh"])
        expenses = db.query(Expense).order_by(Expense.expense_date.desc()).all()
        total_exp = 0.0
        for ex in expenses:
            if not matches_month(ex.expense_date):
                continue
            total_exp += ex.amount
            ws.append([
                ex.id,
                ex.title,
                ex.category,
                ex.amount,
                str(ex.expense_date) if ex.expense_date else "-",
                ex.note or "-"
            ])
        ws.append(["", "", "JAMI XARAJAT:", total_exp, "", ""])
        ws.cell(row=ws.max_row, column=3).font = Font(bold=True)
        ws.cell(row=ws.max_row, column=4).font = Font(bold=True)
        _auto_fit_columns(ws)

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    period_label = month if month else "barcha_davr"
    filename = f"EduCRM_{report_type}_{period_label}.xlsx"

    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )