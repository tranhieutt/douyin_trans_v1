const state = {
  projects: [],
  project: null,
  activeStep: 0,
  jobId: null,
  pollTimer: null,
  projectListStatus: "loading",
  projectListError: "",
  batchLogId: null,
};

const batchStatuses = {
  queued: "Đang chờ lượt",
  running: "Đang xử lý",
  needs_translation: "Chờ bản dịch",
  error: "Cần kiểm tra",
};

const libraryViews = {
  "mv-hoan-thanh": {
    title: "MV Đã Hoàn Thành",
    description: "Các dự án đã xuất video bản cuối.",
    empty: "Chưa có MV hoàn thành.",
  },
  "mv-chua-dich": {
    title: "MV Chưa Dịch",
    description: "Các dự án đang xử lý, đang chờ hoặc chưa xuất bản cuối.",
    empty: "Không có MV đang chờ xử lý.",
  },
  "video-final": {
    title: "Video Final",
    description: "Xem và tải các bản MP4 đã dịch và lồng tiếng.",
    empty: "Chưa có video final.",
  },
};

const steps = [
  { key: "input", title: "Nguồn video", description: "Video gốc được tải từ Douyin hoặc chép từ file MP4 trên máy." },
  { key: "clean", title: "Làm sạch khung hình", description: "Tự dò và làm mờ vùng phụ đề tiếng Trung trước khi gắn bản dịch." },
  { key: "transcript", title: "Nhận diện lời Trung", description: "Faster Whisper nghe tiếng Trung, lọc khoảng lặng và tạo transcript có timing." },
  { key: "translation", title: "Dịch và kiểm tra", description: "Đối chiếu transcript, viết lời Việt tự nhiên và kiểm tra giới hạn 15 từ mỗi câu." },
  { key: "preview", title: "Gắn phụ đề Việt", description: "Burn phụ đề trắng viền đen vào đúng vùng đã làm mờ để duyệt hình và timing." },
  { key: "voice", title: "Tạo giọng Việt", description: "VieNeu đọc từng câu theo đúng mốc thời gian và tự điều chỉnh câu quá dài." },
  { key: "final", title: "Trộn tiếng và xuất bản", description: "Hạ tiếng gốc khi có lời Việt, ghép AAC và tạo video MP4 hoàn chỉnh." },
];

const el = (id) => document.getElementById(id);

function escapeHtml(value = "") {
  return String(value).replace(/[&<>"]/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[char]));
}

async function api(url, options = {}) {
  const response = await fetch(url, {
    ...options,
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Yêu cầu không thành công.");
  return data;
}

function showToast(message) {
  const toast = el("toast");
  toast.textContent = message;
  toast.hidden = false;
  clearTimeout(showToast.timer);
  showToast.timer = setTimeout(() => { toast.hidden = true; }, 4200);
}

function setPanel(name) {
  ["stageLoading", "stageEmpty", "stageError", "stageContent"].forEach((id) => { el(id).hidden = id !== name; });
}

function setDate() {
  const date = new Intl.DateTimeFormat("vi-VN", { weekday: "long", day: "numeric", month: "long" }).format(new Date());
  el("todayLabel").textContent = date.charAt(0).toUpperCase() + date.slice(1);
}

async function loadProjects(preferredProject) {
  setPanel("stageLoading");
  try {
    const data = await api("/api/projects");
    state.projects = data.projects;
    state.projectListStatus = "ready";
    renderLibrary();
    el("projectNameInput").placeholder = data.suggested_name;
    renderProjectSelect();
    const selected = preferredProject || state.project?.name || data.projects[0]?.name;
    if (selected) {
      el("projectSelect").value = selected;
      await loadProject(selected);
    } else {
      state.project = null;
      renderEmptyWorkflow();
      setPanel("stageEmpty");
    }
  } catch (error) {
    state.projectListStatus = "error";
    state.projectListError = error.message;
    renderLibrary();
    el("errorMessage").textContent = error.message;
    setPanel("stageError");
  }
}

function currentView() {
  const hash = location.hash.slice(1);
  return Object.hasOwn(libraryViews, hash) ? hash : "ban-dung";
}

function showView(focus = false) {
  const view = currentView();
  const editing = view === "ban-dung";
  const library = el("libraryView");
  el("editorView").hidden = !editing;
  library.hidden = editing;
  el("projectSelect").closest("label").hidden = !editing;
  document.querySelectorAll("[data-view]").forEach((link) => {
    if (link.dataset.view === view) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  });
  const hiddenView = editing ? library : el("editorView");
  hiddenView.querySelectorAll("video, audio").forEach((media) => media.pause());
  renderLibrary();
  if (focus) el(editing ? "pageTitle" : "libraryTitle").focus();
}

function pendingStatus(project) {
  if (project.running_job) return "Đang xử lý";
  if (project.last_job_status === "queued") return "Đang chờ lượt";
  if (project.last_job_status === "error") return "Cần kiểm tra";
  if (project.exists.preview && !project.exists.voice) return "Chờ duyệt bản xem trước";
  if (project.exists.transcript && !project.exists.translation) return "Chờ bản dịch";
  if (!project.exists.input) return "Chờ video nguồn";
  return "Chờ tiếp tục";
}

function renderLibraryRow(project, view) {
  const name = escapeHtml(project.name);
  if (view === "video-final") {
    const url = escapeHtml(project.media.final);
    return `<li class="library-row">
      <div><h2>${name}</h2>
        <details class="library-player"><summary>Xem video</summary>
          <video controls playsinline preload="none" src="${url}" aria-label="Video final ${name}"></video>
        </details>
      </div>
      <a class="button button-secondary" href="${url}" download="${name}_final.mp4" aria-label="Tải MP4 ${name}">Tải MP4</a>
    </li>`;
  }
  const phase = project.steps.find((step) => step.state === "current" || step.state === "running");
  const doneCount = project.steps.filter((step) => step.state === "done").length;
  const meta = view === "mv-chua-dich"
    ? `${escapeHtml(phase?.label || "Hoàn thành")} · ${pendingStatus(project)} · ${doneCount}/${project.steps.length} công đoạn`
    : "Đã xuất bản cuối";
  return `<li class="library-row">
    <div><h2>${name}</h2><p>${meta}</p></div>
    <button type="button" class="button button-secondary" data-open-project="${name}" aria-label="Mở dự án ${name}">Mở dự án</button>
  </li>`;
}

function renderLibrary() {
  const view = currentView();
  const section = libraryViews[view];
  if (!section) return;
  const matches = state.projects.filter((project) => view === "mv-chua-dich" ? !project.media.final : Boolean(project.media.final));
  const status = el("libraryStatus");
  el("libraryTitle").textContent = section.title;
  el("libraryDescription").textContent = section.description;
  if (state.projectListStatus === "error") status.textContent = state.projectListError;
  else if (state.projectListStatus === "loading") status.textContent = "Đang tải danh sách…";
  else status.textContent = matches.length ? "" : section.empty;
  const list = el("libraryList");
  const markup = matches.map((project) => renderLibraryRow(project, view)).join("");
  if (list.dataset.markup !== markup) {
    list.innerHTML = markup;
    list.dataset.markup = markup;
  }
}

function renderProjectSelect() {
  const select = el("projectSelect");
  if (!state.projects.length) {
    select.innerHTML = '<option value="">Chưa có dự án</option>';
    select.disabled = true;
    return;
  }
  select.disabled = false;
  select.innerHTML = state.projects.map((project) => `<option value="${escapeHtml(project.name)}">${escapeHtml(project.name)}</option>`).join("");
}

async function loadProject(name, preserveStep = false) {
  try {
    const project = await api(`/api/project?name=${encodeURIComponent(name)}`);
    state.project = project;
    if (!preserveStep) {
      const current = project.steps.findIndex((step) => step.state === "current" || step.state === "running");
      state.activeStep = current >= 0 ? current : 6;
    }
    renderProject();
    if (project.running_job && project.running_job.action !== "batch" && !state.jobId) {
      state.jobId = project.running_job.id;
      pollJob();
    }
  } catch (error) {
    el("errorMessage").textContent = error.message;
    setPanel("stageError");
  }
}

function renderEmptyWorkflow() {
  el("projectStatus").textContent = "Chưa có dự án";
  el("stepList").innerHTML = steps.map((step, index) => `
    <li class="step-item waiting">
      <button class="step-button" type="button" disabled>
        <span class="step-orb">${index + 1}</span>
        <span><span class="step-label">${step.title}</span><span class="step-meta">Chưa bắt đầu</span></span>
      </button>
    </li>`).join("");
}

function renderProject() {
  const project = state.project;
  if (!project) return;
  setPanel("stageContent");
  const doneCount = project.steps.filter((step) => step.state === "done").length;
  el("projectStatus").textContent = doneCount === 7 ? "Đã hoàn thành" : `${doneCount}/7 đã xong`;
  el("stepList").innerHTML = project.steps.map((step, index) => {
    const stateLabel = { done: "Đã xong", current: "Sẵn sàng", running: "Đang chạy", waiting: "Đang chờ" }[step.state];
    return `<li class="step-item ${step.state} ${index === state.activeStep ? "active" : ""}">
      <button class="step-button" type="button" data-step="${index}" aria-current="${index === state.activeStep ? "step" : "false"}">
        <span class="step-orb">${step.state === "done" ? "✓" : index + 1}</span>
        <span><span class="step-label">${steps[index].title}</span><span class="step-meta">${stateLabel}</span></span>
        <span class="step-state">${step.state === "running" ? "Đang xử lý" : ""}</span>
      </button>
    </li>`;
  }).join("");
  document.querySelectorAll("[data-step]").forEach((button) => {
    button.addEventListener("click", () => {
      state.activeStep = Number(button.dataset.step);
      renderProject();
    });
  });
  renderStage();
  if (!state.jobId) {
    el("logOutput").textContent = project.log_tail || "Chưa có hoạt động cho dự án này.";
    el("jobIndicator").className = "job-indicator";
    el("jobIndicator").textContent = "Sẵn sàng";
  }
}

function stageStatus(index) {
  return state.project.steps[index]?.state || "waiting";
}

function mediaFrame(url, label) {
  if (!url) return `<div class="media-frame"><div class="empty-state"><p>${escapeHtml(label)} chưa được tạo.</p></div></div>`;
  return `<div class="media-frame"><video controls preload="metadata" src="${url}">Trình duyệt không hỗ trợ video.</video></div>`;
}

function renderStage() {
  const index = state.activeStep;
  const definition = steps[index];
  const status = stageStatus(index);
  el("stageKicker").textContent = `Công đoạn ${index + 1} trong 7`;
  el("stageTitle").textContent = definition.title;
  el("stageDescription").textContent = definition.description;
  el("stageBadge").className = `stage-badge ${status}`;
  el("stageBadge").textContent = { done: "Đã xong", current: "Sẵn sàng", running: "Đang xử lý", waiting: "Đang chờ" }[status];
  const renderers = [renderSource, renderClean, renderTranscript, renderTranslation, renderPreview, renderVoice, renderFinal];
  el("stageBody").innerHTML = renderers[index]();
  bindStageActions(index);
}

function renderSource() {
  const url = state.project.media.input;
  return `<div class="stage-layout">${mediaFrame(url, "Video nguồn")}
    <div class="detail-panel">
      <div class="detail-block"><h3>Đầu vào</h3><p>${url ? "Video nguồn đã sẵn sàng trong thư mục input." : "Dán link ở khung Bắt đầu video mới để tải bản không watermark."}</p></div>
      ${url ? `<a class="file-link" href="${url}" download>Tải video nguồn</a>` : ""}
    </div></div>`;
}

function renderClean() {
  const url = state.project.media.clean;
  return `<div class="stage-layout">${mediaFrame(url, "Video đã làm sạch")}
    <div class="detail-panel">
      <div class="detail-block"><h3>Vùng phụ đề cứng</h3><p>Pipeline dò vùng chữ ở phần dưới khung hình. Nếu tìm thấy, vùng này được làm mờ để đặt phụ đề Việt lên trên.</p></div>
      <div class="detail-block"><h3>Khi dò sai</h3><p>Khai báo vung_sub trong cau_hinh.json rồi chạy lại công đoạn clean.</p></div>
    </div></div>`;
}

function renderTranscript() {
  return `<div class="stage-layout single"><div class="subtitle-column">
    <label for="transcriptView">Transcript tiếng Trung</label>
    <textarea id="transcriptView" class="subtitle-editor" readonly placeholder="Transcript sẽ xuất hiện sau khi nhận diện.">${escapeHtml(state.project.transcript)}</textarea>
  </div></div>`;
}

function renderTranslation() {
  return `<div class="subtitle-grid">
      <div class="subtitle-column"><label for="transcriptView">Bản gốc tiếng Trung</label><textarea id="transcriptView" class="subtitle-editor" readonly>${escapeHtml(state.project.transcript)}</textarea></div>
      <div class="subtitle-column"><label for="translationEditor">Phụ đề tiếng Việt</label><textarea id="translationEditor" class="subtitle-editor" spellcheck="true" placeholder="Dán hoặc nhập phụ đề SRT tiếng Việt tại đây.">${escapeHtml(state.project.translation)}</textarea></div>
    </div>
    <div class="editor-footer"><p class="validation-message" id="validationMessage">Mỗi câu tối đa 15 từ, giữ nguyên số và timing.</p><div class="action-row"><button class="button button-secondary" data-action="save-subtitle" type="button">Lưu và kiểm tra</button><button class="button button-primary" data-action="preview" type="button">Dựng bản xem trước</button></div></div>`;
}

function renderPreview() {
  const url = state.project.media.preview;
  return `<div class="stage-layout">${mediaFrame(url, "Bản xem trước")}
    <div class="detail-panel">
      <div class="detail-block"><h3>Duyệt trước khi lồng tiếng</h3><p>Kiểm tra câu chữ, vị trí phụ đề và timing. Nếu ổn, tiếp tục tạo giọng Việt và trộn bản cuối.</p></div>
      <div class="field"><span>Chỉnh lệch timing (giây)</span><input id="offsetInput" type="number" min="-30" max="30" step="0.1" value="0"><small>Sub hiện muộn thì nhập số âm, hiện sớm thì nhập số dương.</small></div>
      <div class="action-row"><button class="button button-secondary" data-action="offset" type="button">Áp dụng timing</button><button class="button button-primary" data-action="continue" type="button" ${url ? "" : "disabled"}>Duyệt và làm tiếp</button></div>
    </div></div>`;
}

function renderVoice() {
  const audio = state.project.media.voice;
  return `<div class="stage-layout single"><div class="detail-panel">
      <div class="detail-block"><h3>Thiết lập giọng đọc</h3><p>Mặc định dùng giọng nữ Bắc Trúc Ly. Câu dài hơn khung thời gian được tăng tốc riêng và ghi cảnh báo vào log.</p></div>
      <div class="settings-grid">
        <label class="field"><span>Giọng đọc</span><select id="voiceSelect"><option>Trúc Ly</option><option>Mai Anh</option><option>Ngọc Huyền</option><option>Ngọc Linh</option><option>Đoan Trang</option><option>Quỳnh Anh</option></select></label>
        <label class="field"><span>Tốc độ <output id="speedValue" class="range-value">1.00</output></span><input id="speedInput" type="range" min="0.75" max="1.5" step="0.05" value="1"></label>
      </div>
      ${audio ? `<audio controls preload="metadata" src="${audio}"></audio>` : ""}
      <div class="action-row"><button class="button button-secondary" data-action="save-voice" type="button">Lưu thiết lập</button><button class="button button-primary" data-action="revoice" type="button">Tạo lại giọng và bản cuối</button></div>
    </div></div>`;
}

function renderFinal() {
  const url = state.project.media.final;
  return `<div class="stage-layout">${mediaFrame(url, "Video hoàn chỉnh")}
    <div class="detail-panel">
      <div class="detail-block"><h3>${url ? "Video đã hoàn thành" : "Đang chờ bản cuối"}</h3><p>${url ? "Bản MP4 đã có phụ đề Việt, giọng Việt và tiếng gốc được tự hạ khi có lời đọc." : "Hoàn tất các công đoạn trước để tạo file xuất bản."}</p></div>
      ${url ? `<a class="button button-primary" href="${url}" download="${escapeHtml(state.project.name)}_final.mp4">Tải video hoàn chỉnh</a><button class="button button-secondary" data-action="remux" type="button">Trộn lại âm thanh</button>` : ""}
    </div></div>`;
}

function bindStageActions(index) {
  document.querySelectorAll("[data-action]").forEach((button) => button.addEventListener("click", () => handleAction(button.dataset.action)));
  if (index === 5) {
    const speed = el("speedInput");
    speed?.addEventListener("input", () => { el("speedValue").textContent = Number(speed.value).toFixed(2); });
  }
}

async function handleAction(action) {
  if (!state.project) return;
  try {
    if (action === "save-subtitle") {
      const data = await api("/api/subtitle", { method: "POST", body: JSON.stringify({ project: state.project.name, content: el("translationEditor").value }) });
      const message = el("validationMessage");
      message.textContent = data.message;
      message.className = `validation-message ${data.ok ? "success" : "failure"}`;
      showToast(data.ok ? "Phụ đề đã đạt kiểm tra." : "Đã lưu, nhưng phụ đề còn lỗi cần sửa.");
      await loadProject(state.project.name, true);
      return;
    }
    if (action === "save-voice") {
      await api("/api/config", { method: "POST", body: JSON.stringify({ giong: el("voiceSelect").value, toc_do: Number(el("speedInput").value) }) });
      showToast("Đã lưu thiết lập giọng đọc.");
      return;
    }
    const payload = { action, project: state.project.name };
    if (action === "offset") payload.offset = Number(el("offsetInput").value);
    if (action === "revoice") {
      await api("/api/config", { method: "POST", body: JSON.stringify({ giong: el("voiceSelect").value }) });
      payload.speed = Number(el("speedInput").value);
    }
    const data = await api("/api/action", { method: "POST", body: JSON.stringify(payload) });
    beginPolling(data.job);
  } catch (error) {
    showToast(error.message);
  }
}

function beginPolling(job) {
  state.jobId = job.id;
  el("jobIndicator").className = "job-indicator running";
  el("jobIndicator").textContent = "Đang xử lý";
  el("logOutput").textContent = job.output;
  showToast("Tác vụ đã bắt đầu. Bạn có thể theo dõi trong nhật ký.");
  pollJob();
}

async function pollJob() {
  clearTimeout(state.pollTimer);
  if (!state.jobId) return;
  try {
    const job = await api(`/api/job/${state.jobId}`);
    el("logOutput").textContent = job.output || "Đang chuẩn bị...";
    el("logOutput").scrollTop = el("logOutput").scrollHeight;
    if (job.status === "running") {
      el("jobIndicator").className = "job-indicator running";
      el("jobIndicator").textContent = "Đang xử lý";
      if (currentView() === "mv-chua-dich") {
        const data = await api("/api/projects");
        state.projects = data.projects;
        renderLibrary();
      }
      state.pollTimer = setTimeout(pollJob, 1200);
    } else {
      el("jobIndicator").className = `job-indicator ${job.status === "error" ? "error" : ""}`;
      el("jobIndicator").textContent = job.status === "error" ? "Cần kiểm tra" : "Đã xong";
      const projectName = job.project;
      state.jobId = null;
      showToast(job.status === "error" ? "Tác vụ dừng lại. Xem nhật ký để biết chi tiết." : "Tác vụ đã hoàn tất.");
      await loadProjects(projectName);
    }
  } catch (error) {
    el("jobIndicator").className = "job-indicator error";
    el("jobIndicator").textContent = "Mất kết nối";
    state.pollTimer = setTimeout(pollJob, 2500);
  }
}

el("startForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    const data = await api("/api/action", {
      method: "POST",
      body: JSON.stringify({ action: "start", source: el("sourceInput").value.trim(), project: el("projectNameInput").value.trim() }),
    });
    el("projectNameInput").value = data.project;
    state.project = { name: data.project };
    beginPolling(data.job);
  } catch (error) {
    showToast(error.message);
  }
});

el("projectSelect").addEventListener("change", (event) => loadProject(event.target.value));
el("refreshButton").addEventListener("click", () => loadProjects(state.project?.name));
el("retryButton").addEventListener("click", () => loadProjects(state.project?.name));
function openProjectFromList(event) {
  const button = event.target.closest("[data-open-project]");
  if (!button) return;
  const name = button.dataset.openProject;
  renderProjectSelect();
  el("projectSelect").value = name;
  setPanel("stageLoading");
  location.hash = "ban-dung";
  loadProject(name);
}

let batchTimer;
let batchSubmitting = false;

function renderBatch(batch) {
  el("batchSubmit").disabled = batchSubmitting || Boolean(batch?.active);
  if (!batch) return;
  const finished = batch.items.filter((item) => item.status !== "queued" && item.status !== "running").length;
  const errors = batch.items.filter((item) => item.status === "error").length;
  const summary = `Đã xử lý ${finished}/${batch.items.length} video. ${finished - errors} chờ bản dịch, ${errors} cần kiểm tra.`;
  if (el("batchStatus").textContent !== summary) el("batchStatus").textContent = summary;
  const list = el("batchList");
  const markup = batch.items.map((item) => {
    const name = escapeHtml(item.project);
    return `<li class="library-row batch-row">
      <div><h2>${name}</h2><p>${escapeHtml(item.source)}</p><p>${batchStatuses[item.status]}</p></div>
      <div class="action-row">
        <button class="button button-secondary" type="button" data-batch-log="${item.id}" aria-pressed="${state.batchLogId === item.id}">Nhật ký</button>
        <button class="button button-secondary" type="button" data-open-project="${name}">Mở dự án</button>
      </div>
    </li>`;
  }).join("");
  if (list.dataset.markup !== markup) {
    const focusedLog = document.activeElement?.dataset.batchLog;
    list.innerHTML = markup;
    list.dataset.markup = markup;
    if (focusedLog) list.querySelector(`[data-batch-log="${focusedLog}"]`)?.focus();
  }
  const selected = batch.items.find((item) => item.id === state.batchLogId);
  el("batchLog").hidden = !selected;
  el("batchLog").textContent = selected?.output || "";
}

let currentBatch;

async function pollBatch() {
  clearTimeout(batchTimer);
  try {
    const wasActive = currentBatch?.active;
    const { batch } = await api("/api/batch");
    currentBatch = batch;
    renderBatch(batch);
    if (batch?.active) batchTimer = setTimeout(pollBatch, 2000);
    if ((batch?.active && currentView() === "mv-chua-dich") || (wasActive && !batch?.active)) {
      const data = await api("/api/projects");
      state.projects = data.projects;
      state.projectListStatus = "ready";
      renderLibrary();
      renderProjectSelect();
      if (state.project) el("projectSelect").value = state.project.name;
    }
  } catch (error) {
    if (currentBatch?.active) batchTimer = setTimeout(pollBatch, 3000);
    else el("batchStatus").textContent = error.message;
  }
}

el("batchForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (batchSubmitting || currentBatch?.active) return;
  batchSubmitting = true;
  el("batchSubmit").disabled = true;
  try {
    const { batch } = await api("/api/batch", {
      method: "POST",
      body: JSON.stringify({ text: el("batchInput").value }),
    });
    currentBatch = batch;
    state.batchLogId = null;
    el("batchInput").value = "";
    renderBatch(batch);
    pollBatch();
  } catch (error) {
    el("batchStatus").textContent = error.message;
    el("batchSubmit").disabled = false;
  } finally {
    batchSubmitting = false;
  }
});

el("libraryList").addEventListener("click", openProjectFromList);
el("batchList").addEventListener("click", (event) => {
  const logButton = event.target.closest("[data-batch-log]");
  if (logButton) {
    state.batchLogId = state.batchLogId === logButton.dataset.batchLog ? null : logButton.dataset.batchLog;
    renderBatch(currentBatch);
  } else {
    openProjectFromList(event);
  }
});
window.addEventListener("hashchange", () => showView(true));

setDate();
showView();
loadProjects();
pollBatch();
