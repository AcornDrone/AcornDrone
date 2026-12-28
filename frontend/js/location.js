const locationRows = document.getElementById("drone-location-rows");
const locationSummary = document.getElementById("location-summary");
const locationStatus = document.getElementById("location-status");
let locationOptions = [];
let drones = [];
let locationDataError = null;

try {
  locationOptions = getOperationLocationOptions();
  drones = getDroneRegistry();
} catch (error) {
  locationDataError = error;
}

function createDroneRow(drone, currentLocation) {
  const row = document.createElement("tr");
  row.dataset.droneId = drone.id;

  const idCell = document.createElement("th");
  idCell.scope = "row";
  idCell.textContent = drone.id;
  const nameCell = document.createElement("td");
  nameCell.textContent = drone.name;
  const locationCell = document.createElement("td");
  locationCell.dataset.currentLocation = "";
  locationCell.textContent = currentLocation;

  const statusCell = document.createElement("td");
  const badge = document.createElement("span");
  badge.className = drone.status === "online"
    ? "badge text-bg-success bg-opacity-25 text-success border border-success-subtle"
    : "badge text-bg-secondary bg-opacity-25 text-secondary border border-secondary-subtle";
  badge.textContent = drone.status === "online" ? "통신 중" : "오프라인";
  statusCell.append(badge);

  const actionCell = document.createElement("td");
  const controls = document.createElement("div");
  controls.className = "location-action";
  const select = document.createElement("select");
  select.className = "form-select form-select-sm";
  select.setAttribute("aria-label", `${drone.name} 변경할 작전지`);
  locationOptions.forEach((location) => {
    const option = document.createElement("option");
    option.value = location;
    option.textContent = location;
    option.selected = location === currentLocation;
    select.append(option);
  });

  const applyButton = document.createElement("button");
  applyButton.type = "button";
  applyButton.className = "btn btn-primary btn-sm";
  applyButton.dataset.applyLocation = drone.id;
  applyButton.textContent = "적용";
  applyButton.disabled = select.value === currentLocation;
  select.addEventListener("change", () => {
    applyButton.disabled = select.value === currentLocation;
  });

  controls.append(select, applyButton);
  actionCell.append(controls);
  row.append(idCell, nameCell, locationCell, statusCell, actionCell);
  return row;
}

function initializeLocationTable() {
  try {
    if (
      locationDataError ||
      locationOptions.length === 0 ||
      typeof getDroneLocation !== "function" ||
      typeof saveDroneLocation !== "function"
    ) {
      throw locationDataError || new Error("공통 작전지 기능을 불러오지 못했습니다. 페이지를 새로고침해 주세요.");
    }

    locationRows.replaceChildren(...drones.map((drone) => {
      const currentLocation = getDroneLocation(drone.id, drone.defaultLocation);
      return createDroneRow(drone, currentLocation);
    }));
    locationSummary.textContent = `${drones.length}대 등록 · 작전지 ${locationOptions.length}곳`;
    locationStatus.textContent = "";
  } catch (error) {
    locationRows.replaceChildren();
    locationSummary.textContent = "";
    locationStatus.textContent = `작전지 정보를 불러오지 못했습니다: ${error.message}`;
    locationStatus.classList.add("text-danger");
    console.error("작전지 정보를 불러오지 못했습니다.", error);
  }
}

locationRows.addEventListener("click", (event) => {
  const button = event.target.closest("button[data-apply-location]");
  if (!button) return;
  const row = button.closest("tr");
  const select = row.querySelector("select");

  try {
    saveDroneLocation(button.dataset.applyLocation, select.value);
    row.querySelector("[data-current-location]").textContent = select.value;
    button.disabled = true;
    locationStatus.classList.remove("text-danger");
    locationStatus.classList.add("text-success");
    locationStatus.textContent = `${button.dataset.applyLocation}의 작전지를 ${select.value}(으)로 변경해 저장했습니다.`;
  } catch (error) {
    locationStatus.classList.remove("text-success");
    locationStatus.classList.add("text-danger");
    locationStatus.textContent = `작전지 변경 내용을 저장하지 못했습니다: ${error.message}`;
    console.error("작전지 변경 내용을 저장하지 못했습니다.", error);
  }
});

initializeLocationTable();
