function updateHeaderRoleBadge(role) {
  const badge = document.querySelector("header .badge");
  if (!badge) return;

  const isDemo = sessionStorage.getItem("acorn-drone-auth-mode") === "demo";
  const label = role === "super_admin"
    ? "최고관리자"
    : role === "admin"
      ? "관리자"
      : "사용자";
  badge.textContent = isDemo ? `${label} · 시연용` : label;

  badge.className = role === "super_admin"
    ? "badge text-bg-danger bg-opacity-25 text-danger border border-danger-subtle"
    : role === "admin"
      ? "badge text-bg-warning bg-opacity-25 text-warning border border-warning-subtle"
      : "badge text-bg-primary bg-opacity-25 text-info border border-info-subtle";
}

async function initializeSidebar() {
  const role = window.acornAuth?.getRole();
  if (!role) {
    window.location.replace("login.html");
    return;
  }
  updateHeaderRoleBadge(role);

  const sidebar = document.getElementById("sidebar-container");
  if (!sidebar) throw new Error("사이드바 컨테이너를 찾을 수 없습니다.");

  const response = await fetch("sidebar.html", { cache: "no-store" });
  if (!response.ok) {
    throw new Error(`사이드바 파일을 불러오지 못했습니다: ${response.status}`);
  }

  const template = document.createElement("template");
  template.innerHTML = await response.text();
  const nav = template.content.querySelector("[data-sidebar-nav]");
  if (!nav) throw new Error("사이드바 메뉴를 찾을 수 없습니다.");

  const adminNavigation = nav.querySelector("[data-admin-navigation]");
  if (!adminNavigation) throw new Error("관리자 메뉴를 찾을 수 없습니다.");
  const isAdmin = window.acornAuth.isAdmin();
  adminNavigation.hidden = !isAdmin;
  adminNavigation.classList.toggle("d-none", !isAdmin);

  const activeLink = [...nav.querySelectorAll("[data-sidebar-page]")]
    .find((link) => link.dataset.sidebarPage === sidebar.dataset.activePage);
  if (!activeLink) throw new Error("현재 페이지의 사이드바 메뉴를 찾을 수 없습니다.");
  activeLink.classList.add("active");
  activeLink.setAttribute("aria-current", "page");

  sidebar.replaceChildren(template.content);
  const logoutButton = sidebar.querySelector("#logout-btn");
  if (!logoutButton) throw new Error("로그아웃 버튼을 찾을 수 없습니다.");

  logoutButton.addEventListener("click", async () => {
    if (window.acornAuth.getRole()) {
      try {
        await requestApi("/api/auth/logout", "POST");
      } catch (error) {
        console.warn("서버 세션을 즉시 폐기하지 못했습니다.", error);
      }
    }
    try {
      window.acornAuth.clearSession();
    } catch (error) {
      console.error("로그아웃 토큰을 정리하지 못했습니다.", error);
    }
    window.location.href = "login.html";
  });
}

initializeSidebar().catch((error) => {
  const sidebar = document.getElementById("sidebar-container");
  if (sidebar) {
    sidebar.setAttribute("role", "alert");
    sidebar.textContent = "메뉴를 불러오지 못했습니다.";
  }
  console.error("사이드바를 초기화하지 못했습니다.", error);
});
