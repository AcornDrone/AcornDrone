const adminReportRows = document.getElementById("admin-reports-rows");
const adminReportListView = document.getElementById("admin-reports-list-view");
const adminReportDetailView = document.getElementById("admin-report-detail");
const adminReportAttachments = document.getElementById("admin-report-attachments");
const adminReportStatus = document.getElementById("admin-reports-status");
let adminReports = [];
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
    droneCell.textContent = getDroneDisplayName(report.drone);
    const authorCell = document.createElement("td");
    authorCell.textContent = report.author;
    const dateCell = document.createElement("td");
    dateCell.textContent = report.date;
    const attachmentCell = document.createElement("td");
    attachmentCell.textContent = report.attachments.length ? `${report.attachments.length}개` : "—";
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

function createAdminReportAttachment(metadata, storedFile) {
  const item = document.createElement("li");
  item.className = "report-attachment-item";
  const meta = document.createElement("div");
  meta.className = "report-attachment-meta";
  const name = document.createElement("span");
  name.className = "report-attachment-name";
  name.textContent = `${metadata.name} · ${(metadata.size / 1024 / 1024).toFixed(2)} MB`;
  meta.append(name);

  if (!storedFile || !(storedFile.blob instanceof Blob)) {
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
  download.download = metadata.name;
  download.textContent = "다운로드";
  meta.append(download);
  item.append(meta);

  if (metadata.type.startsWith("image/")) {
    const image = document.createElement("img");
    image.className = "report-attachment-preview";
    image.src = url;
    image.alt = `${metadata.name} 미리보기`;
    item.append(image);
  } else if (metadata.type.startsWith("video/")) {
    const video = document.createElement("video");
    video.className = "report-attachment-preview";
    video.src = url;
    video.controls = true;
    video.preload = "metadata";
    video.setAttribute("aria-label", `${metadata.name} 미리보기`);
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
  const report = adminReports.find((item) => item.id === reportId);
  if (!report) {
    showAdminReportStatus("선택한 보고서를 찾을 수 없습니다.", "error");
    return;
  }

  revokeAdminReportObjectUrls();
  selectedAdminReportId = report.id;
  document.getElementById("admin-report-detail-title").textContent = report.title;
  document.getElementById("admin-report-detail-drone").textContent = getDroneDisplayName(report.drone);
  document.getElementById("admin-report-detail-author").textContent = report.author;
  document.getElementById("admin-report-detail-date").textContent = report.date;
  document.getElementById("admin-report-detail-content").textContent = report.content;
  adminReportListView.hidden = true;
  adminReportDetailView.hidden = false;

  if (report.attachments.length === 0) {
    const empty = document.createElement("li");
    empty.className = "report-attachment-empty";
    empty.textContent = "첨부파일이 없습니다.";
    adminReportAttachments.replaceChildren(empty);
    return;
  }

  adminReportAttachments.replaceChildren();
  try {
    const storedFiles = await getStoredReportAttachments(report.id);
    const filesById = new Map(storedFiles.map((file) => [file.fileId, file]));
    adminReportAttachments.replaceChildren(...report.attachments.map((metadata) =>
      createAdminReportAttachment(metadata, filesById.get(metadata.fileId))
    ));
  } catch (error) {
    adminReportAttachments.replaceChildren(...report.attachments.map((metadata) =>
      createAdminReportAttachment(metadata, null)
    ));
    showAdminReportStatus(`첨부파일을 불러오지 못했습니다: ${error.message}`, "error");
    console.error("관리자 보고서 첨부파일을 불러오지 못했습니다.", error);
  }
}

async function deleteAdminReport() {
  const report = adminReports.find((item) => item.id === selectedAdminReportId);
  if (!report) {
    showAdminReportStatus("삭제할 보고서를 찾을 수 없습니다.", "error");
    return;
  }
  if (!window.confirm(`"${report.title}" 보고서를 삭제할까요?`)) return;

  const nextReports = adminReports.filter((item) => item.id !== report.id);
  try {
    saveReportRecords(nextReports);
  } catch (error) {
    showAdminReportStatus(`보고서를 삭제하지 못했습니다: ${error.message}`, "error");
    console.error("관리자 보고서 삭제에 실패했습니다.", error);
    return;
  }

  adminReports = nextReports;
  showAdminReportList();
  try {
    await removeStoredReportAttachments(report.id);
    showAdminReportStatus("보고서와 첨부파일을 삭제했습니다.", "success");
  } catch (error) {
    showAdminReportStatus(`보고서는 삭제했지만 첨부파일을 정리하지 못했습니다: ${error.message}`, "error");
    console.error("관리자 보고서 첨부파일 삭제에 실패했습니다.", error);
  }
}

adminReportRows.addEventListener("click", (event) => {
  const button = event.target.closest("button[data-admin-report-detail]");
  if (button) showAdminReportDetail(Number(button.dataset.adminReportDetail));
});
document.getElementById("admin-report-back").addEventListener("click", showAdminReportList);
document.getElementById("admin-report-delete").addEventListener("click", deleteAdminReport);

try {
  adminReports = loadReportRecords();
  renderAdminReports();
} catch (error) {
  adminReports = [];
  renderAdminReports();
  showAdminReportStatus(`보고서를 불러오지 못했습니다: ${error.message}`, "error");
  console.error("관리자 보고서를 불러오지 못했습니다.", error);
}
