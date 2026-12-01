function showAlert(el, message, type) {
  if (!el) return;
  el.textContent = message;
  el.className = `alert ${type === "success" ? "alert-success" : "alert-error"}`;
}

function formatError(data) {
  if (Array.isArray(data.errors) && data.errors.length > 0) {
    return data.errors.map((e) => `${e.field}: ${e.message}`).join(" | ");
  }
  return data.detail || "Request failed.";
}

document.addEventListener("DOMContentLoaded", () => {
  const loginForm = document.getElementById("login-form");
  if (loginForm) {
    loginForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const alertBox = document.getElementById("auth-alert");
      const payload = {
        username: document.getElementById("login-username").value,
        password: document.getElementById("login-password").value,
      };
      try {
        const res = await fetch("/api/auth/login", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        const data = await res.json();
        if (!res.ok) {
          showAlert(alertBox, formatError(data), "error");
          return;
        }
        showAlert(alertBox, `Authenticated as ${data.user.username} (${data.user.role}). Redirecting...`, "success");
        const dest = data.user.role === "admin" ? "/admin" : "/dashboard";
        window.location.assign(dest);
      } catch (_err) {
        showAlert(alertBox, "Network error while authenticating.", "error");
      }
    });
  }

  const registerForm = document.getElementById("register-form");
  if (registerForm) {
    registerForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const alertBox = document.getElementById("register-alert");
      const payload = {
        username: document.getElementById("reg-username").value,
        email: document.getElementById("reg-email").value,
        password: document.getElementById("reg-password").value,
      };
      try {
        const res = await fetch("/api/auth/register", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        const data = await res.json();
        if (!res.ok) {
          showAlert(alertBox, formatError(data), "error");
          return;
        }
        showAlert(alertBox, "Account created! Redirecting to login...", "success");
        setTimeout(() => window.location.assign("/login"), 800);
      } catch (_err) {
        showAlert(alertBox, "Network error while registering.", "error");
      }
    });
  }

  const createNoteForm = document.getElementById("create-note-form");
  if (createNoteForm) {
    createNoteForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const alertBox = document.getElementById("note-alert");
      const payload = {
        title: document.getElementById("note-title").value,
        classification: document.getElementById("note-classification").value,
        content: document.getElementById("note-content").value,
      };
      try {
        const res = await fetch("/api/resources", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        const data = await res.json();
        if (!res.ok) {
          showAlert(alertBox, formatError(data), "error");
          return;
        }
        window.location.reload();
      } catch (_err) {
        showAlert(alertBox, "Network error saving note.", "error");
      }
    });
  }

  document.querySelectorAll(".delete-note-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const id = btn.getAttribute("data-id");
      const res = await fetch(`/api/resources/${id}`, { method: "DELETE" });
      if (res.ok) {
        window.location.reload();
      }
    });
  });
});
