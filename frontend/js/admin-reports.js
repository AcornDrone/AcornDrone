const adminReportRows = document.getElementById("admin-reports-rows");
const adminReportListView = document.getElementById("admin-reports-list-view");
const adminReportDetailView = document.getElementById("admin-report-detail");
const adminReportAttachments = document.getElementById("admin-report-attachments");
const adminReportStatus = document.getElementById("admin-reports-status");
// 서버(DB)에서 받은 보고서 목록
let adminReports = [];
let adminAttachmentCounts = new Map();
let selectedAdminReportId = null;
const adminReportObjectUrls = new Set();

function showAdminReportStatus(message, state = "") {
  adminReportStatus.textContent = message;
  adminReportStatus.classList.toggle("text-success", state === "success");
  adminReportStatus.classList.toggle("text-danger", state === "error");
}

function revokeAdminReportObjectUrls() {
  adminReportObjectUrls.forEach((url) => URL.revokeObjectURL(url));
  adminReportObjectUrls.clear();
}

function createAdminReportEmptyRow(message) {
  const row = document.createElement("tr");
  const cell = document.createElement("td");
  cell.colSpan = 7;
  cell.className = "text-center text-secondary py-4";
  cell.textContent = message;
  row.append(cell);
  return row;
}

function renderAdminReports() {
  document.getElementById("admin-reports-count").textContent = `${adminReports.length}건`;
  if (adminReports.length === 0) {
    adminReportRows.replaceChildren(createAdminReportEmptyRow("등록된 보고서가 없습니다."));
    return;
  }

  const rows = adminReports.map((report) => {
    const row = document.createElement("tr");
    const idCell = document.createElement("td");
    idCell.textContent = String(report.id);
    const titleCell = document.createElement("td");
    const detailButton = document.createElement("button");
    detailButton.type = "button";
    detailButton.className = "report-title-button";
    detailButton.dataset.adminReportDetail = String(report.id);
    detailButton.textContent = report.title;
    titleCell.append(detailButton);
    const droneCell = document.createElement("td");
    droneCell.textContent = getDroneDisplayName(report.drone, report.droneName);
    const authorCell = document.createElement("td");
    authorCell.textContent = report.author;
    const dateCell = document.createElement("td");
    dateCell.textContent = report.date;
    const attachmentCell = document.createElement("td");
    const attachmentCount = adminAttachmentCounts.get(report.id) || 0;
    attachmentCell.textContent = attachmentCount ? `${attachmentCount}개` : "—";
    const actionCell = document.createElement("td");
    const action = document.createElement("button");
    action.type = "button";
    action.className = "btn btn-outline-primary btn-sm";
    action.dataset.adminReportDetail = String(report.id);
    action.textContent = "상세";
    actionCell.append(action);
    row.append(idCell, titleCell, droneCell, authorCell, dateCell, attachmentCell, actionCell);
    return row;
  });
  adminReportRows.replaceChildren(...rows);
}

function createAdminReportAttachment(storedFile) {
  const item = document.createElement("li");
  item.className = "report-attachment-item";
  const meta = document.createElement("div");
  meta.className = "report-attachment-meta";
  const name = document.createElement("span");
  name.className = "report-attachment-name";
  name.textContent = `${storedFile.name} · ${(storedFile.size / 1024 / 1024).toFixed(2)} MB`;
  meta.append(name);

  if (!(storedFile.blob instanceof Blob)) {
    const missing = document.createElement("span");
    missing.className = "small text-danger";
    missing.textContent = "저장된 파일 데이터를 찾을 수 없습니다.";
    meta.append(missing);
    item.append(meta);
    return item;
  }

  const url = URL.createObjectURL(storedFile.blob);
  adminReportObjectUrls.add(url);
  const download = document.createElement("a");
  download.className = "btn btn-outline-secondary btn-sm";
  download.href = url;
  download.download = storedFile.name;
  download.textContent = "다운로드";
  meta.append(download);
  item.append(meta);

  if (storedFile.type.startsWith("image/")) {
    const image = document.createElement("img");
    image.className = "report-attachment-preview";
    image.src = url;
    image.alt = `${storedFile.name} 미리보기`;
    item.append(image);
  } else if (storedFile.type.startsWith("video/")) {
    const video = document.createElement("video");
    video.className = "report-attachment-preview";
    video.src = url;
    video.controls = true;
    video.preload = "metadata";
    video.setAttribute("aria-label", `${storedFile.name} 미리보기`);
    item.append(video);
  }
  return item;
}

function showAdminReportList() {
  revokeAdminReportObjectUrls();
  selectedAdminReportId = null;
  adminReportDetailView.hidden = true;
  adminReportListView.hidden = false;
  renderAdminReports();
}

async function showAdminReportDetail(reportId) {
  let report;
  try {
    report = await fetchReportDetail(reportId);
  } catch (error) {
    showAdminReportStatus(`보고서를 불러오지 못했습니다: ${error.message}`, "error");
    return;
  }

  revokeAdminReportObjectUrls();
  selectedAdminReportId = report.id;
  document.getElementById("admin-report-detail-title").textContent = report.title;
  document.getElementById("admin-report-detail-drone").textContent = getDroneDisplayName(report.drone, report.droneName);
  document.getElementById("admin-report-detail-author").textContent = report.author;
  document.getElementById("admin-report-detail-date").textContent = report.date;
  document.getElementById("admin-report-detail-content").textContent = report.content || "";
  adminReportListView.hidden = true;
  adminReportDetailView.hidden = false;
  showAdminReportStatus("");

  // 첨부파일은 이 브라우저(IndexedDB)에 board_id 기준으로 보관된다
  let storedFiles = [];
  try {
    storedFiles = await getStoredReportAttachments(report.id);
  } catch (error) {
    showAdminReportStatus(`첨부파일을 불러오지 못했습니다: ${error.message}`, "error");
    console.error("관리자 보고서 첨부파일을 불러오지 못했습니다.", error);
  }

  if (storedFiles.length === 0) {
    const empty = document.createElement("li");
    empty.className = "report-attachment-empty";
    empty.textContent = "첨부파일이 없습니다.";
    adminReportAttachments.replaceChildren(empty);
    return;
  }
  adminReportAttachments.replaceChildren(...storedFiles.map(createAdminReportAttachment));
}

async function loadAdminReports() {
  try {
    await fetchReportDrones();
  } catch (error) {
    console.error("드론 목록을 불러오지 못했습니다.", error);
  }
  adminReports = await fetchReportRecords();
  try {
    adminAttachmentCounts = await getStoredAttachmentCounts();
  } catch (error) {
    adminAttachmentCounts = new Map();
    console.error("첨부파일 개수를 불러오지 못했습니다.", error);
  }
}

async function deleteAdminReport() {
  const report = adminReports.find((item) => item.id === selectedAdminReportId);
  if (!report) {
    showAdminReportStatus("삭제할 보고서를 찾을 수 없습니다.", "error");
    return;
  }
  if (!window.confirm(`"${report.title}" 보고서를 삭제할까요?`)) return;

  try {
    // 현재 서버는 작성자 본인만 삭제를 허용한다 (다른 사람 보고서는 403)
    await deleteReportRecord(report.id);
  } catch (error) {
    showAdminReportStatus(`보고서를 삭제하지 못했습니다: ${error.message}`, "error");
    console.error("관리자 보고서 삭제에 실패했습니다.", error);
    return;
  }

  try {
    await removeStoredReportAttachments(report.id);
  } catch (error) {
    console.error("관리자 보고서 첨부파일 삭제에 실패했습니다.", error);
  }
  try {
    await loadAdminReports();
  } catch (error) {
    adminReports = adminReports.filter((item) => item.id !== report.id);
  }
  showAdminReportList();
  showAdminReportStatus("보고서를 삭제했습니다.", "success");
}

adminReportRows.addEventListener("click", (event) => {
  const button = event.target.closest("button[data-admin-report-detail]");
  if (button) showAdminReportDetail(Number(button.dataset.adminReportDetail));
});
document.getElementById("admin-report-back").addEventListener("click", showAdminReportList);
document.getElementById("admin-report-delete").addEventListener("click", deleteAdminReport);

(async () => {
  try {
    await loadAdminReports();
    renderAdminReports();
  } catch (error) {
    adminReports = [];
    renderAdminReports();
    showAdminReportStatus(`보고서를 불러오지 못했습니다: ${error.message}`, "error");
    console.error("관리자 보고서를 불러오지 못했습니다.", error);
  }
})();
