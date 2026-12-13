from datetime import date
from sqlalchemy.orm import Session
from app.models import (
    User, UserRole, Course, Room, Group, Enrollment,
    Lead, LeadStatus, Payment, PaymentMethod, Expense
)
from app.auth import get_password_hash


def seed_initial_data(db: Session):
    # Agar baza bo'sh bo'lmasa qayta yozmaymiz
    if db.query(User).first():
        return

    # 1. 4 ta asosiy rol uchun foydalanuvchilar (Parol hammasi uchun: 123456)
    default_pw = get_password_hash("123456")

    director = User(
        full_name="Xabibullayev Zikirillo (Direktor)",
        username="director",
        hashed_password=default_pw,
        phone="+998957371006",
        role=UserRole.DIRECTOR
    )
    admin = User(
        full_name="Madina Usmonova (Admin)",
        username="admin",
        hashed_password=default_pw,
        phone="+998901234502",
        role=UserRole.ADMIN
    )
    teacher1 = User(
        full_name="Sardor Rahimov (Python Ustoz)",
        username="teacher",
        hashed_password=default_pw,
        phone="+998901234503",
        role=UserRole.TEACHER,
        salary_percentage=45.0
    )
    teacher2 = User(
        full_name="Nilufar Jo'rayeva (IELTS Ustoz)",
        username="teacher2",
        hashed_password=default_pw,
        phone="+998901234504",
        role=UserRole.TEACHER,
        salary_percentage=40.0
    )

    student1 = User(
        full_name="Jasurbek Tursunov",
        username="student",
        hashed_password=default_pw,
        phone="+998911112233",
        parent_phone="+998911112200",
        role=UserRole.STUDENT,
        balance=0.0
    )
    student2 = User(
        full_name="Zilolaxon Toshpo'latova",
        username="student2",
        hashed_password=default_pw,
        phone="+998934445566",
        parent_phone="+998934445500",
        role=UserRole.STUDENT,
        balance=-350000.0  # Qarzdor o'quvchi namunasi
    )
    student3 = User(
        full_name="Otabek Sobirov",
        username="student3",
        hashed_password=default_pw,
        phone="+998947778899",
        role=UserRole.STUDENT,
        balance=500000.0
    )

    db.add_all([director, admin, teacher1, teacher2, student1, student2, student3])
    db.commit()

    # 2. Xonalar va Kurslar
    room1 = Room(name="1-xona (IT Lab)", capacity=16)
    room2 = Room(name="2-xona (Cambridge)", capacity=14)
    db.add_all([room1, room2])
    db.commit()

    course_py = Course(name="Python Backend & AI", description="FastAPI, Telegram bot va AI", monthly_fee=800000, duration_months=6)
    course_en = Course(name="IELTS Intensive 7.5+", description="Ingliz tili chuqurlashtirilgan", monthly_fee=700000, duration_months=4)
    db.add_all([course_py, course_en])
    db.commit()

    # 3. Guruhlar
    grp1 = Group(
        name="Python-Pro-01",
        course_id=course_py.id,
        teacher_id=teacher1.id,
        room_id=room1.id,
        schedule_days="Du-Chor-Jum",
        schedule_time="14:00 - 16:00"
    )
    grp2 = Group(
        name="IELTS-Master-02",
        course_id=course_en.id,
        teacher_id=teacher2.id,
        room_id=room2.id,
        schedule_days="Se-Pay-Shan",
        schedule_time="16:00 - 18:00"
    )
    db.add_all([grp1, grp2])
    db.commit()

    # 4. O'quvchilarni guruhlarga biriktirish
    db.add_all([
        Enrollment(student_id=student1.id, group_id=grp1.id),
        Enrollment(student_id=student2.id, group_id=grp1.id),
        Enrollment(student_id=student3.id, group_id=grp2.id),
    ])
    db.commit()

    # 5. Lidlar (Voronka)
    db.add_all([
        Lead(full_name="Bekzod Alimov", phone="+998905551122", interested_course="Python Backend & AI", source="Instagram", status=LeadStatus.NEW),
        Lead(full_name="Sevara Qodirova", phone="+998906663344", interested_course="IELTS Intensive 7.5+", source="Telegram", status=LeadStatus.TRIAL),
        Lead(full_name="Dostonbek Ergashev", phone="+998908889900", interested_course="Python Backend & AI", source="Tavsiya", status=LeadStatus.CONTACTED),
    ])

    # 6. To'lovlar va Xarajatlar
    db.add_all([
        Payment(student_id=student1.id, group_id=grp1.id, amount=800000, payment_method=PaymentMethod.CARD, receipt_number="CHK-2026-001", note="1-oy to'lovi"),
        Payment(student_id=student3.id, group_id=grp2.id, amount=1200000, payment_method=PaymentMethod.CASH, receipt_number="CHK-2026-002", note="2 oylik oldindan to'lov"),
        Expense(title="Ofis ijarasi (Dekabr)", category="Ijara", amount=3500000, expense_date=date.today()),
        Expense(title="Instagram Targeting reklama", category="Marketing", amount=1200000, expense_date=date.today()),
    ])
    db.commit()