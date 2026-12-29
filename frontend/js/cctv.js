const MAX_DRONES = 12;
const DRONES_PER_PAGE = 4;
const locations = ["교육장 A", "교육장 B", "실내 점검장"];
const scenes = ["scene-field", "scene-yard", "scene-indoor"];
const cameras = Array.from({ length: MAX_DRONES }, (_, index) => {
  const droneNumber = index + 1;
  return {
    id: `CAM-${String(droneNumber).padStart(2, "0")}`,
    name: "전방 카메라",
    droneId: `DRONE-${String(droneNumber).padStart(2, "0")}`,
    location: locations[index % locations.length],
    status: index === 3 || index === 8 ? "offline" : "online",
    scene: scenes[index % scenes.length],
  };
});

const gridPanel = document.getElementById("camera-grid-panel");
const cameraGrid = document.getElementById("camera-grid");
const emptyState = document.getElementById("empty-state");
const cameraCount = document.getElementById("camera-count");
const summary = document.getElementById("cctv-summary");
const droneFilter = document.getElementById("drone-filter");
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
  if (camera.status === "online") return "통신 중";
  if (camera.status === "offline") return "오프라인";
  return "미할당";
}

function createPreview(camera) {
  const preview = document.createElement("div");
  const isOnline = camera.status === "online";
  preview.className = `camera-preview ${camera.scene}${isOnline ? "" : " is-offline"}`;
  preview.setAttribute("role", "img");
  preview.setAttribute("aria-label", `${camera.droneId || "미할당"} ${camera.name} 예시 화면`);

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
  const drone = document.createElement("p");
  drone.className = "camera-card-drone";
  drone.textContent = camera.droneId || "드론 미할당";
  const location = document.createElement("span");
  location.className = "camera-location";
  location.textContent = camera.location;
  titleGroup.append(title, drone, location);

  const status = document.createElement("span");
  status.className = camera.status === "online"
    ? "badge text-bg-success bg-opacity-25 text-success border border-success-subtle"
    : "badge text-bg-secondary bg-opacity-25 text-secondary border border-secondary-subtle";
  status.textContent = getStatusLabel(camera);
  header.append(titleGroup, status);

  const preview = createPreview(camera);
  if (enableSingleView) {
    const previewButton = document.createElement("button");
    previewButton.type = "button";
    previewButton.className = "camera-preview-button";
    previewButton.dataset.cameraId = camera.id;
    previewButton.setAttribute("aria-label", `${camera.droneId || "미할당"} ${camera.name} 단일 화면 보기`);
    previewButton.append(preview);
    card.append(header, previewButton);
  } else {
    card.append(header, preview);
  }
  return card;
}

function renderGrid() {
  const visibleCameras = getFilteredCameras();
  const pageCount = Math.max(1, Math.ceil(visibleCameras.length / DRONES_PER_PAGE));
  currentPage = Math.min(currentPage, pageCount);
  const startIndex = (currentPage - 1) * DRONES_PER_PAGE;
  const pageCameras = visibleCameras.slice(startIndex, startIndex + DRONES_PER_PAGE);

  cameraGrid.replaceChildren(...pageCameras.map((camera) => createCameraCard(camera)));
  emptyState.hidden = visibleCameras.length > 0;
  cameraCount.textContent = visibleCameras.length
    ? `${startIndex + 1}-${startIndex + pageCameras.length} / ${visibleCameras.length}대`
    : "0대 표시";
  pageIndicator.textContent = `${currentPage} / ${pageCount}`;
  pagePrevious.disabled = currentPage === 1;
  pageNext.disabled = currentPage === pageCount;

  if (fullscreenMode === "grid") renderFullscreenGrid();
}

function getFilteredCameras() {
  const selectedDrone = droneFilter.value;
  return cameras.filter((camera) => selectedDrone === "all" || camera.droneId === selectedDrone);
}

function renderFullscreenGrid() {
  const visibleCameras = getFilteredCameras();
  const pageCount = Math.max(1, Math.ceil(visibleCameras.length / DRONES_PER_PAGE));
  currentPage = Math.min(currentPage, pageCount);
  const startIndex = (currentPage - 1) * DRONES_PER_PAGE;
  const pageCameras = visibleCameras.slice(startIndex, startIndex + DRONES_PER_PAGE);

  fullscreenCameraGrid.replaceChildren(...pageCameras.map((camera) => createCameraCard(camera, false)));
  fullscreenPageIndicator.textContent = `${currentPage} / ${pageCount}`;
  fullscreenPagePrevious.disabled = currentPage === 1;
  fullscreenPageNext.disabled = currentPage === pageCount;
}

function stepPage(delta) {
  const pageCount = Math.max(1, Math.ceil(getFilteredCameras().length / DRONES_PER_PAGE));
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
    ["연결 드론", camera.droneId || "미할당"],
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
  card.append(details);
  singleCameraContent.replaceChildren(card);
}

function createComparePreview(camera, mode) {
  const isOnline = camera.status === "online";
  const label = mode === "raw" ? "RAW · 원본" : "CLEAN · 클린";
  const preview = document.createElement("div");
  preview.className = `camera-preview ${camera.scene} compare-preview compare-preview--${mode}${isOnline ? "" : " is-offline"}`;
  preview.setAttribute("role", "img");
  preview.setAttribute("aria-label", `${camera.droneId} ${label} 예시 화면`);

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
  title.textContent = `${camera.droneId} · ${mode === "raw" ? "원본 화면" : "클린 화면"}`;
  const status = document.createElement("span");
  status.className = camera.status === "online"
    ? "badge text-bg-success bg-opacity-25 text-success border border-success-subtle"
    : "badge text-bg-secondary bg-opacity-25 text-secondary border border-secondary-subtle";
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
    option.textContent = droneId;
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
  singleCameraSelect.value = cameraId;
  gridPanel.hidden = true;
  singlePanel.hidden = false;
  renderSingleCamera();
}

function showCameraGrid() {
  singlePanel.hidden = true;
  gridPanel.hidden = false;
}

function initializeSelectors() {
  for (const camera of cameras) {
    const option = document.createElement("option");
    option.value = camera.droneId;
    option.textContent = camera.droneId;
    droneFilter.append(option);
  }

  for (const camera of cameras) {
    const option = document.createElement("option");
    option.value = camera.id;
    option.textContent = `${camera.droneId || "미할당"} · ${camera.name} (${camera.id})`;
    singleCameraSelect.append(option);
  }
}

cameraGrid.addEventListener("click", (event) => {
  const button = event.target.closest("button[data-camera-id]");
  if (button) showSingleCamera(button.dataset.cameraId);
});

droneFilter.addEventListener("change", () => {
  currentPage = 1;
  renderGrid();
});
pagePrevious.addEventListener("click", () => stepPage(-1));
pageNext.addEventListener("click", () => stepPage(1));
fullscreenPagePrevious.addEventListener("click", () => stepPage(-1));
fullscreenPageNext.addEventListener("click", () => stepPage(1));
singleCameraSelect.addEventListener("change", renderSingleCamera);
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

const onlineCount = cameras.filter((camera) => camera.status === "online").length;
const offlineCount = cameras.filter((camera) => camera.status === "offline").length;
summary.textContent = `${cameras.length}대 등록 · 연결 ${onlineCount} · 오프라인 ${offlineCount}`;
initializeSelectors();
renderGrid();
