const noticesListView = document.getElementById("notices-list-view");
const noticeDetailView = document.getElementById("notice-detail-view");
const noticesRows = document.getElementById("notices-rows");
let notices = [];

function renderNotices() {
  const rows = notices.map((notice) => {
    const row = document.createElement("tr");
    const numberCell = document.createElement("td");
    numberCell.textContent = String(notice.id);
    const titleCell = document.createElement("td");
    const titleButton = document.createElement("button");
    titleButton.type = "button";
    titleButton.className = "notice-title-button";
    titleButton.dataset.noticeId = String(notice.id);
    titleButton.textContent = notice.title;
    titleCell.append(titleButton);
    const dateCell = document.createElement("td");
    dateCell.textContent = notice.date;
    row.append(numberCell, titleCell, dateCell);
    return row;
  });
  noticesRows.replaceChildren(...rows);
  document.getElementById("notices-count").textContent = `공지 ${notices.length}건`;
  if (notices.length === 0) {
    const row = document.createElement("tr");
    const cell = document.createElement("td");
    cell.colSpan = 3;
    cell.className = "text-center text-secondary py-4";
    cell.textContent = "등록된 공지사항이 없습니다.";
    row.append(cell);
    noticesRows.replaceChildren(row);
  }
}

function showNoticeDetail(noticeId) {
  const notice = notices.find((item) => item.id === noticeId);
  if (!notice) {
    const status = document.getElementById("notices-status");
    status.textContent = "선택한 공지사항을 찾을 수 없습니다.";
    status.classList.add("text-danger");
    return;
  }
  document.getElementById("notices-status").textContent = "";
  document.getElementById("notice-detail-title").textContent = notice.title;
  document.getElementById("notice-detail-date").textContent = notice.date;
  document.getElementById("notice-detail-content").textContent = notice.content;
  noticesListView.hidden = true;
  noticeDetailView.hidden = false;
}

noticesRows.addEventListener("click", (event) => {
  const button = event.target.closest("button[data-notice-id]");
  if (button) showNoticeDetail(Number(button.dataset.noticeId));
});
document.getElementById("notice-back").addEventListener("click", () => {
  noticeDetailView.hidden = true;
  noticesListView.hidden = false;
});

try {
  notices = getNoticeRecords();
  renderNotices();
} catch (error) {
  const status = document.getElementById("notices-status");
  status.textContent = `공지사항을 불러오지 못했습니다: ${error.message}`;
  status.classList.add("text-danger");
  console.error("공지사항을 불러오지 못했습니다.", error);
}
