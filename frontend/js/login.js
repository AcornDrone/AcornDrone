const loginTab = document.getElementById("auth-tab-login");
const signupTab = document.getElementById("auth-tab-signup");
const loginForm = document.getElementById("login-form");
const signupForm = document.getElementById("signup-form");
const previewUserLoginButton = document.getElementById("preview-user-login-btn");
const previewAdminLoginButton = document.getElementById("preview-admin-login-btn");
const previewSuperAdminLoginButton = document.getElementById("preview-super-admin-login-btn");
const birthInput = document.getElementById("signup-birthdate");
const statusMessage = document.getElementById("auth-status");

// 인증 진행 상태와 결과 메시지 표시
function showStatus(message, state = "") {
  statusMessage.dataset.state = state;
  statusMessage.textContent = message;
}

// 선택한 탭의 폼 표시 및 이전 메시지 초기화
function showAuthView(showLogin) {
  loginTab.setAttribute("aria-pressed", String(showLogin));
  signupTab.setAttribute("aria-pressed", String(!showLogin));
  loginTab.classList.toggle("active", showLogin);
  signupTab.classList.toggle("active", !showLogin);
  loginForm.hidden = !showLogin;
  signupForm.hidden = showLogin;
  showStatus("");
}

// 로그인 탭 클릭 시 로그인 폼 표시
loginTab.addEventListener("click", () => showAuthView(true));

// 회원가입 탭 클릭 시 회원가입 폼 표시
signupTab.addEventListener("click", () => showAuthView(false));

previewUserLoginButton.addEventListener("click", () => {
  try {
    acornAuth.startDemoSession("user");
    window.location.href = acornAuth.getHomePage("user");
  } catch (error) {
    showStatus(error.message, "error");
  }
});

previewAdminLoginButton.addEventListener("click", () => {
  try {
    acornAuth.startDemoSession("admin");
    window.location.href = acornAuth.getHomePage("admin");
  } catch (error) {
    showStatus(error.message, "error");
  }
});

previewSuperAdminLoginButton.addEventListener("click", () => {
  try {
    acornAuth.startDemoSession("super_admin");
    window.location.href = acornAuth.getHomePage("super_admin");
  } catch (error) {
    showStatus(error.message, "error");
  }
});

// 생년월일 입력을 YYYY.MM.DD 형식으로 변환
birthInput.addEventListener("input", () => {
  const digits = birthInput.value.replace(/\D/g, "").slice(0, 8);
  birthInput.value = [digits.slice(0, 4), digits.slice(4, 6), digits.slice(6)]
    .filter(Boolean)
    .join(".");
});

// 실제 날짜 여부와 1900년부터 오늘까지의 범위 확인
function isValidBirthDate(value) {
  const [year, month, day] = value.split(".").map(Number);
  const date = new Date(year, month - 1, day);

  return year >= 1900 && date <= new Date()
    && date.getFullYear() === year
    && date.getMonth() === month - 1
    && date.getDate() === day;
}

// 입력값 검증, 로그인·회원가입 요청, 결과 표시
async function submitAuth(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const submitButton = form.querySelector('button[type="submit"]');
  if (submitButton.disabled) return;

  const isLogin = form === loginForm;
  const fields = new FormData(form);
  const payload = {
    member_no: fields.get("member_no").trim(),
    password: fields.get("password"),
  };

  if (!isLogin) {
    const birthDate = fields.get("birth_dt");
    if (!isValidBirthDate(birthDate)) {
      showStatus("유효한 생년월일을 입력해 주세요.", "error");
      birthInput.focus();
      return;
    }

    payload.name = fields.get("name").trim();
    payload.rank = fields.get("rank").trim();
    payload.unit_name = fields.get("unit_name").trim();
    payload.gender = fields.get("gender");
    payload.birth_dt = birthDate.replaceAll(".", "-");
  }

  submitButton.disabled = true;
  loginTab.disabled = true;
  signupTab.disabled = true;
  previewUserLoginButton.disabled = true;
  previewAdminLoginButton.disabled = true;
  previewSuperAdminLoginButton.disabled = true;
  showStatus("처리 중입니다.");

  try {
    const path = isLogin ? "/api/auth/login" : "/api/auth/regist";
    const result = await requestApi(path, "POST", { body: payload });
    if (result?.success !== true) {
      throw new Error(result?.message || "요청을 처리할 수 없습니다. 잠시 후 다시 시도해 주세요.");
    }

    if (isLogin) {
      if (typeof result.access_token !== "string" || !result.access_token) {
        throw new Error("서버에서 로그인 토큰을 받지 못했습니다.");
      }
      form.elements.namedItem("password").value = "";
      let role = "user";
      try {
        const serverRole = result.role || result.user?.role || result.member?.role;
        role = acornAuth.normalizeRole(serverRole);
        acornAuth.startApiSession(result.access_token, role);
      } catch {
        throw new Error("브라우저에서 로그인 상태를 저장할 수 없습니다.");
      }
      showStatus(result.message, "success");
      window.location.href = acornAuth.getHomePage(role);
      return;
    } else {
      signupForm.reset();
      showAuthView(true);
      loginForm.elements.namedItem("member_no").value = payload.member_no;
      loginForm.elements.namedItem("password").value = "";
      loginForm.elements.namedItem("member_no").focus();
    }

    showStatus(result.message, "success");
  } catch (error) {
    showStatus(error.message, "error");
  } finally {
    submitButton.disabled = false;
    loginTab.disabled = false;
    signupTab.disabled = false;
    previewUserLoginButton.disabled = false;
    previewAdminLoginButton.disabled = false;
    previewSuperAdminLoginButton.disabled = false;
  }
}

loginForm.addEventListener("submit", submitAuth);
signupForm.addEventListener("submit", submitAuth);
