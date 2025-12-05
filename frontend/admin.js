// UPDATED frontend/admin.js for new dark UI + sidebar
const apiBase = "http://127.0.0.1:8000";

// Get all elements from new admin.html structure
const uploadBtn = document.getElementById("uploadBtn");
const photoFiles = document.getElementById("photoFiles");
const cleanBtn = document.getElementById("cleanBtn");
const studentsBtn = document.getElementById("studentsBtn");
const studentsList = document.getElementById("studentsList");
const downloadBtn2 = document.getElementById("downloadBtn2");
const statusAdmin = document.getElementById("statusAdmin");

// helper to update top-right status text
function setStatus(msg, temp = false) {
  if (statusAdmin) statusAdmin.textContent = msg;
  console.log("[Admin Status] " + msg);

  if (temp) {
    setTimeout(() => {
      statusAdmin.textContent = "Ready";
    }, 2500);
  }
}

// Upload photos
uploadBtn.addEventListener("click", async () => {
  const files = photoFiles.files;

  if (!files || files.length === 0) {
    alert("Select files first");
    return;
  }

  setStatus(`Uploading ${files.length} file(s)...`);
  uploadBtn.disabled = true;

  let uploaded = 0;

  for (let f of files) {
    const fd = new FormData();
    fd.append("file", f);

    try {
      const res = await fetch(apiBase + "/upload_photo", {
        method: "POST",
        body: fd
      });

      if (!res.ok) {
        console.error("Upload error:", res.status, await res.text());
        continue;
      }

      const json = await res.json();
      console.log("Uploaded:", json);
      uploaded++;

    } catch (err) {
      console.error("Upload failed:", err);
    }
  }

  setStatus(`Upload complete (${uploaded}/${files.length})`, true);
  uploadBtn.disabled = false;
});

// Clean Photos
cleanBtn.addEventListener("click", async () => {
  cleanBtn.disabled = true;
  setStatus("Cleaning photos...");

  try {
    const res = await fetch(apiBase + "/clean_photos", { method: "POST" });
    const json = await res.json();
    console.log("Clean result:", json);

    alert(`Cleaned: ${json.processed.length} files`);
    setStatus("Clean complete", true);

  } catch (err) {
    console.error(err);
    setStatus("Clean failed", true);

  } finally {
    cleanBtn.disabled = false;
  }
});

// List Students
studentsBtn.addEventListener("click", async () => {
  setStatus("Fetching student list...");
  studentsList.innerHTML = "";

  try {
    const res = await fetch(apiBase + "/students");
    const json = await res.json();

    if (json.students.length === 0) {
      studentsList.innerHTML = `<div class="small">No students found</div>`;
      setStatus("No students", true);
      return;
    }

    json.students.forEach(name => {
      const div = document.createElement("div");
      div.className = "item";
      div.textContent = name;
      studentsList.appendChild(div);
    });

    setStatus(`Found ${json.students.length} students`, true);

  } catch (err) {
    console.error(err);
    setStatus("List failed", true);
  }
});

// Download attendance CSV
downloadBtn2.addEventListener("click", () => {
  window.open(apiBase + "/download_attendance", "_blank");
});
