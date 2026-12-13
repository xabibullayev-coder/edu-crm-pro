# 🎓 EduCRM Pro — Education Center Management System

**EduCRM Pro** is a modern, full-stack CRM platform built for education centers and academies. It features Role-Based Access Control (RBAC) for 4 distinct user roles, multi-language support (`UZ`, `RU`, `EN`), automated Telegram parent notifications, and an AI Business Analyst powered by Google Gemini.

## ✨ Key Features

- **4 Dedicated Role Cabinets (RBAC):**
  - 👑 **Director (Super Admin):** Full financial analytics, net profit tracking, center expenses, automated teacher payroll calculation, and AI Business Analyst.
  - 🛡️ **Administrator (Manager):** Lead pipeline (Kanban/funnel status), student & teacher onboarding, courses & group scheduling, tuition fee collection with digital receipts.
  - 👨‍🏫 **Teacher:** Personal group dashboard, electronic attendance & grading journal, automatic salary estimation.
  - 🎓 **Student / Parent:** Class schedule, attendance & grade history, balance & payment receipts.
- **🤖 AI Business Analyst (Gemini 2.5 Flash):** Grounded directly in the live SQL database to answer financial, student debtor, and course performance queries.
- **✈️ Telegram Bot Integration:** Automated parent alerts for student absences, payment confirmations, and one-click debtor reminders.
- **🌐 Multi-language UI:** Instant switching between **O'zbek**, **Русский**, and **English**.

## 🛠️ Tech Stack

- **Backend:** Python, FastAPI, SQLAlchemy, Pydantic, JWT (`python-jose`), `bcrypt`
- **Database:** SQLite (Production-ready for PostgreSQL)
- **Frontend:** HTML5, Tailwind CSS, Vanilla JavaScript (SPA), Chart.js
- **AI & Messaging:** Google GenAI SDK (`google-genai`), Telegram Bot HTTP API

## 🚀 Quick Start
