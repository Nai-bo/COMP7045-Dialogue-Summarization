const form = document.getElementById("summary-form");
const dialogue = document.getElementById("dialogue");
const counter = document.getElementById("counter");
const examplesMenu = document.getElementById("examples");
const exampleButtons = examplesMenu.querySelectorAll("button[data-example]");
const clear = document.getElementById("clear");
const model = document.getElementById("model");
const reference = document.getElementById("reference");
const sentences = document.getElementById("sentences");
const sentencesLabel = document.getElementById("sentences-label");
const generate = document.getElementById("generate");
const generateLabel = generate.querySelector(".button-label");
const resultPanel = document.getElementById("result-panel");
const surface = document.getElementById("result-surface");
const placeholder = document.getElementById("result-placeholder");
const placeholderText = document.getElementById("placeholder-text");
const resultContent = document.getElementById("result-content");
const summary = document.getElementById("summary");
const resultNote = document.getElementById("result-note");
const status = document.getElementById("result-status");
const copy = document.getElementById("copy");
const modelResult = document.getElementById("model-result");
const latencyResult = document.getElementById("latency-result");
const wordsResult = document.getElementById("words-result");
const rouge = document.getElementById("rouge");
const service = document.getElementById("service");
const serviceLabel = service.querySelector("span");

const exampleDialogue = [
  "Maya: Can you finish testing the payment fix by noon on Wednesday?",
  "Leo: Yes, I will finish the tests by noon and send you the results.",
  "Maya: Great. We will review the results at 3 p.m. on Wednesday.",
  "Leo: I will bring the test report to the meeting."
].join("\n");

const examples = {
  release: exampleDialogue,
  meeting: "Laura: Are we still meeting at six?\nTom: I may be ten minutes late.\nLaura: No problem. I'll get the table.\nTom: Great, see you there.",
  wallet: "Ali: I left my wallet at your place yesterday. Could you check?\nMohammad: Give me a sec, I'll have a look around my room.\nAli: OK.\nMohammad: Found it!\nAli: Phew, I don't know what I'd do if it wasn't there. Can you bring it to uni tomorrow?\nMohammad: Sure thing.",
  cookies: "Amanda: I baked cookies. Do you want some?\nJerry: Sure!\nAmanda: I'll bring you some tomorrow."
};

let busy = false;
let displayedResult = null;
let copyTimer;

function getPayload() {
  return {
    text: dialogue.value.trim(),
    mode: model.value,
    reference: reference.value.trim() || null,
    num_sentences: model.value === "textrank" ? Number(sentences.value) : 3
  };
}

function updateControls() {
  const hasInput = Boolean(dialogue.value.trim());
  counter.textContent = dialogue.value.length.toLocaleString("en-US") + " / 20,000 字符";
  for (const button of exampleButtons) button.disabled = busy;
  clear.disabled = busy || !dialogue.value;
  generate.disabled = busy || !hasInput;
  generateLabel.textContent = busy ? "生成中" : "生成摘要";
  const showSentences = model.value === "textrank";
  sentences.hidden = !showSentences;
  sentences.disabled = !showSentences;
  sentencesLabel.hidden = !showSentences;
}

function setSurface(state, message = "") {
  surface.dataset.state = state;
  placeholder.hidden = state === "result";
  resultContent.hidden = state !== "result";
  placeholderText.textContent = message;
  status.textContent = message;
}

function resetResult(state = "empty", message = "摘要将在这里显示") {
  displayedResult = null;
  summary.textContent = "";
  resultNote.textContent = "";
  resultNote.hidden = true;
  rouge.replaceChildren();
  rouge.hidden = true;
  clearTimeout(copyTimer);
  copy.textContent = "复制摘要";
  copy.disabled = true;
  modelResult.textContent = "—";
  latencyResult.textContent = "—";
  wordsResult.textContent = "—";
  setSurface(state, message);
}

function updateResultNote() {
  if (!displayedResult) return;
  const { payload, data } = displayedResult;
  const notes = [];
  if (data.warning) notes.push(data.warning);
  if (data.truncated) notes.push("原始对话超过模型输入长度，生成时使用了截断后的内容。");
  if (JSON.stringify(payload) !== JSON.stringify(getPayload())) notes.push("输入已修改，重新生成可更新结果。");
  resultNote.textContent = notes.join(" ");
  resultNote.hidden = notes.length === 0;
}

function showResult(data, payload) {
  displayedResult = { data, payload };
  summary.textContent = data.summary;
  modelResult.textContent = data.effective_mode === "bart" ? "BART" : "TextRank";
  if (Number.isFinite(data.latency_ms)) {
    latencyResult.textContent = data.latency_ms >= 1000
      ? (data.latency_ms / 1000).toFixed(2) + " s"
      : Math.round(data.latency_ms) + " ms";
  }
  wordsResult.textContent = data.summary.trim().split(/\s+/).length.toLocaleString("en-US");
  if (data.rouge) {
    for (const [label, key] of [["ROUGE-1", "rouge1"], ["ROUGE-2", "rouge2"], ["ROUGE-L", "rouge_l"]]) {
      if (!Number.isFinite(data.rouge[key])) continue;
      const metric = document.createElement("span");
      metric.textContent = label + " " + data.rouge[key].toFixed(2);
      rouge.append(metric);
    }
    rouge.hidden = !rouge.childElementCount;
  }
  updateResultNote();
  copy.disabled = false;
  setSurface("result", "摘要已生成，实际模型 " + modelResult.textContent + "。");
}

async function generateSummary(event) {
  event.preventDefault();
  if (busy || !form.reportValidity()) return;
  const payload = getPayload();
  if (!payload.text) return;
  busy = true;
  resultPanel.setAttribute("aria-busy", "true");
  resetResult("loading", payload.mode === "bart"
    ? "正在生成摘要，首次调用 BART 需要加载模型"
    : "正在生成摘要");
  updateControls();
  if (window.matchMedia("(max-width: 720px)").matches) {
    const motion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    resultPanel.scrollIntoView({ behavior: motion ? "auto" : "smooth", block: "start" });
  }
  try {
    const response = await fetch("/api/summarize", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    if (!response.ok) throw new Error("Summary request failed");
    const result = await response.json();
    if (typeof result.summary !== "string" || !result.summary.trim()) throw new Error("Summary is empty");
    showResult(result, payload);
  } catch {
    resetResult("error", "生成失败。请确认服务在运行，再试一次。");
  } finally {
    busy = false;
    resultPanel.setAttribute("aria-busy", "false");
    updateControls();
  }
}

async function copySummary() {
  if (!displayedResult) return;
  try {
    await navigator.clipboard.writeText(displayedResult.data.summary);
    copy.textContent = "已复制";
    status.textContent = "摘要已复制";
    clearTimeout(copyTimer);
    copyTimer = setTimeout(() => { copy.textContent = "复制摘要"; }, 1600);
  } catch {
    const range = document.createRange();
    range.selectNodeContents(summary);
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    copy.textContent = "摘要已选中";
    status.textContent = "摘要已选中，请用键盘复制";
  }
}

async function checkHealth() {
  try {
    const response = await fetch("/api/health", { cache: "no-store" });
    if (!response.ok) throw new Error("Health check failed");
    const health = await response.json();
    if (!health.bart_configured) {
      model.querySelector('[value="bart"]').disabled = true;
      model.value = "textrank";
      updateControls();
    }
    service.dataset.state = "ready";
    serviceLabel.textContent = health.bart_configured ? "BART 已配置" : "TextRank 可用";
  } catch {
    service.dataset.state = "offline";
    serviceLabel.textContent = "服务未连接";
  }
}

form.addEventListener("submit", generateSummary);
form.addEventListener("input", () => {
  updateControls();
  updateResultNote();
});
form.addEventListener("change", () => {
  updateControls();
  updateResultNote();
});
for (const button of exampleButtons) {
  button.addEventListener("click", () => {
    dialogue.value = examples[button.dataset.example];
    examplesMenu.open = false;
    resetResult();
    updateControls();
    dialogue.focus();
  });
}
document.addEventListener("click", (event) => {
  if (examplesMenu.open && !examplesMenu.contains(event.target)) examplesMenu.open = false;
});
examplesMenu.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && examplesMenu.open) {
    examplesMenu.open = false;
    examplesMenu.querySelector("summary").focus();
  }
});
clear.addEventListener("click", () => {
  dialogue.value = "";
  resetResult();
  updateControls();
  dialogue.focus();
});
copy.addEventListener("click", copySummary);
document.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && (event.ctrlKey || event.metaKey) && !generate.disabled) {
    event.preventDefault();
    form.requestSubmit();
  }
});
updateControls();
checkHealth();
