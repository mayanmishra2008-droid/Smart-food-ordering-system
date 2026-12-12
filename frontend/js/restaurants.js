import { apiRequest } from "./api.js";
import { escapeHtml, initParticles, renderFooter, renderNavbar, showToast } from "./common.js";

async function loadRestaurants(query = "") {
  const url = query.trim()
    ? `/api/restaurants?q=${encodeURIComponent(query.trim())}`
    : "/api/restaurants";
  try {
    const res = await apiRequest(url);
    const list = res.restaurants || [];
    const grid = document.getElementById("restaurants-grid");
    const badge = document.getElementById("rest-count-badge");
    const dsaTag = document.getElementById("rest-dsa-tag");
    if (badge) badge.textContent = `${list.length} Restaurant${list.length === 1 ? "" : "s"}`;
    if (dsaTag && res.dsa_used) dsaTag.textContent = res.dsa_used;

    if (!grid) return;
    if (!list.length) {
      grid.innerHTML = `<div class="empty-state" style="grid-column: 1 / -1;">No Haldwani restaurants matched "${escapeHtml(query)}".</div>`;
      return;
    }

    grid.innerHTML = list
      .map(
        (r) => `
          <article class="restaurant-card">
            <div class="restaurant-thumb">
              <img src="${escapeHtml(r.image_url || "/assets/images/north-indian.png")}" alt="${escapeHtml(r.name)}" loading="lazy" />
              <span class="badge-top-left">Graph Hub ${escapeHtml(r.graph_node_id)}</span>
              <span class="badge-bestseller">★ ${Number(r.rating).toFixed(1)}</span>
            </div>
            <div class="restaurant-body">
              <h3 style="font-size: 1.15rem; font-weight: 700;">${escapeHtml(r.name)}</h3>
              <div style="color: var(--accent-amber); font-size: 0.85rem; font-weight: 600;">${escapeHtml(r.cuisine)}</div>
              <p style="color: var(--text-secondary); font-size: 0.86rem; flex: 1;">${escapeHtml(r.description)}</p>
              <div style="font-size: 0.82rem; color: var(--text-muted);">📍 ${escapeHtml(r.address)}</div>
              <div style="font-size: 0.82rem; color: var(--text-muted);">⏱ Avg Prep: ${r.prep_time_min} min • ☎ ${escapeHtml(r.phone)}</div>
              <div style="display: flex; gap: 10px; margin-top: 10px;">
                <a class="btn btn-primary btn-sm" style="flex: 1;" href="/menu.html?restaurant_id=${r.id}">View Menu →</a>
                <a class="btn btn-secondary btn-sm" href="/delivery.html?restaurant_id=${r.id}">Route</a>
              </div>
            </div>
          </article>
        `
      )
      .join("");
  } catch (err) {
    showToast(err.message || "Failed to load restaurants", "error");
  }
}

initParticles();
renderNavbar("restaurants");
renderFooter();

const input = document.getElementById("rest-search-input");
let timer = null;
if (input) {
  input.addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(() => loadRestaurants(input.value), 200);
  });
}

loadRestaurants();
