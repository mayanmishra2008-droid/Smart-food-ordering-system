import { apiRequest } from "./api.js";
import {
  bindFoodGridActions,
  escapeHtml,
  fetchCartState,
  initParticles,
  renderFoodCardHtml,
  renderFooter,
  renderNavbar,
  showToast,
} from "./common.js";

const CATEGORY_ICONS = {
  kumaoni: "🏔️",
  "north-indian": "🍛",
  chinese: "🥟",
  "pizza-burgers": "🍕",
  desserts: "🍫",
  beverages: "☕",
  snacks: "🍟",
  healthy: "🥗",
};

const foodsById = new Map();
let qtyMap = new Map();

function syncQtyMap(cart) {
  qtyMap = new Map();
  for (const item of cart.items || []) {
    qtyMap.set(item.food_item_id, item.quantity);
  }
}

function renderBestsellers(foods) {
  const grid = document.getElementById("home-bestsellers");
  if (!grid) return;
  if (!foods.length) {
    grid.innerHTML = `<div class="empty-state">No bestselling dishes available right now.</div>`;
    return;
  }
  grid.innerHTML = foods.map((f) => renderFoodCardHtml(f, qtyMap.get(f.id) || 0)).join("");
}

async function initHome() {
  initParticles();
  renderNavbar("home");
  renderFooter();

  const searchForm = document.getElementById("hero-search-form");
  const searchInput = document.getElementById("hero-search-input");
  if (searchForm) {
    searchForm.addEventListener("submit", (e) => {
      e.preventDefault();
      const q = (searchInput.value || "").trim();
      window.location.href = q ? `/menu.html?q=${encodeURIComponent(q)}` : "/menu.html";
    });
  }

  try {
    const [catRes, bestRes, restRes, cart] = await Promise.all([
      apiRequest("/api/categories"),
      apiRequest("/api/foods?bestsellers=true&sort=rating_desc"),
      apiRequest("/api/restaurants?top=true"),
      fetchCartState(),
    ]);

    syncQtyMap(cart);

    const catGrid = document.getElementById("home-categories");
    if (catGrid) {
      catGrid.innerHTML = catRes.categories
        .map(
          (c) => `
            <a class="category-tile" href="/menu.html?category=${encodeURIComponent(c.slug)}">
              <div class="category-emoji">${CATEGORY_ICONS[c.slug] || "🍽️"}</div>
              <div class="category-name">${escapeHtml(c.name)}</div>
            </a>
          `
        )
        .join("");
    }

    const bestFoods = bestRes.foods || [];
    foodsById.clear();
    bestFoods.forEach((f) => foodsById.set(f.id, f));
    renderBestsellers(bestFoods);

    const grid = document.getElementById("home-bestsellers");
    bindFoodGridActions(grid, foodsById, (updatedCart) => {
      syncQtyMap(updatedCart);
      renderBestsellers(bestFoods);
    });

    const rests = restRes.restaurants || [];
    const restGrid = document.getElementById("home-restaurants");
    if (restGrid) {
      restGrid.innerHTML = rests
        .map(
          (r) => `
            <article class="restaurant-card">
              <div class="restaurant-thumb">
                <img src="${escapeHtml(r.image_url || "/assets/images/north-indian.png")}" alt="${escapeHtml(r.name)}" loading="lazy" />
                <span class="badge-top-left">Node ${escapeHtml(r.graph_node_id)}</span>
                <span class="badge-bestseller">★ ${Number(r.rating).toFixed(1)}</span>
              </div>
              <div class="restaurant-body">
                <h3 style="font-size: 1.12rem; font-weight: 700;">${escapeHtml(r.name)}</h3>
                <div style="font-size: 0.84rem; color: var(--accent-amber); font-weight: 600;">${escapeHtml(r.cuisine)}</div>
                <p style="font-size: 0.85rem; color: var(--text-secondary); flex: 1;">${escapeHtml(r.description)}</p>
                <div style="font-size: 0.8rem; color: var(--text-muted);">📍 ${escapeHtml(r.address)} • ${r.prep_time_min} min</div>
                <a class="btn btn-primary btn-sm" style="margin-top: 8px;" href="/menu.html?restaurant_id=${r.id}">View Menu →</a>
              </div>
            </article>
          `
        )
        .join("");
    }

    if (rests.length > 0) {
      const top = rests[0];
      const nameEl = document.getElementById("hero-highlight-name");
      const metaEl = document.getElementById("hero-highlight-meta");
      if (nameEl) nameEl.textContent = `${top.name} • ★ ${Number(top.rating).toFixed(1)}`;
      if (metaEl) metaEl.textContent = `${top.address} (${top.graph_node_id})`;
    }
  } catch (err) {
    showToast(err.message || "Failed to load home data", "error");
  }
}

initHome();
