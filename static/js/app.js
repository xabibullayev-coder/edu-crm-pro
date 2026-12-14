const token = localStorage.getItem("crm_token");
const role = localStorage.getItem("crm_role");
const fullName = localStorage.getItem("crm_name");

if (!token || !role) {
    window.location.href = "/";
}

let currentSection = "";
let leadChartInstance = null;
const AI_CHAT_STORAGE_KEY = "educrm_ai_chat_history";

// API Helper
async function apiFetch(url, options = {}) {
    const headers = {
        "Authorization": `Bearer ${token}`,
        ...(options.headers || {})
    };
    if (options.body && !(options.body instanceof FormData)) {
        headers["Content-Type"] = "application/json";
    }
    const res = await fetch(url, { ...options, headers });
    if (res.status === 401) {
        logout();
        return null;
    }
    const data = await res.json();
    if (!res.ok) {
        alert(data.detail || "Xatolik yuz berdi!");
        return null;
    }
    return data;
}

function logout() {
    localStorage.removeItem("crm_token");
    localStorage.removeItem("crm_role");
    localStorage.removeItem("crm_name");
    sessionStorage.removeItem(AI_CHAT_STORAGE_KEY);
    window.location.href = "/";
}

function formatMoney(num) {
    return Number(num || 0).toLocaleString("uz-UZ") + " so'm";
}

function openModal(title, html) {
    document.getElementById("modalTitle").textContent = title;
    document.getElementById("modalBody").innerHTML = html;
    document.getElementById("globalModal").classList.remove("hidden");
}

function closeModal() {
    document.getElementById("globalModal").classList.add("hidden");
}

function changeLanguage(lang) {
    setLang(lang);
    buildSidebar();
    navigate(currentSection);
}

// Sidebar Menu Configuration per Role
function buildSidebar() {
    document.getElementById("userNameDisplay").textContent = fullName;
    document.getElementById("userRoleBadge").textContent = role;

    const menus = {
        director: [
            { id: "dashboard", icon: "📊", key: "nav_dashboard" },
            { id: "leads", icon: "🎯", key: "nav_leads" },
            { id: "students", icon: "🎓", key: "nav_students" },
            { id: "teachers", icon: "👨‍🏫", key: "nav_teachers" },
            { id: "groups", icon: "📚", key: "nav_groups" },
            { id: "finance", icon: "💳", key: "nav_finance" },
            { id: "expenses", icon: "📉", key: "nav_expenses" },
            { id: "ai", icon: "🤖", key: "nav_ai" }
        ],
        admin: [
            { id: "dashboard", icon: "📊", key: "nav_dashboard" },
            { id: "leads", icon: "🎯", key: "nav_leads" },
            { id: "students", icon: "🎓", key: "nav_students" },
            { id: "teachers", icon: "👨‍🏫", key: "nav_teachers" },
            { id: "groups", icon: "📚", key: "nav_groups" },
            { id: "finance", icon: "💳", key: "nav_finance" },
            { id: "ai", icon: "🤖", key: "nav_ai" }
        ],
        teacher: [
            { id: "teacher_cabinet", icon: "📋", key: "nav_teacher_cabinet" }
        ],
        student: [
            { id: "student_cabinet", icon: "🎒", key: "nav_student_cabinet" }
        ]
    };

    const nav = document.getElementById("sidebarNav");
    const items = menus[role] || [];
    nav.innerHTML = items.map(item => `
        <button onclick="navigate('${item.id}')" id="nav-${item.id}"
            class="sidebar-link w-full flex items-center gap-3 px-4 py-2.5 rounded-xl text-left hover:bg-slate-800 hover:text-white transition ${currentSection === item.id ? 'active' : ''}">
            <span>${item.icon}</span>
            <span>${t(item.key)}</span>
        </button>
    `).join("");
}

async function navigate(section) {
    currentSection = section;
    document.querySelectorAll(".sidebar-link").forEach(el => el.classList.remove("active"));
    const activeBtn = document.getElementById(`nav-${section}`);
    if (activeBtn) activeBtn.classList.add("active");

    const titleMap = {
        dashboard: "nav_dashboard",
        leads: "nav_leads",
        students: "nav_students",
        teachers: "nav_teachers",
        groups: "nav_groups",
        finance: "nav_finance",
        expenses: "nav_expenses",
        ai: "nav_ai",
        teacher_cabinet: "nav_teacher_cabinet",
        student_cabinet: "nav_student_cabinet"
    };
    document.getElementById("pageTitle").textContent = t(titleMap[section] || section);

    const container = document.getElementById("mainContent");
    container.innerHTML = `<div class="text-center py-12 text-slate-400">Yuklanmoqda...</div>`;

    if (section === "dashboard") await renderAdminDashboard(container);
    else if (section === "leads") await renderLeads(container);
    else if (section === "students") await renderUsers(container, "student");
    else if (section === "teachers") await renderUsers(container, "teacher");
    else if (section === "groups") await renderGroupsAndCourses(container);
    else if (section === "finance") await renderPayments(container);
    else if (section === "expenses") await renderExpensesAndPayroll(container);
    else if (section === "ai") renderAIChat(container);
    else if (section === "teacher_cabinet") await renderTeacherCabinet(container);
    else if (section === "student_cabinet") await renderStudentCabinet(container);
}

// ==========================================
// 1. DIRECTOR & ADMIN DASHBOARD
// ==========================================
async function renderAdminDashboard(container) {
    const data = await apiFetch("/api/admin/dashboard");
    if (!data) return;

    container.innerHTML = `
        <div class="flex flex-wrap justify-between items-center gap-3 bg-white p-4 rounded-2xl shadow-xs border border-slate-200 fade-in">
            <div>
                <h2 class="font-bold text-slate-800 text-sm">📊 Oylik va umumiy Excel hisobotlar</h2>
                <p class="text-xs text-slate-500">O'quvchilar, o'qituvchilar, to'lovlar va xarajatlarni alohida yoki bitta faylda yuklab oling</p>
            </div>
            <button onclick="showExcelExportModal('all')" class="px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-semibold rounded-xl shadow-xs flex items-center gap-2 transition">
                <span>📥</span> <span>Excel hisobot yuklash</span>
            </button>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5 fade-in">
            <div class="bg-white p-5 rounded-2xl shadow-xs border border-slate-200">
                <p class="text-xs font-semibold text-slate-400 uppercase">${t("stat_students")}</p>
                <p class="text-2xl font-bold text-slate-800 mt-1">${data.total_students} nafar</p>
            </div>
            <div class="bg-white p-5 rounded-2xl shadow-xs border border-slate-200">
                <p class="text-xs font-semibold text-slate-400 uppercase">${t("stat_groups")}</p>
                <p class="text-2xl font-bold text-indigo-600 mt-1">${data.active_groups} ta</p>
            </div>
            <div class="bg-white p-5 rounded-2xl shadow-xs border border-slate-200">
                <p class="text-xs font-semibold text-slate-400 uppercase">${t("stat_income")}</p>
                <p class="text-2xl font-bold text-emerald-600 mt-1">${formatMoney(data.total_income)}</p>
            </div>
            <div class="bg-white p-5 rounded-2xl shadow-xs border border-slate-200">
                <p class="text-xs font-semibold text-slate-400 uppercase">${t("stat_profit")}</p>
                <p class="text-2xl font-bold ${data.net_profit >= 0 ? 'text-blue-600' : 'text-red-600'} mt-1">${formatMoney(data.net_profit)}</p>
            </div>
        </div>

        <div class="grid grid-cols-1 lg:grid-cols-2 gap-6 fade-in">
            <!-- Lead Funnel Chart -->
            <div class="bg-white p-6 rounded-2xl shadow-xs border border-slate-200">
                <h3 class="font-bold text-slate-800 mb-4">${t("lead_chart_title")}</h3>
                <canvas id="leadFunnelChart" height="190"></canvas>
            </div>

            <!-- Debtors List -->
            <div class="bg-white p-6 rounded-2xl shadow-xs border border-slate-200">
                <div class="flex justify-between items-center mb-4">
                    <h3 class="font-bold text-slate-800">${t("debtors_title")} (${data.debtors.length})</h3>
                    <button onclick="notifyDebtors()" class="px-3 py-1.5 bg-sky-600 hover:bg-sky-700 text-white text-xs font-semibold rounded-lg transition">
                        ✈️ ${t("notify_debtors_btn")}
                    </button>
                </div>
                <div class="overflow-x-auto">
                    <table class="w-full text-sm text-left">
                        <thead class="text-xs text-slate-400 uppercase bg-slate-50">
                            <tr>
                                <th class="px-3 py-2">O'quvchi</th>
                                <th class="px-3 py-2">Telefon</th>
                                <th class="px-3 py-2 text-right">Qarzdorlik</th>
                            </tr>
                        </thead>
                        <tbody class="divide-y divide-slate-100">
                            ${data.debtors.length ? data.debtors.map(d => `
                                <tr>
                                    <td class="px-3 py-2.5 font-medium">${d.full_name}</td>
                                    <td class="px-3 py-2.5 text-slate-500">${d.phone || '-'}</td>
                                    <td class="px-3 py-2.5 text-right font-bold text-red-600">${formatMoney(d.balance)}</td>
                                </tr>
                            `).join("") : `<tr><td colspan="3" class="py-6 text-center text-slate-400">Qarzdorlar yo'q 🎉</td></tr>`}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    `;

    const ctx = document.getElementById("leadFunnelChart");
    if (leadChartInstance) leadChartInstance.destroy();
    leadChartInstance = new Chart(ctx, {
        type: "bar",
        data: {
            labels: ["Yangi", "Bog'lanildi", "Sinov darsi", "O'quvchi bo'ldi", "Rad etildi"],
            datasets: [{
                label: "Lidlar soni",
                data: [
                    data.lead_stats.new || 0,
                    data.lead_stats.contacted || 0,
                    data.lead_stats.trial || 0,
                    data.lead_stats.enrolled || 0,
                    data.lead_stats.rejected || 0
                ],
                backgroundColor: ["#6366f1", "#3b82f6", "#f59e0b", "#10b981", "#ef4444"],
                borderRadius: 8
            }]
        },
        options: { responsive: true, plugins: { legend: { display: false } } }
    });
}

async function notifyDebtors() {
    const res = await apiFetch("/api/ai/notify-debtors", { method: "POST" });
    if (res) alert(res.message);
}

// ==========================================
// 2. LEADS PIPELINE (VORONKA)
// ==========================================
async function renderLeads(container) {
    const leads = await apiFetch("/api/admin/leads");
    if (!leads) return;

    const statusColors = {
        new: "bg-indigo-100 text-indigo-700",
        contacted: "bg-blue-100 text-blue-700",
        trial: "bg-amber-100 text-amber-700",
        enrolled: "bg-emerald-100 text-emerald-700",
        rejected: "bg-red-100 text-red-700"
    };

    container.innerHTML = `
        <div class="flex justify-end">
            <button onclick="showAddLeadModal()" class="px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-semibold rounded-xl shadow-sm">
                ${t("add_lead")}
            </button>
        </div>
        <div class="bg-white rounded-2xl shadow-xs border border-slate-200 overflow-hidden fade-in">
            <table class="w-full text-sm text-left">
                <thead class="text-xs text-slate-500 uppercase bg-slate-50 border-b border-slate-200">
                    <tr>
                        <th class="px-5 py-3">F.I.Sh</th>
                        <th class="px-5 py-3">Telefon</th>
                        <th class="px-5 py-3">Kurs</th>
                        <th class="px-5 py-3">Manba</th>
                        <th class="px-5 py-3">Holati</th>
                    </tr>
                </thead>
                <tbody class="divide-y divide-slate-100">
                    ${leads.map(l => `
                        <tr class="hover:bg-slate-50">
                            <td class="px-5 py-3 font-semibold">${l.full_name}</td>
                            <td class="px-5 py-3">${l.phone}</td>
                            <td class="px-5 py-3">${l.interested_course || '-'}</td>
                            <td class="px-5 py-3 text-slate-500">${l.source}</td>
                            <td class="px-5 py-3">
                                <select onchange="changeLeadStatus(${l.id}, this.value)" class="px-2.5 py-1 rounded-lg text-xs font-bold ${statusColors[l.status]}">
                                    <option value="new" ${l.status === 'new' ? 'selected' : ''}>Yangi</option>
                                    <option value="contacted" ${l.status === 'contacted' ? 'selected' : ''}>Bog'lanildi</option>
                                    <option value="trial" ${l.status === 'trial' ? 'selected' : ''}>Sinov darsi</option>
                                    <option value="enrolled" ${l.status === 'enrolled' ? 'selected' : ''}>O'quvchiga aylandi</option>
                                    <option value="rejected" ${l.status === 'rejected' ? 'selected' : ''}>Rad etildi</option>
                                </select>
                            </td>
                        </tr>
                    `).join("")}
                </tbody>
            </table>
        </div>
    `;
}

function showAddLeadModal() {
    openModal(t("add_lead"), `
        <form onsubmit="submitLead(event)" class="space-y-3 text-sm">
            <div>
                <label class="block text-xs font-semibold text-slate-600 mb-1">To'liq ism-familiya (F.I.Sh)</label>
                <input id="leadName" required placeholder="Masalan: Jasur Karimov" class="w-full px-3 py-2 border rounded-xl">
            </div>
            <div>
                <label class="block text-xs font-semibold text-slate-600 mb-1">Telefon raqami</label>
                <input id="leadPhone" required placeholder="+998901234567" class="w-full px-3 py-2 border rounded-xl">
            </div>
            <div>
                <label class="block text-xs font-semibold text-slate-600 mb-1">Qiziqqan kursi</label>
                <input id="leadCourse" placeholder="Masalan: Python Backend" class="w-full px-3 py-2 border rounded-xl">
            </div>
            <div>
                <label class="block text-xs font-semibold text-slate-600 mb-1">Qayerdan keldi (Manba)</label>
                <select id="leadSource" class="w-full px-3 py-2 border rounded-xl">
                    <option value="Instagram">Instagram</option>
                    <option value="Telegram">Telegram</option>
                    <option value="Tavsiya">Tavsiya</option>
                </select>
            </div>
            <button type="submit" class="w-full py-2.5 bg-indigo-600 text-white font-semibold rounded-xl">Saqlash</button>
        </form>
    `);
}

async function submitLead(e) {
    e.preventDefault();
    const res = await apiFetch("/api/admin/leads", {
        method: "POST",
        body: JSON.stringify({
            full_name: document.getElementById("leadName").value,
            phone: document.getElementById("leadPhone").value,
            interested_course: document.getElementById("leadCourse").value,
            source: document.getElementById("leadSource").value
        })
    });
    if (res) {
        closeModal();
        navigate("leads");
    }
}

async function changeLeadStatus(id, status) {
    await apiFetch(`/api/admin/leads/${id}/status`, {
        method: "PATCH",
        body: JSON.stringify({ status })
    });
}

// ==========================================
// 3. STUDENTS & TEACHERS MANAGEMENT
// ==========================================
async function renderUsers(container, targetRole) {
    const users = await apiFetch(`/api/admin/users?role=${targetRole}`);
    if (!users) return;

    const btnText = targetRole === "student" ? t("add_student") : t("add_teacher");
    const excelType = targetRole === "student" ? "students" : "teachers";

    container.innerHTML = `
        <div class="flex flex-wrap gap-2 justify-end">
            <button onclick="downloadExcelReport('${excelType}', '')" class="px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-semibold rounded-xl">
                📥 Excel yuklash
            </button>
            <button onclick="showAddUserModal('${targetRole}')" class="px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-semibold rounded-xl">
                ${btnText}
            </button>
        </div>
        <div class="bg-white rounded-2xl shadow-xs border border-slate-200 overflow-hidden fade-in">
            <table class="w-full text-sm text-left">
                <thead class="text-xs text-slate-500 uppercase bg-slate-50 border-b border-slate-200">
                    <tr>
                        <th class="px-5 py-3">F.I.Sh</th>
                        <th class="px-5 py-3">Username</th>
                        <th class="px-5 py-3">Telefon</th>
                        <th class="px-5 py-3">${targetRole === 'student' ? 'Balans' : 'Oylik foizi'}</th>
                    </tr>
                </thead>
                <tbody class="divide-y divide-slate-100">
                    ${users.map(u => `
                        <tr class="hover:bg-slate-50">
                            <td class="px-5 py-3 font-semibold">${u.full_name}</td>
                            <td class="px-5 py-3 text-slate-500">@${u.username}</td>
                            <td class="px-5 py-3">${u.phone || '-'}</td>
                            <td class="px-5 py-3 font-bold ${targetRole === 'student' ? (u.balance < 0 ? 'text-red-600' : 'text-emerald-600') : 'text-indigo-600'}">
                                ${targetRole === 'student' ? formatMoney(u.balance) : u.salary_percentage + '%'}
                            </td>
                        </tr>
                    `).join("")}
                </tbody>
            </table>
        </div>
    `;
}

function showAddUserModal(targetRole) {
    openModal(targetRole === "student" ? t("add_student") : t("add_teacher"), `
        <form onsubmit="submitUser(event, '${targetRole}')" class="space-y-3 text-sm">
            <div>
                <label class="block text-xs font-semibold text-slate-600 mb-1">To'liq ism-familiya</label>
                <input id="uFullName" required placeholder="Masalan: Alisher Valiyev" class="w-full px-3 py-2 border rounded-xl">
            </div>
            <div>
                <label class="block text-xs font-semibold text-slate-600 mb-1">Login (tizimga kirish uchun username)</label>
                <input id="uUsername" required placeholder="Masalan: alisher_uz" class="w-full px-3 py-2 border rounded-xl">
            </div>
            <div>
                <label class="block text-xs font-semibold text-slate-600 mb-1">Parol</label>
                <input id="uPassword" required type="password" placeholder="Kamida 6 ta belgi" class="w-full px-3 py-2 border rounded-xl">
            </div>
            <div>
                <label class="block text-xs font-semibold text-slate-600 mb-1">Telefon raqami</label>
                <input id="uPhone" placeholder="+998901234567" class="w-full px-3 py-2 border rounded-xl">
            </div>
            ${targetRole === 'student'
                ? `<div>
                    <label class="block text-xs font-semibold text-slate-600 mb-1">Ota-ona Telegram Chat ID (ixtiyoriy)</label>
                    <input id="uTgId" placeholder="Masalan: 123456789" class="w-full px-3 py-2 border rounded-xl">
                   </div>`
                : `<div>
                    <label class="block text-xs font-semibold text-slate-600 mb-1">Oylik maosh ulushi (%)</label>
                    <input id="uPercent" type="number" min="1" max="100" value="40" placeholder="Masalan: 40" class="w-full px-3 py-2 border rounded-xl">
                    <p class="text-[11px] text-slate-400 mt-1">Guruh to'lovlaridan o'qituvchiga beriladigan foiz ulushi</p>
                   </div>`
            }
            <button type="submit" class="w-full py-2.5 bg-indigo-600 text-white font-semibold rounded-xl">Yaratish</button>
        </form>
    `);
}

async function submitUser(e, targetRole) {
    e.preventDefault();
    const payload = {
        full_name: document.getElementById("uFullName").value,
        username: document.getElementById("uUsername").value,
        password: document.getElementById("uPassword").value,
        phone: document.getElementById("uPhone").value,
        role: targetRole
    };
    if (targetRole === "student") {
        payload.telegram_chat_id = document.getElementById("uTgId").value || null;
    } else {
        payload.salary_percentage = parseFloat(document.getElementById("uPercent").value || 40);
    }
    const res = await apiFetch("/api/admin/users", { method: "POST", body: JSON.stringify(payload) });
    if (res) {
        closeModal();
        navigate(targetRole === "student" ? "students" : "teachers");
    }
}

// ==========================================
// 4. GROUPS & COURSES
// ==========================================
async function renderGroupsAndCourses(container) {
    const [groups, courses] = await Promise.all([
        apiFetch("/api/admin/groups"),
        apiFetch("/api/admin/courses")
    ]);
    if (!groups || !courses) return;

    container.innerHTML = `
        <div class="flex flex-wrap gap-3 justify-end">
            <button onclick="showAddCourseModal()" class="px-4 py-2 bg-slate-800 hover:bg-slate-900 text-white text-sm font-semibold rounded-xl">${t("add_course")}</button>
            <button onclick="showAddGroupModal()" class="px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-semibold rounded-xl">${t("add_group")}</button>
            <button onclick="showEnrollModal()" class="px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-semibold rounded-xl">+ ${t("enroll_student")}</button>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-2 gap-5 fade-in">
            ${groups.map(g => `
                <div class="bg-white p-5 rounded-2xl shadow-xs border border-slate-200">
                    <div class="flex justify-between items-start">
                        <div>
                            <span class="px-2.5 py-0.5 text-xs font-bold rounded-full bg-indigo-50 text-indigo-600">${g.course_name}</span>
                            <h3 class="text-lg font-bold text-slate-800 mt-1">${g.name}</h3>
                        </div>
                        <span class="text-sm font-bold text-emerald-600">${formatMoney(g.monthly_fee)}</span>
                    </div>
                    <div class="mt-3 text-xs text-slate-500 space-y-1">
                        <p>👨‍🏫 Ustoz: <strong class="text-slate-700">${g.teacher_name}</strong></p>
                        <p>🕒 Vaqt: <strong class="text-slate-700">${g.schedule_days} | ${g.schedule_time}</strong> (${g.room_name})</p>
                        <p>👥 O'quvchilar: <strong class="text-slate-700">${g.student_count} nafar</strong></p>
                    </div>
                </div>
            `).join("")}
        </div>
    `;
}

function showAddCourseModal() {
    openModal(t("add_course"), `
        <form onsubmit="submitCourse(event)" class="space-y-3 text-sm">
            <div>
                <label class="block text-xs font-semibold text-slate-600 mb-1">Kurs nomi</label>
                <input id="cName" required placeholder="Masalan: Frontend React" class="w-full px-3 py-2 border rounded-xl">
            </div>
            <div>
                <label class="block text-xs font-semibold text-slate-600 mb-1">Oylik to'lov summasi (so'mda)</label>
                <input id="cFee" required type="number" placeholder="Masalan: 500000" class="w-full px-3 py-2 border rounded-xl">
            </div>
            <div>
                <label class="block text-xs font-semibold text-slate-600 mb-1">Kurs davomiyligi (oy)</label>
                <input id="cDur" required type="number" value="4" placeholder="Masalan: 4" class="w-full px-3 py-2 border rounded-xl">
            </div>
            <button type="submit" class="w-full py-2.5 bg-indigo-600 text-white font-semibold rounded-xl">Saqlash</button>
        </form>
    `);
}

async function submitCourse(e) {
    e.preventDefault();
    const res = await apiFetch("/api/admin/courses", {
        method: "POST",
        body: JSON.stringify({
            name: document.getElementById("cName").value,
            monthly_fee: parseFloat(document.getElementById("cFee").value),
            duration_months: parseInt(document.getElementById("cDur").value)
        })
    });
    if (res) { closeModal(); navigate("groups"); }
}

async function showAddGroupModal() {
    const [courses, teachers, rooms] = await Promise.all([
        apiFetch("/api/admin/courses"),
        apiFetch("/api/admin/users?role=teacher"),
        apiFetch("/api/admin/rooms")
    ]);
    openModal(t("add_group"), `
        <form onsubmit="submitGroup(event)" class="space-y-3 text-sm">
            <div>
                <label class="block text-xs font-semibold text-slate-600 mb-1">Guruh nomi</label>
                <input id="gName" required placeholder="Masalan: Py-202" class="w-full px-3 py-2 border rounded-xl">
            </div>
            <div>
                <label class="block text-xs font-semibold text-slate-600 mb-1">Yo'nalish (Kurs)</label>
                <select id="gCourse" class="w-full px-3 py-2 border rounded-xl">
                    ${courses.map(c => `<option value="${c.id}">${c.name}</option>`).join("")}
                </select>
            </div>
            <div>
                <label class="block text-xs font-semibold text-slate-600 mb-1">O'qituvchi</label>
                <select id="gTeacher" class="w-full px-3 py-2 border rounded-xl">
                    ${teachers.map(t => `<option value="${t.id}">${t.full_name}</option>`).join("")}
                </select>
            </div>
            <div>
                <label class="block text-xs font-semibold text-slate-600 mb-1">Xona</label>
                <select id="gRoom" class="w-full px-3 py-2 border rounded-xl">
                    ${rooms.map(r => `<option value="${r.id}">${r.name}</option>`).join("")}
                </select>
            </div>
            <div>
                <label class="block text-xs font-semibold text-slate-600 mb-1">Dars kunlari</label>
                <input id="gDays" required value="Du-Chor-Jum" placeholder="Du-Chor-Jum" class="w-full px-3 py-2 border rounded-xl">
            </div>
            <div>
                <label class="block text-xs font-semibold text-slate-600 mb-1">Dars vaqti</label>
                <input id="gTime" required value="15:00 - 17:00" placeholder="15:00 - 17:00" class="w-full px-3 py-2 border rounded-xl">
            </div>
            <button type="submit" class="w-full py-2.5 bg-indigo-600 text-white font-semibold rounded-xl">Guruh ochish</button>
        </form>
    `);
}

async function submitGroup(e) {
    e.preventDefault();
    const res = await apiFetch("/api/admin/groups", {
        method: "POST",
        body: JSON.stringify({
            name: document.getElementById("gName").value,
            course_id: parseInt(document.getElementById("gCourse").value),
            teacher_id: parseInt(document.getElementById("gTeacher").value),
            room_id: parseInt(document.getElementById("gRoom").value),
            schedule_days: document.getElementById("gDays").value,
            schedule_time: document.getElementById("gTime").value
        })
    });
    if (res) { closeModal(); navigate("groups"); }
}

async function showEnrollModal() {
    const [students, groups] = await Promise.all([
        apiFetch("/api/admin/users?role=student"),
        apiFetch("/api/admin/groups")
    ]);
    openModal(t("enroll_student"), `
        <form onsubmit="submitEnroll(event)" class="space-y-3 text-sm">
            <div>
                <label class="block text-xs font-semibold text-slate-600 mb-1">O'quvchini tanlang</label>
                <select id="enStudent" class="w-full px-3 py-2 border rounded-xl">
                    ${students.map(s => `<option value="${s.id}">${s.full_name}</option>`).join("")}
                </select>
            </div>
            <div>
                <label class="block text-xs font-semibold text-slate-600 mb-1">Guruhni tanlang</label>
                <select id="enGroup" class="w-full px-3 py-2 border rounded-xl">
                    ${groups.map(g => `<option value="${g.id}">${g.name} (${g.course_name})</option>`).join("")}
                </select>
            </div>
            <button type="submit" class="w-full py-2.5 bg-emerald-600 text-white font-semibold rounded-xl">Guruhga qo'shish</button>
        </form>
    `);
}

async function submitEnroll(e) {
    e.preventDefault();
    const res = await apiFetch("/api/admin/enroll", {
        method: "POST",
        body: JSON.stringify({
            student_id: parseInt(document.getElementById("enStudent").value),
            group_id: parseInt(document.getElementById("enGroup").value)
        })
    });
    if (res) { alert(res.message); closeModal(); navigate("groups"); }
}

// ==========================================
// 5. FINANCE & PAYMENTS
// ==========================================
async function renderPayments(container) {
    const payments = await apiFetch("/api/admin/payments");
    if (!payments) return;

    container.innerHTML = `
        <div class="flex flex-wrap gap-2 justify-end">
            <button onclick="showExcelExportModal('payments')" class="px-4 py-2 bg-slate-800 hover:bg-slate-900 text-white text-sm font-semibold rounded-xl">
                📥 To'lovlar Excel
            </button>
            <button onclick="showPaymentModal()" class="px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-semibold rounded-xl">
                ${t("add_payment")}
            </button>
        </div>
        <div class="bg-white rounded-2xl shadow-xs border border-slate-200 overflow-hidden fade-in">
            <table class="w-full text-sm text-left">
                <thead class="text-xs text-slate-500 uppercase bg-slate-50 border-b border-slate-200">
                    <tr>
                        <th class="px-5 py-3">Kvitansiya</th>
                        <th class="px-5 py-3">O'quvchi</th>
                        <th class="px-5 py-3">Summa</th>
                        <th class="px-5 py-3">Usul</th>
                        <th class="px-5 py-3">Sana</th>
                    </tr>
                </thead>
                <tbody class="divide-y divide-slate-100">
                    ${payments.map(p => `
                        <tr class="hover:bg-slate-50">
                            <td class="px-5 py-3 font-mono text-xs text-indigo-600 font-bold">${p.receipt_number}</td>
                            <td class="px-5 py-3 font-semibold">${p.student_name}</td>
                            <td class="px-5 py-3 font-bold text-emerald-600">+${formatMoney(p.amount)}</td>
                            <td class="px-5 py-3 uppercase text-xs">${p.payment_method}</td>
                            <td class="px-5 py-3 text-slate-500">${p.payment_date}</td>
                        </tr>
                    `).join("")}
                </tbody>
            </table>
        </div>
    `;
}

async function showPaymentModal() {
    const students = await apiFetch("/api/admin/users?role=student");
    openModal(t("add_payment"), `
        <form onsubmit="submitPayment(event)" class="space-y-3 text-sm">
            <div>
                <label class="block text-xs font-semibold text-slate-600 mb-1">O'quvchi</label>
                <select id="payStudent" class="w-full px-3 py-2 border rounded-xl">
                    ${students.map(s => `<option value="${s.id}">${s.full_name} (Balans: ${formatMoney(s.balance)})</option>`).join("")}
                </select>
            </div>
            <div>
                <label class="block text-xs font-semibold text-slate-600 mb-1">To'lov summasi (so'mda)</label>
                <input id="payAmount" required type="number" placeholder="Masalan: 500000" class="w-full px-3 py-2 border rounded-xl">
            </div>
            <div>
                <label class="block text-xs font-semibold text-slate-600 mb-1">To'lov usuli</label>
                <select id="payMethod" class="w-full px-3 py-2 border rounded-xl">
                    <option value="cash">Naqd</option>
                    <option value="card">Plastik karta</option>
                    <option value="transfer">Bank o'tkazma</option>
                </select>
            </div>
            <div>
                <label class="block text-xs font-semibold text-slate-600 mb-1">Izoh</label>
                <input id="payNote" placeholder="Masalan: Yanvar oyi uchun" class="w-full px-3 py-2 border rounded-xl">
            </div>
            <button type="submit" class="w-full py-2.5 bg-emerald-600 text-white font-semibold rounded-xl">To'lovni tasdiqlash</button>
        </form>
    `);
}

async function submitPayment(e) {
    e.preventDefault();
    const res = await apiFetch("/api/admin/payments", {
        method: "POST",
        body: JSON.stringify({
            student_id: parseInt(document.getElementById("payStudent").value),
            amount: parseFloat(document.getElementById("payAmount").value),
            payment_method: document.getElementById("payMethod").value,
            note: document.getElementById("payNote").value
        })
    });
    if (res) {
        alert(`✅ To'lov qabul qilindi! Kvitansiya: ${res.receipt_number}`);
        closeModal();
        navigate("finance");
    }
}

// ==========================================
// 6. DIRECTOR: EXPENSES & TEACHER PAYROLL
// ==========================================
async function renderExpensesAndPayroll(container) {
    const [expenses, dash] = await Promise.all([
        apiFetch("/api/admin/expenses"),
        apiFetch("/api/admin/dashboard")
    ]);
    if (!expenses || !dash) return;

    container.innerHTML = `
        <div class="grid grid-cols-1 lg:grid-cols-2 gap-6 fade-in">
            <!-- Teacher Payroll -->
            <div class="bg-white p-6 rounded-2xl shadow-xs border border-slate-200">
                <div class="flex justify-between items-center mb-4">
                    <h3 class="font-bold text-slate-800">👨‍🏫 O'qituvchilar oylik hisoboti</h3>
                    <button onclick="downloadExcelReport('teachers', '')" class="px-3 py-1.5 bg-emerald-600 text-white text-xs font-semibold rounded-lg">📥 Excel</button>
                </div>
                <table class="w-full text-sm text-left">
                    <thead class="text-xs text-slate-400 uppercase bg-slate-50">
                        <tr>
                            <th class="px-3 py-2">O'qituvchi</th>
                            <th class="px-3 py-2">Ulush</th>
                            <th class="px-3 py-2 text-right">Hisoblangan maosh</th>
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-slate-100">
                        ${dash.teacher_salaries.map(ts => `
                            <tr>
                                <td class="px-3 py-2.5 font-semibold">${ts.full_name}</td>
                                <td class="px-3 py-2.5">${ts.percentage}%</td>
                                <td class="px-3 py-2.5 text-right font-bold text-indigo-600">${formatMoney(ts.calculated_salary)}</td>
                            </tr>
                        `).join("")}
                    </tbody>
                </table>
            </div>

            <!-- Center Expenses -->
            <div class="bg-white p-6 rounded-2xl shadow-xs border border-slate-200">
                <div class="flex justify-between items-center mb-4">
                    <h3 class="font-bold text-slate-800">📉 Markaz xarajatlari</h3>
                    <div class="flex gap-2">
                        <button onclick="showExcelExportModal('expenses')" class="px-3 py-1.5 bg-slate-800 text-white text-xs font-semibold rounded-lg">📥 Excel</button>
                        <button onclick="showAddExpenseModal()" class="px-3 py-1.5 bg-red-600 text-white text-xs font-semibold rounded-lg">${t("add_expense")}</button>
                    </div>
                </div>
                <table class="w-full text-sm text-left">
                    <thead class="text-xs text-slate-400 uppercase bg-slate-50">
                        <tr>
                            <th class="px-3 py-2">Nomi</th>
                            <th class="px-3 py-2">Kategoriya</th>
                            <th class="px-3 py-2 text-right">Summa</th>
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-slate-100">
                        ${expenses.map(ex => `
                            <tr>
                                <td class="px-3 py-2.5 font-medium">${ex.title}</td>
                                <td class="px-3 py-2.5 text-slate-500">${ex.category}</td>
                                <td class="px-3 py-2.5 text-right font-bold text-red-600">-${formatMoney(ex.amount)}</td>
                            </tr>
                        `).join("")}
                    </tbody>
                </table>
            </div>
        </div>
    `;
}

function showAddExpenseModal() {
    openModal(t("add_expense"), `
        <form onsubmit="submitExpense(event)" class="space-y-3 text-sm">
            <div>
                <label class="block text-xs font-semibold text-slate-600 mb-1">Xarajat nomi</label>
                <input id="exTitle" required placeholder="Masalan: Elektr energiya" class="w-full px-3 py-2 border rounded-xl">
            </div>
            <div>
                <label class="block text-xs font-semibold text-slate-600 mb-1">Kategoriya</label>
                <input id="exCat" required value="Kommunal" placeholder="Kategoriya" class="w-full px-3 py-2 border rounded-xl">
            </div>
            <div>
                <label class="block text-xs font-semibold text-slate-600 mb-1">Summa (so'mda)</label>
                <input id="exAmount" required type="number" placeholder="Masalan: 300000" class="w-full px-3 py-2 border rounded-xl">
            </div>
            <button type="submit" class="w-full py-2.5 bg-red-600 text-white font-semibold rounded-xl">Saqlash</button>
        </form>
    `);
}

async function submitExpense(e) {
    e.preventDefault();
    const res = await apiFetch("/api/admin/expenses", {
        method: "POST",
        body: JSON.stringify({
            title: document.getElementById("exTitle").value,
            category: document.getElementById("exCat").value,
            amount: parseFloat(document.getElementById("exAmount").value)
        })
    });
    if (res) { closeModal(); navigate("expenses"); }
}

// ==========================================
// 7. AI ANALYST CHAT (PERSISTENT HISTORY)
// ==========================================
function renderAIChat(container) {
    const savedHistory = sessionStorage.getItem(AI_CHAT_STORAGE_KEY);
    const initialMessages = savedHistory || `
        <div class="bg-slate-100 text-slate-800 p-3.5 rounded-2xl rounded-tl-none max-w-[85%]">
            ${t("ai_welcome")}
        </div>
    `;

    container.innerHTML = `
        <div class="max-w-3xl mx-auto bg-white rounded-2xl shadow-xs border border-slate-200 flex flex-col h-[75vh] fade-in">
            <div class="p-4 border-b border-slate-100 flex items-center justify-between bg-indigo-50/50 rounded-t-2xl">
                <div class="flex items-center gap-3">
                    <span class="text-2xl">🤖</span>
                    <div>
                        <h3 class="font-bold text-slate-800">EduCRM Pro — AI Business Analyst</h3>
                        <p class="text-xs text-slate-500">Gemini 2.5 Flash • Real-time SQL Data Grounded</p>
                    </div>
                </div>
                <button onclick="clearAIChat()" class="px-3 py-1.5 text-xs font-semibold text-slate-500 hover:text-red-600 hover:bg-red-50 rounded-lg transition">
                    🗑️ Tozalash
                </button>
            </div>
            <div id="aiMessages" class="flex-1 overflow-y-auto p-5 space-y-4 text-sm">
                ${initialMessages}
            </div>
            <form onsubmit="sendAIMessage(event)" class="p-4 border-t border-slate-100 flex gap-2">
                <input id="aiInput" required data-i18n-placeholder="ai_placeholder" placeholder="${t("ai_placeholder")}"
                    class="flex-1 px-4 py-2.5 border border-slate-300 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500">
                <button type="submit" class="px-5 py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-semibold rounded-xl">
                    ${t("send")}
                </button>
            </form>
        </div>
    `;

    const box = document.getElementById("aiMessages");
    if (box) box.scrollTop = box.scrollHeight;
}

function clearAIChat() {
    sessionStorage.removeItem(AI_CHAT_STORAGE_KEY);
    const container = document.getElementById("mainContent");
    if (container && currentSection === "ai") {
        renderAIChat(container);
    }
}

async function sendAIMessage(e) {
    e.preventDefault();
    const input = document.getElementById("aiInput");
    const msg = input.value.trim();
    if (!msg) return;

    const box = document.getElementById("aiMessages");
    box.innerHTML += `<div class="bg-indigo-600 text-white p-3.5 rounded-2xl rounded-tr-none max-w-[80%] ml-auto">${msg}</div>`;
    input.value = "";
    box.scrollTop = box.scrollHeight;
    sessionStorage.setItem(AI_CHAT_STORAGE_KEY, box.innerHTML);

    const loadingId = "ai-load-" + Date.now();
    box.innerHTML += `<div id="${loadingId}" class="bg-slate-100 text-slate-400 p-3.5 rounded-2xl max-w-[60%]">Tahlil qilinmoqda...</div>`;
    box.scrollTop = box.scrollHeight;

    const res = await apiFetch("/api/ai/chat", {
        method: "POST",
        body: JSON.stringify({ message: msg, language: getLang() })
    });
    document.getElementById(loadingId)?.remove();

    if (res) {
        box.innerHTML += `<div class="bg-slate-100 text-slate-800 p-3.5 rounded-2xl rounded-tl-none max-w-[85%] whitespace-pre-line">${res.reply}</div>`;
        box.scrollTop = box.scrollHeight;
        sessionStorage.setItem(AI_CHAT_STORAGE_KEY, box.innerHTML);
    }
}

// ==========================================
// 8. TEACHER CABINET (ELECTRONIC JOURNAL)
// ==========================================
let teacherGroupsData = [];

async function renderTeacherCabinet(container) {
    const data = await apiFetch("/api/teacher/dashboard");
    if (!data) return;
    teacherGroupsData = data.groups;

    container.innerHTML = `
        <div class="bg-white p-5 rounded-2xl shadow-xs border border-slate-200 flex justify-between items-center fade-in">
            <div>
                <p class="text-xs text-slate-400 uppercase font-semibold">${t("my_salary")} (${data.salary_percentage}%)</p>
                <p class="text-2xl font-bold text-emerald-600 mt-1">${formatMoney(data.estimated_salary)}</p>
            </div>
            <span class="text-3xl">👨‍🏫</span>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-2 gap-4 fade-in">
            ${data.groups.map((g, idx) => `
                <div class="bg-white p-5 rounded-2xl shadow-xs border border-slate-200">
                    <h3 class="font-bold text-lg text-slate-800">${g.name} — ${g.course_name}</h3>
                    <p class="text-xs text-slate-500 mt-1">🕒 ${g.schedule_days} | ${g.schedule_time} (${g.room_name})</p>
                    <button onclick="openJournal(${idx})" class="mt-4 w-full py-2 bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-semibold rounded-xl">
                        📋 Elektron jurnalni ochish (${g.students.length} o'quvchi)
                    </button>
                </div>
            `).join("")}
        </div>

        <div id="journalArea" class="hidden bg-white p-6 rounded-2xl shadow-xs border border-slate-200 fade-in"></div>
    `;
}

function openJournal(groupIndex) {
    const group = teacherGroupsData[groupIndex];
    const today = new Date().toISOString().split("T")[0];
    const area = document.getElementById("journalArea");
    area.classList.remove("hidden");

    area.innerHTML = `
        <div class="flex flex-wrap justify-between items-center gap-3 mb-4">
            <h3 class="font-bold text-lg text-slate-800">Jurnal: ${group.name}</h3>
            <input type="date" id="lessonDate" value="${today}" class="px-3 py-1.5 border rounded-xl text-sm">
        </div>
        <table class="w-full text-sm text-left mb-4">
            <thead class="text-xs text-slate-500 uppercase bg-slate-50">
                <tr>
                    <th class="px-4 py-2">O'quvchi</th>
                    <th class="px-4 py-2">Davomat</th>
                    <th class="px-4 py-2">Baho (0-100)</th>
                    <th class="px-4 py-2">Izoh</th>
                </tr>
            </thead>
            <tbody class="divide-y divide-slate-100">
                ${group.students.map(s => `
                    <tr class="att-row" data-student-id="${s.id}">
                        <td class="px-4 py-2.5 font-semibold">${s.full_name}</td>
                        <td class="px-4 py-2.5">
                            <select class="att-status px-2.5 py-1 border rounded-lg text-xs font-semibold">
                                <option value="present">✅ Keldi</option>
                                <option value="absent">❌ Kelmadi</option>
                                <option value="excused">⚠️ Sababli</option>
                            </select>
                        </td>
                        <td class="px-4 py-2.5">
                            <input type="number" min="0" max="100" placeholder="85" class="att-grade w-20 px-2.5 py-1 border rounded-lg">
                        </td>
                        <td class="px-4 py-2.5">
                            <input type="text" placeholder="Uyga vazifa..." class="att-comment w-full px-2.5 py-1 border rounded-lg">
                        </td>
                    </tr>
                `).join("")}
            </tbody>
        </table>
        <button onclick="submitAttendance(${group.id})" class="px-6 py-2.5 bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-semibold rounded-xl">
            💾 ${t("save_attendance")}
        </button>
    `;
}

async function submitAttendance(groupId) {
    const lessonDate = document.getElementById("lessonDate").value;
    const records = [];
    document.querySelectorAll(".att-row").forEach(row => {
        const gradeVal = row.querySelector(".att-grade").value;
        records.push({
            student_id: parseInt(row.getAttribute("data-student-id")),
            status: row.querySelector(".att-status").value,
            grade: gradeVal ? parseInt(gradeVal) : null,
            comment: row.querySelector(".att-comment").value || null
        });
    });

    const res = await apiFetch("/api/teacher/attendance", {
        method: "POST",
        body: JSON.stringify({ group_id: groupId, lesson_date: lessonDate, records })
    });
    if (res) alert(res.message);
}

// ==========================================
// 9. STUDENT CABINET
// ==========================================
async function renderStudentCabinet(container) {
    const data = await apiFetch("/api/student/dashboard");
    if (!data) return;

    container.innerHTML = `
        <div class="bg-white p-5 rounded-2xl shadow-xs border border-slate-200 flex justify-between items-center fade-in">
            <div>
                <p class="text-xs text-slate-400 uppercase font-semibold">${t("my_balance")}</p>
                <p class="text-2xl font-bold ${data.balance < 0 ? 'text-red-600' : 'text-emerald-600'} mt-1">${formatMoney(data.balance)}</p>
            </div>
            <span class="text-3xl">🎓</span>
        </div>

        <div class="bg-white p-6 rounded-2xl shadow-xs border border-slate-200 fade-in">
            <h3 class="font-bold text-slate-800 mb-3">📚 ${t("my_schedule")}</h3>
            <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                ${data.groups.map(g => `
                    <div class="p-4 rounded-xl bg-slate-50 border border-slate-200">
                        <p class="font-bold text-indigo-600">${g.group_name} (${g.course_name})</p>
                        <p class="text-xs text-slate-600 mt-1">👨‍🏫 Ustoz: ${g.teacher_name}</p>
                        <p class="text-xs text-slate-600">🕒 ${g.schedule_days} | ${g.schedule_time} (${g.room_name})</p>
                    </div>
                `).join("")}
            </div>
        </div>

        <div class="grid grid-cols-1 lg:grid-cols-2 gap-6 fade-in">
            <div class="bg-white p-6 rounded-2xl shadow-xs border border-slate-200">
                <h3 class="font-bold text-slate-800 mb-3">📊 ${t("my_grades")}</h3>
                <table class="w-full text-sm text-left">
                    <thead class="text-xs text-slate-400 uppercase bg-slate-50">
                        <tr><th class="px-3 py-2">Sana</th><th class="px-3 py-2">Holat</th><th class="px-3 py-2">Baho</th></tr>
                    </thead>
                    <tbody class="divide-y divide-slate-100">
                        ${data.attendances.map(a => `
                            <tr>
                                <td class="px-3 py-2">${a.date}</td>
                                <td class="px-3 py-2 font-semibold">${a.status === 'present' ? '✅ Keldi' : (a.status === 'absent' ? '❌ Kelmadi' : '⚠️ Sababli')}</td>
                                <td class="px-3 py-2 font-bold text-indigo-600">${a.grade ?? '-'}</td>
                            </tr>
                        `).join("")}
                    </tbody>
                </table>
            </div>

            <div class="bg-white p-6 rounded-2xl shadow-xs border border-slate-200">
                <h3 class="font-bold text-slate-800 mb-3">💳 ${t("my_payments")}</h3>
                <table class="w-full text-sm text-left">
                    <thead class="text-xs text-slate-400 uppercase bg-slate-50">
                        <tr><th class="px-3 py-2">Chek</th><th class="px-3 py-2">Summa</th><th class="px-3 py-2">Sana</th></tr>
                    </thead>
                    <tbody class="divide-y divide-slate-100">
                        ${data.payments.map(p => `
                            <tr>
                                <td class="px-3 py-2 font-mono text-xs">${p.receipt_number}</td>
                                <td class="px-3 py-2 font-bold text-emerald-600">${formatMoney(p.amount)}</td>
                                <td class="px-3 py-2 text-slate-500">${p.date}</td>
                            </tr>
                        `).join("")}
                    </tbody>
                </table>
            </div>
        </div>
    `;
}

// ==========================================
// 10. EXCEL HISOBOTLARNI YUKLAB OLISH
// ==========================================
function showExcelExportModal(defaultType = "all") {
    const currentMonth = new Date().toISOString().slice(0, 7);
    openModal("📥 Excel hisobot yuklab olish", `
        <form onsubmit="handleExcelExport(event)" class="space-y-4 text-sm">
            <div>
                <label class="block text-xs font-semibold text-slate-600 mb-1">Qaysi hisobot kerak?</label>
                <select id="excelReportType" class="w-full px-3 py-2 border rounded-xl">
                    <option value="all" ${defaultType === 'all' ? 'selected' : ''}>📦 Hammasini bitta Excel faylda (4 ta sahifali)</option>
                    <option value="students" ${defaultType === 'students' ? 'selected' : ''}>🎓 Faqat O'quvchilar (balans va guruhlari)</option>
                    <option value="teachers" ${defaultType === 'teachers' ? 'selected' : ''}>👨‍🏫 Faqat O'qituvchilar (oylik hisoboti)</option>
                    <option value="payments" ${defaultType === 'payments' ? 'selected' : ''}>💳 Faqat To'lovlar (kirim)</option>
                    <option value="expenses" ${defaultType === 'expenses' ? 'selected' : ''}>📉 Faqat Xarajatlar (chiqim)</option>
                </select>
            </div>
            <div>
                <label class="block text-xs font-semibold text-slate-600 mb-1">Oyni tanlang (barcha davr uchun bo'sh qoldiring)</label>
                <input id="excelReportMonth" type="month" value="${currentMonth}" class="w-full px-3 py-2 border rounded-xl">
                <button type="button" onclick="document.getElementById('excelReportMonth').value=''" class="text-xs text-indigo-600 hover:underline mt-1">
                    Barcha davr (oy tanlamasdan yuklash)
                </button>
            </div>
            <button type="submit" class="w-full py-2.5 bg-emerald-600 hover:bg-emerald-700 text-white font-semibold rounded-xl">
                ⬇️ Excel (.xlsx) yuklab olish
            </button>
        </form>
    `);
}

function handleExcelExport(e) {
    e.preventDefault();
    const type = document.getElementById("excelReportType").value;
    const month = document.getElementById("excelReportMonth").value;
    downloadExcelReport(type, month);
    closeModal();
}

async function downloadExcelReport(reportType = "all", month = "") {
    const params = new URLSearchParams({ report_type: reportType });
    if (month) params.append("month", month);

    const res = await fetch(`/api/admin/export-excel?${params.toString()}`, {
        headers: { "Authorization": `Bearer ${token}` }
    });
    if (!res.ok) {
        alert("Excel fayl yaratishda xatolik yuz berdi!");
        return;
    }
    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `EduCRM_${reportType}_${month || "barcha_davr"}.xlsx`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(url);
}

// Initial Load
applyTranslations();
buildSidebar();
const defaultRoute = role === "teacher" ? "teacher_cabinet" : (role === "student" ? "student_cabinet" : "dashboard");
navigate(defaultRoute);