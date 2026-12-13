from google import genai
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.config import settings
from app.models import User, UserRole, Course, Group, Lead, Payment, Expense


def ask_crm_ai(db: Session, user_message: str, language: str = "uz") -> str:
    if not settings.GEMINI_API_KEY or "YourGeminiApiKey" in settings.GEMINI_API_KEY:
        return "⚠️ .env fayliga haqiqiy GEMINI_API_KEY kiriting! (Google AI Studio'dan bepul olish mumkin)."

    # Bazadan jonli statistikani yig'amiz (Context Grounding)
    total_students = db.query(User).filter(User.role == UserRole.STUDENT, User.is_active == True).count()
    total_teachers = db.query(User).filter(User.role == UserRole.TEACHER, User.is_active == True).count()
    total_groups = db.query(Group).filter(Group.is_active == True).count()
    total_leads = db.query(Lead).count()
    total_income = db.query(func.sum(Payment.amount)).scalar() or 0.0
    total_expense = db.query(func.sum(Expense.amount)).scalar() or 0.0

    debtors = db.query(User).filter(User.role == UserRole.STUDENT, User.balance < 0).all()
    debtors_list = ", ".join([f"{s.full_name} ({s.balance:,.0f} so'm)" for s in debtors]) or "Yo'q"

    courses = db.query(Course).all()
    courses_info = ", ".join([f"{c.name} ({c.monthly_fee:,.0f} so'm)" for c in courses])

    lang_instruction = {
        "uz": "Javobni faqat O'zbek tilida, aniq, qisqa va professional tahlilchi sifatida ber.",
        "ru": "Отвечай только на русском языке, четко, кратко и как профессиональный бизнес-аналитик.",
        "en": "Answer only in English, clearly, concisely, and as a professional business analyst."
    }.get(language, "Javobni O'zbek tilida ber.")

    system_context = f"""
    Sen "EduCRM Pro" o'quv markazi CRM tizimining rasmiy AI Bosh Tahlilchisisan.
    Quyida o'quv markazining HOZIRGI REAL MA'LUMOTLAR BAZASI holati keltirilgan:
    - Faol o'quvchilar soni: {total_students} nafar
    - O'qituvchilar soni: {total_teachers} nafar
    - Faol guruhlar soni: {total_groups} ta
    - Jami lidlar (murojaatlar): {total_leads} ta
    - Umumiy tushum (daromad): {total_income:,.0f} so'm
    - Umumiy xarajatlar: {total_expense:,.0f} so'm
    - Sof foyda: {(total_income - total_expense):,.0f} so'm
    - Qarzdor o'quvchilar: {debtors_list}
    - Mavjud kurslar: {courses_info}

    Qoidalar:
    1. Faqat yuqoridagi real raqamlarga tayanib javob ber. Raqam to'qib chiqarma.
    2. {lang_instruction}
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