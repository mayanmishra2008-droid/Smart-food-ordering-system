import { apiRequest, getSavedUser, getToken, saveAuthSession } from "./api.js";
import {
  escapeHtml,
  formatINR,
  initParticles,
  renderFooter,
  renderNavbar,
  showToast,
} from "./common.js";

const ORDER_STATUSES = [
  "Order Placed",
  "Confirmed",
  "Preparing",
  "Out for Delivery",
  "Delivered",
];

let cachedFoods = [];
let cachedCategories = [];

function showGate(showLogin) {
  document.getElementById("admin-login-gate").style.display = showLogin ? "block" : "none";
  document.getElementById("admin-dashboard").style.display = showLogin ? "none" : "block";
}

function renderStats(overview) {
  const m = overview.metrics;
  const t = overview.dsa_telemetry;
  document.getElementById("admin-dsa-telemetry").textContent =
    `Queue: ${t.fifo_queue_size} | Order HashMap: ${t.order_hashmap_size} | Food HashMap: ${t.food_hashmap_size} | Graph: ${t.graph_nodes}V/${t.graph_edges}E`;

  document.getElementById("admin-stats-grid").innerHTML = `
    <div class="stat-card">
      <div class="stat-label">Total Orders</div>
      <div class="stat-value">${m.total_orders}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">FIFO Queue Size</div>
      <div class="stat-value">${m.queue_length}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Total Revenue</div>
      <div class="stat-value">${formatINR(m.total_revenue)}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Menu Dishes</div>
      <div class="stat-value">${m.total_dishes}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Categories</div>
      <div class="stat-value">${m.total_categories}</div>
    </div>
  `;
}

function renderQueue(queue) {
  const el = document.getElementById("admin-queue-list");
  if (!queue.length) {
    el.innerHTML = `<div style="color: var(--text-secondary); padding: 12px 0;">FIFO Queue is currently empty. New checkout orders will enqueue automatically here.</div>`;
    return;
  }
  el.innerHTML = queue
    .map(
      (q, idx) => `
        <div class="queue-node-card">
          <div style="display: flex; justify-content: space-between; margin-bottom: 6px;">
            <strong style="color: var(--accent-gold);">${escapeHtml(q.order_code)}</strong>
            <span class="dsa-tag">${idx === 0 ? "HEAD (Next)" : `#${idx + 1}`}</span>
          </div>
          <div style="font-size: 0.86rem; font-weight: 600;">${escapeHtml(q.customer_name)}</div>
          <div style="font-size: 0.8rem; color: var(--text-secondary);">${escapeHtml(q.restaurant_name)} → Zone ${escapeHtml(q.delivery_zone_id)}</div>
          <div style="font-size: 0.84rem; margin-top: 6px; font-weight: 700;">${formatINR(q.total_amount)}</div>
        </div>
      `
    )
    .join("");
}

function renderOrdersTable(orders) {
  const tbody = document.getElementById("admin-orders-tbody");
  tbody.innerHTML = orders
    .map((o) => {
      const itemsText = (o.items || []).map((i) => `${i.quantity}× ${escapeHtml(i.name)}`).join(", ");
      const routeText = o.delivery
        ? `${o.delivery.origin_node}→${o.delivery.destination_node} (${o.delivery.distance_km} km, ${o.delivery.eta_minutes}m)`
        : "—";
      const optionsHtml = ORDER_STATUSES.map(
        (s) => `<option value="${s}" ${o.status === s ? "selected" : ""}>${s}</option>`
      ).join("");

      return `
        <tr>
          <td>
            <strong>${escapeHtml(o.order_code)}</strong>
            <div style="font-size: 0.76rem; color: var(--text-muted);">${o.queue_position ? `Queued #${o.queue_position}` : "Dequeued"}</div>
          </td>
          <td>
            <div><strong>${escapeHtml(o.customer_name)}</strong> (${escapeHtml(o.customer_phone)})</div>
            <div style="font-size: 0.8rem; color: var(--text-secondary);">${escapeHtml(o.delivery_address)}</div>
          </td>
          <td>
            <div>${escapeHtml(o.restaurant_name)}</div>
            <div style="font-size: 0.78rem; color: var(--accent-gold);">${escapeHtml(routeText)}</div>
          </td>
          <td>
            <div style="font-size: 0.82rem;">${itemsText}</div>
            <strong>${formatINR(o.total_amount)}</strong>
          </td>
          <td>
            <span style="font-size: 0.8rem;">${escapeHtml(o.payment?.method || "cod")} (${escapeHtml(o.payment?.status || "")})</span>
          </td>
          <td>
            <select class="select order-status-select" data-order-id="${o.id}" style="min-width: 155px; padding: 6px 10px;">
              ${optionsHtml}
            </select>
          </td>
        </tr>
      `;
    })
    .join("");
}

function renderFoodsTable(foods) {
  cachedFoods = foods;
  const tbody = document.getElementById("admin-foods-tbody");
  tbody.innerHTML = foods
    .map(
      (f) => `
        <tr>
          <td>#${f.id}</td>
          <td>
            <strong>${escapeHtml(f.name)}</strong>
            <div style="font-size: 0.78rem; color: var(--text-muted);">${escapeHtml(f.description)}</div>
          </td>
          <td>${escapeHtml(f.restaurant_name)}</td>
          <td>${escapeHtml(f.category_name)}</td>
          <td><strong>${formatINR(f.price)}</strong></td>
          <td>${f.is_veg ? "Veg" : "Non-Veg"}</td>
          <td style="white-space: nowrap;">
            <button class="btn btn-secondary btn-sm edit-food-btn" type="button" data-id="${f.id}">Edit</button>
            <button class="btn btn-danger btn-sm del-food-btn" type="button" data-id="${f.id}">Delete</button>
          </td>
        </tr>
      `
    )
    .join("");
}

function renderCategoriesTable(categories) {
  cachedCategories = categories;
  const tbody = document.getElementById("admin-cats-tbody");
  tbody.innerHTML = categories
    .map(
      (c) => `
        <tr>
          <td>#${c.id}</td>
          <td><strong>${escapeHtml(c.name)}</strong></td>
          <td><code>${escapeHtml(c.slug)}</code></td>
          <td>${escapeHtml(c.description)}</td>
          <td style="white-space: nowrap;">
            <button class="btn btn-secondary btn-sm edit-cat-btn" type="button" data-id="${c.id}">Edit</button>
            <button class="btn btn-danger btn-sm del-cat-btn" type="button" data-id="${c.id}">Delete</button>
          </td>
        </tr>
      `
    )
    .join("");
}

async function loadAdminData() {
  try {
    const [overview, queueRes, ordersRes, foodsRes, catsRes, restsRes] = await Promise.all([
      apiRequest("/api/admin/overview"),
      apiRequest("/api/admin/queue"),
      apiRequest("/api/admin/orders"),
      apiRequest("/api/admin/foods"),
      apiRequest("/api/categories"),
      apiRequest("/api/restaurants"),
    ]);

    renderStats(overview);
    renderQueue(queueRes.queue || []);
    renderOrdersTable(ordersRes.orders || []);
    renderFoodsTable(foodsRes.foods || []);
    renderCategoriesTable(catsRes.categories || []);

    const restSel = document.getElementById("food-restaurant");
    if (restSel) {
      restSel.innerHTML = (restsRes.restaurants || [])
        .map((r) => `<option value="${r.id}">${escapeHtml(r.name)}</option>`)
        .join("");
    }
    const catSel = document.getElementById("food-category");
    if (catSel) {
      catSel.innerHTML = (catsRes.categories || [])
        .map((c) => `<option value="${c.id}">${escapeHtml(c.name)}</option>`)
        .join("");
    }
  } catch (err) {
    if (err.status === 401 || err.status === 403) {
      showGate(true);
    } else {
      showToast(err.message || "Error loading admin data", "error");
    }
  }
}

function resetFoodForm() {
  document.getElementById("edit-food-id").value = "";
  document.getElementById("admin-food-form").reset();
  document.getElementById("food-form-heading").textContent = "Add New Food Item";
  document.getElementById("food-save-btn").textContent = "Add Food Item";
  document.getElementById("food-cancel-edit").style.display = "none";
}

function resetCategoryForm() {
  document.getElementById("edit-cat-id").value = "";
  document.getElementById("admin-cat-form").reset();
  document.getElementById("cat-form-heading").textContent = "Add New Category";
  document.getElementById("cat-save-btn").textContent = "Add Category";
  document.getElementById("cat-cancel-edit").style.display = "none";
}

function initAdmin() {
  initParticles();
  renderNavbar("admin");
  renderFooter();

  const user = getSavedUser();
  if (getToken() && user && user.role === "admin") {
    showGate(false);
    loadAdminData();
  } else {
    showGate(true);
  }

  document.getElementById("admin-login-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const data = await apiRequest("/api/auth/login", {
        method: "POST",
        body: {
          email: document.getElementById("admin-email").value.trim(),
          password: document.getElementById("admin-password").value,
        },
      });
      if (data.user.role !== "admin") {
        showToast("This account does not have administrator privileges.", "error");
        return;
      }
      saveAuthSession(data.access_token, data.user);
      renderNavbar("admin");
      showGate(false);
      showToast("Signed in as Administrator.", "success");
      loadAdminData();
    } catch (err) {
      showToast(err.message || "Admin login failed", "error");
    }
  });

  document.getElementById("admin-refresh-btn")?.addEventListener("click", loadAdminData);

  document.getElementById("dequeue-next-btn")?.addEventListener("click", async () => {
    try {
      const res = await apiRequest("/api/admin/queue/dequeue", { method: "POST" });
      showToast(
        `Dequeued ${res.processed_order.order_code} → Status: ${res.processed_order.status}`,
        "success"
      );
      loadAdminData();
    } catch (err) {
      showToast(err.message || "Queue is empty", "error");
    }
  });

  // Tabs
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      const tab = btn.dataset.tab;
      document.querySelectorAll(".tab-panel").forEach((panel) => {
        panel.style.display = panel.id === `tab-${tab}` ? "block" : "none";
      });
    });
  });

  // Order status update
  document.getElementById("admin-orders-tbody")?.addEventListener("change", async (e) => {
    const sel = e.target.closest(".order-status-select");
    if (!sel) return;
    try {
      await apiRequest(`/api/admin/orders/${sel.dataset.orderId}/status`, {
        method: "PATCH",
        body: { status: sel.value },
      });
      showToast(`Order status updated to ${sel.value}`, "success");
      loadAdminData();
    } catch (err) {
      showToast(err.message || "Could not update order status", "error");
    }
  });

  // Food Add / Edit
  document.getElementById("admin-food-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const editId = document.getElementById("edit-food-id").value;
    const payload = {
      name: document.getElementById("food-name").value.trim(),
      price: Number(document.getElementById("food-price").value),
      restaurant_id: Number(document.getElementById("food-restaurant").value),
      category_id: Number(document.getElementById("food-category").value),
      prep_time_min: Number(document.getElementById("food-prep").value),
      is_veg: document.getElementById("food-veg").value === "true",
      description: document.getElementById("food-desc").value.trim(),
      is_bestseller: document.getElementById("food-bestseller").checked,
    };

    try {
      if (editId) {
        await apiRequest(`/api/admin/foods/${editId}`, { method: "PUT", body: payload });
        showToast("Dish updated successfully", "success");
      } else {
        await apiRequest("/api/admin/foods", { method: "POST", body: payload });
        showToast("Dish created successfully", "success");
      }
      resetFoodForm();
      loadAdminData();
    } catch (err) {
      showToast(err.message || "Could not save food item", "error");
    }
  });

  document.getElementById("food-cancel-edit")?.addEventListener("click", resetFoodForm);

  document.getElementById("admin-foods-tbody")?.addEventListener("click", async (e) => {
    const editBtn = e.target.closest(".edit-food-btn");
    const delBtn = e.target.closest(".del-food-btn");

    if (editBtn) {
      const f = cachedFoods.find((x) => x.id === Number(editBtn.dataset.id));
      if (!f) return;
      document.getElementById("edit-food-id").value = String(f.id);
      document.getElementById("food-name").value = f.name;
      document.getElementById("food-price").value = String(f.price);
      document.getElementById("food-restaurant").value = String(f.restaurant_id);
      document.getElementById("food-category").value = String(f.category_id);
      document.getElementById("food-prep").value = String(f.prep_time_min);
      document.getElementById("food-veg").value = f.is_veg ? "true" : "false";
      document.getElementById("food-desc").value = f.description;
      document.getElementById("food-bestseller").checked = Boolean(f.is_bestseller);
      document.getElementById("food-form-heading").textContent = `Edit Dish #${f.id}`;
      document.getElementById("food-save-btn").textContent = "Update Food Item";
      document.getElementById("food-cancel-edit").style.display = "inline-flex";
      window.scrollTo({ top: 320, behavior: "smooth" });
    } else if (delBtn) {
      try {
        await apiRequest(`/api/admin/foods/${delBtn.dataset.id}`, { method: "DELETE" });
        showToast("Dish deleted", "info");
        loadAdminData();
      } catch (err) {
        showToast(err.message || "Could not delete dish", "error");
      }
    }
  });

  // Category Add / Edit / Delete
  document.getElementById("admin-cat-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const editId = document.getElementById("edit-cat-id").value;
    const payload = {
      name: document.getElementById("cat-name").value.trim(),
      display_order: Number(document.getElementById("cat-order").value),
      description: document.getElementById("cat-desc").value.trim(),
    };
    try {
      if (editId) {
        await apiRequest(`/api/admin/categories/${editId}`, { method: "PUT", body: payload });
        showToast("Category updated", "success");
      } else {
        await apiRequest("/api/admin/categories", { method: "POST", body: payload });
        showToast("Category created", "success");
      }
      resetCategoryForm();
      loadAdminData();
    } catch (err) {
      showToast(err.message || "Could not save category", "error");
    }
  });

  document.getElementById("cat-cancel-edit")?.addEventListener("click", resetCategoryForm);

  document.getElementById("admin-cats-tbody")?.addEventListener("click", async (e) => {
    const editBtn = e.target.closest(".edit-cat-btn");
    const delBtn = e.target.closest(".del-cat-btn");

    if (editBtn) {
      const c = cachedCategories.find((x) => x.id === Number(editBtn.dataset.id));
      if (!c) return;
      document.getElementById("edit-cat-id").value = String(c.id);
      document.getElementById("cat-name").value = c.name;
      document.getElementById("cat-order").value = String(c.display_order);
      document.getElementById("cat-desc").value = c.description;
      document.getElementById("cat-form-heading").textContent = `Edit Category #${c.id}`;
      document.getElementById("cat-save-btn").textContent = "Update Category";
      document.getElementById("cat-cancel-edit").style.display = "inline-flex";
    } else if (delBtn) {
      try {
        await apiRequest(`/api/admin/categories/${delBtn.dataset.id}`, { method: "DELETE" });
        showToast("Category deleted", "info");
        loadAdminData();
      } catch (err) {
        showToast(err.message || "Could not delete category", "error");
      }
    }
  });
}

initAdmin();
