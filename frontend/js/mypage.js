const PROFILE_STORAGE_KEY = "acorn-drone-profile";
const DEFAULT_PROFILE_NAME = "홍길동";

const profileForm = document.getElementById("profile-form");
const profileNameInput = document.getElementById("profile-name");
const profileStatus = document.getElementById("profile-status");
const profileSaveButton = document.getElementById("profile-save");

function loadProfileName() {
  const serialized = localStorage.getItem(PROFILE_STORAGE_KEY);
  if (serialized === null) return DEFAULT_PROFILE_NAME;

  let profile;
  try {
    profile = JSON.parse(serialized);
  } catch {
    throw new Error("저장된 계정 정보 형식이 올바르지 않습니다.");
  }
  if (!profile || typeof profile.name !== "string" || !profile.name.trim() || profile.name.length > 20) {
    throw new Error("저장된 이름 정보가 올바르지 않습니다.");
  }
  return profile.name;
}

try {
  profileNameInput.value = loadProfileName();
} catch (error) {
  profileNameInput.value = "";
  profileSaveButton.disabled = true;
  profileStatus.classList.add("text-danger");
  profileStatus.textContent = `계정 정보를 불러오지 못했습니다: ${error.message}`;
  console.error("마이페이지 계정 정보 로드에 실패했습니다.", error);
}

profileForm.addEventListener("submit", (event) => {
  event.preventDefault();
  const name = profileNameInput.value.trim();
  if (!name) {
    profileStatus.classList.add("text-danger");
    profileStatus.textContent = "이름을 입력해 주세요.";
    profileNameInput.focus();
    return;
  }

  try {
    localStorage.setItem(PROFILE_STORAGE_KEY, JSON.stringify({ name }));
    profileStatus.classList.remove("text-danger");
    profileStatus.classList.add("text-success");
    profileStatus.textContent = "이름을 저장했습니다. 현재 브라우저에만 적용됩니다.";
  } catch (error) {
    profileStatus.classList.remove("text-success");
    profileStatus.classList.add("text-danger");
    profileStatus.textContent = `이름을 저장하지 못했습니다: ${error.message}`;
    console.error("마이페이지 계정 정보 저장에 실패했습니다.", error);
  }
});
