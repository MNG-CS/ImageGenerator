const API = "/api";

let state = {
  models: [],
  selectedModel: null,
  paramSpec: null,
  paramValues: {},
};

// ---------------------------------------------------------------- utils
async function apiGet(path) {
  const res = await fetch(API + path);
  if (!res.ok) throw new Error((await res.json()).detail || res.statusText);
  return res.json();
}
async function apiSend(method, path, body) {
  const res = await fetch(API + path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) throw new Error((await res.json()).detail || res.statusText);
  return res.json();
}
function fmtCost(v) {
  if (v === null || v === undefined) return "—";
  return "$" + Number(v).toFixed(4);
}
function openModal(id) { document.getElementById(id).classList.remove("hidden"); }
function closeModal(id) { document.getElementById(id).classList.add("hidden"); }

document.querySelectorAll(".modal-close").forEach((btn) =>
  btn.addEventListener("click", () => closeModal(btn.dataset.close))
);

// ---------------------------------------------------------------- key status
async function refreshKeyStatus() {
  const el = document.getElementById("key-status");
  const text = document.getElementById("key-status-text");
  try {
    const health = await apiGet("/health");
    if (health.has_api_key) {
      el.className = "key-status ok";
      text.textContent = "API key พร้อมใช้งาน";
    } else {
      el.className = "key-status bad";
      text.textContent = "ยังไม่ได้ตั้งค่า API key";
    }
  } catch (e) {
    el.className = "key-status bad";
    text.textContent = "เชื่อมต่อ backend ไม่ได้";
  }
}

// ---------------------------------------------------------------- models
async function loadModels(refresh = false) {
  const { models } = await apiGet(`/models${refresh ? "?refresh=true" : ""}`);
  state.models = models;
  const datalist = document.getElementById("model-options");
  datalist.innerHTML = "";
  const modelFilter = document.getElementById("dash-model-filter");
  modelFilter.innerHTML = '<option value="">ทุกโมเดล</option>';
  models.forEach((m) => {
    const opt = document.createElement("option");
    opt.value = m.id;
    opt.label = m.name;
    datalist.appendChild(opt);

    const fOpt = document.createElement("option");
    fOpt.value = m.id;
    fOpt.textContent = m.name;
    modelFilter.appendChild(fOpt);
  });

  const settings = await apiGet("/settings");
  if (settings.last_model && models.some((m) => m.id === settings.last_model)) {
    document.getElementById("model-search").value = settings.last_model;
    await selectModel(settings.last_model);
  } else if (models.length) {
    document.getElementById("model-search").value = models[0].id;
    await selectModel(models[0].id);
  }
}

async function selectModel(modelId) {
  state.selectedModel = modelId;
  const { params } = await apiGet(`/models/${encodeURIComponent(modelId)}/params`);
  state.paramSpec = params;
  buildParamForm(params);
}

function buildParamForm(spec) {
  const container = document.getElementById("param-form");
  container.innerHTML = "";
  state.paramValues = {};

  const addRow = (key, labelText, controlEl) => {
    const row = document.createElement("div");
    row.className = "param-row";
    const label = document.createElement("label");
    label.textContent = labelText;
    row.appendChild(label);
    row.appendChild(controlEl);
    container.appendChild(row);
  };

  if (spec.aspect_ratio) {
    const sel = document.createElement("select");
    spec.aspect_ratio.forEach((v) => {
      const o = document.createElement("option");
      o.value = v; o.textContent = v;
      sel.appendChild(o);
    });
    sel.onchange = () => (state.paramValues.aspect_ratio = sel.value);
    state.paramValues.aspect_ratio = spec.aspect_ratio[0];
    addRow("aspect_ratio", "อัตราส่วนภาพ", sel);
  }

  if (spec.size) {
    const sel = document.createElement("select");
    spec.size.forEach((v) => {
      const o = document.createElement("option");
      o.value = v; o.textContent = v;
      sel.appendChild(o);
    });
    sel.onchange = () => (state.paramValues.size = sel.value);
    state.paramValues.size = spec.size[0];
    addRow("size", "ขนาดภาพ", sel);
  }

  if (spec.quality) {
    const sel = document.createElement("select");
    spec.quality.forEach((v) => {
      const o = document.createElement("option");
      o.value = v; o.textContent = v;
      sel.appendChild(o);
    });
    sel.onchange = () => (state.paramValues.quality = sel.value);
    addRow("quality", "คุณภาพ", sel);
  }

  if (spec.steps) {
    const inp = document.createElement("input");
    inp.type = "number";
    inp.min = spec.steps.min; inp.max = spec.steps.max; inp.value = spec.steps.default;
    state.paramValues.steps = spec.steps.default;
    inp.oninput = () => (state.paramValues.steps = Number(inp.value));
    addRow("steps", `จำนวนขั้นตอน (${spec.steps.min}-${spec.steps.max})`, inp);
  }

  if (spec.seed) {
    const inp = document.createElement("input");
    inp.type = "number";
    inp.placeholder = "สุ่มอัตโนมัติ (เว้นว่างได้)";
    inp.oninput = () => {
      state.paramValues.seed = inp.value ? Number(inp.value) : undefined;
    };
    addRow("seed", "Seed", inp);
  }

  if (spec.n) {
    const inp = document.createElement("input");
    inp.type = "number";
    inp.min = spec.n.min; inp.max = spec.n.max; inp.value = spec.n.default;
    state.paramValues.n = spec.n.default;
    inp.oninput = () => (state.paramValues.n = Number(inp.value));
    addRow("n", `จำนวนภาพ (${spec.n.min}-${spec.n.max})`, inp);
  }
}

document.getElementById("model-search").addEventListener("change", (e) => selectModel(e.target.value));
document.getElementById("btn-refresh-models").addEventListener("click", () => loadModels(true));
document.getElementById("btn-add-model").addEventListener("click", () => openModal("modal-settings"));

// ---------------------------------------------------------------- generate
document.getElementById("btn-generate").addEventListener("click", async () => {
  const btn = document.getElementById("btn-generate");
  const statusEl = document.getElementById("generate-status");
  const prompt = document.getElementById("prompt").value.trim();
  if (!prompt) { statusEl.textContent = "กรุณาใส่ prompt ก่อน"; return; }
  if (!state.selectedModel) { statusEl.textContent = "กรุณาเลือกโมเดลก่อน"; return; }

  btn.disabled = true;
  statusEl.textContent = "กำลังสร้างภาพ...";
  try {
    const { images } = await apiSend("POST", "/generate", {
      model_id: state.selectedModel,
      prompt,
      params: state.paramValues,
    });
    statusEl.textContent = `สร้างสำเร็จ ${images.length} ภาพ`;
    renderPreview(images);
    loadHistory();
  } catch (e) {
    statusEl.textContent = "ผิดพลาด: " + e.message;
  } finally {
    btn.disabled = false;
  }
});

function renderPreview(records) {
  const grid = document.getElementById("preview-grid");
  grid.innerHTML = "";
  records.forEach((r) => grid.appendChild(makePreviewCard(r)));
}

function makePreviewCard(r) {
  const card = document.createElement("div");
  card.className = "preview-card";
  const img = document.createElement("img");
  img.src = `${API}/image/${r.id}`;
  img.loading = "lazy";
  const meta = document.createElement("div");
  meta.className = "pc-meta";
  meta.innerHTML = `<div>${r.model_id}</div><div class="pc-cost">${fmtCost(r.cost)}</div>`;
  card.appendChild(img);
  card.appendChild(meta);
  card.onclick = () => {
    document.getElementById("prompt").value = r.prompt;
  };
  return card;
}

// ---------------------------------------------------------------- history
async function loadHistory() {
  const { records } = await apiGet("/history");
  const list = document.getElementById("history-list");
  list.innerHTML = "";
  if (!records.length) {
    list.innerHTML = '<p class="muted small">ยังไม่มีประวัติการสร้างภาพ</p>';
    return;
  }
  records.forEach((r) => {
    const item = document.createElement("div");
    item.className = "history-item";
    item.innerHTML = `
      <img src="${API}/image/${r.id}?thumb=true" loading="lazy">
      <div class="hi-meta">
        <div class="hi-prompt">${r.prompt}</div>
        <div class="hi-model">${r.model_id}</div>
        <div class="hi-cost">${fmtCost(r.cost)}</div>
      </div>`;
    item.onclick = () => {
      document.getElementById("prompt").value = r.prompt;
      renderPreview([r]);
    };
    list.appendChild(item);
  });
}

document.getElementById("history-filter").addEventListener("input", async (e) => {
  const q = e.target.value.toLowerCase();
  document.querySelectorAll(".history-item").forEach((el) => {
    el.style.display = el.textContent.toLowerCase().includes(q) ? "flex" : "none";
  });
});

// ---------------------------------------------------------------- settings
document.getElementById("btn-settings").addEventListener("click", async () => {
  const settings = await apiGet("/settings");
  document.getElementById("input-api-key").placeholder = settings.masked_api_key || "sk-or-v1-...";
  document.getElementById("toggle-lan").checked = !!settings.lan_access;
  openModal("modal-settings");
});

document.getElementById("btn-save-key").addEventListener("click", async () => {
  const val = document.getElementById("input-api-key").value.trim();
  if (!val) return;
  await apiSend("POST", "/settings/api-key", { api_key: val });
  document.getElementById("input-api-key").value = "";
  refreshKeyStatus();
});

document.getElementById("btn-test-key").addEventListener("click", async () => {
  const result = document.getElementById("key-test-result");
  result.textContent = "กำลังทดสอบ...";
  try {
    const data = await apiSend("POST", "/settings/api-key/test");
    result.textContent = `ใช้งานได้ | เครดิตคงเหลือ: ${data.limit ?? "ไม่จำกัด"} | ใช้ไปแล้ว: ${data.usage ?? 0}`;
  } catch (e) {
    result.textContent = "ผิดพลาด: " + e.message;
  }
});

document.getElementById("btn-add-custom-model").addEventListener("click", async () => {
  const id = document.getElementById("input-custom-model-id").value.trim();
  if (!id) return;
  await apiSend("POST", "/settings/custom-model", { model_id: id });
  document.getElementById("input-custom-model-id").value = "";
  loadModels(false);
});

document.getElementById("toggle-lan").addEventListener("change", async (e) => {
  await apiSend("PATCH", "/settings", { lan_access: e.target.checked });
});

// ---------------------------------------------------------------- dashboard
document.getElementById("btn-dashboard").addEventListener("click", async () => {
  openModal("modal-dashboard");
  refreshDashboard();
});

document.getElementById("btn-dash-refresh").addEventListener("click", refreshDashboard);

async function refreshDashboard() {
  const from = document.getElementById("dash-from").value;
  const to = document.getElementById("dash-to").value;
  const modelId = document.getElementById("dash-model-filter").value;
  const qs = new URLSearchParams();
  if (from) qs.set("date_from", from);
  if (to) qs.set("date_to", to);
  if (modelId) qs.set("model_id", modelId);

  const summary = await apiGet("/dashboard/summary?" + qs.toString());
  document.getElementById("dash-total-cost").textContent = fmtCost(summary.total_cost);
  document.getElementById("dash-total-images").textContent = summary.total_images;

  const byModel = document.getElementById("dash-by-model");
  byModel.innerHTML = "";
  Object.entries(summary.by_model).forEach(([model, cost]) => {
    const row = document.createElement("div");
    row.className = "dbm-row";
    row.innerHTML = `<span>${model}</span><span class="dbm-cost">${fmtCost(cost)}</span>`;
    byModel.appendChild(row);
  });
}

document.getElementById("btn-dash-export").addEventListener("click", () => {
  window.open(API + "/dashboard/export.csv", "_blank");
});

// ---------------------------------------------------------------- boot
(async function init() {
  await refreshKeyStatus();
  await loadModels();
  await loadHistory();
})();
