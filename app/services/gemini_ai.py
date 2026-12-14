import json
from datetime import date, datetime
from google import genai
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.config import settings
from app.models import (
    User, UserRole, Course, Group, Enrollment,
    Lead, Payment, Expense, Attendance
)


def ask_crm_ai(db: Session, user_message: str, language: str = "uz") -> str:
    if not settings.GEMINI_API_KEY or "YourGeminiApiKey" in settings.GEMINI_API_KEY:
        return "⚠️ .env fayliga haqiqiy GEMINI_API_KEY kiriting! (Google AI Studio'dan bepul olish mumkin)."

    # 1. Umumiy moliyaviy ko'rsatkichlar
    total_income = db.query(func.sum(Payment.amount)).scalar() or 0.0
    total_expense = db.query(func.sum(Expense.amount)).scalar() or 0.0

    # 2. Barcha o'quvchilar (guruhlari, telefoni va balansi/qarzi bilan)
    students = db.query(User).filter(User.role == UserRole.STUDENT).all()
    students_data = []
    for s in students:
        active_groups = [
            e.group.name for e in s.enrollments
            if e.is_active and e.group
        ]
        students_data.append({
            "id": s.id,
            "ism_familiya": s.full_name,
            "username": s.username,
            "telefon": s.phone or "Kiritilmagan",
            "ota_ona_telefoni": s.parent_phone or "Kiritilmagan",
            "guruhlari": active_groups if active_groups else ["Guruhga biriktirilmagan"],
            "balans_somda": s.balance,
            "qarzdormi": s.balance < 0,
            "qarz_summasi_somda": abs(s.balance) if s.balance < 0 else 0,
            "faolmi": s.is_active,
            "royxatdan_otgan_sana": s.created_at.strftime("%Y-%m-%d") if s.created_at else ""
        })

    # 3. Barcha o'qituvchilar (telefoni, maosh foizi va guruhlari bilan)
    teachers = db.query(User).filter(User.role == UserRole.TEACHER).all()
    teachers_data = []
    for t in teachers:
        t_groups = [g.name for g in t.teaching_groups if g.is_active]
        teachers_data.append({
            "id": t.id,
            "ism_familiya": t.full_name,
            "username": t.username,
            "telefon": t.phone or "Kiritilmagan",
            "maosh_foizi": f"{t.salary_percentage}%",
            "guruhlari": t_groups,
            "faolmi": t.is_active
        })

    # 4. Barcha lidlar / nomzodlar (telefoni, kursi, manbasi, holati va sanasi)
    leads = db.query(Lead).order_by(Lead.created_at.desc()).all()
    leads_data = [
        {
            "id": l.id,
            "ism_familiya": l.full_name,
            "telefon": l.phone,
            "qiziqqan_kursi": l.interested_course or "Ko'rsatilmagan",
            "manba": l.source,
            "holati": l.status.value if hasattr(l.status, "value") else str(l.status),
            "izoh": l.notes or "",
            "murojaat_sanasi": l.created_at.strftime("%Y-%m-%d") if l.created_at else ""
        }
        for l in leads
    ]

    # 5. Kurslar va Guruhlar
    courses = db.query(Course).all()
    courses_data = [
        {
            "nomi": c.name,
            "oylik_narxi_somda": c.monthly_fee,
            "davomiyligi_oy": c.duration_months,
            "faolmi": c.is_active
        }
        for c in courses
    ]

    groups = db.query(Group).all()
    groups_data = [
        {
            "guruh_nomi": g.name,
            "kurs": g.course.name if g.course else "",
            "oqituvchi": g.teacher.full_name if g.teacher else "",
            "xona": g.room.name if g.room else "",
            "kunlar": g.schedule_days,
            "vaqt": g.schedule_time,
            "oquvchilar_soni": len([e for e in g.enrollments if e.is_active]),
            "faolmi": g.is_active
        }
        for g in groups
    ]

    # 6. Oxirgi 50 ta to'lov va xarajatlar
    payments = db.query(Payment).order_by(Payment.payment_date.desc()).limit(50).all()
    payments_data = [
        {
            "kvitansiya": p.receipt_number,
            "oquvchi": p.student.full_name if p.student else "",
            "summa_somda": p.amount,
            "usul": p.payment_method.value if hasattr(p.payment_method, "value") else str(p.payment_method),
            "sana": p.payment_date.strftime("%Y-%m-%d") if p.payment_date else "",
            "izoh": p.note or ""
        }
        for p in payments
    ]

    expenses = db.query(Expense).order_by(Expense.expense_date.desc()).limit(50).all()
    expenses_data = [
        {
            "nomi": ex.title,
            "kategoriya": ex.category,
            "summa_somda": ex.amount,
            "sana": str(ex.expense_date) if ex.expense_date else ""
        }
        for ex in expenses
    ]

    # 7. Oxirgi 50 ta davomat va baholar
    attendances = db.query(Attendance).order_by(Attendance.lesson_date.desc()).limit(50).all()
    attendances_data = [
        {
            "sana": str(a.lesson_date),
            "guruh": a.group.name if a.group else "",
            "oquvchi": a.student.full_name if a.student else "",
            "holat": a.status.value if hasattr(a.status, "value") else str(a.status),
            "baho": a.grade,
            "izoh": a.comment or ""
        }
        for a in attendances
    ]

    db_snapshot = {
        "bugungi_sana": str(date.today()),
        "umumiy_statistika": {
            "faol_oquvchilar_soni": len([s for s in students if s.is_active]),
            "qarzdor_oquvchilar_soni": len([s for s in students if s.balance < 0]),
            "oqituvchilar_soni": len([t for t in teachers if t.is_active]),
            "faol_guruhlar_soni": len([g for g in groups if g.is_active]),
            "jami_lidlar_soni": len(leads),
            "umumiy_tushum_somda": total_income,
            "umumiy_xarajat_somda": total_expense,
            "sof_foyda_somda": total_income - total_expense
        },
        "qarzdorlar_royxati": [s for s in students_data if s["qarzdormi"]],
        "barcha_oquvchilar": students_data,
        "oqituvchilar": teachers_data,
        "lidlar_nomzodlar": leads_data,
        "kurslar": courses_data,
        "guruhlar": groups_data,
        "oxirgi_tolovlar": payments_data,
        "xarajatlar": expenses_data,
        "oxirgi_davomat_va_baholar": attendances_data
    }

    lang_instruction = {
        "uz": "Javobni faqat O'zbek tilida, aniq, tushunarli va professional biznes-tahlilchi sifatida ber.",
        "ru": "Отвечай только на русском языке, четко, понятно и как профессиональный бизнес-аналитик.",
        "en": "Answer only in English, clearly, concisely, and as a professional business analyst."
    }.get(language, "Javobni O'zbek tilida ber.")

    system_context = f"""
Sen "EduCRM Pro" o'quv markazi CRM tizimining rasmiy AI Bosh Tahlilchisisan.
Quyida o'quv markazining HOZIRGI REAL MA'LUMOTLAR BAZASI (JSON ko'rinishida) keltirilgan:

{json.dumps(db_snapshot, ensure_ascii=False, indent=2)}

QAT'IY QOIDALAR:
1. Foydalanuvchi kimlar haqida so'rasa (qarzdorlar, lidlar/nomzodlar, o'qituvchilar, o'quvchilar, guruhlar, to'lovlar yoki davomat), FAQAT sonini aytib cheklanma! Har birining ISMI-FAMILIYASI, TELEFON RAQAMI, GURUHI, SUMMASI (qarzi yoki balansi) va SANASINI aniq ro'yxat (1, 2, 3...) ko'rinishida batafsil chiqarib ber.
2. Agar "bugun" deb so'ralsa, `bugungi_sana` ({date.today()}) bilan mos keladigan yozuvlarni ajratib ko'rsat (agar bugungi sana bo'yicha yozuv bo'lmasa, buni ochiq ayt va oxirgi kelgan yozuvlarni ham ko'rsat).
3. Faqat yuqoridagi JSON bazadagi real ma'lumotlarga tayanib javob ber. Bazada yo'q ma'lumotni o'ylab topma.
4. {lang_instruction}
"""

    try:
        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=f"{system_context}\n\nFoydalanuvchi savoli: {user_message}"
        )
        return response.text
    except Exception as e:
        return f"AI xizmatida xatolik yuz berdi: {str(e)}"