const faqRows = document.getElementById("faq-rows");
const faqListView = document.getElementById("faq-list-view");
const faqDetailView = document.getElementById("faq-detail-view");
let faqItems = [];

function renderFaqList() {
  const rows = faqItems.map((item) => {
    const row = document.createElement("tr");
    const numberCell = document.createElement("td");
    numberCell.textContent = String(item.id);
    const questionCell = document.createElement("td");
    const questionButton = document.createElement("button");
    questionButton.type = "button";
    questionButton.className = "faq-question-button";
    questionButton.dataset.faqId = String(item.id);
    questionButton.textContent = item.question;
    questionCell.append(questionButton);
    const categoryCell = document.createElement("td");
    const categoryBadge = document.createElement("span");
    categoryBadge.className = "badge text-bg-primary bg-opacity-25 text-info border border-info-subtle";
    categoryBadge.textContent = item.category;
    categoryCell.append(categoryBadge);
    row.append(numberCell, questionCell, categoryCell);
    return row;
  });
  faqRows.replaceChildren(...rows);
  document.getElementById("faq-count").textContent = `질문 ${faqItems.length}개`;
  if (faqItems.length === 0) {
    const row = document.createElement("tr");
    const cell = document.createElement("td");
    cell.colSpan = 3;
    cell.className = "text-center text-secondary py-4";
    cell.textContent = "등록된 FAQ가 없습니다.";
    row.append(cell);
    faqRows.replaceChildren(row);
  }
}

function showFaqDetail(faqId) {
  const item = faqItems.find((faq) => faq.id === faqId);
  if (!item) {
    const status = document.getElementById("faq-status");
    status.textContent = "선택한 질문을 찾을 수 없습니다.";
    status.classList.add("text-danger");
    return;
  }
  document.getElementById("faq-status").textContent = "";
  document.getElementById("faq-detail-category").textContent = item.category;
  document.getElementById("faq-detail-question").textContent = `Q. ${item.question}`;
  document.getElementById("faq-detail-answer").textContent = item.answer;
  faqListView.hidden = true;
  faqDetailView.hidden = false;
}

faqRows.addEventListener("click", (event) => {
  const button = event.target.closest("button[data-faq-id]");
  if (button) showFaqDetail(Number(button.dataset.faqId));
});
document.getElementById("faq-back").addEventListener("click", () => {
  faqDetailView.hidden = true;
  faqListView.hidden = false;
});

try {
  faqItems = getFaqRecords();
  renderFaqList();
} catch (error) {
  const status = document.getElementById("faq-status");
  status.textContent = `FAQ를 불러오지 못했습니다: ${error.message}`;
  status.classList.add("text-danger");
  console.error("FAQ를 불러오지 못했습니다.", error);
}
