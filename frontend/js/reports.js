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

// 서버(DB)에서 받은 보고서 목록
let reports = [];
let reportDrones = [];
let attachmentCounts = new Map();
let activeFilter = "all";
let editingReportId = null;
let selectedReportId = null;
let selectedReportDetail = null;
let formAttachments = [];
let attachmentSequence = 0;
const activeObjectUrls = new Set();
const currentMemberNo = getCurrentMemberNo();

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

// 작성자 판단: 로그인 토큰의 군번과 보고서의 member_no 비교 (최종 권한 확인은 서버가 한다)
function isCurrentUserAuthor(report) {
  return Boolean(currentMemberNo) && report.author === currentMemberNo;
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
    droneBadge.textContent = getDroneDisplayName(report.drone, report.droneName);
    droneCell.append(droneBadge);

    const authorCell = document.createElement("td");
    authorCell.textContent = report.author;
    const dateCell = document.createElement("td");
    dateCell.textContent = report.date;
    const attachmentCell = document.createElement("td");
    const count = attachmentCounts.get(report.id) || 0;
    attachmentCell.textContent = count ? `${count}개` : "—";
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

// 서버에서 목록과 첨부 개수를 다시 읽어 온다
async function reloadReports() {
  reports = await fetchReportRecords();
  try {
    attachmentCounts = await getStoredAttachmentCounts();
  } catch (error) {
    attachmentCounts = new Map();
    console.error("첨부파일 개수를 불러오지 못했습니다.", error);
  }
  renderReportList();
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
  selectedReportDetail = null;
  renderReportList();
}

function createAttachmentElement(storedFile) {
  const item = document.createElement("li");
  item.className = "report-attachment-item";
  const meta = document.createElement("div");
  meta.className = "report-attachment-meta";
  const name = document.createElement("span");
  name.className = "report-attachment-name";
  name.textContent = `${storedFile.name} · ${(storedFile.size / 1024 / 1024).toFixed(2)} MB`;
  meta.append(name);

  if (storedFile.blob instanceof Blob) {
    const url = URL.createObjectURL(storedFile.blob);
    activeObjectUrls.add(url);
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
  let report;
  try {
    report = await fetchReportDetail(reportId);
  } catch (error) {
    showStatus(`보고서를 불러오지 못했습니다: ${error.message}`, "error");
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
  selectedReportDetail = report;
  document.getElementById("report-detail-title").textContent = report.title;
  document.getElementById("report-detail-drone").textContent = getDroneDisplayName(report.drone, report.droneName);
  document.getElementById("report-detail-author").textContent = report.author;
  document.getElementById("report-detail-date").textContent = report.date;
  document.getElementById("report-detail-content").textContent = report.content || "";

  const canManage = isCurrentUserAuthor(report);
  document.getElementById("report-detail-edit").hidden = !canManage;
  document.getElementById("report-detail-delete").hidden = !canManage;
  document.getElementById("report-owner-note").hidden = canManage;
  listView.hidden = true;
  detailView.hidden = false;
  formView.hidden = true;
  showStatus("");
  detailAttachmentsList.replaceChildren();

  let storedFiles = [];
  try {
    storedFiles = await getStoredReportAttachments(report.id);
  } catch (error) {
    showStatus(`첨부파일을 불러오지 못했습니다: ${error.message}`, "error");
    console.error("보고서 첨부파일을 불러오지 못했습니다.", error);
  }

  if (storedFiles.length === 0) {
    const empty = document.createElement("li");
    empty.className = "report-attachment-empty";
    empty.textContent = "첨부파일이 없습니다.";
    detailAttachmentsList.append(empty);
    return;
  }
  detailAttachmentsList.replaceChildren(...storedFiles.map(createAttachmentElement));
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

async function openReportForm(reportId = null) {
  const report = reportId === null ? null : selectedReportDetail;
  if (reportId !== null && (!report || report.id !== reportId)) {
    showStatus("수정할 보고서를 찾을 수 없습니다.", "error");
    return;
  }
  if (report && !isCurrentUserAuthor(report)) {
    showStatus("본인이 작성한 보고서만 수정할 수 있습니다.", "error");
    return;
  }

  try {
    reportDrones = await fetchReportDrones();
  } catch (error) {
    showStatus(`드론 목록을 불러오지 못했습니다: ${error.message}`, "error");
    console.error("보고서 작성용 드론 목록을 불러오지 못했습니다.", error);
    return;
  }
  const droneIds = reportDrones.map((drone) => drone.id);
  if (droneIds.length === 0 && !report) {
    showStatus("보고서를 작성하려면 등록된 드론이 필요합니다.", "error");
    return;
  }
  if (report && report.drone && !droneIds.includes(report.drone)) droneIds.push(report.drone);
  reportDroneInput.replaceChildren(...droneIds.map((droneId) => {
    const option = document.createElement("option");
    option.value = droneId;
    option.textContent = getDroneDisplayName(droneId, report?.droneName);
    option.selected = report ? report.drone === droneId : droneId === droneIds[0];
    return option;
  }));

  formAttachments = [];
  if (report) {
    try {
      const storedFiles = await getStoredReportAttachments(report.id);
      formAttachments = storedFiles.map(({ fileId, name, type, size }) => ({ fileId, name, type, size, file: null }));
    } catch (error) {
      console.error("기존 첨부파일을 불러오지 못했습니다.", error);
    }
  }

  editingReportId = report ? report.id : null;
  reportTitleInput.value = report ? report.title : "";
  reportContentInput.value = report ? report.content || "" : "";
  reportFileInput.value = "";
  renderFormAttachments();
  document.getElementById("report-form-title").textContent = report ? "작전 상황 보고 수정" : "작전 상황 보고 작성";
  reportSubmitButton.textContent = report ? "수정 저장" : "등록";
  showStatus("");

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

// 첨부파일은 이 브라우저(IndexedDB)에 board_id 기준으로 보관한다
async function syncAttachments(reportId, attachments) {
  const newAttachments = attachments.filter((attachment) => attachment.file);
  if (newAttachments.length) {
    await runAttachmentTransaction("readwrite", (store) => {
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
    });
  }
  await removeStoredReportAttachments(reportId, attachments.map((attachment) => attachment.fileId));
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
  if (!drone) {
    showStatus("대상 드론을 선택해 주세요.", "error");
    return;
  }

  const isEditing = editingReportId !== null;
  reportSubmitButton.disabled = true;
  showStatus("보고서를 저장하고 있습니다.");
  try {
    // 1) 본문은 서버(DB board 테이블)에 저장
    let reportId;
    if (isEditing) {
      await updateReportRecord(editingReportId, { title, drone, content });
      reportId = editingReportId;
    } else {
      reportId = await createReportRecord({ title, drone, content });
    }

    // 2) 첨부파일은 브라우저에 보관 (실패해도 본문 저장은 유지)
    let attachmentError = null;
    if (reportId !== null && reportId !== undefined) {
      try {
        await syncAttachments(reportId, formAttachments);
      } catch (error) {
        attachmentError = error;
        console.error("보고서 첨부파일을 저장하지 못했습니다.", error);
      }
    }

    editingReportId = null;
    await reloadReports();
    showReportList();
    showStatus(
      attachmentError
        ? `보고서는 저장했지만 첨부파일을 저장하지 못했습니다: ${attachmentError.message}`
        : "작전 상황 보고를 저장했습니다.",
      attachmentError ? "error" : "success"
    );
  } catch (error) {
    showStatus(`보고서를 저장하지 못했습니다: ${error.message}`, "error");
    console.error("작전 상황 보고 저장에 실패했습니다.", error);
  } finally {
    reportSubmitButton.disabled = false;
  }
}

async function deleteSelectedReport() {
  const report = selectedReportDetail;
  if (!report || report.id !== selectedReportId) {
    showStatus("삭제할 보고서를 찾을 수 없습니다.", "error");
    return;
  }
  if (!isCurrentUserAuthor(report)) {
    showStatus("본인이 작성한 보고서만 삭제할 수 있습니다.", "error");
    return;
  }
  if (!window.confirm(`"${report.title}" 보고서를 삭제할까요?`)) return;

  try {
    await deleteReportRecord(report.id);
  } catch (error) {
    showStatus(`보고서를 삭제하지 못했습니다: ${error.message}`, "error");
    console.error("작전 상황 보고 삭제에 실패했습니다.", error);
    return;
  }

  try {
    await removeStoredReportAttachments(report.id);
  } catch (error) {
    console.error("보고서 첨부파일 삭제에 실패했습니다.", error);
  }
  try {
    await reloadReports();
  } catch (error) {
    reports = reports.filter((item) => item.id !== report.id);
  }
  showReportList();
  showStatus("작전 상황 보고를 삭제했습니다.", "success");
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
    const reportId = editingReportId;
    editingReportId = null;
    showReportDetail(reportId);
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

// 첫 화면: 드론 이름 목록과 보고서 목록을 서버에서 읽는다
(async () => {
  renderReportList();
  showStatus("보고서를 불러오고 있습니다.");
  try {
    reportDrones = await fetchReportDrones();
  } catch (error) {
    console.error("드론 목록을 불러오지 못했습니다.", error);
  }
  try {
    await reloadReports();
    showStatus("");
  } catch (error) {
    reports = [];
    renderReportList();
    document.getElementById("report-create").disabled = true;
    document.querySelectorAll("[data-report-filter]").forEach((button) => {
      button.disabled = true;
    });
    showStatus(`보고서를 불러오지 못했습니다: ${error.message}`, "error");
    console.error("작전 상황 보고를 불러오지 못했습니다.", error);
  }
})();
