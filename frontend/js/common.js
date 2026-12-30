// 지정한 HTTP 메서드로 API 호출 및 JSON 응답 처리
async function requestApi(path, method, { body, headers } = {}) {
  if (typeof method !== "string" || !method.trim()) {
    throw new TypeError("HTTP 메서드를 지정해 주세요.");
  }

  const requestMethod = method.trim().toUpperCase();
  const requestHeaders = new Headers(headers);
  if (!requestHeaders.has("Accept")) {
    requestHeaders.set("Accept", "application/json");
  }
  if (!requestHeaders.has("Authorization")) {
    const accessToken = sessionStorage.getItem("access_token");
    if (accessToken) {
      requestHeaders.set("Authorization", `Bearer ${accessToken}`);
    }
  }

  const options = { method: requestMethod, headers: requestHeaders };
  if (body !== undefined) {
    if (requestMethod === "GET" || requestMethod === "HEAD") {
      throw new TypeError("GET과 HEAD 요청의 입력값은 URL 쿼리에 넣어 주세요.");
    }
    if (!requestHeaders.has("Content-Type")) {
      requestHeaders.set("Content-Type", "application/json");
    }
    options.body = JSON.stringify(body);
  }

  let response;
  try {
    response = await fetch(path, options);
  } catch {
    throw new Error("서버에 연결할 수 없습니다. 잠시 후 다시 시도해 주세요.");
  }

  if (response.status === 422) {
    throw new Error("입력값을 확인해 주세요.");
  }
  if (!response.ok) {
    // 오류 응답의 JSON 파싱 실패 시 기본 메시지 사용
    const error = await response.json().catch(() => null);
    const detail = typeof error?.detail === "string" ? error.detail : "";
    throw new Error(error?.message || detail || "요청을 처리할 수 없습니다. 잠시 후 다시 시도해 주세요.");
  }
  if (requestMethod === "HEAD" || response.status === 204 || response.status === 205) {
    return null;
  }

  try {
    return await response.json();
  } catch {
    throw new Error("서버 응답을 읽을 수 없습니다. 잠시 후 다시 시도해 주세요.");
  }
}

const DRONE_LOCATION_STORAGE_KEY = "acorn-drone-location-overrides-v2";
const OPERATION_LOCATION_STORAGE_KEY = "acorn-drone-operation-sites-v2";
const DRONE_REGISTRY_STORAGE_KEY = "acorn-drone-admin-drones-v2";
const SELECTED_MAIN_DRONE_STORAGE_KEY = "acorn-drone-selected-main-id-v2";
const DEFAULT_OPERATION_LOCATIONS = Object.freeze([
  "포천", "인천", "화천", "아프가니스탄", "로드리게스 훈련장", "철원",
  "영월", "원주", "평창", "홍천", "성남", "용인", "남양주", "파주",
  "고양", "의정부", "연천", "춘천", "양구", "인제", "대전", "세종",
  "광주", "대구", "부산", "울산", "양산",
]);
const DRONE_STATUS_LABELS = Object.freeze(["미사용", "사용중", "복귀중"]);
const DRONE_STATUS_OPTIONS = Object.freeze([
  Object.freeze({ code: 0, label: "미사용" }),
  Object.freeze({ code: 1, label: "사용중" }),
  Object.freeze({ code: 2, label: "복귀중" }),
]);
const DEFAULT_DB_DRONES = Object.freeze([
  { id: "24dfcd12d3184ee09c292e535691f1ed", name: "독수리-01", defaultLocation: "철원", status: 1 },
  { id: "e0520805b93145f08e882684d9542fe1", name: "독수리-02", defaultLocation: "양구", status: 1 },
  { id: "99d90bbdedb74db984d578ab97f9db65", name: "독수리-03", defaultLocation: "로드리게스 훈련장", status: 1 },
  { id: "9b7bdb29acdd40a3accb78ca244eb285", name: "독수리-04", defaultLocation: "인천", status: 2 },
  { id: "e39b5c1b92374e839523eee656daa241", name: "독수리-05", defaultLocation: "포천", status: 0 },
  { id: "7cd5c1ad811143b4987d05fa5e656b1a", name: "참매-01", defaultLocation: "연천", status: 1 },
  { id: "3bff956e488b4cc498e9282b040c9d0d", name: "참매-02", defaultLocation: "춘천", status: 1 },
  { id: "a99de3ca7cbd488aabcb3ed15ea07617", name: "참매-03", defaultLocation: "포천", status: 1 },
  { id: "8e0d535eef5c48a39cbb530f7efdf3b2", name: "참매-04", defaultLocation: "인제", status: 2 },
  { id: "6a10f1886ce341b1961e489cd54e4ed1", name: "참매-05", defaultLocation: "고양", status: 0 },
]);

function normalizeDroneStatus(status) {
  if (status === 0 || status === 1 || status === 2) return status;
  if (typeof status === "string") {
    const trimmed = status.trim();
    if (trimmed === "0" || trimmed === "미사용" || trimmed === "offline") return 0;
    if (trimmed === "1" || trimmed === "사용중" || trimmed === "online" || trimmed === "ACTIVE") return 1;
    if (trimmed === "2" || trimmed === "복귀중") return 2;
  }
  return null;
}

function getDroneStatusLabel(status) {
  const code = normalizeDroneStatus(status);
  return code === null ? "상태 미확인" : DRONE_STATUS_LABELS[code];
}

function getDroneStatusBadgeClass(status) {
  const code = normalizeDroneStatus(status);
  if (code === 1) {
    return "badge text-bg-success bg-opacity-25 text-success border border-success-subtle";
  }
  if (code === 2) {
    return "badge text-bg-warning bg-opacity-25 text-warning border border-warning-subtle";
  }
  return "badge text-bg-secondary bg-opacity-25 text-secondary border border-secondary-subtle";
}

function isValidLocationList(locations) {
  return Array.isArray(locations) &&
    locations.length > 0 &&
    locations.every((location) => typeof location === "string" && location.trim()) &&
    new Set(locations).size === locations.length;
}

function getOperationLocationOptions() {
  const serialized = localStorage.getItem(OPERATION_LOCATION_STORAGE_KEY);
  if (serialized === null) return [...DEFAULT_OPERATION_LOCATIONS];

  let locations;
  try {
    locations = JSON.parse(serialized);
  } catch {
    throw new Error("저장된 작전지 목록 형식이 올바르지 않습니다.");
  }
  if (!isValidLocationList(locations)) {
    throw new Error("저장된 작전지 목록이 비어 있거나 형식이 올바르지 않습니다.");
  }
  return locations;
}

function createDefaultDroneRegistry() {
  return DEFAULT_DB_DRONES.map((drone) => ({
    ...drone,
  }));
}

function isValidDroneId(id) {
  return typeof id === "string" && /^[0-9a-fA-F]{32}$/.test(id);
}

function isValidDroneRegistry(drones, locations = getOperationLocationOptions()) {
  if (!Array.isArray(drones)) return false;
  const ids = new Set();
  return drones.every((drone) => {
    if (
      !drone ||
      !isValidDroneId(drone.id) ||
      typeof drone.name !== "string" ||
      !drone.name.trim() ||
      !locations.includes(drone.defaultLocation) ||
      ![0, 1, 2].includes(drone.status) ||
      ids.has(drone.id)
    ) {
      return false;
    }
    ids.add(drone.id);
    return true;
  });
}

function migrateLegacyDroneRecord(drone) {
  if (!drone || typeof drone !== "object") return drone;
  const isLegacy =
    Object.prototype.hasOwnProperty.call(drone, "serialNumber") ||
    Object.prototype.hasOwnProperty.call(drone, "performance") ||
    typeof drone.status === "string";
  let status = normalizeDroneStatus(drone.status);
  if (isLegacy && drone.status === "online") {
    const defaultDrone = DEFAULT_DB_DRONES.find((item) => item.id === drone.id);
    if (defaultDrone && defaultDrone.status === 2) {
      status = 2;
    }
  }
  return {
    id: drone.id,
    name: drone.name,
    defaultLocation: drone.defaultLocation,
    status,
  };
}

function getDroneRegistry() {
  const serialized = localStorage.getItem(DRONE_REGISTRY_STORAGE_KEY);
  if (serialized === null) return createDefaultDroneRegistry();

  let drones;
  try {
    drones = JSON.parse(serialized);
  } catch {
    throw new Error("저장된 드론 목록 형식이 올바르지 않습니다.");
  }
  if (!Array.isArray(drones)) {
    throw new Error("저장된 드론 목록에 누락되었거나 중복된 정보가 있습니다.");
  }

  const needsMigration = drones.some((drone) =>
    drone &&
    typeof drone === "object" &&
    (
      Object.prototype.hasOwnProperty.call(drone, "serialNumber") ||
      Object.prototype.hasOwnProperty.call(drone, "performance") ||
      typeof drone.status === "string"
    )
  );
  const normalized = needsMigration ? drones.map(migrateLegacyDroneRecord) : drones;
  if (!isValidDroneRegistry(normalized)) {
    throw new Error("저장된 드론 목록에 누락되었거나 중복된 정보가 있습니다.");
  }
  if (needsMigration) {
    localStorage.setItem(DRONE_REGISTRY_STORAGE_KEY, JSON.stringify(normalized));
  }
  return normalized;
}

function saveDroneRegistry(drones) {
  if (!isValidDroneRegistry(drones)) {
    throw new TypeError("드론 ID, 이름, 상태, 작전지 정보를 확인해 주세요.");
  }
  localStorage.setItem(DRONE_REGISTRY_STORAGE_KEY, JSON.stringify(drones));
  const selectedId = localStorage.getItem(SELECTED_MAIN_DRONE_STORAGE_KEY);
  if (selectedId && !drones.some((drone) => drone.id === selectedId)) {
    if (drones.length) {
      localStorage.setItem(SELECTED_MAIN_DRONE_STORAGE_KEY, drones[0].id);
    } else {
      localStorage.removeItem(SELECTED_MAIN_DRONE_STORAGE_KEY);
    }
  }
}

function getSelectedMainDroneId(drones = getDroneRegistry()) {
  const ids = drones.map((drone) => typeof drone === "string" ? drone : drone.droneId || drone.id);
  const savedId = localStorage.getItem(SELECTED_MAIN_DRONE_STORAGE_KEY);
  if (ids.includes(savedId)) return savedId;

  const selectedId = ids[0] || null;
  if (selectedId) {
    localStorage.setItem(SELECTED_MAIN_DRONE_STORAGE_KEY, selectedId);
  } else {
    localStorage.removeItem(SELECTED_MAIN_DRONE_STORAGE_KEY);
  }
  return selectedId;
}

function saveSelectedMainDroneId(droneId, drones = getDroneRegistry()) {
  const ids = drones.map((drone) => typeof drone === "string" ? drone : drone.droneId || drone.id);
  if (typeof droneId !== "string" || !ids.includes(droneId)) {
    throw new TypeError("등록된 드론을 선택해 주세요.");
  }
  localStorage.setItem(SELECTED_MAIN_DRONE_STORAGE_KEY, droneId);
}

function createDemoDashboardData(drone, sample) {
  if (!drone || !sample || typeof sample !== "object") {
    throw new TypeError("드론과 대시보드 시연 데이터가 필요합니다.");
  }

  const areaName = getDroneLocation(drone.id, drone.defaultLocation);
  return {
    ...sample,
    drone_id: drone.id,
    drone_name: drone.name,
    status: normalizeDroneStatus(drone.status) ?? 0,
    area: sample.area
      ? { ...sample.area, area_name: areaName }
      : null,
  };
}

function saveOperationLocationOptions(locations) {
  if (!isValidLocationList(locations)) {
    throw new TypeError("작전지는 한 곳 이상이어야 하며 이름이 중복될 수 없습니다.");
  }

  const drones = getDroneRegistry();
  const overrides = readDroneLocationOverrides();
  if (
    drones.some((drone) => !locations.includes(drone.defaultLocation)) ||
    Object.values(overrides).some((location) => !locations.includes(location))
  ) {
    throw new Error("이 작전지를 사용하는 드론이 있습니다. 먼저 드론 위치를 변경해 주세요.");
  }

  localStorage.setItem(OPERATION_LOCATION_STORAGE_KEY, JSON.stringify(locations));
  saveDroneRegistry(drones);
  localStorage.setItem(DRONE_LOCATION_STORAGE_KEY, JSON.stringify(overrides));
}

function readDroneLocationOverrides() {
  const serialized = localStorage.getItem(DRONE_LOCATION_STORAGE_KEY);
  if (serialized === null) return {};

  let overrides;
  try {
    overrides = JSON.parse(serialized);
  } catch {
    throw new Error("저장된 드론 위치 정보 형식이 올바르지 않습니다.");
  }

  if (!overrides || typeof overrides !== "object" || Array.isArray(overrides)) {
    throw new Error("저장된 드론 위치 정보 형식이 올바르지 않습니다.");
  }
  if (Object.values(overrides).some((location) => !getOperationLocationOptions().includes(location))) {
    throw new Error("저장된 드론 위치 정보에 등록되지 않은 작전지가 있습니다.");
  }
  return overrides;
}

function getDroneLocation(droneId, defaultLocation) {
  const overrides = readDroneLocationOverrides();
  return Object.prototype.hasOwnProperty.call(overrides, droneId)
    ? overrides[droneId]
    : defaultLocation;
}

function saveDroneLocation(droneId, location) {
  if (typeof droneId !== "string" || !droneId.trim()) {
    throw new TypeError("드론 ID가 필요합니다.");
  }
  if (!getOperationLocationOptions().includes(location)) {
    throw new TypeError("등록된 작전지를 선택해 주세요.");
  }

  const overrides = readDroneLocationOverrides();
  overrides[droneId] = location;
  localStorage.setItem(DRONE_LOCATION_STORAGE_KEY, JSON.stringify(overrides));
}

function removeDroneLocationOverride(droneId) {
  const overrides = readDroneLocationOverrides();
  delete overrides[droneId];
  localStorage.setItem(DRONE_LOCATION_STORAGE_KEY, JSON.stringify(overrides));
}
