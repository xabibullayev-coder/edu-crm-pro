const translations = {
    uz: {
        login_title: "Tizimga kirish",
        login_subtitle: "O'quv markazi boshqaruv tizimi",
        username: "Login (Username)",
        password: "Parol",
        login_btn: "Kirish",
        demo_accounts: "Tezkor kirish (Demo akkauntlar):",
        logout: "Chiqish",
        nav_dashboard: "Bosh sahifa",
        nav_leads: "Lidlar (Voronka)",
        nav_students: "O'quvchilar",
        nav_teachers: "O'qituvchilar",
        nav_groups: "Guruhlar & Kurslar",
        nav_finance: "Moliya & To'lovlar",
        nav_expenses: "Xarajatlar & Oylik",
        nav_ai: "AI Bosh Tahlilchi",
        nav_teacher_cabinet: "Mening guruhlarim & Jurnal",
        nav_student_cabinet: "Mening kabinetim",
        stat_students: "Faol o'quvchilar",
        stat_groups: "Faol guruhlar",
        stat_income: "Umumiy tushum",
        stat_profit: "Sof foyda",
        debtors_title: "Qarzdor o'quvchilar",
        notify_debtors_btn: "Telegram orqali eslatish",
        lead_chart_title: "Lidlar voronkasi statistikasi",
        add_lead: "+ Yangi lid qo'shish",
        add_student: "+ Yangi o'quvchi",
        add_teacher: "+ Yangi o'qituvchi",
        add_course: "+ Yangi kurs",
        add_group: "+ Yangi guruh",
        enroll_student: "Guruhga biriktirish",
        add_payment: "+ To'lov qabul qilish",
        add_expense: "+ Xarajat qo'shish",
        ai_welcome: "Assalomu alaykum! Men EduCRM Pro AI tahlilchisiman. Markaz moliyasi, qarzdorlar yoki kurslar bo'yicha istalgan savol bering.",
        ai_placeholder: "Savolingizni yozing (masalan: Qarzdorlar kimlar?)...",
        send: "Yuborish",
        save_attendance: "Davomat va baholarni saqlash",
        my_salary: "Hisoblangan oylik maosh",
        my_balance: "Mening balansim",
        my_schedule: "Dars jadvalim",
        my_grades: "Davomat va baholarim",
        my_payments: "To'lovlar tarixi"
    },
    ru: {
        login_title: "Вход в систему",
        login_subtitle: "Система управления учебным центром",
        username: "Логин (Username)",
        password: "Пароль",
        login_btn: "Войти",
        demo_accounts: "Быстрый вход (Демо аккаунты):",
        logout: "Выйти",
        nav_dashboard: "Главная",
        nav_leads: "Лиды (Воронка)",
        nav_students: "Ученики",
        nav_teachers: "Учителя",
        nav_groups: "Группы и Курсы",
        nav_finance: "Финансы и Оплаты",
        nav_expenses: "Расходы и Зарплаты",
        nav_ai: "AI Бизнес-Аналитик",
        nav_teacher_cabinet: "Мои группы и Журнал",
        nav_student_cabinet: "Мой кабинет",
        stat_students: "Активные ученики",
        stat_groups: "Активные группы",
        stat_income: "Общая выручка",
        stat_profit: "Чистая прибыль",
        debtors_title: "Должники",
        notify_debtors_btn: "Напомнить в Telegram",
        lead_chart_title: "Статистика воронки лидов",
        add_lead: "+ Новый лид",
        add_student: "+ Новый ученик",
        add_teacher: "+ Новый учитель",
        add_course: "+ Новый курс",
        add_group: "+ Новая группа",
        enroll_student: "Добавить в группу",
        add_payment: "+ Принять оплату",
        add_expense: "+ Добавить расход",
        ai_welcome: "Здравствуйте! Я AI-аналитик EduCRM Pro. Задайте любой вопрос по финансам, должникам или курсам.",
        ai_placeholder: "Введите вопрос (например: Кто должники?)...",
        send: "Отправить",
        save_attendance: "Сохранить посещаемость и оценки",
        my_salary: "Расчетная зарплата",
        my_balance: "Мой баланс",
        my_schedule: "Мое расписание",
        my_grades: "Посещаемость и оценки",
        my_payments: "История оплат"
    },
    en: {
        login_title: "Sign In",
        login_subtitle: "Education Center Management System",
        username: "Username",
        password: "Password",
        login_btn: "Login",
        demo_accounts: "Quick Login (Demo Accounts):",
        logout: "Logout",
        nav_dashboard: "Dashboard",
        nav_leads: "Leads Pipeline",
        nav_students: "Students",
        nav_teachers: "Teachers",
        nav_groups: "Groups & Courses",
        nav_finance: "Finance & Payments",
        nav_expenses: "Expenses & Payroll",
        nav_ai: "AI Business Analyst",
        nav_teacher_cabinet: "My Groups & Journal",
        nav_student_cabinet: "My Cabinet",
        stat_students: "Active Students",
        stat_groups: "Active Groups",
        stat_income: "Total Revenue",
        stat_profit: "Net Profit",
        debtors_title: "Student Debtors",
        notify_debtors_btn: "Remind via Telegram",
        lead_chart_title: "Lead Funnel Analytics",
        add_lead: "+ Add Lead",
        add_student: "+ Add Student",
        add_teacher: "+ Add Teacher",
        add_course: "+ Add Course",
        add_group: "+ Add Group",
        enroll_student: "Enroll to Group",
        add_payment: "+ Accept Payment",
        add_expense: "+ Add Expense",
        ai_welcome: "Hello! I am the EduCRM Pro AI Analyst. Ask me anything about finances, debtors, or courses.",
        ai_placeholder: "Type your question (e.g., Who are the debtors?)...",
        send: "Send",
        save_attendance: "Save Attendance & Grades",
        my_salary: "Estimated Salary",
        my_balance: "My Balance",
        my_schedule: "My Schedule",
        my_grades: "Attendance & Grades",
        my_payments: "Payment History"
    }
};

function getLang() {
    return localStorage.getItem("crm_lang") || "uz";
}

function setLang(lang) {
    localStorage.setItem("crm_lang", lang);
    applyTranslations();
}

function t(key) {
    const lang = getLang();
    return (translations[lang] && translations[lang][key]) || key;
}

function applyTranslations() {
    document.querySelectorAll("[data-i18n]").forEach(el => {
        const key = el.getAttribute("data-i18n");
        el.textContent = t(key);
    });
    document.querySelectorAll("[data-i18n-placeholder]").forEach(el => {
        const key = el.getAttribute("data-i18n-placeholder");
        el.placeholder = t(key);
    });
    const langSelect = document.getElementById("langSwitcher");
    if (langSelect) langSelect.value = getLang();
}