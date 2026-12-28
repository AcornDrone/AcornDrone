const clockEl = document.getElementById("dash-clock");
const locEl = document.getElementById("dash-loc");
const dronePillEl = document.getElementById("dash-drone-pill");
const captureTimeEl = document.getElementById("dash-capture-time");
const statusEl = document.getElementById("dash-status");
const originalImageEl = document.getElementById("dash-original-image");
const restoredImageEl = document.getElementById("dash-restored-image");

const SAMPLE_CHART_DATA = {
  totalDrones: 3,
  activeDrones: 2,
  idleDrones: 1,
  personCounts: [3, 6, 5, 9, 7, 10],
  vehicleCounts: [1, 2, 4, 3, 4, 5],
};
const DRONE_STATUS_LABELS = ["미사용", "사용 중", "복귀 중"];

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

  const total = Math.max(1, Number(data.totalDrones) || 0);
  const active = Math.max(0, Number(data.activeDrones) || 0);
  const idle = Math.max(0, Number(data.idleDrones) ?? total - active);
  const circumference = 2 * Math.PI * 50;
  const activeLen = (Math.min(active, total) / total) * circumference;

  const arcEl = document.getElementById("donut-active-arc");
  arcEl.setAttribute("stroke-dasharray", `${activeLen.toFixed(1)} ${circumference.toFixed(1)}`);
  document.getElementById("donut-total").textContent = `${total}대`;
  document.getElementById("donut-active-count").textContent = `${active}대`;
  document.getElementById("donut-idle-count").textContent = `${idle}대`;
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

async function loadDashboardData() {
  statusEl.textContent = "대시보드 JSON을 불러오는 중입니다.";
  renderCharts(SAMPLE_CHART_DATA);

  try {
    const response = await fetch("./dashboard-main.mock.json", {
      headers: { Accept: "application/json" },
    });
    if (!response.ok) {
      throw new Error(`JSON 요청 실패: HTTP ${response.status}`);
    }

    const data = await response.json();
    if (
      !data ||
      typeof data !== "object" ||
      Array.isArray(data) ||
      typeof data.drone_id !== "string" ||
      typeof data.area?.area_name !== "string"
    ) {
      throw new Error("대시보드 JSON의 필수 필드가 올바르지 않습니다.");
    }

    const statusCode = Number(data.status);
    const droneStatus = Number.isInteger(statusCode)
      ? DRONE_STATUS_LABELS[statusCode]
      : undefined;
    locEl.textContent = data.area.area_name;
    dronePillEl.textContent = `● ${data.drone_id} · ${droneStatus || "상태 미확인"}`;
    captureTimeEl.textContent = formatCaptureTime(data.capture_time);

    const frames = Array.isArray(data.area.items) ? data.area.items : data.area.itmes;
    if (Array.isArray(frames) && frames[0] && typeof frames[0] === "object") {
      setFeedImage(originalImageEl, frames[0].original_url, "원본");
      setFeedImage(restoredImageEl, frames[0].restored_url, "클린");
    }

    statusEl.textContent = "JSON 파일 데이터를 표시했습니다. 그래프는 예시 집계 데이터입니다.";
  } catch (error) {
    statusEl.textContent = "대시보드 JSON 파일을 불러오지 못했습니다.";
    console.error("Failed to load dashboard JSON:", error);
  }
}

updateClock();
setInterval(updateClock, 1000);
loadDashboardData();