const MEMBER_STORAGE_KEY = "acorn-drone-admin-members-v2";
const MEMBER_ROLE_LABELS = Object.freeze({
  user: "일반 사용자",
  admin: "관리자",
  super_admin: "최고관리자",
});
const SAMPLE_MEMBERS = [
  {
    id: "sample-member-001",
    memberNo: "21-000001",
    name: "김민수",
    rank: "중사",
    birthDate: "1998-04-12",
    gender: "남성",
    unitName: "제1부대",
    registeredDrones: ["24dfcd12d3184ee09c292e535691f1ed", "99d90bbdedb74db984d578ab97f9db65"],
    appliedAt: "2026-12-24",
    status: "pending",
    role: "user",
    lockReason: "",
    lockNote: "",
  },
  {
    id: "sample-member-002",
    memberNo: "20-000014",
    name: "이서연",
    rank: "중위",
    birthDate: "1997-09-03",
    gender: "여성",
    unitName: "제2부대",
    registeredDrones: ["e0520805b93145f08e882684d9542fe1"],
    appliedAt: "2026-12-20",
    status: "approved",
    role: "user",
    lockReason: "",
    lockNote: "",
  },
  {
    id: "sample-member-003",
    memberNo: "19-000027",
    name: "박준호",
    rank: "대위",
    birthDate: "1994-01-27",
    gender: "남성",
    unitName: "본부 관제실",
    registeredDrones: ["9b7bdb29acdd40a3accb78ca244eb285", "e39b5c1b92374e839523eee656daa241"],
    appliedAt: "2026-12-10",
    status: "locked",
    role: "user",
    lockReason: "관리자 조치",
    lockNote: "샘플 잠금 계정",
  },
];

const memberRows = document.getElementById("member-rows");
const statusFilter = document.getElementById("member-status-filter");
const searchInput = document.getElementById("member-search");
const adminStatus = document.getElementById("admin-status");
const detailDialog = document.getElementById("member-detail-dialog");
const lockDialog = document.getElementById("member-lock-dialog");
const lockForm = document.getElementById("member-lock-form");
let members = [];
let selectedMemberId = null;
let lockTargetMemberId = null;

function isValidMember(member) {
  return member &&
    typeof member.id === "string" &&
    typeof member.memberNo === "string" &&
    typeof member.name === "string" &&
    typeof member.rank === "string" &&
    typeof member.birthDate === "string" &&
    typeof member.gender === "string" &&
    typeof member.unitName === "string" &&
    Array.isArray(member.registeredDrones) &&
    member.registeredDrones.every((drone) => typeof drone === "string") &&
    typeof member.appliedAt === "string" &&
    ["pending", "approved", "locked"].includes(member.status) &&
    ["user", "admin", "super_admin"].includes(member.role) &&
    typeof member.lockReason === "string" &&
    typeof member.lockNote === "string";
}

function loadMembers() {
  const serialized = localStorage.getItem(MEMBER_STORAGE_KEY);
  if (serialized === null) return SAMPLE_MEMBERS.map((member) => ({ ...member }));

  let savedMembers;
  try {
    savedMembers = JSON.parse(serialized);
  } catch {
    throw new Error("저장된 회원 데이터 형식이 올바르지 않습니다.");
  }
  if (!Array.isArray(savedMembers) || !savedMembers.every(isValidMember)) {
    throw new Error("저장된 회원 데이터에 필수 정보가 없거나 형식이 올바르지 않습니다.");
  }
  return savedMembers;
}

function showAdminStatus(message, state = "") {
  adminStatus.textContent = message;
  adminStatus.classList.toggle("text-success", state === "success");
  adminStatus.classList.toggle("text-danger", state === "error");
}

function saveMembers(nextMembers, successMessage) {
  try {
    localStorage.setItem(MEMBER_STORAGE_KEY, JSON.stringify(nextMembers));
    members = nextMembers;
    renderMembers();
    showAdminStatus(successMessage, "success");
    return true;
  } catch (error) {
    showAdminStatus(`회원 정보를 저장하지 못했습니다: ${error.message}`, "error");
    console.error("회원 관리 데이터 저장에 실패했습니다.", error);
    return false;
  }
}

function getStatusLabel(status) {
  return {
    pending: "승인 대기",
    approved: "승인",
    locked: "잠금",
  }[status];
}

function createRoleBadge(role) {
  const badge = document.createElement("span");
  const style = {
    user: "text-bg-secondary bg-opacity-25 text-secondary border border-secondary-subtle",
    admin: "text-bg-primary bg-opacity-25 text-info border border-info-subtle",
    super_admin: "text-bg-warning bg-opacity-25 text-warning border border-warning-subtle",
  }[role];
  badge.className = `badge ${style}`;
  badge.textContent = MEMBER_ROLE_LABELS[role];
  return badge;
}

function createStatusBadge(status) {
  const badge = document.createElement("span");
  const style = {
    pending: "text-bg-warning bg-opacity-25 text-warning border border-warning-subtle",
    approved: "text-bg-success bg-opacity-25 text-success border border-success-subtle",
    locked: "text-bg-danger bg-opacity-25 text-danger border border-danger-subtle",
  }[status];
  badge.className = `badge ${style}`;
  badge.textContent = getStatusLabel(status);
  return badge;
}

function getVisibleMembers() {
  const filter = statusFilter.value;
  const query = searchInput.value.trim().toLocaleLowerCase("ko-KR");
  return members.filter((member) => {
    const matchesStatus = filter === "all" || member.status === filter;
    const searchTarget = `${member.memberNo} ${member.name} ${member.unitName}`.toLocaleLowerCase("ko-KR");
    return matchesStatus && (!query || searchTarget.includes(query));
  });
}

function createActionButton(member, action, label, style) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = `btn ${style} btn-sm`;
  button.dataset.memberAction = action;
  button.dataset.memberId = member.id;
  button.textContent = label;
  return button;
}

function renderMembers() {
  const counts = {
    pending: members.filter((member) => member.status === "pending").length,
    approved: members.filter((member) => member.status === "approved").length,
    locked: members.filter((member) => member.status === "locked").length,
  };
  document.getElementById("pending-count").textContent = `${counts.pending}명`;
  document.getElementById("approved-count").textContent = `${counts.approved}명`;
  document.getElementById("locked-count").textContent = `${counts.locked}명`;

  const visibleMembers = getVisibleMembers();
  const rows = visibleMembers.map((member) => {
    const row = document.createElement("tr");
    const memberNoCell = document.createElement("td");
    memberNoCell.textContent = member.memberNo;
    const nameCell = document.createElement("td");
    nameCell.textContent = member.name;
    const rankUnitCell = document.createElement("td");
    rankUnitCell.textContent = `${member.rank} · ${member.unitName}`;
    const dateCell = document.createElement("td");
    dateCell.textContent = member.appliedAt;
    const statusCell = document.createElement("td");
    statusCell.append(createStatusBadge(member.status));
    const roleCell = document.createElement("td");
    roleCell.append(createRoleBadge(member.role));
    const actionCell = document.createElement("td");
    const actionGroup = document.createElement("div");
    actionGroup.className = "member-action-group";
    actionGroup.append(createActionButton(member, "detail", "상세", "btn-outline-secondary"));
    if (member.status === "pending") {
      actionGroup.append(createActionButton(member, "approve", "승인", "btn-primary"));
    } else if (member.status === "approved") {
      actionGroup.append(createActionButton(member, "lock", "잠금", "btn-outline-danger"));
    } else {
      actionGroup.append(createActionButton(member, "unlock", "해제", "btn-outline-success"));
    }
    actionCell.append(actionGroup);
    row.append(memberNoCell, nameCell, rankUnitCell, dateCell, statusCell, roleCell, actionCell);
    return row;
  });

  if (rows.length === 0) {
    const row = document.createElement("tr");
    const cell = document.createElement("td");
    cell.colSpan = 7;
    cell.className = "text-center text-secondary py-4";
    cell.textContent = "조건에 맞는 회원이 없습니다.";
    row.append(cell);
    rows.push(row);
  }
  memberRows.replaceChildren(...rows);
  document.getElementById("member-result-count").textContent = `${visibleMembers.length}명 표시`;
}

function calculateAge(birthDate) {
  const birth = new Date(`${birthDate}T00:00:00`);
  if (Number.isNaN(birth.getTime())) return "확인 불가";
  const now = new Date();
  let age = now.getFullYear() - birth.getFullYear();
  const beforeBirthday = now.getMonth() < birth.getMonth() ||
    (now.getMonth() === birth.getMonth() && now.getDate() < birth.getDate());
  if (beforeBirthday) age -= 1;
  return `${age}세`;
}

function isSuperAdmin() {
  return window.acornAuth?.getRole() === "super_admin";
}

function getAssignableRoles() {
  return isSuperAdmin() ? ["user", "admin", "super_admin"] : ["user", "admin"];
}

function populateRoleSelect() {
  const select = document.getElementById("member-role-select");
  const options = getAssignableRoles().map((role) => {
    const option = document.createElement("option");
    option.value = role;
    option.textContent = MEMBER_ROLE_LABELS[role];
    return option;
  });
  select.replaceChildren(...options);
  return select;
}

function openMemberDetail(memberId) {
  const member = members.find((item) => item.id === memberId);
  if (!member) {
    showAdminStatus("선택한 회원 정보를 찾을 수 없습니다.", "error");
    return;
  }
  selectedMemberId = member.id;
  const details = [
    ["군번", member.memberNo],
    ["이름", member.name],
    ["계급", member.rank],
    ["나이", calculateAge(member.birthDate)],
    ["성별", member.gender],
    ["소속", member.unitName],
    ["등록 드론", member.registeredDrones.length ? member.registeredDrones.join(", ") : "없음"],
    ["가입 신청일", member.appliedAt],
    ["상태", getStatusLabel(member.status)],
    ["권한", MEMBER_ROLE_LABELS[member.role]],
  ];
  const fields = document.getElementById("member-detail-fields");
  const nodes = [];
  details.forEach(([label, value]) => {
    const term = document.createElement("dt");
    term.textContent = label;
    const description = document.createElement("dd");
    description.textContent = value;
    nodes.push(term, description);
  });
  fields.replaceChildren(...nodes);

  const lockDescription = document.getElementById("member-lock-description");
  lockDescription.hidden = member.status !== "locked";
  lockDescription.textContent = member.status === "locked"
    ? `잠금 사유: ${member.lockReason}${member.lockNote ? ` · ${member.lockNote}` : ""}`
    : "";

  const canEditRole = member.status === "approved" && (isSuperAdmin() || member.role !== "super_admin");
  document.getElementById("member-role-editor").hidden = !canEditRole;
  if (canEditRole) {
    const roleSelect = populateRoleSelect();
    roleSelect.value = member.role;
  }
  document.getElementById("member-detail-approve").hidden = member.status !== "pending";
  document.getElementById("member-detail-lock").hidden = member.status !== "approved";
  document.getElementById("member-detail-unlock").hidden = member.status !== "locked";
  detailDialog.showModal();
}

function updateMemberStatus(memberId, status, lockReason = "", lockNote = "") {
  const member = members.find((item) => item.id === memberId);
  if (!member) {
    showAdminStatus("선택한 회원 정보를 찾을 수 없습니다.", "error");
    return false;
  }

  const nextMembers = members.map((item) => item.id === memberId
    ? {
      ...item,
      status,
      lockReason: status === "locked" ? lockReason : "",
      lockNote: status === "locked" ? lockNote : "",
    }
    : item);
  const successMessage = status === "approved"
    ? `${member.name} 회원의 가입을 승인했습니다.`
    : status === "locked"
      ? `${member.name} 회원을 잠금 처리했습니다.`
      : `${member.name} 회원의 잠금을 해제했습니다.`;
  return saveMembers(nextMembers, successMessage);
}

function updateMemberRole(memberId, role) {
  const member = members.find((item) => item.id === memberId);
  if (!member || member.status !== "approved") {
    showAdminStatus("승인된 회원의 권한만 변경할 수 있습니다.", "error");
    return false;
  }
  if (!Object.prototype.hasOwnProperty.call(MEMBER_ROLE_LABELS, role)) {
    showAdminStatus("변경할 권한을 확인해 주세요.", "error");
    return false;
  }
  if (!isSuperAdmin() && (member.role === "super_admin" || role === "super_admin")) {
    showAdminStatus("최고관리자 권한 부여 및 변경은 최고관리자만 가능합니다.", "error");
    return false;
  }
  if (member.role === role) {
    showAdminStatus("현재 권한과 동일합니다.");
    return false;
  }

  const nextMembers = members.map((item) => item.id === memberId ? { ...item, role } : item);
  const saved = saveMembers(nextMembers, `${member.name} 회원의 권한을 ${MEMBER_ROLE_LABELS[role]}(으)로 변경했습니다.`);
  if (saved) {
    detailDialog.close();
    openMemberDetail(memberId);
  }
  return saved;
}

function openLockDialog(memberId) {
  const member = members.find((item) => item.id === memberId);
  if (!member || member.status !== "approved") return;
  lockTargetMemberId = member.id;
  document.getElementById("member-lock-target").textContent = `${member.memberNo} · ${member.name}`;
  document.getElementById("member-lock-reason").value = "관리자 조치";
  document.getElementById("member-lock-note").value = "";
  document.getElementById("member-lock-error").textContent = "";
  lockDialog.showModal();
}

function handleMemberAction(action, memberId) {
  if (action === "detail") {
    openMemberDetail(memberId);
  } else if (action === "approve") {
    updateMemberStatus(memberId, "approved");
  } else if (action === "lock") {
    openLockDialog(memberId);
  } else if (action === "unlock") {
    updateMemberStatus(memberId, "approved");
  }
}

memberRows.addEventListener("click", (event) => {
  const button = event.target.closest("button[data-member-action]");
  if (button) handleMemberAction(button.dataset.memberAction, button.dataset.memberId);
});
statusFilter.addEventListener("change", renderMembers);
searchInput.addEventListener("input", renderMembers);
document.getElementById("member-detail-close").addEventListener("click", () => detailDialog.close());
document.getElementById("member-detail-approve").addEventListener("click", () => {
  if (updateMemberStatus(selectedMemberId, "approved")) detailDialog.close();
});
document.getElementById("member-detail-lock").addEventListener("click", () => {
  detailDialog.close();
  openLockDialog(selectedMemberId);
});
document.getElementById("member-detail-unlock").addEventListener("click", () => {
  if (updateMemberStatus(selectedMemberId, "approved")) detailDialog.close();
});
document.getElementById("member-role-save").addEventListener("click", () => {
  updateMemberRole(selectedMemberId, document.getElementById("member-role-select").value);
});
document.getElementById("member-lock-close").addEventListener("click", () => lockDialog.close());
document.getElementById("member-lock-cancel").addEventListener("click", () => lockDialog.close());
lockForm.addEventListener("submit", (event) => {
  event.preventDefault();
  const reason = document.getElementById("member-lock-reason").value;
  const note = document.getElementById("member-lock-note").value.trim();
  if (reason === "사망 정보 확인" && !note) {
    document.getElementById("member-lock-error").textContent = "사망 정보 확인을 선택한 경우 메모를 입력해 주세요.";
    return;
  }
  if (updateMemberStatus(lockTargetMemberId, "locked", reason, note)) {
    lockDialog.close();
    if (detailDialog.open) detailDialog.close();
  }
});
detailDialog.addEventListener("click", (event) => {
  if (event.target === detailDialog) detailDialog.close();
});
lockDialog.addEventListener("click", (event) => {
  if (event.target === lockDialog) lockDialog.close();
});

try {
  members = loadMembers();
  renderMembers();
} catch (error) {
  showAdminStatus(`회원 목록을 불러오지 못했습니다: ${error.message}`, "error");
  document.querySelectorAll("#member-status-filter, #member-search, #member-rows button").forEach((control) => {
    control.disabled = true;
  });
  console.error("회원 관리 데이터를 불러오지 못했습니다.", error);
}
