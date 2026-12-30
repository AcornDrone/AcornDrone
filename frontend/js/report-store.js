// 작전 상황 보고: 본문은 서버(/api/reports, DB board 테이블)에 저장하고
// 첨부파일은 백엔드 API가 생기기 전까지 이 브라우저(IndexedDB)에 board_id 기준으로 보관한다.
const REPORT_ATTACHMENTS_DB = "acorn-drone-report-attachments";
const REPORT_ATTACHMENTS_STORE = "attachments";

// 로그인 토큰(JWT)의 sub 값 = 로그인한 사람의 군번
function getCurrentMemberNo() {
  const token = sessionStorage.getItem("access_token");
  if (!token) return null;
  try {
    const payload = token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/");
    const padded = payload.padEnd(payload.length + ((4 - (payload.length % 4)) % 4), "=");
    const json = decodeURIComponent(
      Array.from(atob(padded), (char) => `%${char.charCodeAt(0).toString(16).padStart(2, "0")}`).join("")
    );
    const sub = JSON.parse(json).sub;
    return typeof sub === "string" ? sub : null;
  } catch {
    return null;
  }
}

// 서버 날짜(ISO 문자열)를 YYYY-MM-DD로 표시
function formatReportDate(value) {
  if (typeof value !== "string") return "";
  return value.slice(0, 10);
}

// 서버 응답(board_id, drone_id, member_no, reg_dt)을 화면에서 쓰는 이름으로 변환
function toReportRecord(item) {
  return {
    id: item.board_id,
    title: item.title,
    drone: item.drone_id || "",
    droneName: item.drone_name || "",
    author: item.member_no,
    date: formatReportDate(item.reg_dt),
    content: typeof item.content === "string" ? item.content : null,
  };
}

// 보고서 목록 전체 조회 (서버는 10건씩 페이지로 나눠 준다)
async function fetchReportRecords() {
  const first = await requestApi("/api/reports?page=1", "GET");
  const items = [...first.board];
  const totalPages = Math.max(1, Math.ceil(first.total / first.page_size));
  for (let page = 2; page <= totalPages; page += 1) {
    const next = await requestApi(`/api/reports?page=${page}`, "GET");
    items.push(...next.board);
  }
  return items.map(toReportRecord);
}

// 보고서 상세 조회 (내용, 기체 이름 포함)
async function fetchReportDetail(reportId) {
  const detail = await requestApi(`/api/reports/${encodeURIComponent(reportId)}`, "GET");
  return toReportRecord(detail);
}

// 등록: 새 board_id를 돌려준다
async function createReportRecord({ title, drone, content }) {
  const result = await requestApi("/api/reports", "POST", {
    body: { title, drone_id: drone, content },
  });
  return result?.board_id ?? null;
}

async function updateReportRecord(reportId, { title, drone, content }) {
  return requestApi(`/api/reports/${encodeURIComponent(reportId)}`, "PATCH", {
    body: { title, drone_id: drone, content },
  });
}

async function deleteReportRecord(reportId) {
  return requestApi(`/api/reports/${encodeURIComponent(reportId)}`, "DELETE");
}

// 보고서 작성용 드론 목록 (DB drone 테이블, /api/cctv 응답 사용)
const reportDroneNames = new Map();

async function fetchReportDrones() {
  const result = await requestApi("/api/cctv", "GET");
  const drones = (result?.drones || []).map((drone) => ({ id: drone.drone_id, name: drone.drone_name }));
  drones.forEach((drone) => reportDroneNames.set(drone.id, drone.name));
  return drones;
}

// 드론 ID를 이름으로 표시 (목록 API에는 기체 이름이 없어서 드론 목록으로 찾는다)
function getDroneDisplayName(droneId, fallbackName = "") {
  if (!droneId) return "—";
  return reportDroneNames.get(droneId) || fallbackName || droneId;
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

// 목록 화면의 '첨부' 칸에 쓸 보고서별 첨부 개수
function getStoredAttachmentCounts() {
  return openReportAttachmentDatabase().then((database) => new Promise((resolve, reject) => {
    const transaction = database.transaction(REPORT_ATTACHMENTS_STORE, "readonly");
    const request = transaction.objectStore(REPORT_ATTACHMENTS_STORE).getAll();
    request.onsuccess = () => {
      const counts = new Map();
      request.result.forEach((file) => counts.set(file.reportId, (counts.get(file.reportId) || 0) + 1));
      resolve(counts);
    };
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
