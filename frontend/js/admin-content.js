const noticeForm = document.getElementById("notice-form");
const faqForm = document.getElementById("faq-form");
const adminNoticeRows = document.getElementById("admin-notice-rows");
const adminFaqRows = document.getElementById("admin-faq-rows");
const contentAdminStatus = document.getElementById("content-admin-status");
let noticeRecords = [];
let faqRecords = [];

function showContentAdminStatus(message, state = "") {
  contentAdminStatus.textContent = message;
  contentAdminStatus.classList.toggle("text-success", state === "success");
  contentAdminStatus.classList.toggle("text-danger", state === "error");
}

function createContentActionButton(label, action, id, style) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = `btn ${style} btn-sm`;
  button.dataset[action] = String(id);
  button.textContent = label;
  return button;
}

function createContentEmptyRow(message, columnCount) {
  const row = document.createElement("tr");
  const cell = document.createElement("td");
  cell.colSpan = columnCount;
  cell.className = "text-center text-secondary py-4";
  cell.textContent = message;
  row.append(cell);
  return row;
}

function renderAdminNotices() {
  document.getElementById("notice-list-count").textContent = `${noticeRecords.length}건`;
  if (noticeRecords.length === 0) {
    adminNoticeRows.replaceChildren(createContentEmptyRow("등록된 공지사항이 없습니다.", 3));
    return;
  }

  const rows = noticeRecords.map((notice) => {
    const row = document.createElement("tr");
    const titleCell = document.createElement("td");
    titleCell.textContent = notice.title;
    const dateCell = document.createElement("td");
    dateCell.textContent = notice.date;
    const actionsCell = document.createElement("td");
    const actions = document.createElement("div");
    actions.className = "content-admin-actions";
    actions.append(
      createContentActionButton("수정", "editNotice", notice.id, "btn-outline-primary"),
      createContentActionButton("삭제", "deleteNotice", notice.id, "btn-outline-danger")
    );
    actionsCell.append(actions);
    row.append(titleCell, dateCell, actionsCell);
    return row;
  });
  adminNoticeRows.replaceChildren(...rows);
}

function renderAdminFaq() {
  document.getElementById("faq-list-count").textContent = `${faqRecords.length}개`;
  if (faqRecords.length === 0) {
    adminFaqRows.replaceChildren(createContentEmptyRow("등록된 FAQ가 없습니다.", 3));
    return;
  }

  const rows = faqRecords.map((faq) => {
    const row = document.createElement("tr");
    const questionCell = document.createElement("td");
    questionCell.textContent = faq.question;
    const categoryCell = document.createElement("td");
    categoryCell.textContent = faq.category;
    const actionsCell = document.createElement("td");
    const actions = document.createElement("div");
    actions.className = "content-admin-actions";
    actions.append(
      createContentActionButton("수정", "editFaq", faq.id, "btn-outline-primary"),
      createContentActionButton("삭제", "deleteFaq", faq.id, "btn-outline-danger")
    );
    actionsCell.append(actions);
    row.append(questionCell, categoryCell, actionsCell);
    return row;
  });
  adminFaqRows.replaceChildren(...rows);
}

function renderAdminContent() {
  renderAdminNotices();
  renderAdminFaq();
}

function getNextContentId(records) {
  return records.reduce((highest, record) => Math.max(highest, record.id), 0) + 1;
}

function resetNoticeForm() {
  noticeForm.reset();
  delete noticeForm.dataset.editingId;
  document.getElementById("notice-form-title").textContent = "공지사항 등록";
  noticeForm.querySelector('button[type="submit"]').textContent = "공지 등록";
  document.getElementById("notice-cancel-edit").hidden = true;
}

function resetFaqForm() {
  faqForm.reset();
  delete faqForm.dataset.editingId;
  document.getElementById("faq-form-title").textContent = "FAQ 등록";
  faqForm.querySelector('button[type="submit"]').textContent = "FAQ 등록";
  document.getElementById("faq-cancel-edit").hidden = true;
}

function handleNoticeSubmit(event) {
  event.preventDefault();
  const editingId = Number(noticeForm.dataset.editingId);
  const notice = {
    id: editingId || getNextContentId(noticeRecords),
    title: document.getElementById("notice-title-input").value.trim(),
    date: document.getElementById("notice-date-input").value,
    content: document.getElementById("notice-body-input").value.trim(),
  };
  const nextRecords = editingId
    ? noticeRecords.map((record) => record.id === editingId ? notice : record)
    : [...noticeRecords, notice];
  try {
    saveNoticeRecords(nextRecords);
    noticeRecords = nextRecords;
    renderAdminNotices();
    resetNoticeForm();
    showContentAdminStatus(editingId ? "공지사항을 수정했습니다." : "공지사항을 등록했습니다.", "success");
  } catch (error) {
    showContentAdminStatus(`공지사항을 저장하지 못했습니다: ${error.message}`, "error");
    console.error("공지사항 관리 작업에 실패했습니다.", error);
  }
}

function handleFaqSubmit(event) {
  event.preventDefault();
  const editingId = Number(faqForm.dataset.editingId);
  const faq = {
    id: editingId || getNextContentId(faqRecords),
    question: document.getElementById("faq-question-input").value.trim(),
    category: document.getElementById("faq-category-input").value.trim(),
    answer: document.getElementById("faq-answer-input").value.trim(),
  };
  const nextRecords = editingId
    ? faqRecords.map((record) => record.id === editingId ? faq : record)
    : [...faqRecords, faq];
  try {
    saveFaqRecords(nextRecords);
    faqRecords = nextRecords;
    renderAdminFaq();
    resetFaqForm();
    showContentAdminStatus(editingId ? "FAQ를 수정했습니다." : "FAQ를 등록했습니다.", "success");
  } catch (error) {
    showContentAdminStatus(`FAQ를 저장하지 못했습니다: ${error.message}`, "error");
    console.error("FAQ 관리 작업에 실패했습니다.", error);
  }
}

function handleNoticeTableClick(event) {
  const editButton = event.target.closest("button[data-edit-notice]");
  if (editButton) {
    const notice = noticeRecords.find((record) => record.id === Number(editButton.dataset.editNotice));
    if (!notice) {
      showContentAdminStatus("선택한 공지사항을 찾을 수 없습니다.", "error");
      return;
    }
    noticeForm.dataset.editingId = String(notice.id);
    document.getElementById("notice-title-input").value = notice.title;
    document.getElementById("notice-date-input").value = notice.date;
    document.getElementById("notice-body-input").value = notice.content;
    document.getElementById("notice-form-title").textContent = "공지사항 수정";
    noticeForm.querySelector('button[type="submit"]').textContent = "수정 저장";
    document.getElementById("notice-cancel-edit").hidden = false;
    noticeForm.scrollIntoView({ behavior: "smooth", block: "center" });
    return;
  }

  const deleteButton = event.target.closest("button[data-delete-notice]");
  if (!deleteButton) return;
  const notice = noticeRecords.find((record) => record.id === Number(deleteButton.dataset.deleteNotice));
  if (!notice) {
    showContentAdminStatus("선택한 공지사항을 찾을 수 없습니다.", "error");
    return;
  }
  if (!window.confirm(`"${notice.title}" 공지사항을 삭제할까요?`)) return;
  const nextRecords = noticeRecords.filter((record) => record.id !== notice.id);
  try {
    saveNoticeRecords(nextRecords);
    noticeRecords = nextRecords;
    renderAdminNotices();
    if (Number(noticeForm.dataset.editingId) === notice.id) resetNoticeForm();
    showContentAdminStatus("공지사항을 삭제했습니다.", "success");
  } catch (error) {
    showContentAdminStatus(`공지사항을 삭제하지 못했습니다: ${error.message}`, "error");
    console.error("공지사항 삭제에 실패했습니다.", error);
  }
}

function handleFaqTableClick(event) {
  const editButton = event.target.closest("button[data-edit-faq]");
  if (editButton) {
    const faq = faqRecords.find((record) => record.id === Number(editButton.dataset.editFaq));
    if (!faq) {
      showContentAdminStatus("선택한 FAQ를 찾을 수 없습니다.", "error");
      return;
    }
    faqForm.dataset.editingId = String(faq.id);
    document.getElementById("faq-question-input").value = faq.question;
    document.getElementById("faq-category-input").value = faq.category;
    document.getElementById("faq-answer-input").value = faq.answer;
    document.getElementById("faq-form-title").textContent = "FAQ 수정";
    faqForm.querySelector('button[type="submit"]').textContent = "수정 저장";
    document.getElementById("faq-cancel-edit").hidden = false;
    faqForm.scrollIntoView({ behavior: "smooth", block: "center" });
    return;
  }

  const deleteButton = event.target.closest("button[data-delete-faq]");
  if (!deleteButton) return;
  const faq = faqRecords.find((record) => record.id === Number(deleteButton.dataset.deleteFaq));
  if (!faq) {
    showContentAdminStatus("선택한 FAQ를 찾을 수 없습니다.", "error");
    return;
  }
  if (!window.confirm(`"${faq.question}" FAQ를 삭제할까요?`)) return;
  const nextRecords = faqRecords.filter((record) => record.id !== faq.id);
  try {
    saveFaqRecords(nextRecords);
    faqRecords = nextRecords;
    renderAdminFaq();
    if (Number(faqForm.dataset.editingId) === faq.id) resetFaqForm();
    showContentAdminStatus("FAQ를 삭제했습니다.", "success");
  } catch (error) {
    showContentAdminStatus(`FAQ를 삭제하지 못했습니다: ${error.message}`, "error");
    console.error("FAQ 삭제에 실패했습니다.", error);
  }
}

noticeForm.addEventListener("submit", handleNoticeSubmit);
faqForm.addEventListener("submit", handleFaqSubmit);
adminNoticeRows.addEventListener("click", handleNoticeTableClick);
adminFaqRows.addEventListener("click", handleFaqTableClick);
document.getElementById("notice-cancel-edit").addEventListener("click", resetNoticeForm);
document.getElementById("faq-cancel-edit").addEventListener("click", resetFaqForm);

try {
  noticeRecords = getNoticeRecords();
  faqRecords = getFaqRecords();
  renderAdminContent();
} catch (error) {
  showContentAdminStatus(`공지·FAQ 데이터를 불러오지 못했습니다: ${error.message}`, "error");
  noticeForm.querySelectorAll("input, textarea, button").forEach((control) => {
    control.disabled = true;
  });
  faqForm.querySelectorAll("input, textarea, button").forEach((control) => {
    control.disabled = true;
  });
  console.error("공지·FAQ 관리 데이터를 불러오지 못했습니다.", error);
}
