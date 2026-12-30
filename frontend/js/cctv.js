const DRONES_PER_PAGE = 4;
const CAMERA_ASSIGNMENTS_STORAGE_KEY = "acorn-cctv-camera-drone-assignments";
const scenes = ["scene-field", "scene-yard", "scene-indoor"];
let availableDrones = [];
let cameras = [];
let droneDataError = null;
try {
  availableDrones = getDroneRegistry();
  cameras = createCameraSlots(availableDrones);
} catch (error) {
  droneDataError = error;
}

const gridPanel = document.getElementById("camera-grid-panel");
const cameraGrid = document.getElementById("camera-grid");
const emptyState = document.getElementById("empty-state");
const summary = document.getElementById("cctv-summary");
const singlePanel = document.getElementById("single-camera-panel");
const singleCameraSelect = document.getElementById("single-camera-select");
const singleCameraContent = document.getElementById("single-camera-content");
const fullscreenOverlay = document.getElementById("fullscreen-cctv");
const fullscreenTitle = document.getElementById("fullscreen-title");
const fullscreenStatus = document.getElementById("fullscreen-status");
const fullscreenCameraGrid = document.getElementById("fullscreen-camera-grid");
const fullscreenCompareGrid = document.getElementById("fullscreen-compare-grid");
const compareDroneControl = document.getElementById("compare-drone-control");
const compareDroneSelect = document.getElementById("compare-drone-select");
const compareDroneLocation = document.getElementById("compare-drone-location");
const pagePrevious = document.getElementById("page-previous");
const pageNext = document.getElementById("page-next");
const pageIndicator = document.getElementById("page-indicator");
const fullscreenGridPager = document.getElementById("fullscreen-grid-pager");
const fullscreenPagePrevious = document.getElementById("fullscreen-page-previous");
const fullscreenPageNext = document.getElementById("fullscreen-page-next");
const fullscreenPageIndicator = document.getElementById("fullscreen-page-indicator");

let fullscreenMode = null;
let nativeFullscreenActive = false;
let currentPage = 1;

function getStatusLabel(camera) {
  if (camera.statusCode === 0) return "미사용";
  if (camera.statusCode === 1) return "사용중";
  if (camera.statusCode === 2) return "복귀중";
  if (camera.status === "online") return "사용중";
  if (camera.status === "offline") return "미사용";
  return "미할당";
}

function getStatusBadgeClass(camera) {
  if (camera.statusCode === 2) {
    return "badge text-bg-warning bg-opacity-25 text-warning border border-warning-subtle";
  }
  if (camera.statusCode === 1 || (camera.statusCode === undefined && camera.status === "online")) {
    return "badge text-bg-success bg-opacity-25 text-success border border-success-subtle";
  }
  return "badge text-bg-secondary bg-opacity-25 text-secondary border border-secondary-subtle";
}

function getDroneLabel(droneId) {
  if (!droneId) return "드론 미할당";
  return availableDrones.find((item) => item.id === droneId)?.name || droneId;
}

function getSavedCameraAssignments() {
  const serialized = localStorage.getItem(CAMERA_ASSIGNMENTS_STORAGE_KEY);
  if (serialized === null) return {};

  let assignments;
  try {
    assignments = JSON.parse(serialized);
  } catch {
    throw new Error("저장된 카메라 드론 연결 정보 형식이 올바르지 않습니다.");
  }
  if (!assignments || typeof assignments !== "object" || Array.isArray(assignments)) {
    throw new Error("저장된 카메라 드론 연결 정보 형식이 올바르지 않습니다.");
  }
  if (!Object.values(assignments).every((droneId) => typeof droneId === "string")) {
    throw new Error("저장된 카메라 드론 연결 정보에 올바르지 않은 값이 있습니다.");
  }
  return assignments;
}

function createCameraSlots(drones) {
  const assignments = getSavedCameraAssignments();
  return drones.map((drone, index) => {
    const savedDroneId = assignments[`CAM-${String(index + 1).padStart(2, "0")}`];
    const assignedDrone = drones.find((item) => item.id === savedDroneId) || drone;
    return {
      id: `CAM-${String(index + 1).padStart(2, "0")}`,
      name: "전방 카메라",
      droneId: assignedDrone.id,
      location: assignedDrone.defaultLocation === "작전지 없음"
        ? "작전지 없음"
        : getDroneLocation(assignedDrone.id, assignedDrone.defaultLocation),
      status: assignedDrone.status,
      statusCode: assignedDrone.statusCode,
      scene: scenes[index % scenes.length],
    };
  });
}

function saveCameraAssignments() {
  const assignments = {};
  for (const camera of cameras) {
    if (camera.droneId) assignments[camera.id] = camera.droneId;
  }
  localStorage.setItem(CAMERA_ASSIGNMENTS_STORAGE_KEY, JSON.stringify(assignments));
}

function assignCameraDrone(cameraId, droneId) {
  const camera = cameras.find((item) => item.id === cameraId);
  const drone = availableDrones.find((item) => item.id === droneId);
  if (!camera || !drone) {
    throw new TypeError("카메라와 등록된 드론을 확인해 주세요.");
  }

  camera.droneId = drone.id;
  camera.location = drone.defaultLocation === "작전지 없음"
    ? "작전지 없음"
    : getDroneLocation(drone.id, drone.defaultLocation);
  camera.status = drone.status;
  camera.statusCode = drone.statusCode;
  saveCameraAssignments();
  saveSelectedMainDroneId(drone.id, availableDrones);
  currentPage = Math.min(currentPage, Math.max(1, Math.ceil(cameras.length / DRONES_PER_PAGE)));
  renderGrid();
  if (!singlePanel.hidden) renderSingleCamera();
}

function createDroneAssignmentSelect(camera) {
  const label = document.createElement("label");
  label.className = "camera-drone-assignment";
  const labelText = document.createElement("span");
  labelText.textContent = "연결 드론";

  const select = document.createElement("select");
  select.className = "form-select form-select-sm cctv-camera-drone-select";
  select.setAttribute("aria-label", `${camera.id} 연결 드론 선택`);
  for (const drone of availableDrones) {
    const option = document.createElement("option");
    option.value = drone.id;
    option.textContent = drone.name || drone.id;
    select.append(option);
  }
  select.value = camera.droneId || "";
  select.addEventListener("change", () => {
    try {
      assignCameraDrone(camera.id, select.value);
    } catch (error) {
      summary.textContent = error.message;
      console.error("카메라 드론 연결을 변경하지 못했습니다.", error);
    }
  });
  label.append(labelText, select);
  return label;
}

function createPreview(camera) {
  const preview = document.createElement("div");
  const isOnline = camera.status === "online";
  preview.className = `camera-preview ${camera.scene}${isOnline ? "" : " is-offline"}`;
  preview.setAttribute("role", "img");
  preview.setAttribute("aria-label", `${getDroneLabel(camera.droneId)} ${camera.name} 예시 화면`);

  const top = document.createElement("div");
  top.className = "camera-preview-top";

  const status = document.createElement("span");
  status.className = "d-flex align-items-center gap-2";
  const dot = document.createElement("span");
  dot.className = `camera-live-dot${isOnline ? "" : " is-offline"}`;
  status.append(dot, document.createTextNode(isOnline ? "샘플 화면" : getStatusLabel(camera)));

  const cameraId = document.createElement("span");
  cameraId.textContent = camera.id;
  top.append(status, cameraId);
  preview.append(top);

  const bottom = document.createElement("span");
  bottom.className = "camera-preview-bottom";
  bottom.textContent = isOnline ? "실시간 스트림 미연동" : "영상 없음";
  preview.append(bottom);
  return preview;
}

function createCameraCard(camera, enableSingleView = true) {
  const card = document.createElement("article");
  card.className = "camera-card";

  const header = document.createElement("div");
  header.className = "camera-card-header";

  const titleGroup = document.createElement("div");
  titleGroup.className = "camera-card-title";
  const title = document.createElement("h2");
  title.className = "h6 fw-semibold mb-0";
  title.textContent = camera.name;
  const location = document.createElement("span");
  location.className = "camera-location";
  location.textContent = camera.location;
  titleGroup.append(title);
  if (enableSingleView) {
    titleGroup.append(createDroneAssignmentSelect(camera));
  } else {
    const drone = document.createElement("p");
    drone.className = "camera-card-drone";
    drone.textContent = getDroneLabel(camera.droneId);
    titleGroup.append(drone);
  }
  titleGroup.append(location);

  const status = document.createElement("span");
  status.className = getStatusBadgeClass(camera);
  status.textContent = getStatusLabel(camera);
  header.append(titleGroup, status);

  const preview = createPreview(camera);
  if (enableSingleView) {
    const previewButton = document.createElement("button");
    previewButton.type = "button";
    previewButton.className = "camera-preview-button";
    previewButton.dataset.cameraId = camera.id;
    previewButton.setAttribute("aria-label", `${getDroneLabel(camera.droneId)} ${camera.name} 단일 화면 보기`);
    previewButton.append(preview);
    card.append(header, previewButton);
  } else {
    card.append(header, preview);
  }
  return card;
}

function updateCameraGridLayout(container, cameraCount) {
  const availableWidth = container?.getBoundingClientRect().width || window.innerWidth;
  let columns = 2;

  if (cameraCount <= 1 || availableWidth < 620) {
    columns = 1;
  } else if (cameraCount === 2) {
    columns = 2;
  } else if (availableWidth >= 1180) {
    columns = 2;
  }

  container?.style.setProperty("--camera-columns", String(columns));
  container?.parentElement?.style.setProperty("--camera-columns", String(columns));
}

function updateFullscreenGridLayout(cameraCount) {
  const availableWidth = fullscreenOverlay.getBoundingClientRect().width || window.innerWidth;
  let columns = cameraCount <= 1 ? 1 : 2;
  let rows = cameraCount <= 1 ? 1 : cameraCount <= 2 ? 1 : 2;

  if (availableWidth < 700) {
    columns = 1;
    rows = cameraCount;
  }

  fullscreenCameraGrid.style.setProperty("--fullscreen-columns", String(columns));
  fullscreenCameraGrid.style.setProperty("--fullscreen-rows", String(rows));
}

function renderGrid() {
  const pageCount = Math.max(1, Math.ceil(cameras.length / DRONES_PER_PAGE));
  currentPage = Math.min(currentPage, pageCount);
  const startIndex = (currentPage - 1) * DRONES_PER_PAGE;
  const pageCameras = cameras.slice(startIndex, startIndex + DRONES_PER_PAGE);

  updateCameraGridLayout(cameraGrid, pageCameras.length);
  cameraGrid.replaceChildren(...pageCameras.map((camera) => createCameraCard(camera)));
  emptyState.hidden = cameras.length > 0;
  pageIndicator.textContent = `${currentPage} / ${pageCount}`;
  pagePrevious.disabled = currentPage === 1;
  pageNext.disabled = currentPage === pageCount;

  if (fullscreenMode === "grid") renderFullscreenGrid();
}

function renderFullscreenGrid() {
  const pageCount = Math.max(1, Math.ceil(cameras.length / DRONES_PER_PAGE));
  currentPage = Math.min(currentPage, pageCount);
  const startIndex = (currentPage - 1) * DRONES_PER_PAGE;
  const pageCameras = cameras.slice(startIndex, startIndex + DRONES_PER_PAGE);

  updateFullscreenGridLayout(pageCameras.length);
  fullscreenCameraGrid.replaceChildren(...pageCameras.map((camera) => createCameraCard(camera, false)));
  fullscreenPageIndicator.textContent = `${currentPage} / ${pageCount}`;
  fullscreenPagePrevious.disabled = currentPage === 1;
  fullscreenPageNext.disabled = currentPage === pageCount;
}

function stepPage(delta) {
  const pageCount = Math.max(1, Math.ceil(cameras.length / DRONES_PER_PAGE));
  currentPage = Math.min(pageCount, Math.max(1, currentPage + delta));
  renderGrid();
}

function renderSingleCamera() {
  const camera = cameras.find((item) => item.id === singleCameraSelect.value);
  if (!camera) {
    singleCameraContent.replaceChildren();
    return;
  }

  const card = document.createElement("article");
  card.className = "single-camera-card";
  card.append(createPreview(camera));

  const details = document.createElement("div");
  details.className = "single-camera-details";
  for (const [label, value] of [
    ["카메라", `${camera.id} · ${camera.name}`],
    ["상태", getStatusLabel(camera)],
    ["위치", camera.location],
  ]) {
    const item = document.createElement("div");
    item.className = "small";
    const title = document.createElement("span");
    title.className = "text-secondary me-2";
    title.textContent = label;
    const content = document.createElement("strong");
    content.textContent = value;
    item.append(title, content);
    details.append(item);
  }
  details.append(createDroneAssignmentSelect(camera));
  card.append(details);
  singleCameraContent.replaceChildren(card);
}

function createComparePreview(camera, mode) {
  const isOnline = camera.status === "online";
  const label = mode === "raw" ? "RAW · 원본" : "CLEAN · 클린";
  const preview = document.createElement("div");
  preview.className = `camera-preview ${camera.scene} compare-preview compare-preview--${mode}${isOnline ? "" : " is-offline"}`;
  preview.setAttribute("role", "img");
  preview.setAttribute("aria-label", `${getDroneLabel(camera.droneId)} ${label} 예시 화면`);

  const top = document.createElement("div");
  top.className = "camera-preview-top";
  const modeLabel = document.createElement("strong");
  modeLabel.textContent = label;
  const cameraId = document.createElement("span");
  cameraId.textContent = camera.id;
  top.append(modeLabel, cameraId);

  const bottom = document.createElement("span");
  bottom.className = "camera-preview-bottom";
  bottom.textContent = isOnline ? "샘플 화면 · 스트림 미연동" : "영상 없음";
  preview.append(top, bottom);
  return preview;
}

function createCompareCard(camera, mode) {
  const card = document.createElement("article");
  card.className = `camera-card compare-camera-card compare-camera-card--${mode}`;

  const header = document.createElement("div");
  header.className = "camera-card-header";
  const title = document.createElement("h3");
  title.className = "h6 fw-semibold mb-0";
  title.textContent = `${getDroneLabel(camera.droneId)} · ${mode === "raw" ? "원본 화면" : "클린 화면"}`;
  const status = document.createElement("span");
  status.className = getStatusBadgeClass(camera);
  status.textContent = getStatusLabel(camera);
  header.append(title, status);

  card.append(header, createComparePreview(camera, mode));
  return card;
}

function populateCompareDroneSelect() {
  const droneIds = [...new Set(cameras.map((camera) => camera.droneId).filter(Boolean))];
  const previousValue = compareDroneSelect.value;
  compareDroneSelect.replaceChildren();

  for (const droneId of droneIds) {
    const option = document.createElement("option");
    option.value = droneId;
    option.textContent = getDroneLabel(droneId);
    compareDroneSelect.append(option);
  }

  if (droneIds.includes(previousValue)) {
    compareDroneSelect.value = previousValue;
  }
}

function renderCompareFullscreen() {
  const camera = cameras.find((item) => item.droneId === compareDroneSelect.value);
  if (!camera) {
    fullscreenCompareGrid.replaceChildren();
    compareDroneLocation.textContent = "";
    return;
  }

  compareDroneLocation.textContent = `${camera.location} · ${getStatusLabel(camera)}`;
  fullscreenCompareGrid.replaceChildren(
    createCompareCard(camera, "raw"),
    createCompareCard(camera, "clean")
  );
}

function showFullscreenMode(mode) {
  fullscreenMode = mode;
  fullscreenOverlay.hidden = false;
  fullscreenStatus.textContent = "";
  document.body.classList.add("cctv-fullscreen-open");

  const isCompare = mode === "compare";
  fullscreenTitle.textContent = isCompare ? "원본·클린 화면 비교" : "4분할 전체화면";
  fullscreenCameraGrid.hidden = isCompare;
  fullscreenCompareGrid.hidden = !isCompare;
  compareDroneControl.hidden = !isCompare;
  fullscreenGridPager.hidden = isCompare;

  if (isCompare) {
    populateCompareDroneSelect();
    renderCompareFullscreen();
  } else {
    renderFullscreenGrid();
  }
  fullscreenOverlay.focus();
}

async function openFullscreen(mode) {
  showFullscreenMode(mode);
  if (typeof fullscreenOverlay.requestFullscreen !== "function") {
    fullscreenStatus.textContent = "브라우저 전체화면은 지원되지 않아 화면 내 확대 모드로 표시합니다.";
    return;
  }

  try {
    if (document.fullscreenElement !== fullscreenOverlay) {
      await fullscreenOverlay.requestFullscreen();
    }
  } catch (error) {
    fullscreenStatus.textContent = "브라우저 전체화면을 사용할 수 없어 화면 내 확대 모드로 표시합니다.";
    console.error("CCTV 전체화면 전환에 실패했습니다.", error);
  }
}

function hideFullscreen() {
  fullscreenMode = null;
  nativeFullscreenActive = false;
  fullscreenOverlay.hidden = true;
  document.body.classList.remove("cctv-fullscreen-open");
}

async function closeFullscreen() {
  const shouldExitNativeFullscreen = document.fullscreenElement === fullscreenOverlay;
  hideFullscreen();
  if (!shouldExitNativeFullscreen) return;

  try {
    await document.exitFullscreen();
  } catch (error) {
    summary.textContent = "브라우저 전체화면을 종료하지 못했습니다. Esc 키를 눌러 닫아 주세요.";
    console.error("CCTV 전체화면 종료에 실패했습니다.", error);
  }
}

function showSingleCamera(cameraId) {
  const selectedCamera = cameras.find((camera) => camera.id === cameraId);
  if (selectedCamera?.droneId) {
    saveSelectedMainDroneId(selectedCamera.droneId, cameras);
  }
  singleCameraSelect.value = cameraId;
  gridPanel.hidden = true;
  singlePanel.hidden = false;
  renderSingleCamera();
}

function showCameraGrid() {
  singlePanel.hidden = true;
  gridPanel.hidden = false;
  renderGrid();
}

function initializeSelectors() {
  singleCameraSelect.replaceChildren();
  for (const camera of cameras) {
    const option = document.createElement("option");
    option.value = camera.id;
    option.textContent = `${getDroneLabel(camera.droneId)} · ${camera.name} (${camera.id})`;
    singleCameraSelect.append(option);
  }
}

cameraGrid.addEventListener("click", (event) => {
  const button = event.target.closest("button[data-camera-id]");
  if (button) showSingleCamera(button.dataset.cameraId);
});

pagePrevious.addEventListener("click", () => stepPage(-1));
pageNext.addEventListener("click", () => stepPage(1));
fullscreenPagePrevious.addEventListener("click", () => stepPage(-1));
fullscreenPageNext.addEventListener("click", () => stepPage(1));
singleCameraSelect.addEventListener("change", () => {
  const selectedCamera = cameras.find((camera) => camera.id === singleCameraSelect.value);
  if (selectedCamera?.droneId) {
    saveSelectedMainDroneId(selectedCamera.droneId, cameras);
  }
  renderSingleCamera();
});
document.getElementById("back-to-grid").addEventListener("click", showCameraGrid);
document.getElementById("open-grid-fullscreen").addEventListener("click", () => openFullscreen("grid"));
document.getElementById("open-compare-fullscreen").addEventListener("click", () => openFullscreen("compare"));
document.getElementById("close-fullscreen").addEventListener("click", closeFullscreen);
compareDroneSelect.addEventListener("change", renderCompareFullscreen);
document.addEventListener("fullscreenchange", () => {
  if (document.fullscreenElement === fullscreenOverlay) {
    nativeFullscreenActive = true;
  } else if (nativeFullscreenActive) {
    hideFullscreen();
  }
});
fullscreenOverlay.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && fullscreenMode) {
    closeFullscreen();
  }
});

const onlineCount = availableDrones.filter((drone) => drone.status === "online").length;
const offlineCount = availableDrones.filter((drone) => drone.status === "offline").length;
summary.textContent = droneDataError
  ? `드론 목록을 불러오지 못했습니다: ${droneDataError.message}`
  : `${availableDrones.length}대 등록 · 연결 ${onlineCount} · 오프라인 ${offlineCount}`;
if (droneDataError) console.error("CCTV 드론 목록을 불러오지 못했습니다.", droneDataError);
initializeSelectors();
renderGrid();

async function loadCctvApiData() {
  try {
    const response = await requestApi("/api/cctv", "GET");
    if (!response || !Array.isArray(response.drones)) return;

    availableDrones = response.drones.map((drone) => {
      const numericStatus = Number(drone.status);
      const statusCode = [0, 1, 2].includes(numericStatus) ? numericStatus : undefined;
      return {
        id: drone.drone_id,
        name: drone.drone_name || drone.drone_id,
        defaultLocation: drone.area?.area_name || "작전지 없음",
        status: [1, 2].includes(numericStatus) || drone.status === "ACTIVE" ? "online" : "offline",
        statusCode,
      };
    });
    if (availableDrones.some((drone) => typeof drone.id !== "string" || !drone.id)) {
      throw new Error("CCTV 응답에 올바르지 않은 드론 ID가 포함되어 있습니다.");
    }
    cameras = createCameraSlots(availableDrones);
    droneDataError = null;
    currentPage = 1;
    getSelectedMainDroneId(availableDrones);
    initializeSelectors();
    renderGrid();

    const activeCount = availableDrones.filter((drone) => drone.statusCode === 1).length;
    const returningCount = availableDrones.filter((drone) => drone.statusCode === 2).length;
    const idleCount = availableDrones.filter((drone) => drone.statusCode === 0).length;
    summary.textContent = `${availableDrones.length}대 등록 · 사용중 ${activeCount} · 복귀중 ${returningCount} · 미사용 ${idleCount}`;
  } catch (error) {
    console.warn("CCTV API를 사용할 수 없어 등록된 드론 목록을 표시합니다.", error);
  }
}

loadCctvApiData();

function syncAdaptiveGridLayout() {
  const startIndex = (currentPage - 1) * DRONES_PER_PAGE;
  const pageCameras = cameras.slice(startIndex, startIndex + DRONES_PER_PAGE);
  updateCameraGridLayout(cameraGrid, pageCameras.length);
  if (fullscreenMode === "grid") {
    updateFullscreenGridLayout(pageCameras.length);
  }
}

if (typeof ResizeObserver === "function") {
  const cctvResizeObserver = new ResizeObserver(syncAdaptiveGridLayout);
  cctvResizeObserver.observe(gridPanel);
  cctvResizeObserver.observe(fullscreenOverlay);
} else {
  window.addEventListener("resize", syncAdaptiveGridLayout);
}
