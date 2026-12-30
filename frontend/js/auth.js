(() => {
  const AUTH_ROLE_KEY = "acorn-drone-auth-role";
  const AUTH_MODE_KEY = "acorn-drone-auth-mode";
  const ADMIN_ONLY_PAGES = new Set([
    "admin.html",
    "admin",
    "admin-assets.html",
    "admin-assets",
    "admin-content.html",
    "admin-content",
    "admin-reports.html",
    "admin-reports",
  ]);
  const AUTH_ROLES = new Set(["user", "admin", "super_admin"]);

  function readAuthRole() {
    try {
      const role = sessionStorage.getItem(AUTH_ROLE_KEY);
      const mode = sessionStorage.getItem(AUTH_MODE_KEY);
      const hasToken = Boolean(sessionStorage.getItem("access_token"));
      return AUTH_ROLES.has(role) && (mode === "demo" || (mode === "api" && hasToken))
        ? role
        : null;
    } catch (error) {
      console.error("로그인 상태를 확인하지 못했습니다.", error);
      return null;
    }
  }

  function isAdminRole(role) {
    return role === "admin" || role === "super_admin";
  }

  function normalizeAuthRole(role) {
    return AUTH_ROLES.has(role) ? role : "user";
  }

  function getAuthHomePage(role) {
    return isAdminRole(role) ? "admin.html" : "dashboard.html";
  }

  function startDemoSession(role) {
    if (role !== "user" && role !== "admin" && role !== "super_admin") {
      throw new TypeError("시연 로그인 권한을 확인해 주세요.");
    }
    sessionStorage.removeItem("access_token");
    sessionStorage.setItem(AUTH_ROLE_KEY, role);
    sessionStorage.setItem(AUTH_MODE_KEY, "demo");
  }

  function startApiSession(accessToken, role) {
    if (typeof accessToken !== "string" || !accessToken) {
      throw new TypeError("로그인 토큰이 필요합니다.");
    }
    sessionStorage.setItem(AUTH_ROLE_KEY, normalizeAuthRole(role));
    sessionStorage.setItem(AUTH_MODE_KEY, "api");
    sessionStorage.setItem("access_token", accessToken);
  }

  function clearAuthSession() {
    sessionStorage.removeItem("access_token");
    sessionStorage.removeItem(AUTH_ROLE_KEY);
    sessionStorage.removeItem(AUTH_MODE_KEY);
  }

  window.acornAuth = Object.freeze({
    clearSession: clearAuthSession,
    getHomePage: getAuthHomePage,
    getRole: readAuthRole,
    isAdmin: () => isAdminRole(readAuthRole()),
    normalizeRole: normalizeAuthRole,
    startApiSession,
    startDemoSession,
  });

  const rawPageName = (window.location.pathname.split("/").filter(Boolean).pop() || "index.html").toLocaleLowerCase();
  if (rawPageName !== "login.html" && rawPageName !== "login") {
    document.documentElement.style.visibility = "hidden";
    const role = readAuthRole();
    if (!role) {
      window.location.replace("login.html");
    } else if (ADMIN_ONLY_PAGES.has(rawPageName) && !isAdminRole(role)) {
      window.location.replace("dashboard.html");
    } else {
      document.documentElement.style.visibility = "";
    }
  }
})();
