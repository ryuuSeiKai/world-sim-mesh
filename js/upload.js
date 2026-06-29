const CONFIG = {
  apiUrl: ""
};

export function createUploadModal() {
  const modal = document.createElement("div");
  modal.id = "upload-modal";
  modal.style.cssText = `
    display:none; position:fixed; top:0; left:0; right:0; bottom:0;
    background:rgba(0,0,0,0.7); z-index:1000;
    align-items:center; justify-content:center;
  `;
  modal.innerHTML = `
    <div style="background:rgba(30,41,59,0.95); backdrop-filter:blur(12px); border:1px solid rgba(255,255,255,0.1); border-radius:16px; padding:32px; width:400px; max-width:90vw; color:#f8fafc; font-family:system-ui,sans-serif;">
      <h3 style="margin:0 0 16px 0; font-size:18px; color:#06b6d4;">Upload Photo to Voxelize</h3>
      <div id="upload-preview-area" style="margin-bottom:16px; text-align:center;">
        <img id="upload-preview-img" style="max-width:100%; max-height:200px; border-radius:8px; display:none;" />
        <div id="upload-placeholder" style="padding:40px; border:2px dashed rgba(255,255,255,0.2); border-radius:8px; cursor:pointer;">
          Click to select an image
        </div>
      </div>
      <input type="file" id="upload-file-input" accept="image/png,image/jpeg" style="display:none;" />
      <div style="margin-bottom:16px;">
        <label style="font-size:13px; color:#94a3b8; display:block; margin-bottom:6px;">AI Provider</label>
        <select id="upload-provider" style="width:100%; padding:8px; border-radius:6px; background:#1e293b; border:1px solid rgba(255,255,255,0.1); color:#f8fafc;">
          <option value="triposr">TripoSR (local)</option>
          <option value="tripo3d">Tripo3D (cloud)</option>
          <option value="meshy">Meshy (cloud)</option>
        </select>
      </div>
      <div id="upload-error" style="display:none; padding:10px; background:rgba(239,68,68,0.2); border-radius:6px; color:#fca5a5; font-size:13px; margin-bottom:12px;"></div>
      <div id="upload-loading" style="display:none; text-align:center; padding:20px;">
        <div style="font-size:14px; color:#94a3b8;" id="upload-loading-text">Generating 3D mesh...</div>
      </div>
      <div id="upload-actions" style="display:flex; gap:8px;">
        <button id="upload-cancel-btn" style="flex:1; padding:10px; border-radius:6px; background:rgba(255,255,255,0.1); border:1px solid rgba(255,255,255,0.1); color:#f8fafc; cursor:pointer;">Cancel</button>
        <button id="upload-submit-btn" style="flex:1; padding:10px; border-radius:6px; background:#06b6d4; border:none; color:#0f172a; font-weight:600; cursor:pointer;" disabled>Voxelize</button>
      </div>
    </div>
  `;
  document.body.appendChild(modal);
  return modal;
}

export function initUpload(onItemReady) {
  const modal = createUploadModal();
  const fileInput = document.getElementById("upload-file-input");
  const previewImg = document.getElementById("upload-preview-img");
  const placeholder = document.getElementById("upload-placeholder");
  const submitBtn = document.getElementById("upload-submit-btn");
  const cancelBtn = document.getElementById("upload-cancel-btn");
  const errorEl = document.getElementById("upload-error");
  const loadingEl = document.getElementById("upload-loading");
  const loadingText = document.getElementById("upload-loading-text");
  const actionsEl = document.getElementById("upload-actions");
  const providerSelect = document.getElementById("upload-provider");

  let selectedFile = null;

  function show() { modal.style.display = "flex"; reset(); }
  function hide() { modal.style.display = "none"; reset(); }

  function reset() {
    selectedFile = null;
    previewImg.style.display = "none";
    placeholder.style.display = "block";
    submitBtn.disabled = true;
    errorEl.style.display = "none";
    loadingEl.style.display = "none";
    actionsEl.style.display = "flex";
    fileInput.value = "";
  }

  function showError(msg) {
    errorEl.textContent = msg;
    errorEl.style.display = "block";
    loadingEl.style.display = "none";
    actionsEl.style.display = "flex";
  }

  placeholder.addEventListener("click", () => fileInput.click());
  previewImg.addEventListener("click", () => fileInput.click());

  fileInput.addEventListener("change", (e) => {
    const file = e.target.files[0];
    if (!file) return;
    selectedFile = file;
    const reader = new FileReader();
    reader.onload = (ev) => {
      previewImg.src = ev.target.result;
      previewImg.style.display = "block";
      placeholder.style.display = "none";
      submitBtn.disabled = false;
    };
    reader.readAsDataURL(file);
  });

  cancelBtn.addEventListener("click", hide);
  modal.addEventListener("click", (e) => { if (e.target === modal) hide(); });

  submitBtn.addEventListener("click", async () => {
    if (!selectedFile) return;
    errorEl.style.display = "none";
    loadingEl.style.display = "block";
    actionsEl.style.display = "none";
    loadingText.textContent = "Generating 3D mesh...";

    try {
      const formData = new FormData();
      formData.append("image", selectedFile);
      formData.append("provider", providerSelect.value);
      formData.append("resolution", "16");

      const resp = await fetch(`${CONFIG.apiUrl}/api/voxelize`, { method: "POST", body: formData });
      if (!resp.ok) throw new Error("Server error: " + resp.status);
      const { job_id } = await resp.json();

      let attempts = 0;
      const maxAttempts = 60;
      while (attempts < maxAttempts) {
        await new Promise(r => setTimeout(r, 3000));
        attempts++;
        const statusResp = await fetch(`${CONFIG.apiUrl}/api/jobs/${job_id}`);
        const job = await statusResp.json();
        if (job.status === "done") {
          loadingText.textContent = "Done!";
          hide();
          onItemReady(job.result);
          return;
        } else if (job.status === "failed") {
          showError(`Mesh generation failed: ${job.error}. Try a different photo.`);
          return;
        } else {
          loadingText.textContent = `Processing... (${attempts * 3}s)`;
        }
      }
      showError("Generation is taking too long. Try a simpler image.");
    } catch (e) {
      if (e.message.includes("Failed to fetch") || e.message.includes("NetworkError")) {
        showError("Server unreachable. Is the Docker container running?");
      } else {
        showError(e.message);
      }
    }
  });

  return { show, hide };
}
