import asyncio
import httpx
from app.config import settings
from app.database import SessionLocal
from app.models import Lead, LeadStatus, User, UserRole, Course

user_states = {}


async def send_telegram_notification(chat_id: str, text: str, reply_markup: dict = None) -> bool:
    if not settings.TELEGRAM_BOT_TOKEN or not chat_id:
        return False

    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML"
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(url, json=payload)
            return resp.status_code == 200
    except Exception:
        return False


def get_active_course_names():
    db = SessionLocal()
    try:
        courses = db.query(Course).filter(Course.is_active == True).all()
        return [c.name for c in courses]
    finally:
        db.close()


def save_lead_from_bot(full_name: str, phone: str, course: str):
    db = SessionLocal()
    try:
        lead = Lead(
            full_name=full_name,
            phone=phone,
            interested_course=course or "Umumiy maslahat",
            source="Telegram Kanal / Bot",
            status=LeadStatus.NEW
        )
        db.add(lead)
        db.commit()

        admins = db.query(User).filter(
            User.role.in_([UserRole.DIRECTOR, UserRole.ADMIN]),
            User.telegram_chat_id.isnot(None)
        ).all()
        return [a.telegram_chat_id for a in admins]
    finally:
        db.close()


async def start_telegram_polling():
    if not settings.TELEGRAM_BOT_TOKEN or "123456789:ABC" in settings.TELEGRAM_BOT_TOKEN:
        return

    base_url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}"
    offset = 0

    main_keyboard = {
        "keyboard": [
            [{"text": "✍️ Kursga yozilish"}],
            [{"text": "🆔 Mening Chat ID raqamim"}]
        ],
        "resize_keyboard": True
    }

    async with httpx.AsyncClient(timeout=35.0) as client:
        try:
            await client.get(f"{base_url}/deleteWebhook")
        except Exception:
            pass

        while True:
            try:
                resp = await client.get(
                    f"{base_url}/getUpdates",
                    params={"offset": offset, "timeout": 25}
                )
                if resp.status_code == 200:
                    data = resp.json()
                    for update in data.get("result", []):
                        offset = update["update_id"] + 1
                        message = update.get("message")
                        if not message:
                            continue

                        chat_id = str(message["chat"]["id"])
                        first_name = message["chat"].get("first_name", "Foydalanuvchi")
                        text = message.get("text", "")
                        contact = message.get("contact")

                        # 1. /start buyrug'i (agar ?start=Kurs_Nomi bilan kirsa to'g'ridan-to'g'ri ism so'raydi)
                        if text.startswith("/start"):
                            parts = text.split(maxsplit=1)
                            course_param = parts[1].replace("_", " ") if len(parts) > 1 else ""
                            user_states.pop(chat_id, None)

                            if course_param:
                                user_states[chat_id] = {"step": "ask_name", "course": course_param}
                                await send_telegram_notification(
                                    chat_id,
                                    f"👋 Assalomu alaykum, <b>{first_name}</b>!\n"
                                    f"📚 Siz <b>{course_param}</b> kursiga qiziqish bildirdingiz.\n\n"
                                    f"Ro'yxatdan o'tish uchun <b>ism-familiyangizni</b> yozing:",
                                    {"remove_keyboard": True}
                                )
                            else:
                                await send_telegram_notification(
                                    chat_id,
                                    f"👋 Assalomu alaykum, <b>{first_name}</b>!\n"
                                    f"🎓 <b>EduCRM Pro</b> rasmiy botiga xush kelibsiz.\n\n"
                                    f"Quyidagi tugmalardan birini tanlang:",
                                    main_keyboard
                                )

                        # 2. Chat ID ni ko'rish
                        elif text == "🆔 Mening Chat ID raqamim" or text.startswith("/id"):
                            await send_telegram_notification(
                                chat_id,
                                f"🆔 Sizning Telegram Chat ID raqamingiz:\n\n<code>{chat_id}</code>\n\n"
                                f"<i>(Nusxa olish uchun raqam ustiga bosing va administratorga bering)</i>",
                                main_keyboard
                            )

                        # 3. Kursga yozilish tugmasi bosilganda -> Bazadagi kurslarni tugma qilib chiqaramiz
                        elif text == "✍️ Kursga yozilish":
                            courses = get_active_course_names()
                            user_states[chat_id] = {"step": "ask_course"}
                            
                            course_buttons = [[{"text": c}] for c in courses]
                            if not course_buttons:
                                course_buttons = [[{"text": "Python Backend"}], [{"text": "IELTS"}]]
                                
                            course_kb = {
                                "keyboard": course_buttons,
                                "resize_keyboard": True,
                                "one_time_keyboard": True
                            }
                            await send_telegram_notification(
                                chat_id,
                                "📚 Qaysi kursga yozilmoqchisiz? Quyidagilardan birini tanlang yoki nomini yozing:",
                                course_kb
                            )

                        # 4. Bosqichma-bosqich ariza qabul qilish
                        elif chat_id in user_states:
                            state = user_states[chat_id]

                            if state["step"] == "ask_course" and text:
                                state["course"] = text
                                state["step"] = "ask_name"
                                await send_telegram_notification(
                                    chat_id,
                                    f"✅ Tanlangan kurs: <b>{text}</b>\n\n"
                                    f"👤 Endi <b>ism-familiyangizni</b> kiriting:",
                                    {"remove_keyboard": True}
                                )

                            elif state["step"] == "ask_name" and text:
                                state["full_name"] = text
                                state["step"] = "ask_phone"
                                phone_kb = {
                                    "keyboard": [[{"text": "📞 Telefon raqamni yuborish", "request_contact": True}]],
                                    "resize_keyboard": True,
                                    "one_time_keyboard": True
                                }
                                await send_telegram_notification(
                                    chat_id,
                                    "📞 Telefon raqamingizni yozing yoki pastdagi tugmani bosing:",
                                    phone_kb
                                )

                            elif state["step"] == "ask_phone":
                                phone_num = contact["phone_number"] if contact else text
                                if phone_num:
                                    selected_course = state.get("course", "Umumiy maslahat")
                                    admin_ids = save_lead_from_bot(
                                        state["full_name"],
                                        phone_num,
                                        selected_course
                                    )
                                    user_states.pop(chat_id, None)

                                    await send_telegram_notification(
                                        chat_id,
                                        f"✅ <b>Rahmat, {state['full_name']}!</b>\n"
                                        f"📚 Kurs: <b>{selected_course}</b>\n"
                                        f"Sizning arizangiz qabul qilindi. Tez orada operatorimiz bog'lanadi!",
                                        main_keyboard
                                    )

                                    for adm_id in admin_ids:
                                        await send_telegram_notification(
                                            adm_id,
                                            f"🔥 <b>Telegram Botdan yangi Lid!</b>\n"
                                            f"👤 Ism: <b>{state['full_name']}</b>\n"
                                            f"📞 Tel: <code>{phone_num}</code>\n"
                                            f"📚 Kurs: <b>{selected_course}</b>"
                                        )

            except asyncio.CancelledError:
                break
            except Exception:
                await asyncio.sleep(3)