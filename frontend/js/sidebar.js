async function initializeSidebar() {
  const sidebar = document.getElementById("sidebar-container");
  if (!sidebar) throw new Error("사이드바 컨테이너를 찾을 수 없습니다.");

  // const response = await fetch("sidebar.html");
  // if (!response.ok) {
  //   throw new Error(`사이드바 파일을 불러오지 못했습니다: ${response.status}`);
  // }

  // const template = document.createElement("template");
  // template.innerHTML = await response.text();
  // const nav = template.content.querySelector("[data-sidebar-nav]");
  const nav = sidebar.querySelector("[data-sidebar-nav]");
  if (!nav) throw new Error("사이드바 메뉴를 찾을 수 없습니다.");

  const activeLink = [...nav.querySelectorAll("[data-sidebar-page]")]
    .find((link) => link.dataset.sidebarPage === sidebar.dataset.activePage);
  if (!activeLink) throw new Error("현재 페이지의 사이드바 메뉴를 찾을 수 없습니다.");
  activeLink.classList.add("active");
  activeLink.setAttribute("aria-current", "page");

  // sidebar.replaceChildren(template.content);
  const logoutButton = sidebar.querySelector("#logout-btn");
  if (!logoutButton) throw new Error("로그아웃 버튼을 찾을 수 없습니다.");

  logoutButton.addEventListener("click", () => {
    try {
      sessionStorage.removeItem("access_token");
    } catch (error) {
      console.error("로그아웃 토큰을 정리하지 못했습니다.", error);
    }
    window.location.href = "/login";
    // window.location.href = "login.html";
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
