const listView = document.getElementById("reports-list-view");
const detailView = document.getElementById("report-detail-view");
const formView = document.getElementById("report-form-view");
const reportRows = document.getElementById("reports-rows");
const reportCount = document.getElementById("reports-count");
const statusMessage = document.getElementById("reports-status");
const reportForm = document.getElementById("report-form");
const reportTitleInput = document.getElementById("report-title-input");
const reportDroneInput = document.getElementById("report-drone-input");
const reportContentInput = document.getElementById("report-content-input");
const reportFileInput = document.getElementById("report-file-input");
const formAttachmentsList = document.getElementById("report-form-attachments");
const detailAttachmentsList = document.getElementById("report-detail-attachments");
const reportSubmitButton = document.getElementById("report-form-submit");

let reports = [];
let activeFilter = "all";
let editingReportId = null;
let selectedReportId = null;
let formAttachments = [];
let attachmentSequence = 0;
const activeObjectUrls = new Set();

function showStatus(message, state = "") {
  statusMessage.textContent = message;
  statusMessage.classList.toggle("text-success", state === "success");
  statusMessage.classList.toggle("text-danger", state === "error");
}

function createFileId() {
  attachmentSequence += 1;
  const randomPart = globalThis.crypto?.randomUUID?.();
  return randomPart || `report-file-${Date.now()}-${attachmentSequence}`;
}

function runAttachmentTransaction(mode, operation) {
  return openReportAttachmentDatabase().then((database) => new Promise((resolve, reject) => {
    const transaction = database.transaction(REPORT_ATTACHMENTS_STORE, mode);
    const store = transaction.objectStore(REPORT_ATTACHMENTS_STORE);
    let result;
    try {
      result = operation(store);
    } catch (error) {
      transaction.abort();
      reject(error);
      return;
    }
    transaction.oncomplete = () => resolve(result);
    transaction.onerror = () => reject(transaction.error || new Error("첨부파일을 처리하지 못했습니다."));
    transaction.onabort = () => reject(transaction.error || new Error("첨부파일 처리가 취소되었습니다."));
  }));
}

// API-09: DB의 보고서 목록을 가져와 화면이 쓰는 이름으로 바꾼다
async function loadReports() {
  const result = await requestApi("/api/reports", "GET");
  reports = result.board.map((report) => ({
    id: report.board_id,
    title: report.title,
    drone: report.drone_id,
    author: report.member_no,
    date: report.reg_dt.slice(0, 10),
    content: "",
    attachments: [],
  }));
  renderReportList();
}

function isCurrentUserAuthor(report) {
  return report.author === CURRENT_REPORT_AUTHOR;
}

function renderReportList() {
  const visibleReports = activeFilter === "mine"
    ? reports.filter(isCurrentUserAuthor)
    : reports;
  const rows = visibleReports.map((report) => {
    const row = document.createElement("tr");
    const idCell = document.createElement("td");
    idCell.textContent = String(report.id);

    const titleCell = document.createElement("td");
    const titleButton = document.createElement("button");
    titleButton.type = "button";
    titleButton.className = "report-title-button";
    titleButton.dataset.reportDetail = String(report.id);
    titleButton.textContent = report.title;
    titleCell.append(titleButton);

    const droneCell = document.createElement("td");
    const droneBadge = document.createElement("span");
    droneBadge.className = "badge text-bg-primary bg-opacity-25 text-info border border-info-subtle";
    droneBadge.textContent = getDroneDisplayName(report.drone);
    droneCell.append(droneBadge);

    const authorCell = document.createElement("td");
    authorCell.textContent = report.author;
    const dateCell = document.createElement("td");
    dateCell.textContent = report.date;
    const attachmentCell = document.createElement("td");
    attachmentCell.textContent = report.attachments.length ? `${report.attachments.length}개` : "—";
    row.append(idCell, titleCell, droneCell, authorCell, dateCell, attachmentCell);
    return row;
  });

  if (rows.length === 0) {
    const emptyRow = document.createElement("tr");
    const emptyCell = document.createElement("td");
    emptyCell.colSpan = 6;
    emptyCell.className = "text-center text-secondary py-4";
    emptyCell.textContent = activeFilter === "mine"
      ? "내가 작성한 보고서가 없습니다."
      : "등록된 보고서가 없습니다.";
    emptyRow.append(emptyCell);
    rows.push(emptyRow);
  }

  reportRows.replaceChildren(...rows);
  reportCount.textContent = `${activeFilter === "mine" ? "내 보고서" : "전체 보고서"} ${visibleReports.length}건`;
  document.querySelectorAll("[data-report-filter]").forEach((button) => {
    const isActive = button.dataset.reportFilter === activeFilter;
    button.classList.toggle("active", isActive);
    button.setAttribute("aria-pressed", String(isActive));
  });
}

function revokeAttachmentUrls() {
  activeObjectUrls.forEach((url) => URL.revokeObjectURL(url));
  activeObjectUrls.clear();
}

function showReportList() {
  revokeAttachmentUrls();
  listView.hidden = false;
  detailView.hidden = true;
  formView.hidden = true;
  selectedReportId = null;
  renderReportList();
}

function createAttachmentElement(metadata, storedFile) {
  const item = document.createElement("li");
  item.className = "report-attachment-item";
  const meta = document.createElement("div");
  meta.className = "report-attachment-meta";
  const name = document.createElement("span");
  name.className = "report-attachment-name";
  name.textContent = `${metadata.name} · ${(metadata.size / 1024 / 1024).toFixed(2)} MB`;
  meta.append(name);

  if (storedFile && storedFile.blob instanceof Blob) {
    const url = URL.createObjectURL(storedFile.blob);
    activeObjectUrls.add(url);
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
  } else {
    const missing = document.createElement("span");
    missing.className = "small text-danger";
    missing.textContent = "저장된 파일 데이터를 찾을 수 없습니다.";
    meta.append(missing);
    item.append(meta);
  }
  return item;
}

async function showReportDetail(reportId) {
  const report = reports.find((item) => item.id === reportId);
  if (!report) {
    showStatus("선택한 보고서를 찾을 수 없습니다.", "error");
    return;
  }

  // API-11: 목록에는 내용이 없으므로 글 하나를 따로 가져온다
  let detail;
  try {
    detail = await requestApi(`/api/reports/${reportId}`, "GET");
  } catch (error) {
    showStatus(`보고서를 불러오지 못했습니다: ${error.message}`, "error");
    return;
  }
  showStatus("");

  revokeAttachmentUrls();
  selectedReportId = report.id;
  document.getElementById("report-detail-title").textContent = detail.title;
  document.getElementById("report-detail-drone").textContent = detail.drone_name || "—";
  document.getElementById("report-detail-author").textContent = detail.member_no;
  document.getElementById("report-detail-date").textContent = detail.reg_dt.slice(0, 10);
  document.getElementById("report-detail-content").textContent = detail.content;

  const canManage = isCurrentUserAuthor(report);
  document.getElementById("report-detail-edit").hidden = !canManage;
  document.getElementById("report-detail-delete").hidden = !canManage;
  document.getElementById("report-owner-note").hidden = canManage;
  listView.hidden = true;
  detailView.hidden = false;
  formView.hidden = true;
  detailAttachmentsList.replaceChildren();

  if (report.attachments.length === 0) {
    const empty = document.createElement("li");
    empty.className = "report-attachment-empty";
    empty.textContent = "첨부파일이 없습니다.";
    detailAttachmentsList.append(empty);
    return;
  }

  try {
    const storedFiles = await getStoredReportAttachments(report.id);
    const filesById = new Map(storedFiles.map((file) => [file.fileId, file]));
    detailAttachmentsList.replaceChildren(...report.attachments.map((metadata) =>
      createAttachmentElement(metadata, filesById.get(metadata.fileId))
    ));
  } catch (error) {
    detailAttachmentsList.replaceChildren();
    report.attachments.forEach((metadata) => {
      detailAttachmentsList.append(createAttachmentElement(metadata, null));
    });
    showStatus(`첨부파일을 불러오지 못했습니다: ${error.message}`, "error");
    console.error("보고서 첨부파일을 불러오지 못했습니다.", error);
  }
}

function renderFormAttachments() {
  if (formAttachments.length === 0) {
    const empty = document.createElement("li");
    empty.className = "report-attachment-empty";
    empty.textContent = "선택된 첨부파일이 없습니다.";
    formAttachmentsList.replaceChildren(empty);
    return;
  }

  const rows = formAttachments.map((attachment) => {
    const row = document.createElement("li");
    row.className = "report-attachment-item report-attachment-meta";
    const name = document.createElement("span");
    name.className = "report-attachment-name";
    const source = attachment.file ? "새 파일" : "기존 파일";
    name.textContent = `${attachment.name} · ${(attachment.size / 1024 / 1024).toFixed(2)} MB · ${source}`;

    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "btn btn-outline-danger btn-sm";
    remove.dataset.attachmentRemove = attachment.fileId;
    remove.textContent = "제거";
    remove.setAttribute("aria-label", `${attachment.name} 첨부 제거`);
    row.append(name, remove);
    return row;
  });
  formAttachmentsList.replaceChildren(...rows);
}

function openReportForm(reportId = null) {
  const report = reportId === null
    ? null
    : reports.find((item) => item.id === reportId);
  if (reportId !== null && !report) {
    showStatus("수정할 보고서를 찾을 수 없습니다.", "error");
    return;
  }
  if (report && !isCurrentUserAuthor(report)) {
    showStatus("본인이 작성한 보고서만 수정할 수 있습니다.", "error");
    return;
  }

  editingReportId = report ? report.id : null;
  let drones;
  try {
    drones = getDroneRegistry();
  } catch (error) {
    showStatus(`드론 목록을 불러오지 못했습니다: ${error.message}`, "error");
    console.error("보고서 작성용 드론 목록을 불러오지 못했습니다.", error);
    return;
  }
  const droneIds = drones.map((drone) => drone.id);
  if (droneIds.length === 0 && !report) {
    showStatus("보고서를 작성하려면 등록된 드론이 필요합니다.", "error");
    return;
  }
  if (report && !droneIds.includes(report.drone)) droneIds.push(report.drone);
  reportDroneInput.replaceChildren(...droneIds.map((droneId) => {
    const option = document.createElement("option");
    option.value = droneId;
    option.textContent = drones.find((drone) => drone.id === droneId)?.name || droneId;
    option.selected = report ? report.drone === droneId : droneId === droneIds[0];
    return option;
  }));
  formAttachments = report
    ? report.attachments.map((attachment) => ({ ...attachment, file: null }))
    : [];
  reportTitleInput.value = report ? report.title : "";
  reportContentInput.value = report ? report.content : "";
  reportFileInput.value = "";
  renderFormAttachments();
  document.getElementById("report-form-title").textContent = report ? "작전 상황 보고 수정" : "작전 상황 보고 작성";
  reportSubmitButton.textContent = report ? "수정 저장" : "등록";

  listView.hidden = true;
  detailView.hidden = true;
  formView.hidden = false;
  reportTitleInput.focus();
}

function selectReportFiles() {
  const rejectedFiles = [];
  for (const file of reportFileInput.files) {
    if (!file.type.startsWith("image/") && !file.type.startsWith("video/")) {
      rejectedFiles.push(file.name);
      continue;
    }
    formAttachments.push({
      fileId: createFileId(),
      name: file.name,
      type: file.type,
      size: file.size,
      file,
    });
  }
  reportFileInput.value = "";
  renderFormAttachments();
  if (rejectedFiles.length) {
    showStatus(`이미지 또는 영상이 아닌 파일은 첨부할 수 없습니다: ${rejectedFiles.join(", ")}`, "error");
  } else {
    showStatus("");
  }
}

function createLocalDate() {
  const now = new Date();
  return [
    now.getFullYear(),
    String(now.getMonth() + 1).padStart(2, "0"),
    String(now.getDate()).padStart(2, "0"),
  ].join("-");
}

function storeNewAttachmentBlobs(reportId, attachments) {
  const newAttachments = attachments.filter((attachment) => attachment.file);
  if (newAttachments.length === 0) return Promise.resolve([]);

  return runAttachmentTransaction("readwrite", (store) => {
    newAttachments.forEach((attachment) => {
      store.put({
        fileId: attachment.fileId,
        reportId,
        name: attachment.name,
        type: attachment.type,
        size: attachment.size,
        blob: attachment.file,
      });
    });
    return newAttachments.map((attachment) => attachment.fileId);
  });
}

async function persistReports(nextReports, reportId, attachments) {
  const newFileIds = await storeNewAttachmentBlobs(reportId, attachments);
  try {
    saveReportRecords(nextReports);
  } catch (error) {
    if (newFileIds.length) {
      try {
        await removeStoredReportAttachments(reportId, attachments
          .filter((attachment) => !newFileIds.includes(attachment.fileId))
          .map((attachment) => attachment.fileId));
      } catch (cleanupError) {
        console.error("저장 실패 후 새 첨부파일을 정리하지 못했습니다.", cleanupError);
      }
    }
    throw error;
  }

  try {
    await removeStoredReportAttachments(
      reportId,
      attachments.map((attachment) => attachment.fileId)
    );
    return true;
  } catch (error) {
    console.error("저장 후 이전 첨부파일을 정리하지 못했습니다.", error);
    return false;
  }
}

async function saveReport(event) {
  event.preventDefault();
  const title = reportTitleInput.value.trim();
  const drone = reportDroneInput.value;
  const content = reportContentInput.value.trim();
  if (!title || !content) {
    showStatus("제목과 상황 내용을 입력해 주세요.", "error");
    return;
  }

  const existingReport = editingReportId === null
    ? null
    : reports.find((report) => report.id === editingReportId);
  if (editingReportId !== null && (!existingReport || !isCurrentUserAuthor(existingReport))) {
    showStatus("본인이 작성한 보고서만 수정할 수 있습니다.", "error");
    return;
  }

  const reportId = existingReport
    ? existingReport.id
    : reports.reduce((maxId, report) => Math.max(maxId, report.id), 0) + 1;
  const attachments = formAttachments.map(({ fileId, name, type, size }) => ({ fileId, name, type, size }));
  const nextReport = existingReport
    ? { ...existingReport, title, drone, content, attachments }
    : {
      id: reportId,
      title,
      drone,
      author: CURRENT_REPORT_AUTHOR,
      date: createLocalDate(),
      content,
      attachments,
    };
  const nextReports = existingReport
    ? reports.map((report) => report.id === reportId ? nextReport : report)
    : [nextReport, ...reports];

  reportSubmitButton.disabled = true;
  showStatus("보고서를 저장하고 있습니다.");
  try {
    // API-10: 작성자는 보내지 않는다. 서버가 토큰에서 군번을 꺼낸다
    await requestApi("/api/reports", "POST", {
      body: { title, drone_id: drone, content },
    });
    await loadReports();
    showReportList();
    showStatus("작전 상황 보고를 저장했습니다.", "success");
  } catch (error) {
    showStatus(`보고서를 저장하지 못했습니다: ${error.message}`, "error");
    console.error("작전 상황 보고 저장에 실패했습니다.", error);
  } finally {
    reportSubmitButton.disabled = false;
  }
}

async function deleteSelectedReport() {
  const report = reports.find((item) => item.id === selectedReportId);
  if (!report) {
    showStatus("삭제할 보고서를 찾을 수 없습니다.", "error");
    return;
  }
  if (!isCurrentUserAuthor(report)) {
    showStatus("본인이 작성한 보고서만 삭제할 수 있습니다.", "error");
    return;
  }
  if (!window.confirm(`"${report.title}" 보고서를 삭제할까요?`)) return;

  const nextReports = reports.filter((item) => item.id !== report.id);
  try {
    saveReportRecords(nextReports);
  } catch (error) {
    showStatus(`보고서를 삭제하지 못했습니다: ${error.message}`, "error");
    console.error("작전 상황 보고 삭제에 실패했습니다.", error);
    return;
  }

  reports = nextReports;
  showReportList();
  try {
    await removeStoredReportAttachments(report.id);
    showStatus("작전 상황 보고를 삭제했습니다.", "success");
  } catch (error) {
    showStatus(`보고서는 삭제했지만 첨부파일을 정리하지 못했습니다: ${error.message}`, "error");
    console.error("보고서 첨부파일 삭제에 실패했습니다.", error);
  }
}

document.querySelectorAll("[data-report-filter]").forEach((button) => {
  button.addEventListener("click", () => {
    activeFilter = button.dataset.reportFilter;
    showStatus("");
    renderReportList();
  });
});
document.getElementById("report-create").addEventListener("click", () => openReportForm());
reportRows.addEventListener("click", (event) => {
  const button = event.target.closest("button[data-report-detail]");
  if (button) showReportDetail(Number(button.dataset.reportDetail));
});
document.getElementById("report-detail-back").addEventListener("click", showReportList);
document.getElementById("report-detail-edit").addEventListener("click", () => openReportForm(selectedReportId));
document.getElementById("report-detail-delete").addEventListener("click", deleteSelectedReport);
document.getElementById("report-form-cancel").addEventListener("click", () => {
  if (editingReportId !== null) {
    showReportDetail(editingReportId);
  } else {
    showReportList();
  }
});
formAttachmentsList.addEventListener("click", (event) => {
  const button = event.target.closest("button[data-attachment-remove]");
  if (!button) return;
  formAttachments = formAttachments.filter((attachment) => attachment.fileId !== button.dataset.attachmentRemove);
  renderFormAttachments();
});
reportFileInput.addEventListener("change", selectReportFiles);
reportForm.addEventListener("submit", saveReport);

// 화면을 열 때 DB의 보고서 목록을 가져온다
loadReports().catch((error) => {
  showStatus(`보고서를 불러오지 못했습니다: ${error.message}`, "error");
  console.error("작전 상황 보고를 불러오지 못했습니다.", error);
});
