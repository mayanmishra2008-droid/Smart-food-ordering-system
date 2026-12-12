import { apiRequest, getSavedUser, getToken } from "./api.js";
import {
  clearAllCart,
  escapeHtml,
  fetchCartState,
  formatINR,
  initParticles,
  renderFooter,
  renderNavbar,
  showToast,
} from "./common.js";

let currentCart = null;

async function initCheckout() {
  initParticles();
  renderNavbar("cart");
  renderFooter();

  const user = getSavedUser();
  if (user) {
    const nameInput = document.getElementById("co-name");
    const phoneInput = document.getElementById("co-phone");
    if (nameInput && !nameInput.value) nameInput.value = user.full_name || "";
    if (phoneInput && !phoneInput.value) phoneInput.value = user.phone || "";
  }

  try {
    const [graphData, cart] = await Promise.all([
      apiRequest("/api/delivery/graph"),
      fetchCartState(),
    ]);
    currentCart = cart;

    const zoneSelect = document.getElementById("co-zone");
    if (zoneSelect) {
      zoneSelect.innerHTML = (graphData.customer_zones || [])
        .map(
          (z) =>
            `<option value="${escapeHtml(z.id)}">[${escapeHtml(z.id)}] ${escapeHtml(z.name)} — ${escapeHtml(z.area)}</option>`
        )
        .join("");
    }

    const summaryEl = document.getElementById("co-items-summary");
    const subEl = document.getElementById("co-subtotal");
    const delEl = document.getElementById("co-delivery");
    const totEl = document.getElementById("co-total");

    const items = cart.items || [];
    if (!items.length) {
      if (summaryEl) {
        summaryEl.innerHTML = `<div style="color: var(--text-secondary);">Your cart is empty. <a href="/menu.html" style="color: var(--accent-orange);">Browse dishes</a></div>`;
      }
      const btn = document.getElementById("place-order-btn");
      if (btn) btn.disabled = true;
    } else {
      if (summaryEl) {
        summaryEl.innerHTML = items
          .map(
            (i) => `
              <div class="summary-line">
                <span>${i.quantity}× ${escapeHtml(i.name)}</span>
                <span>${formatINR(i.line_total)}</span>
              </div>
            `
          )
          .join("");
      }
      if (subEl) subEl.textContent = formatINR(cart.subtotal);
      if (delEl) delEl.textContent = cart.delivery_fee === 0 ? "FREE" : formatINR(cart.delivery_fee);
      if (totEl) totEl.textContent = formatINR(cart.final_payable);
    }
  } catch (err) {
    showToast(err.message || "Failed to initialize checkout", "error");
  }

  // Highlight selected payment card
  const radios = document.querySelectorAll('input[name="payment_method"]');
  radios.forEach((r) => {
    r.addEventListener("change", () => {
      document.getElementById("pay-card-cod")?.classList.toggle("selected", r.value === "cod" && r.checked);
      document
        .getElementById("pay-card-sim")
        ?.classList.toggle("selected", r.value === "simulated_online" && r.checked);
    });
  });

  const form = document.getElementById("checkout-form");
  if (form) {
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (!currentCart || !currentCart.items || !currentCart.items.length) {
        showToast("Your cart is empty.", "error");
        return;
      }

      const btn = document.getElementById("place-order-btn");
      btn.disabled = true;
      btn.textContent = "Computing Dijkstra Route & Placing Order...";

      const method =
        document.querySelector('input[name="payment_method"]:checked')?.value || "cod";

      const payload = {
        customer_name: document.getElementById("co-name").value.trim(),
        customer_phone: document.getElementById("co-phone").value.trim(),
        delivery_zone_id: document.getElementById("co-zone").value,
        delivery_address: document.getElementById("co-address").value.trim(),
        instructions: document.getElementById("co-instructions").value.trim(),
        payment_method: method,
      };

      // If guest checkout (no JWT), pass items directly; if logged in, backend reads DB cart or items
      if (!getToken()) {
        payload.items = currentCart.items.map((i) => ({
          food_item_id: i.food_item_id,
          quantity: i.quantity,
        }));
      }

      try {
        const res = await apiRequest("/api/orders", {
          method: "POST",
          body: payload,
        });
        await clearAllCart();
        const code = res.order.order_code;
        showToast(`Order ${code} placed!`, "success");
        window.location.href = `/tracking.html?order_id=${encodeURIComponent(code)}`;
      } catch (err) {
        showToast(err.message || "Could not place order", "error");
        btn.disabled = false;
        btn.textContent = "Confirm & Place Order →";
      }
    });
  }
}

initCheckout();
