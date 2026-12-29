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

  const token = sessionStorage.getItem("access_token");
  if (token && !requestHeaders.has("Authorization")) {
    requestHeaders.set("Authorization", `Bearer ${token}`);}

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

const DRONE_LOCATION_STORAGE_KEY = "acorn-drone-location-overrides";
const OPERATION_LOCATION_STORAGE_KEY = "acorn-drone-operation-sites";
const DRONE_REGISTRY_STORAGE_KEY = "acorn-drone-admin-drones";
const SELECTED_MAIN_DRONE_STORAGE_KEY = "acorn-drone-selected-main-id";
const DEFAULT_OPERATION_LOCATIONS = Object.freeze(["교육장 A", "교육장 B", "실내 점검장"]);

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
  return Array.from({ length: 12 }, (_, index) => {
    const number = index + 1;
    return {
      id: `DRONE-${String(number).padStart(2, "0")}`,
      name: `드론 ${String(number).padStart(2, "0")}`,
      serialNumber: `SAMPLE-SN-${String(number).padStart(3, "0")}`,
      performance: "기본형",
      defaultLocation: DEFAULT_OPERATION_LOCATIONS[(number - 1) % DEFAULT_OPERATION_LOCATIONS.length],
      status: number === 4 || number === 9 ? "offline" : "online",
    };
  });
}

function isValidDroneRegistry(drones, locations = getOperationLocationOptions()) {
  if (!Array.isArray(drones)) return false;
  const ids = new Set();
  const serialNumbers = new Set();
  return drones.every((drone) => {
    if (
      !drone ||
      typeof drone.id !== "string" ||
      !/^DRONE-\d{2,}$/.test(drone.id) ||
      typeof drone.name !== "string" ||
      !drone.name.trim() ||
      typeof drone.serialNumber !== "string" ||
      !drone.serialNumber.trim() ||
      typeof drone.performance !== "string" ||
      !drone.performance.trim() ||
      !locations.includes(drone.defaultLocation) ||
      !["online", "offline"].includes(drone.status) ||
      ids.has(drone.id) ||
      serialNumbers.has(drone.serialNumber)
    ) {
      return false;
    }
    ids.add(drone.id);
    serialNumbers.add(drone.serialNumber);
    return true;
  });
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
  if (!isValidDroneRegistry(drones)) {
    throw new Error("저장된 드론 목록에 누락되었거나 중복된 정보가 있습니다.");
  }
  return drones;
}

function saveDroneRegistry(drones) {
  if (!isValidDroneRegistry(drones)) {
    throw new TypeError("드론 ID, 일련번호, 성능, 작전지 정보를 확인해 주세요.");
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
    status: drone.status === "offline" ? 0 : 1,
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
