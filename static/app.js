const EXAMPLE_QUESTIONS = [
  "What is the current guarantee fee structure under CGS-I?",
  "How many Member Lending Institutions does CGTMSE have?",
  "List all the credit guarantee schemes offered by CGTMSE",
  "What is the guarantee coverage for women entrepreneurs?",
  "Compare CGS-I and CGS-II",
  "Which NBFCs are registered as MLIs under CGS-II?",
];

const messagesEl = document.getElementById("messages");
const chipsEl = document.getElementById("chips");
const form = document.getElementById("composer");
const input = document.getElementById("question");
const sendBtn = document.getElementById("send-btn");

EXAMPLE_QUESTIONS.forEach((q) => {
  const chip = document.createElement("button");
  chip.type = "button";
  chip.className = "chip";
  chip.textContent = q;
  chip.addEventListener("click", () => {
    input.value = q;
    form.requestSubmit();
  });
  chipsEl.appendChild(chip);
});

document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((t) => t.classList.remove("active"));
    document.querySelectorAll(".panel").forEach((p) => p.classList.remove("active"));
    tab.classList.add("active");
    document.getElementById(`panel-${tab.dataset.tab}`).classList.add("active");
  });
});

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

function renderMarkdownish(text) {
  let html = escapeHtml(text);
  html = html.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  html = html.replace(/^### (.*)$/gm, "<h4>$1</h4>");
  html = html.replace(/^\d+\.\s+(.*)$/gm, "<li>$1</li>");
  html = html.replace(/(<li>.*<\/li>\n?)+/g, (m) => `<ol>${m}</ol>`);
  html = html
    .split(/\n{2,}/)
    .map((para) => (para.startsWith("<h4>") || para.startsWith("<ol>") ? para : `<p>${para}</p>`))
    .join("");
  return html;
}

function familyLabel(fam) {
  return (fam || "").replace(/_/g, " ");
}

function addUserMessage(text) {
  const welcome = document.querySelector(".welcome");
  if (welcome) welcome.remove();

  const row = document.createElement("div");
  row.className = "msg user";
  row.innerHTML = `<div class="avatar">U</div><div class="bubble"><div class="bubble-text"></div></div>`;
  row.querySelector(".bubble-text").textContent = text;
  messagesEl.appendChild(row);
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

function addAssistantMessage() {
  const row = document.createElement("div");
  row.className = "msg assistant";
  row.innerHTML = `
    <div class="avatar">C</div>
    <div class="bubble">
      <div class="bubble-text"><span class="cursor"></span></div>
      <div class="sources-toggle" style="display:none">Sources <span class="count"></span> &#9662;</div>
      <div class="sources-panel"></div>
    </div>`;
  messagesEl.appendChild(row);
  messagesEl.scrollTop = messagesEl.scrollHeight;
  return row;
}

function renderSources(row, sources) {
  const toggle = row.querySelector(".sources-toggle");
  const panel = row.querySelector(".sources-panel");
  if (!sources.length) return;

  toggle.style.display = "inline-flex";
  toggle.querySelector(".count").textContent = `(${sources.length})`;
  toggle.addEventListener("click", () => panel.classList.toggle("open"));

  panel.innerHTML = sources
    .map(
      (s) => `
      <div class="source-card">
        <div class="s-title">${escapeHtml(s.title)}</div>
        <div class="s-meta"><span class="fam">${escapeHtml(familyLabel(s.family))}</span>${escapeHtml(s.date || "Date not specified")}</div>
        ${s.url ? `<a href="${escapeHtml(s.url)}" target="_blank" rel="noopener">View source &#8599;</a>` : ""}
      </div>`
    )
    .join("");
}

function streamAnswer(question) {
  addUserMessage(question);
  const row = addAssistantMessage();
  const textEl = row.querySelector(".bubble-text");
  let buffer = "";

  sendBtn.disabled = true;

  const url = "/api/chat?q=" + encodeURIComponent(question);
  const es = new EventSource(url);

  es.addEventListener("token", (e) => {
    buffer += e.data;
    textEl.innerHTML = renderMarkdownish(buffer) + '<span class="cursor"></span>';
    messagesEl.scrollTop = messagesEl.scrollHeight;
  });

  es.addEventListener("sources", (e) => {
    try { renderSources(row, JSON.parse(e.data)); } catch (_) {}
  });

  es.addEventListener("done", () => {
    textEl.innerHTML = renderMarkdownish(buffer);
    messagesEl.scrollTop = messagesEl.scrollHeight;
    es.close();
    sendBtn.disabled = false;
  });

  es.addEventListener("error", (e) => {
    if (es.readyState === EventSource.CLOSED) {
      if (!buffer) textEl.textContent = "Something went wrong. Please try again.";
      sendBtn.disabled = false;
    }
  });
}

form.addEventListener("submit", (e) => {
  e.preventDefault();
  const q = input.value.trim();
  if (!q) return;
  input.value = "";
  streamAnswer(q);
});
