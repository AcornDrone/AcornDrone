const droneRegisterForm = document.getElementById("drone-register-form");
const siteRegisterForm = document.getElementById("site-register-form");
const droneRows = document.getElementById("admin-drone-rows");
const siteRows = document.getElementById("admin-site-rows");
const adminAssetsStatus = document.getElementById("assets-admin-status");
const droneLocationInput = document.getElementById("drone-location-input");
let drones = [];
let sites = [];

function showAssetsStatus(message, state = "") {
  adminAssetsStatus.textContent = message;
  adminAssetsStatus.classList.toggle("text-success", state === "success");
  adminAssetsStatus.classList.toggle("text-danger", state === "error");
}

function loadAssetData() {
  sites = getOperationLocationOptions();
  drones = getDroneRegistry();
  populateDroneLocationInput();
  renderDroneTable();
  renderSiteTable();
}

function populateDroneLocationInput() {
  const options = sites.map((site) => {
    const option = document.createElement("option");
    option.value = site;
    option.textContent = site;
    return option;
  });
  droneLocationInput.replaceChildren(...options);
}

function createEmptyRow(message, columnCount) {
  const row = document.createElement("tr");
  const cell = document.createElement("td");
  cell.colSpan = columnCount;
  cell.className = "text-center text-secondary py-4";
  cell.textContent = message;
  row.append(cell);
  return row;
}

function renderDroneTable() {
  document.getElementById("drone-list-count").textContent = `${drones.length}대`;
  if (drones.length === 0) {
    droneRows.replaceChildren(createEmptyRow("등록된 드론이 없습니다.", 5));
    return;
  }

  const rows = drones.map((drone) => {
    const row = document.createElement("tr");
    row.dataset.droneId = drone.id;
    const idCell = document.createElement("th");
    idCell.scope = "row";
    idCell.textContent = drone.id;
    const nameCell = document.createElement("td");
    nameCell.textContent = drone.name;

    const statusCell = document.createElement("td");
    const statusSelect = document.createElement("select");
    statusSelect.className = "form-select form-select-sm admin-drone-status-select";
    statusSelect.dataset.droneStatusSelect = drone.id;
    statusSelect.setAttribute("aria-label", `${drone.name} 상태`);
    DRONE_STATUS_OPTIONS.forEach(({ code, label }) => {
      const option = document.createElement("option");
      option.value = String(code);
      option.textContent = label;
      option.selected = code === drone.status;
      statusSelect.append(option);
    });
    statusCell.append(statusSelect);

    const locationCell = document.createElement("td");
    const controls = document.createElement("div");
    controls.className = "admin-drone-location-control";
    const select = document.createElement("select");
    select.className = "form-select form-select-sm";
    select.dataset.droneLocationSelect = drone.id;
    select.setAttribute("aria-label", `${drone.name} 기본 작전지`);
    const currentLocation = getDroneLocation(drone.id, drone.defaultLocation);
    sites.forEach((site) => {
      const option = document.createElement("option");
      option.value = site;
      option.textContent = site;
      option.selected = site === currentLocation;
      select.append(option);
    });
    const saveLocationButton = document.createElement("button");
    saveLocationButton.type = "button";
    saveLocationButton.className = "btn btn-outline-primary btn-sm";
    saveLocationButton.dataset.saveDroneLocation = drone.id;
    saveLocationButton.textContent = "위치 적용";
    saveLocationButton.disabled = select.value === currentLocation;
    select.addEventListener("change", () => {
      saveLocationButton.disabled = select.value === currentLocation;
    });
    controls.append(select, saveLocationButton);
    locationCell.append(controls);

    const actionCell = document.createElement("td");
    const deleteButton = document.createElement("button");
    deleteButton.type = "button";
    deleteButton.className = "btn btn-outline-danger btn-sm";
    deleteButton.dataset.deleteDrone = drone.id;
    deleteButton.textContent = "삭제";
    actionCell.append(deleteButton);
    row.append(idCell, nameCell, statusCell, locationCell, actionCell);
    return row;
  });
  droneRows.replaceChildren(...rows);
}

function renderSiteTable() {
  document.getElementById("site-list-count").textContent = `${sites.length}곳`;
  if (sites.length === 0) {
    siteRows.replaceChildren(createEmptyRow("등록된 작전지가 없습니다.", 3));
    return;
  }

  const rows = sites.map((site) => {
    const row = document.createElement("tr");
    row.dataset.siteName = site;
    const siteCell = document.createElement("td");
    siteCell.textContent = site;

    const countCell = document.createElement("td");
    countCell.textContent = `${drones.filter((drone) =>
      drone.defaultLocation === site || getDroneLocation(drone.id, drone.defaultLocation) === site
    ).length}대`;
    const actionCell = document.createElement("td");
    const deleteButton = document.createElement("button");
    deleteButton.type = "button";
    deleteButton.className = "btn btn-outline-danger btn-sm";
    deleteButton.dataset.deleteSite = site;
    deleteButton.textContent = "삭제";
    actionCell.append(deleteButton);
    row.append(siteCell, countCell, actionCell);
    return row;
  });
  siteRows.replaceChildren(...rows);
}

function createNextDroneId() {
  if (typeof crypto?.randomUUID === "function") {
    return crypto.randomUUID().replaceAll("-", "");
  }
  return Array.from({ length: 32 }, () => Math.floor(Math.random() * 16).toString(16)).join("");
}

function handleRegisterDrone(event) {
  event.preventDefault();
  const name = document.getElementById("drone-name-input").value.trim();
  const status = Number(document.getElementById("drone-status-input").value);
  const defaultLocation = droneLocationInput.value;
  if (!name || ![0, 1, 2].includes(status) || !defaultLocation) {
    showAssetsStatus("드론 이름, 상태, 기본 작전지를 모두 입력해 주세요.", "error");
    return;
  }

  const nextDrones = [
    ...drones,
    {
      id: createNextDroneId(),
      name,
      defaultLocation,
      status,
    },
  ];
  try {
    saveDroneRegistry(nextDrones);
    loadAssetData();
    droneRegisterForm.reset();
    document.getElementById("drone-status-input").value = "1";
    showAssetsStatus(`${name} (${nextDrones[nextDrones.length - 1].id}) 드론을 등록했습니다.`, "success");
  } catch (error) {
    showAssetsStatus(`드론을 등록하지 못했습니다: ${error.message}`, "error");
    console.error("드론 등록에 실패했습니다.", error);
  }
}

function handleDroneTableChange(event) {
  const statusSelect = event.target.closest("select[data-drone-status-select]");
  if (!statusSelect) return;
  const droneId = statusSelect.dataset.droneStatusSelect;
  const nextStatus = Number(statusSelect.value);
  const drone = drones.find((item) => item.id === droneId);
  if (!drone || ![0, 1, 2].includes(nextStatus)) {
    showAssetsStatus("선택한 드론 또는 상태 정보를 찾을 수 없습니다.", "error");
    return;
  }

  const nextDrones = drones.map((item) => item.id === droneId
    ? { ...item, status: nextStatus }
    : item);
  try {
    saveDroneRegistry(nextDrones);
    loadAssetData();
    showAssetsStatus(`${drone.name}의 상태를 ${getDroneStatusLabel(nextStatus)}(으)로 변경했습니다.`, "success");
  } catch (error) {
    showAssetsStatus(`드론 상태를 변경하지 못했습니다: ${error.message}`, "error");
    console.error("드론 상태 변경에 실패했습니다.", error);
  }
}

function handleDroneTableClick(event) {
  const locationButton = event.target.closest("button[data-save-drone-location]");
  if (locationButton) {
    const droneId = locationButton.dataset.saveDroneLocation;
    const select = droneRows.querySelector(`select[data-drone-location-select="${CSS.escape(droneId)}"]`);
    const drone = drones.find((item) => item.id === droneId);
    if (!drone || !select) {
      showAssetsStatus("선택한 드론 정보를 찾을 수 없습니다.", "error");
      return;
    }

    const nextDrones = drones.map((item) => item.id === droneId
      ? { ...item, defaultLocation: select.value }
      : item);
    try {
      saveDroneRegistry(nextDrones);
      saveDroneLocation(droneId, select.value);
      loadAssetData();
      showAssetsStatus(`${droneId}의 작전지를 ${select.value}(으)로 변경했습니다.`, "success");
    } catch (error) {
      showAssetsStatus(`드론 위치를 변경하지 못했습니다: ${error.message}`, "error");
      console.error("드론 위치 변경에 실패했습니다.", error);
    }
    return;
  }

  const deleteButton = event.target.closest("button[data-delete-drone]");
  if (!deleteButton) return;
  const drone = drones.find((item) => item.id === deleteButton.dataset.deleteDrone);
  if (!drone || !window.confirm(`${drone.id} · ${drone.name} 드론을 삭제할까요?`)) return;
  try {
    saveDroneRegistry(drones.filter((item) => item.id !== drone.id));
    removeDroneLocationOverride(drone.id);
    loadAssetData();
    showAssetsStatus(`${drone.id} 드론을 삭제했습니다.`, "success");
  } catch (error) {
    showAssetsStatus(`드론을 삭제하지 못했습니다: ${error.message}`, "error");
    console.error("드론 삭제에 실패했습니다.", error);
  }
}

function handleRegisterSite(event) {
  event.preventDefault();
  const nameInput = document.getElementById("site-name-input");
  const name = nameInput.value.trim();
  if (!name) {
    showAssetsStatus("작전지 이름을 입력해 주세요.", "error");
    return;
  }
  if (sites.some((site) => site.toLocaleLowerCase() === name.toLocaleLowerCase())) {
    showAssetsStatus("이미 등록된 작전지 이름입니다.", "error");
    return;
  }

  try {
    saveOperationLocationOptions([...sites, name]);
    loadAssetData();
    siteRegisterForm.reset();
    showAssetsStatus(`${name} 작전지를 추가했습니다.`, "success");
  } catch (error) {
    showAssetsStatus(`작전지를 추가하지 못했습니다: ${error.message}`, "error");
    console.error("작전지 추가에 실패했습니다.", error);
  }
}

function handleSiteTableClick(event) {
  const deleteButton = event.target.closest("button[data-delete-site]");
  if (!deleteButton) return;
  const site = deleteButton.dataset.deleteSite;
  if (!window.confirm(`${site} 작전지를 삭제할까요?`)) return;
  try {
    saveOperationLocationOptions(sites.filter((item) => item !== site));
    loadAssetData();
    showAssetsStatus(`${site} 작전지를 삭제했습니다.`, "success");
  } catch (error) {
    showAssetsStatus(`작전지를 삭제하지 못했습니다: ${error.message}`, "error");
    console.error("작전지 삭제에 실패했습니다.", error);
  }
}

droneRegisterForm.addEventListener("submit", handleRegisterDrone);
siteRegisterForm.addEventListener("submit", handleRegisterSite);
droneRows.addEventListener("click", handleDroneTableClick);
droneRows.addEventListener("change", handleDroneTableChange);
siteRows.addEventListener("click", handleSiteTableClick);

try {
  loadAssetData();
} catch (error) {
  showAssetsStatus(`드론·작전지 목록을 불러오지 못했습니다: ${error.message}`, "error");
  droneRegisterForm.querySelectorAll("input, select, button").forEach((control) => {
    control.disabled = true;
  });
  siteRegisterForm.querySelectorAll("input, button").forEach((control) => {
    control.disabled = true;
  });
  console.error("드론·작전지 관리 데이터를 불러오지 못했습니다.", error);
}
