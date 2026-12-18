const studentForm = document.querySelector("#student-form");
const registerInput = document.querySelector("#register-number");
const nameInput = document.querySelector("#student-name");
const departmentInput = document.querySelector("#department");
const yearInput = document.querySelector("#year");
const contactInput = document.querySelector("#contact");
const searchInput = document.querySelector("#search-input");
const departmentFilter = document.querySelector("#department-filter");
const rowsElement = document.querySelector("#student-rows");
const appStatus = document.querySelector("#app-status");
const toast = document.querySelector("#toast");
const deleteDialog = document.querySelector("#delete-dialog");

const state = {
  editingRegister: null,
  pendingDelete: null,
  currentResponse: { students: [], summary: { total: 0, departments: 0, first_year: 0 } },
  responseCache: new Map(),
};

let searchTimer;
let loadSequence = 0;
let toastTimer;

async function requestJson(url, options = {}) {
  const response = await fetch(url, {
    ...options,
    headers: { "Content-Type": "application/json", ...options.headers },
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(payload.error || "The request could not be completed.");
  }
  return payload;
}

async function loadStudents(force = false) {
  const query = searchInput.value.trim();
  const cacheKey = query.toLocaleLowerCase();
  const sequence = ++loadSequence;
  appStatus.classList.remove("is-error");
  appStatus.textContent = "Loading student records...";

  try {
    let payload = state.responseCache.get(cacheKey);
    if (!payload || force) {
      payload = await requestJson(`/api/students?q=${encodeURIComponent(query)}`);
      state.responseCache.set(cacheKey, payload);
    }
    if (sequence !== loadSequence) return;

    state.currentResponse = payload;
    document.querySelector("#stat-total").textContent = payload.summary.total;
    document.querySelector("#stat-departments").textContent = payload.summary.departments;
    document.querySelector("#stat-first-year").textContent = payload.summary.first_year;
    renderRows();
    appStatus.textContent = "Connected to the local student database.";
  } catch (error) {
    if (sequence !== loadSequence) return;
    appStatus.classList.add("is-error");
    appStatus.textContent = error.message;
    rowsElement.replaceChildren(makeEmptyRow("Could not load student records."));
    showToast(error.message, true);
  }
}

function renderRows() {
  const department = departmentFilter.value;
  const records = state.currentResponse.students.filter((student) => !department || student.department === department);
  rowsElement.replaceChildren();

  if (records.length === 0) {
    const message = searchInput.value.trim() || department
      ? "No students match these filters."
      : "No student records found.";
    rowsElement.append(makeEmptyRow(message));
  } else {
    records.forEach((student) => rowsElement.append(makeStudentRow(student)));
  }

  document.querySelector("#result-count").textContent = `${records.length} ${records.length === 1 ? "record" : "records"}`;
  document.querySelector("#visible-count").textContent = `${records.length} shown`;
}

function makeEmptyRow(message) {
  const row = document.createElement("tr");
  const cell = document.createElement("td");
  cell.colSpan = 6;
  cell.className = "empty-cell";
  cell.textContent = message;
  row.append(cell);
  return row;
}

function makeStudentRow(student) {
  const row = document.createElement("tr");
  row.dataset.registerNumber = student.register_number;

  const registerCell = document.createElement("td");
  registerCell.className = "register-cell";
  registerCell.textContent = student.register_number;
  row.append(registerCell);

  const nameCell = document.createElement("td");
  nameCell.className = "name-cell";
  nameCell.textContent = student.student_name;
  row.append(nameCell);

  const departmentCell = document.createElement("td");
  const departmentPill = document.createElement("span");
  departmentPill.className = "department-pill";
  departmentPill.textContent = student.department;
  departmentCell.append(departmentPill);
  row.append(departmentCell);

  [student.year, student.contact || "—"].forEach((value) => {
    const cell = document.createElement("td");
    cell.textContent = value;
    row.append(cell);
  });

  const actionsCell = document.createElement("td");
  const actions = document.createElement("div");
  actions.className = "row-actions";
  actions.append(
    makeIconButton("Edit student", "edit", student, () => loadStudentIntoForm(student)),
    makeIconButton("Delete student", "delete", student, () => askToDelete(student)),
  );
  actionsCell.append(actions);
  row.append(actionsCell);

  row.addEventListener("click", (event) => {
    if (!event.target.closest("button")) loadStudentIntoForm(student);
  });
  return row;
}

function makeIconButton(label, kind, student, onClick) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = `icon-button ${kind === "delete" ? "delete" : ""}`;
  button.setAttribute("aria-label", `${label}: ${student.register_number}`);
  button.title = label;
  button.innerHTML = kind === "edit"
    ? '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m14 5 5 5M4 20l4.2-.8L19 8.4 15.6 5 4.8 15.8 4 20Z"/><path d="M13.8 6.8 17.2 10"/></svg>'
    : '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M10 11v6m4-6v6M6 7l1 14h10l1-14M9 7V4h6v3"/></svg>';
  button.addEventListener("click", (event) => {
    event.stopPropagation();
    onClick();
  });
  return button;
}

function loadStudentIntoForm(student) {
  state.editingRegister = student.register_number;
  registerInput.value = student.register_number;
  nameInput.value = student.student_name;
  departmentInput.value = student.department;
  yearInput.value = student.year;
  contactInput.value = student.contact;
  document.querySelector("#editor-title").textContent = "Edit student";
  document.querySelector("#save-button").textContent = "Save changes";
  const badge = document.querySelector("#editor-badge");
  badge.textContent = "Editing";
  badge.classList.add("is-editing");
  appStatus.textContent = `Editing ${student.register_number}.`;
  if (window.matchMedia("(max-width: 850px)").matches) {
    document.querySelector("#editor-title").scrollIntoView({ behavior: "smooth", block: "center" });
  }
}

function clearForm() {
  studentForm.reset();
  state.editingRegister = null;
  document.querySelector("#editor-title").textContent = "New student";
  document.querySelector("#save-button").textContent = "Add student";
  const badge = document.querySelector("#editor-badge");
  badge.textContent = "Ready";
  badge.classList.remove("is-editing");
}

studentForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const student = {
    register_number: registerInput.value.trim().toUpperCase(),
    student_name: nameInput.value.trim(),
    department: departmentInput.value,
    year: yearInput.value,
    contact: contactInput.value.trim(),
  };
  if (!student.register_number || !student.student_name || !student.department || !student.year) {
    showToast("Complete all required fields.", true);
    return;
  }

  const isEditing = Boolean(state.editingRegister);
  const url = isEditing
    ? `/api/students/${encodeURIComponent(state.editingRegister)}`
    : "/api/students";
  try {
    await requestJson(url, {
      method: isEditing ? "PUT" : "POST",
      body: JSON.stringify(student),
    });
    clearForm();
    state.responseCache.clear();
    await loadStudents(true);
    showToast(isEditing ? "Student details updated." : "Student added.");
  } catch (error) {
    showToast(error.message, true);
  }
});

function askToDelete(student) {
  state.pendingDelete = student;
  document.querySelector("#delete-message").textContent = `Delete ${student.student_name} (${student.register_number})? This cannot be undone.`;
  deleteDialog.showModal();
}

document.querySelector("#confirm-delete-button").addEventListener("click", async () => {
  const student = state.pendingDelete;
  if (!student) return;
  try {
    await requestJson(`/api/students/${encodeURIComponent(student.register_number)}`, { method: "DELETE" });
    deleteDialog.close();
    if (state.editingRegister === student.register_number) clearForm();
    state.pendingDelete = null;
    state.responseCache.clear();
    await loadStudents(true);
    showToast("Student record deleted.");
  } catch (error) {
    deleteDialog.close();
    showToast(error.message, true);
  }
});

document.querySelector("#clear-button").addEventListener("click", clearForm);
document.querySelector("#new-student-button").addEventListener("click", () => {
  clearForm();
  registerInput.focus();
  document.querySelector("#editor-title").scrollIntoView({ behavior: "smooth", block: "center" });
});

document.querySelector("#export-button").addEventListener("click", () => {
  window.location.assign("/api/export");
});

searchInput.addEventListener("input", () => {
  window.clearTimeout(searchTimer);
  searchTimer = window.setTimeout(() => loadStudents(), 180);
});
departmentFilter.addEventListener("change", renderRows);
document.querySelector("#show-all-button").addEventListener("click", () => {
  searchInput.value = "";
  departmentFilter.value = "";
  loadStudents();
});

document.querySelector("#delete-dialog").addEventListener("close", () => {
  state.pendingDelete = null;
});

function showToast(message, isError = false) {
  window.clearTimeout(toastTimer);
  toast.textContent = message;
  toast.classList.toggle("error", isError);
  toast.classList.add("visible");
  toastTimer = window.setTimeout(() => toast.classList.remove("visible"), 3000);
}

loadStudents();
