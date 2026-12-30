const clockEl = document.getElementById("dash-clock");
const locEl = document.getElementById("dash-loc");
const dronePillEl = document.getElementById("dash-drone-pill");
const captureTimeEl = document.getElementById("dash-capture-time");
const statusEl = document.getElementById("dash-status");
const originalImageEl = document.getElementById("dash-original-image");
const restoredImageEl = document.getElementById("dash-restored-image");
const feedBoxEl = document.getElementById("dash-feed-box");
const droneSelectEl = document.getElementById("dash-drone-select");

const SAMPLE_CHART_DATA = {
  totalDrones: 3,
  activeDrones: 2,
  idleDrones: 1,
  personCounts: [3, 6, 5, 9, 7, 10],
  vehicleCounts: [1, 2, 4, 3, 4, 5],
};
const DRONE_STATUS_LABELS = ["미사용", "사용중", "복귀중"];
const OBJECT_LABELS = Object.freeze({
  Artillery: "자주포",
  Missile: "미사일",
  Radar: "레이더",
  Rocket_Launcher: "방사포",
  Soldier: "사람",
  Tank: "전차",
  Vehicle: "일반 차량",
});

function updateClock() {
  const now = new Date();
  const timeStr = new Intl.DateTimeFormat("ko-KR", {
    timeZone: "Asia/Seoul",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
  }).format(now);
  clockEl.textContent = `${timeStr} KST`;
}

function renderCharts(data) {
  const maxVal = Math.max(10, ...data.personCounts, ...data.vehicleCounts);
  const xCoords = [52, 128, 204, 280, 356, 432];
  const toPoints = (arr) =>
    arr
      .slice(0, xCoords.length)
      .map((v, i) => `${xCoords[i]},${Math.round(160 - (Math.max(0, v) / maxVal) * 136)}`)
      .join(" ");

  document.getElementById("chart-person-line").setAttribute("points", toPoints(data.personCounts));
  document.getElementById("chart-vehicle-line").setAttribute("points", toPoints(data.vehicleCounts));

  const total = Math.max(0, Number(data.totalDrones) || 0);
  const active = Math.max(0, Number(data.activeDrones) || 0);
  const parsedIdle = Number(data.idleDrones);
  const idle = Number.isFinite(parsedIdle) ? Math.max(0, parsedIdle) : Math.max(0, total - active);
  const circumference = 2 * Math.PI * 50;
  const activeLen = total > 0 ? (Math.min(active, total) / total) * circumference : 0;

  const arcEl = document.getElementById("donut-active-arc");
  arcEl.setAttribute("stroke-dasharray", `${activeLen.toFixed(1)} ${circumference.toFixed(1)}`);
  document.getElementById("donut-total").textContent = `${total}대`;
  document.getElementById("donut-active-count").textContent = `${active}대`;
  document.getElementById("donut-idle-count").textContent = `${idle}대`;
}

function renderApiChart(data) {
  const maxVal = Math.max(10, ...data.personCounts, ...data.vehicleCounts);
  const xCoords = [52, 128, 204, 280, 356, 432];
  const toPoints = (arr) =>
    arr
      .slice(0, xCoords.length)
      .map((v, i) => `${xCoords[i]},${Math.round(160 - (Math.max(0, v) / maxVal) * 136)}`)
      .join(" ");

  document.getElementById("chart-person-line").setAttribute("points", toPoints(data.personCounts));
  document.getElementById("chart-vehicle-line").setAttribute("points", toPoints(data.vehicleCounts));
}

function renderGraphLabels(labels) {
  const labelElements = document.querySelectorAll(
    'section[aria-label="시간별 탐지 상세 그래프"] svg g text'
  );
  labelElements.forEach((element, index) => {
    element.textContent = labels[index] || "";
  });
}

function formatCaptureTime(value) {
  const timestamp = new Date(value);
  if (Number.isNaN(timestamp.getTime())) {
    return "—";
  }

  return new Intl.DateTimeFormat("ko-KR", {
    timeZone: "Asia/Seoul",
    dateStyle: "short",
    timeStyle: "short",
  }).format(timestamp);
}

function setFeedImage(imageEl, url, label) {
  if (typeof url !== "string" || !url.trim()) {
    return;
  }

  const imageUrl = new URL(url, window.location.href);
  if (imageUrl.origin !== window.location.origin) {
    statusEl.textContent = `${label} 이미지는 같은 사이트의 주소만 표시할 수 있습니다.`;
    console.error(`${label} image URL must be same-origin:`, url);
    return;
  }

  imageEl.addEventListener("load", () => {
    imageEl.hidden = false;
  }, { once: true });
  imageEl.addEventListener("error", () => {
    statusEl.textContent = `${label} 이미지를 불러오지 못했습니다.`;
    console.error(`${label} image failed to load:`, imageUrl.href);
  }, { once: true });
  imageEl.src = imageUrl.href;
}

function updateFeedLayout() {
  if (!feedBoxEl) return;

  const availableWidth = feedBoxEl.getBoundingClientRect().width;
  const narrow = availableWidth < 720;
  feedBoxEl.classList.toggle("is-narrow", narrow);
  feedBoxEl.classList.toggle("is-split", !narrow);

  if (narrow) {
    feedBoxEl.style.minHeight = "480px";
  } else {
    feedBoxEl.style.minHeight = "";
  }
}

let dashboardLoadId = 0;
let demoDrones = [];

function populateDroneSelector(drones, selectedId) {
  droneSelectEl.replaceChildren(...drones.map((drone) => {
    const option = document.createElement("option");
    option.value = drone.id;
    option.textContent = drone.name || drone.id;
    return option;
  }));
  droneSelectEl.disabled = drones.length === 0;
  droneSelectEl.value = selectedId || "";
}

async function fetchOptionalApi(path) {
  try {
    return await requestApi(path, "GET");
  } catch (error) {
    console.warn(`대시보드 API 요청 실패: ${path}`, error);
    return null;
  }
}

function getDemoUsage(drones) {
  const active = drones.filter((drone) => drone.status === "online").length;
  return { totalDrones: drones.length, activeDrones: active, idleDrones: drones.length - active };
}

async function loadDashboardData(droneId = getSelectedMainDroneId(demoDrones)) {
  const loadId = ++dashboardLoadId;
  statusEl.textContent = "대시보드 데이터를 불러오는 중입니다.";
  const drone = demoDrones.find((item) => item.id === droneId);
  if (!drone) {
    statusEl.textContent = "표시할 드론이 없습니다. 관리자 화면에서 드론을 등록해 주세요.";
    dronePillEl.textContent = "등록된 드론 없음";
    locEl.textContent = "—";
    captureTimeEl.textContent = "—";
    originalImageEl.hidden = true;
    restoredImageEl.hidden = true;
    renderCharts({ ...SAMPLE_CHART_DATA, ...getDemoUsage(demoDrones) });
    return;
  }

  saveSelectedMainDroneId(droneId, demoDrones);
  droneSelectEl.value = droneId;

  const [mainData, graph, usage] = await Promise.all([
    fetchOptionalApi(`/api/dashboard/main/${encodeURIComponent(droneId)}`),
    fetchOptionalApi(`/api/dashboard/graph/${encodeURIComponent(droneId)}`),
    fetchOptionalApi("/api/dashboard/usage"),
  ]);
  if (loadId !== dashboardLoadId) return;

  let data = mainData;
  let isDemoData = false;
  if (!data) {
    try {
      const response = await fetch("./dashboard-main.mock.json", {
        headers: { Accept: "application/json" },
      });
      if (!response.ok) throw new Error(`JSON 요청 실패: HTTP ${response.status}`);
      data = createDemoDashboardData(drone, await response.json());
      isDemoData = true;
    } catch (error) {
      statusEl.textContent = "대시보드 시연 데이터를 불러오지 못했습니다.";
      console.error("Failed to load dashboard demo data:", error);
      return;
    }
  }
  if (loadId !== dashboardLoadId) return;

  try {
    const area = data.area || data.areas || null;
    if (
      !data ||
      typeof data !== "object" ||
      Array.isArray(data) ||
      typeof data.drone_id !== "string"
    ) {
      throw new Error("대시보드 응답의 필수 필드가 올바르지 않습니다.");
    }

    const statusCode = Number(data.status);
    const droneStatus = Number.isInteger(statusCode)
      ? DRONE_STATUS_LABELS[statusCode]
      : undefined;
    const areaName = typeof area?.area_name === "string" && area.area_name.trim()
      ? area.area_name
      : "작전지 없음";
    locEl.textContent = isDemoData
      ? getDroneLocation(data.drone_id, areaName)
      : areaName;
    dronePillEl.textContent = `● ${data.drone_name || drone.name} · ${droneStatus || "상태 미확인"}`;
    captureTimeEl.textContent = formatCaptureTime(data.capture_time);

    const frames = Array.isArray(area?.items) ? area.items : [];
    originalImageEl.hidden = true;
    restoredImageEl.hidden = true;
    if (frames[0] && typeof frames[0] === "object") {
      setFeedImage(originalImageEl, frames[0].original_url, "원본");
      setFeedImage(restoredImageEl, frames[0].restored_url, "클린");
    }

    const findSeriesCounts = (targetCode, fallbackLabel) =>
      graph?.series?.find((series) =>
        series.label === targetCode ||
        OBJECT_LABELS[series.label] === fallbackLabel ||
        series.label === fallbackLabel
      )?.counts;
    const personCounts = findSeriesCounts("Soldier", "사람");
    const vehicleCounts = findSeriesCounts("Vehicle", "일반 차량");
    const graphData = {
      personCounts: personCounts || SAMPLE_CHART_DATA.personCounts,
      vehicleCounts: vehicleCounts || SAMPLE_CHART_DATA.vehicleCounts,
    };
    document.getElementById("graph-source-label").textContent = graph
      ? "백엔드 탐지 데이터 · 단위: 건"
      : "시연 탐지 예시 · 단위: 건";
    if (graph?.times && Array.isArray(graph.series)) {
      renderGraphLabels(graph.times.map((value) => {
        const timestamp = new Date(value);
        return Number.isNaN(timestamp.getTime())
          ? ""
          : new Intl.DateTimeFormat("ko-KR", { hour: "2-digit", hour12: false }).format(timestamp);
      }));
    } else {
      renderGraphLabels(["09:00", "10:00", "11:00", "12:00", "13:00", "14:00"]);
    }
    renderCharts({
      ...graphData,
      ...(usage
        ? {
            totalDrones: Number.isFinite(Number(usage.total))
              ? Number(usage.total)
              : (usage.active || 0) + (usage.idle || 0),
            activeDrones: usage.active || 0,
            idleDrones: usage.idle || 0,
          }
        : getDemoUsage(demoDrones)),
    });
    document.getElementById("usage-source-label").textContent = usage
      ? "백엔드 드론 사용 현황"
      : "시연 드론 목록 기준";

    statusEl.textContent = isDemoData
      ? "시연 데이터 · 드론 선택과 위치는 브라우저에 저장됩니다."
      : graph && usage
        ? "백엔드 API 데이터를 표시했습니다."
        : "백엔드 API 일부를 사용할 수 없어 샘플 그래프를 표시합니다.";
  } catch (error) {
    statusEl.textContent = "대시보드 데이터를 표시하지 못했습니다.";
    console.error("Failed to render dashboard data:", error);
  }
}

async function initializeDashboard() {
  demoDrones = getDroneRegistry();

  if (sessionStorage.getItem("access_token")) {
    const cctvData = await fetchOptionalApi("/api/cctv");
    if (Array.isArray(cctvData?.drones) && cctvData.drones.length > 0) {
      demoDrones = cctvData.drones.map((drone) => ({
        id: drone.drone_id,
        name: drone.drone_name || drone.drone_id,
        defaultLocation: drone.area?.area_name || "작전지 없음",
        status: [1, 2].includes(Number(drone.status)) ? "online" : "offline",
      }));
    }
  }

  const selectedDroneId = getSelectedMainDroneId(demoDrones);
  populateDroneSelector(demoDrones, selectedDroneId);
  await loadDashboardData(selectedDroneId);
}

droneSelectEl.addEventListener("change", () => {
  try {
    saveSelectedMainDroneId(droneSelectEl.value, demoDrones);
    loadDashboardData(droneSelectEl.value);
  } catch (error) {
    statusEl.textContent = error.message;
  }
});

updateClock();
setInterval(updateClock, 1000);
initializeDashboard();

updateFeedLayout();
if (typeof ResizeObserver === "function") {
  const feedResizeObserver = new ResizeObserver(updateFeedLayout);
  feedResizeObserver.observe(feedBoxEl);
} else {
  window.addEventListener("resize", updateFeedLayout);
}