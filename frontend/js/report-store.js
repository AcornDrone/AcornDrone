const REPORTS_STORAGE_KEY = "acorn-drone-operation-reports";
const REPORT_ATTACHMENTS_DB = "acorn-drone-report-attachments";
const REPORT_ATTACHMENTS_STORE = "attachments";
const CURRENT_REPORT_AUTHOR = "홍길동";
const SAMPLE_REPORTS = [
  {
    id: 1,
    title: "교육장 A 야간 정찰 비행 보고",
    drone: "DRONE-01",
    author: CURRENT_REPORT_AUTHOR,
    date: "2026-12-21",
    content: "교육장 A 구역 정상 비행 및 영상 수신 양호.",
    attachments: [],
  },
  {
    id: 2,
    title: "실내 점검장 배터리 체크 완료",
    drone: "DRONE-03",
    author: "김관제",
    date: "2026-12-20",
    content: "배터리 잔량 95%, 프로펠러 이상 없음.",
    attachments: [],
  },
];

function isValidReportAttachments(value) {
  return Array.isArray(value) && value.every((attachment) =>
    attachment &&
    typeof attachment.fileId === "string" &&
    typeof attachment.name === "string" &&
    typeof attachment.type === "string" &&
    Number.isFinite(attachment.size) &&
    attachment.size >= 0
  );
}

function isValidReportList(value) {
  return Array.isArray(value) && value.every((report) =>
    report &&
    Number.isSafeInteger(report.id) &&
    typeof report.title === "string" &&
    typeof report.drone === "string" &&
    /^DRONE-\d{2,}$/.test(report.drone) &&
    typeof report.author === "string" &&
    typeof report.date === "string" &&
    /^\d{4}-\d{2}-\d{2}$/.test(report.date) &&
    typeof report.content === "string" &&
    (report.attachments === undefined || isValidReportAttachments(report.attachments))
  );
}

function loadReportRecords() {
  const serialized = localStorage.getItem(REPORTS_STORAGE_KEY);
  if (serialized === null) return SAMPLE_REPORTS.map((report) => ({ ...report }));

  let savedReports;
  try {
    savedReports = JSON.parse(serialized);
  } catch {
    throw new Error("저장된 보고서 데이터 형식이 올바르지 않습니다.");
  }
  if (!isValidReportList(savedReports)) {
    throw new Error("저장된 보고서 데이터에 필수 정보가 없거나 형식이 올바르지 않습니다.");
  }
  return savedReports.map((report) => ({
    ...report,
    attachments: report.attachments || [],
  }));
}

function saveReportRecords(records) {
  if (!isValidReportList(records)) {
    throw new TypeError("보고서 데이터 형식이 올바르지 않습니다.");
  }
  localStorage.setItem(REPORTS_STORAGE_KEY, JSON.stringify(records));
}

let reportAttachmentDatabasePromise;

function openReportAttachmentDatabase() {
  if (reportAttachmentDatabasePromise) return reportAttachmentDatabasePromise;
  if (!("indexedDB" in window)) {
    return Promise.reject(new Error("이 브라우저에서는 첨부파일 저장을 지원하지 않습니다."));
  }

  reportAttachmentDatabasePromise = new Promise((resolve, reject) => {
    const request = indexedDB.open(REPORT_ATTACHMENTS_DB, 1);
    request.onupgradeneeded = () => {
      const database = request.result;
      if (!database.objectStoreNames.contains(REPORT_ATTACHMENTS_STORE)) {
        const store = database.createObjectStore(REPORT_ATTACHMENTS_STORE, { keyPath: "fileId" });
        store.createIndex("reportId", "reportId", { unique: false });
      }
    };
    request.onsuccess = () => {
      const database = request.result;
      database.onversionchange = () => database.close();
      resolve(database);
    };
    request.onerror = () => reject(request.error || new Error("첨부파일 저장소를 열지 못했습니다."));
    request.onblocked = () => reject(new Error("다른 탭에서 첨부파일 저장소를 사용 중입니다."));
  });
  return reportAttachmentDatabasePromise;
}

function getStoredReportAttachments(reportId) {
  return openReportAttachmentDatabase().then((database) => new Promise((resolve, reject) => {
    const transaction = database.transaction(REPORT_ATTACHMENTS_STORE, "readonly");
    const request = transaction.objectStore(REPORT_ATTACHMENTS_STORE)
      .index("reportId")
      .getAll(reportId);
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error || new Error("첨부파일 목록을 불러오지 못했습니다."));
    transaction.onabort = () => reject(transaction.error || new Error("첨부파일 목록을 불러오지 못했습니다."));
  }));
}

function removeStoredReportAttachments(reportId, keepFileIds = []) {
  return openReportAttachmentDatabase().then((database) => new Promise((resolve, reject) => {
    const transaction = database.transaction(REPORT_ATTACHMENTS_STORE, "readwrite");
    const index = transaction.objectStore(REPORT_ATTACHMENTS_STORE).index("reportId");
    const request = index.openCursor(IDBKeyRange.only(reportId));
    const keep = new Set(keepFileIds);
    request.onsuccess = () => {
      const cursor = request.result;
      if (!cursor) return;
      if (!keep.has(cursor.value.fileId)) cursor.delete();
      cursor.continue();
    };
    transaction.oncomplete = resolve;
    transaction.onerror = () => reject(transaction.error || new Error("첨부파일 정리를 완료하지 못했습니다."));
    transaction.onabort = () => reject(transaction.error || new Error("첨부파일 정리가 취소되었습니다."));
  }));
}
