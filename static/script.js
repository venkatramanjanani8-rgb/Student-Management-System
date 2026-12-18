/**
 * Student Management System - Frontend Controller
 * Connects HTML5/CSS3 UI with Flask REST API and SQLite persistence.
 */

const state = {
  activeSection: "dashboard",
  students: [],
  attendanceRecords: [],
  deleteTarget: null,
};

const SECTION_TITLES = {
  dashboard: "Dashboard",
  "add-student": "Add Student",
  "view-students": "View Students",
  "search-student": "Search Student",
  attendance: "Attendance",
  settings: "Settings",
};

function getTodayIso() {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, "0");
  const d = String(now.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

function showToast(message, type = "info") {
  const container = document.getElementById("toast-container");
  const toast = document.createElement("div");
  toast.className = `toast ${type}`;
  toast.textContent = message;
  container.appendChild(toast);
  setTimeout(() => toast.remove(), 4000);
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text ?? "";
  return div.innerHTML;
}

function switchSection(sectionId) {
  state.activeSection = sectionId;
  document.querySelectorAll(".view-section").forEach((el) => el.classList.add("hidden"));
  const target = document.getElementById(`section-${sectionId}`);
  if (target) target.classList.remove("hidden");

  document.querySelectorAll(".sidebar-nav .nav-item").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.section === sectionId);
  });

  document.getElementById("topbar-title").textContent = SECTION_TITLES[sectionId] || "Dashboard";
  closeMobileSidebar();

  if (sectionId === "dashboard") loadDashboard();
  if (sectionId === "view-students") loadStudents();
  if (sectionId === "search-student") runSearch();
  if (sectionId === "attendance") loadAttendance();
  if (sectionId === "settings") loadSettings();
}

function openMobileSidebar() {
  document.getElementById("sidebar").classList.add("open");
  document.getElementById("sidebar-backdrop").classList.remove("hidden");
}

function closeMobileSidebar() {
  document.getElementById("sidebar").classList.remove("open");
  document.getElementById("sidebar-backdrop").classList.add("hidden");
}

async function loadDashboard() {
  try {
    const res = await fetch("/api/dashboard");
    const data = await res.json();
    const stats = data.stats || {};

    document.getElementById("kpi-total").textContent = stats.totalStudents ?? 0;
    document.getElementById("kpi-active").textContent = stats.activeStudents ?? 0;
    document.getElementById("kpi-hold").textContent = stats.onHoldStudents ?? 0;
    document.getElementById("kpi-graduated").textContent = stats.graduatedStudents ?? 0;

    document
      .getElementById("empty-db-banner")
      .classList.toggle("hidden", (stats.totalStudents ?? 0) > 0);

    const att = data.attendanceSummary || {};
    document.getElementById("dash-att-date").textContent = att.date || getTodayIso();
    document.getElementById("dash-att-marked").textContent = `${att.totalMarked ?? 0} of ${
      att.totalEligible ?? 0
    } students marked`;
    document.getElementById("dash-att-present").textContent = att.presentCount ?? 0;
    document.getElementById("dash-att-absent").textContent = att.absentCount ?? 0;
    document.getElementById("dash-att-late").textContent = att.lateCount ?? 0;
    document.getElementById("dash-att-rate").textContent = `${att.attendanceRate ?? 0}%`;

    renderYearChart(data.yearDistribution || []);
    renderDepartmentChart(data.departmentDistribution || [], stats.totalStudents || 0);
  } catch {
    showToast("Failed to load dashboard data.", "error");
  }
}

function renderYearChart(yearDist) {
  const container = document.getElementById("year-chart");
  const years = ["1st Year", "2nd Year", "3rd Year", "4th Year"];
  const counts = years.map((yr) => {
    const found = yearDist.find((item) => item.year_of_study === yr);
    return { year: yr, count: found ? found.count : 0 };
  });
  const maxVal = Math.max(1, ...counts.map((c) => c.count));

  container.innerHTML = counts
    .map((c) => {
      const pct = c.count > 0 ? Math.max(10, Math.round((c.count / maxVal) * 100)) : 4;
      return `
        <div class="bar-col">
          <span class="bar-num">${c.count}</span>
          <div class="bar-track">
            <div class="bar-fill" style="height:${pct}%"></div>
          </div>
          <span class="bar-name">${escapeHtml(c.year)}</span>
        </div>
      `;
    })
    .join("");
}

function renderDepartmentChart(deptDist, total) {
  const container = document.getElementById("department-chart");
  if (deptDist.length === 0) {
    container.innerHTML = `<p class="muted-sm">No department records available yet.</p>`;
    return;
  }
  const maxVal = Math.max(1, ...deptDist.map((d) => d.count));
  container.innerHTML = deptDist
    .map((d) => {
      const widthPct = Math.max(6, Math.round((d.count / maxVal) * 100));
      const sharePct = total > 0 ? Math.round((d.count / total) * 100) : 0;
      return `
        <div>
          <div class="dept-row-head">
            <strong>${escapeHtml(d.department)}</strong>
            <span class="mono tabular-nums">${d.count} (${sharePct}%)</span>
          </div>
          <div class="dept-track">
            <div class="dept-fill" style="width:${widthPct}%"></div>
          </div>
        </div>
      `;
    })
    .join("");
}

async function fetchNextStudentId() {
  const res = await fetch("/api/students/next-id");
  const data = await res.json();
  return data.student_id || "";
}

async function openAddStudentForm() {
  document.getElementById("edit-record-id").value = "";
  document.getElementById("form-heading").textContent = "Add New Student";
  document.getElementById("form-subheading").textContent = "Register a new student record into SQLite.";
  document.getElementById("form-submit-btn").textContent = "Add Student";
  document.getElementById("auto-id-btn").classList.remove("hidden");
  document.getElementById("form-error-box").classList.add("hidden");
  document.getElementById("student-form").reset();
  document.getElementById("f-dob").value = "2005-01-15";
  document.getElementById("f-student-id").value = await fetchNextStudentId();
  switchSection("add-student");
}

function openEditStudentForm(student) {
  document.getElementById("edit-record-id").value = student.id;
  document.getElementById("form-heading").textContent = "Edit Student Details";
  document.getElementById("form-subheading").textContent = `Updating record for ${student.full_name}`;
  document.getElementById("form-submit-btn").textContent = "Save Changes";
  document.getElementById("auto-id-btn").classList.add("hidden");
  document.getElementById("form-error-box").classList.add("hidden");

  document.getElementById("f-student-id").value = student.student_id;
  document.getElementById("f-full-name").value = student.full_name;
  document.getElementById("f-email").value = student.email;
  document.getElementById("f-phone").value = student.phone;
  document.getElementById("f-gender").value = student.gender;
  document.getElementById("f-dob").value = student.dob;
  document.getElementById("f-department").value = student.department;
  document.getElementById("f-course").value = student.course;
  document.getElementById("f-year").value = student.year_of_study;
  document.getElementById("f-status").value = student.status;
  document.getElementById("f-address").value = student.address;
  switchSection("add-student");
}

async function handleStudentFormSubmit(event) {
  event.preventDefault();
  const errorBox = document.getElementById("form-error-box");
  errorBox.classList.add("hidden");

  const editId = document.getElementById("edit-record-id").value;
  const payload = {
    student_id: document.getElementById("f-student-id").value.trim(),
    full_name: document.getElementById("f-full-name").value.trim(),
    email: document.getElementById("f-email").value.trim(),
    phone: document.getElementById("f-phone").value.trim(),
    gender: document.getElementById("f-gender").value,
    dob: document.getElementById("f-dob").value,
    department: document.getElementById("f-department").value,
    course: document.getElementById("f-course").value.trim(),
    year_of_study: document.getElementById("f-year").value,
    status: document.getElementById("f-status").value,
    address: document.getElementById("f-address").value.trim(),
  };

  const url = editId ? `/api/students/${editId}` : "/api/students";
  const method = editId ? "PUT" : "POST";

  try {
    const res = await fetch(url, {
      method,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) {
      errorBox.textContent = data.error || "Please check all fields.";
      errorBox.classList.remove("hidden");
      showToast(data.error || "Validation error.", "error");
      return;
    }

    showToast(data.message, "success");
    await loadDashboard();
    if (editId) {
      switchSection("view-students");
    } else {
      document.getElementById("student-form").reset();
      document.getElementById("f-dob").value = "2005-01-15";
      document.getElementById("f-student-id").value = await fetchNextStudentId();
    }
  } catch {
    showToast("Network error while saving student.", "error");
  }
}

function statusClass(status) {
  if (status === "Active") return "text-green";
  if (status === "On Hold") return "text-amber";
  return "text-blue";
}

function renderStudentRows(tbodyId, emptyStateId, rows) {
  const tbody = document.getElementById(tbodyId);
  const emptyEl = document.getElementById(emptyStateId);

  if (!rows || rows.length === 0) {
    tbody.innerHTML = "";
    emptyEl.classList.remove("hidden");
    return;
  }

  emptyEl.classList.add("hidden");
  tbody.innerHTML = rows
    .map(
      (s) => `
      <tr>
        <td class="mono tabular-nums">${escapeHtml(s.student_id)}</td>
        <td><strong>${escapeHtml(s.full_name)}</strong></td>
        <td>${escapeHtml(s.email)}</td>
        <td>${escapeHtml(s.department)}</td>
        <td>${escapeHtml(s.course)}</td>
        <td class="tabular-nums">${escapeHtml(s.year_of_study)}</td>
        <td><span class="status-text ${statusClass(s.status)}">${escapeHtml(s.status)}</span></td>
        <td class="text-right">
          <div class="row-actions">
            <button type="button" class="btn btn-outline btn-sm" onclick='editStudentById(${s.id})'>Edit</button>
            <button type="button" class="btn btn-outline btn-sm text-red" onclick='openDeleteModal(${s.id})'>Delete</button>
          </div>
        </td>
      </tr>
    `
    )
    .join("");
}

async function loadStudents() {
  const q = document.getElementById("table-filter-input").value.trim();
  const status = document.getElementById("table-status-filter").value;
  const res = await fetch(
    `/api/students?q=${encodeURIComponent(q)}&status=${encodeURIComponent(status)}`
  );
  const data = await res.json();
  state.students = data.students || [];
  renderStudentRows("students-tbody", "students-empty-state", state.students);
}

async function runSearch() {
  const q = document.getElementById("search-query-input").value.trim();
  const res = await fetch(`/api/students?q=${encodeURIComponent(q)}`);
  const data = await res.json();
  const rows = data.students || [];
  state.students = rows;
  renderStudentRows("search-tbody", "search-empty-state", rows);
}

window.editStudentById = function (id) {
  const found = state.students.find((s) => s.id === id);
  if (found) openEditStudentForm(found);
};

window.openDeleteModal = function (id) {
  const found = state.students.find((s) => s.id === id);
  if (!found) return;
  state.deleteTarget = found;
  document.getElementById(
    "delete-modal-text"
  ).textContent = `Are you sure you want to delete ${found.full_name} (${found.student_id})?`;
  document.getElementById("delete-modal").classList.remove("hidden");
};

async function confirmDeleteStudent() {
  if (!state.deleteTarget) return;
  const res = await fetch(`/api/students/${state.deleteTarget.id}`, { method: "DELETE" });
  const data = await res.json();
  document.getElementById("delete-modal").classList.add("hidden");
  state.deleteTarget = null;
  if (!res.ok) {
    showToast(data.error || "Failed to delete student.", "error");
    return;
  }
  showToast(data.message, "success");
  await loadStudents();
  await runSearch();
  await loadDashboard();
}

async function seedSampleStudents() {
  const res = await fetch("/api/students/seed-sample", { method: "POST" });
  const data = await res.json();
  showToast(data.message, "info");
  await loadDashboard();
  await loadStudents();
}

/* Attendance Tracking Module */
async function loadAttendance() {
  const dateInput = document.getElementById("att-date-input");
  if (!dateInput.value) dateInput.value = getTodayIso();
  const selectedDate = dateInput.value;
  const dept = document.getElementById("att-dept-filter").value;

  const [attRes, histRes] = await Promise.all([
    fetch(`/api/attendance?date=${encodeURIComponent(selectedDate)}&department=${encodeURIComponent(dept)}`),
    fetch("/api/attendance/history"),
  ]);
  const attData = await attRes.json();
  const histData = await histRes.json();
  state.attendanceRecords = attData.records || [];

  // Populate department dropdown dynamically
  const deptSelect = document.getElementById("att-dept-filter");
  const existingVal = deptSelect.value;
  const depts = ["All", ...new Set(state.attendanceRecords.map((r) => r.department)).sort()];
  if (dept === "All") {
    deptSelect.innerHTML = depts
      .map((d) => `<option value="${escapeHtml(d)}">${d === "All" ? "All Departments" : escapeHtml(d)}</option>`)
      .join("");
    deptSelect.value = existingVal;
  }

  renderAttendanceTable();
  renderAttendanceHistory(histData.history || []);
}

function updateAttendanceCounters() {
  let present = 0;
  let absent = 0;
  let late = 0;
  for (const r of state.attendanceRecords) {
    if (r.attendance_status === "Present") present++;
    else if (r.attendance_status === "Absent") absent++;
    else if (r.attendance_status === "Late") late++;
  }
  const marked = present + absent + late;
  const rate = marked > 0 ? Math.round(((present + late) / marked) * 100) : 0;

  document.getElementById("att-count-present").textContent = present;
  document.getElementById("att-count-absent").textContent = absent;
  document.getElementById("att-count-late").textContent = late;
  document.getElementById("att-count-rate").textContent = `${rate}%`;
}

function renderAttendanceTable() {
  const tbody = document.getElementById("attendance-tbody");
  const emptyEl = document.getElementById("att-empty-state");

  if (state.attendanceRecords.length === 0) {
    tbody.innerHTML = "";
    emptyEl.classList.remove("hidden");
    updateAttendanceCounters();
    return;
  }

  emptyEl.classList.add("hidden");
  tbody.innerHTML = state.attendanceRecords
    .map(
      (r, idx) => `
      <tr>
        <td class="mono tabular-nums">${escapeHtml(r.student_id)}</td>
        <td><strong>${escapeHtml(r.full_name)}</strong></td>
        <td>${escapeHtml(r.department)}</td>
        <td>${escapeHtml(r.year_of_study)}</td>
        <td>
          <div class="att-seg">
            <button type="button" class="att-btn ${r.attendance_status === "Present" ? "active-present" : ""}" onclick="setAttendanceStatus(${idx}, 'Present')">Present</button>
            <button type="button" class="att-btn ${r.attendance_status === "Absent" ? "active-absent" : ""}" onclick="setAttendanceStatus(${idx}, 'Absent')">Absent</button>
            <button type="button" class="att-btn ${r.attendance_status === "Late" ? "active-late" : ""}" onclick="setAttendanceStatus(${idx}, 'Late')">Late</button>
          </div>
        </td>
        <td>
          <input type="text" value="${escapeHtml(r.remarks)}" placeholder="Optional note..." onchange="setAttendanceRemark(${idx}, this.value)" />
        </td>
      </tr>
    `
    )
    .join("");
  updateAttendanceCounters();
}

window.setAttendanceStatus = function (idx, status) {
  state.attendanceRecords[idx].attendance_status = status;
  renderAttendanceTable();
};

window.setAttendanceRemark = function (idx, text) {
  state.attendanceRecords[idx].remarks = text;
};

function renderAttendanceHistory(history) {
  const tbody = document.getElementById("att-history-tbody");
  if (history.length === 0) {
    tbody.innerHTML = `<tr><td colspan="6" class="muted-sm">No attendance sessions saved yet.</td></tr>`;
    return;
  }
  tbody.innerHTML = history
    .map(
      (row) => `
      <tr>
        <td class="mono">${escapeHtml(row.attendance_date)}</td>
        <td class="text-right mono text-green tabular-nums">${row.present_count}</td>
        <td class="text-right mono text-red tabular-nums">${row.absent_count}</td>
        <td class="text-right mono text-amber tabular-nums">${row.late_count}</td>
        <td class="text-right mono tabular-nums">${row.total_marked}</td>
        <td class="text-right">
          <button type="button" class="link-btn" onclick="loadAttendanceDate('${escapeHtml(row.attendance_date)}')">Load Date</button>
        </td>
      </tr>
    `
    )
    .join("");
}

window.loadAttendanceDate = function (dateStr) {
  document.getElementById("att-date-input").value = dateStr;
  loadAttendance();
};

async function saveAttendance() {
  const dateVal = document.getElementById("att-date-input").value;
  const marked = state.attendanceRecords
    .filter((r) => r.attendance_status)
    .map((r) => ({
      student_db_id: r.student_db_id,
      status: r.attendance_status,
      remarks: r.remarks || "",
    }));

  if (marked.length === 0) {
    showToast("Please mark Present, Absent, or Late for at least one student.", "error");
    return;
  }

  const res = await fetch("/api/attendance", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ date: dateVal, records: marked }),
  });
  const data = await res.json();
  if (!res.ok) {
    showToast(data.error || "Failed to save attendance.", "error");
    return;
  }
  showToast(data.message, "success");
  await loadAttendance();
  await loadDashboard();
}

async function loadSettings() {
  const res = await fetch("/api/settings");
  const data = await res.json();
  document.getElementById("s-institution").value = data.institution_name || "";
  document.getElementById("s-academic-year").value = data.academic_year || "";
  document.getElementById("sidebar-institution").textContent = data.institution_name || "";
  document.getElementById("dash-institution").textContent = data.institution_name || "";
  document.getElementById("dash-year").textContent = data.academic_year || "";
}

async function saveSettings(e) {
  e.preventDefault();
  const payload = {
    institution_name: document.getElementById("s-institution").value.trim(),
    academic_year: document.getElementById("s-academic-year").value.trim(),
  };
  const res = await fetch("/api/settings", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (!res.ok) {
    showToast(data.error || "Failed to save settings.", "error");
    return;
  }
  showToast(data.message, "success");
  await loadSettings();
}

document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".sidebar-nav .nav-item").forEach((btn) => {
    btn.addEventListener("click", () => {
      const section = btn.dataset.section;
      if (section === "add-student") {
        openAddStudentForm();
      } else {
        switchSection(section);
      }
    });
  });

  document.getElementById("open-sidebar-btn").addEventListener("click", openMobileSidebar);
  document.getElementById("close-sidebar-btn").addEventListener("click", closeMobileSidebar);
  document.getElementById("sidebar-backdrop").addEventListener("click", closeMobileSidebar);

  document.getElementById("topbar-new-student-btn").addEventListener("click", openAddStudentForm);
  document.getElementById("dash-add-btn").addEventListener("click", openAddStudentForm);
  document.getElementById("empty-add-btn").addEventListener("click", openAddStudentForm);
  document.getElementById("records-add-btn").addEventListener("click", openAddStudentForm);
  document.getElementById("dash-mark-att-btn").addEventListener("click", () => switchSection("attendance"));
  document.getElementById("open-att-register-btn").addEventListener("click", () => switchSection("attendance"));

  document.getElementById("auto-id-btn").addEventListener("click", async () => {
    document.getElementById("f-student-id").value = await fetchNextStudentId();
  });
  document.getElementById("student-form").addEventListener("submit", handleStudentFormSubmit);
  document.getElementById("form-back-btn").addEventListener("click", () => switchSection("view-students"));
  document.getElementById("form-cancel-btn").addEventListener("click", () => switchSection("view-students"));

  document.getElementById("table-filter-input").addEventListener("input", loadStudents);
  document.getElementById("table-status-filter").addEventListener("change", loadStudents);

  document.getElementById("search-form").addEventListener("submit", (e) => {
    e.preventDefault();
    runSearch();
  });
  document.getElementById("search-query-input").addEventListener("input", runSearch);

  document.getElementById("delete-cancel-btn").addEventListener("click", () => {
    document.getElementById("delete-modal").classList.add("hidden");
    state.deleteTarget = null;
  });
  document.getElementById("delete-confirm-btn").addEventListener("click", confirmDeleteStudent);

  document.getElementById("seed-sample-btn").addEventListener("click", seedSampleStudents);
  document.getElementById("settings-seed-btn").addEventListener("click", seedSampleStudents);
  document.getElementById("settings-form").addEventListener("submit", saveSettings);

  document.getElementById("att-date-input").value = getTodayIso();
  document.getElementById("att-date-input").addEventListener("change", loadAttendance);
  document.getElementById("att-dept-filter").addEventListener("change", loadAttendance);
  document.getElementById("mark-all-present-btn").addEventListener("click", () => {
    state.attendanceRecords.forEach((r) => (r.attendance_status = "Present"));
    renderAttendanceTable();
  });
  document.getElementById("save-attendance-btn").addEventListener("click", saveAttendance);

  document.getElementById("logout-btn").addEventListener("click", () => {
    document.getElementById("app-shell").classList.add("hidden");
    document.getElementById("logout-screen").classList.remove("hidden");
  });
  document.getElementById("sign-back-in-btn").addEventListener("click", () => {
    document.getElementById("logout-screen").classList.add("hidden");
    document.getElementById("app-shell").classList.remove("hidden");
    switchSection("dashboard");
  });

  loadSettings();
  loadDashboard();
});
