const CONTENT_STORAGE_KEYS = Object.freeze({
  notices: "acorn-drone-notices",
  faq: "acorn-drone-faq-v2",
});

const DEFAULT_NOTICE_RECORDS = [
  {
    id: 1,
    title: "정기 시스템 점검 및 CCTV 업데이트 안내",
    date: "2026-12-20",
    content: "12월 22일 02:00~04:00 시스템 점검이 진행됩니다. 점검 중 일부 CCTV 수신이 지연될 수 있습니다.",
  },
  {
    id: 2,
    title: "작전지 위치 변경 프로세스 개선 안내",
    date: "2026-12-18",
    content: "드론별 작전지를 선택해 변경할 수 있습니다. 변경 내용은 현재 브라우저에 저장됩니다.",
  },
];

const DEFAULT_FAQ_RECORDS = [
  {
    id: 1,
    question: "로그인 계정이 잠겼을 때는 어떻게 하나요?",
    date: "2026-12-20",
    answer: "비밀번호 입력 오류가 누적되어 계정이 잠기면 관리자에게 잠금 해제를 요청해 주세요.",
  },
  {
    id: 2,
    question: "CCTV 전체 화면 4분할은 어디서 보나요?",
    date: "2026-12-18",
    answer: "CCTV 메뉴에서 '4분할 전체화면'을 선택하면 드론 화면을 페이지별로 확인할 수 있습니다.",
  },
];

function isValidContentDate(value) {
  const date = typeof value === "string" ? new Date(`${value}T00:00:00Z`) : null;
  return typeof value === "string" &&
    /^\d{4}-\d{2}-\d{2}$/.test(value) &&
    !Number.isNaN(date.getTime()) &&
    date.toISOString().slice(0, 10) === value;
}

function isValidNoticeRecord(record) {
  return record &&
    Number.isInteger(record.id) &&
    record.id > 0 &&
    typeof record.title === "string" &&
    Boolean(record.title.trim()) &&
    isValidContentDate(record.date) &&
    typeof record.content === "string" &&
    Boolean(record.content.trim());
}

function isValidFaqRecord(record) {
  return record &&
    Number.isInteger(record.id) &&
    record.id > 0 &&
    typeof record.question === "string" &&
    Boolean(record.question.trim()) &&
    isValidContentDate(record.date) &&
    typeof record.answer === "string" &&
    Boolean(record.answer.trim());
}

function readContentRecords(key, defaults, validator, label) {
  const serialized = localStorage.getItem(key);
  if (serialized === null) return defaults.map((record) => ({ ...record }));

  let records;
  try {
    records = JSON.parse(serialized);
  } catch {
    throw new Error(`저장된 ${label} 데이터 형식이 올바르지 않습니다.`);
  }
  if (
    !Array.isArray(records) ||
    !records.every(validator) ||
    new Set(records.map((record) => record.id)).size !== records.length
  ) {
    throw new Error(`저장된 ${label} 데이터에 누락되었거나 중복된 정보가 있습니다.`);
  }
  return records;
}

function writeContentRecords(key, records, validator, label) {
  if (
    !Array.isArray(records) ||
    !records.every(validator) ||
    new Set(records.map((record) => record.id)).size !== records.length
  ) {
    throw new TypeError(`${label} 입력 정보를 확인해 주세요.`);
  }
  localStorage.setItem(key, JSON.stringify(records));
}

function getNoticeRecords() {
  return readContentRecords(
    CONTENT_STORAGE_KEYS.notices,
    DEFAULT_NOTICE_RECORDS,
    isValidNoticeRecord,
    "공지사항"
  );
}

function saveNoticeRecords(records) {
  writeContentRecords(CONTENT_STORAGE_KEYS.notices, records, isValidNoticeRecord, "공지사항");
}

function getFaqRecords() {
  return readContentRecords(
    CONTENT_STORAGE_KEYS.faq,
    DEFAULT_FAQ_RECORDS,
    isValidFaqRecord,
    "FAQ"
  );
}

function saveFaqRecords(records) {
  writeContentRecords(CONTENT_STORAGE_KEYS.faq, records, isValidFaqRecord, "FAQ");
}
