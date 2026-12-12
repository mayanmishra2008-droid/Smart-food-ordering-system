import { apiRequest, saveAuthSession } from "./api.js";
import {
  initParticles,
  renderFooter,
  renderNavbar,
  showToast,
  syncGuestCartOnLogin,
} from "./common.js";

initParticles();
renderNavbar("");
renderFooter();

const loginForm = document.getElementById("login-form");
if (loginForm) {
  loginForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = document.getElementById("login-submit-btn");
    btn.disabled = true;
    btn.textContent = "Signing in...";

    try {
      const data = await apiRequest("/api/auth/login", {
        method: "POST",
        body: {
          email: document.getElementById("login-email").value.trim(),
          password: document.getElementById("login-password").value,
        },
      });
      saveAuthSession(data.access_token, data.user);
      await syncGuestCartOnLogin();
      showToast(`Welcome back, ${data.user.full_name}!`, "success");
      window.location.href = data.user.role === "admin" ? "/admin.html" : "/menu.html";
    } catch (err) {
      showToast(err.message || "Login failed", "error");
      btn.disabled = false;
      btn.textContent = "Login with JWT →";
    }
  });
}

const regForm = document.getElementById("register-form");
if (regForm) {
  regForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = document.getElementById("reg-submit-btn");
    btn.disabled = true;
    btn.textContent = "Creating account...";

    try {
      const data = await apiRequest("/api/auth/register", {
        method: "POST",
        body: {
          full_name: document.getElementById("reg-name").value.trim(),
          email: document.getElementById("reg-email").value.trim(),
          phone: document.getElementById("reg-phone").value.trim(),
          password: document.getElementById("reg-password").value,
        },
      });
      saveAuthSession(data.access_token, data.user);
      await syncGuestCartOnLogin();
      showToast("Account created! Welcome to SmartBite.", "success");
      window.location.href = "/menu.html";
    } catch (err) {
      showToast(err.message || "Registration failed", "error");
      btn.disabled = false;
      btn.textContent = "Create Account →";
    }
  });
}
