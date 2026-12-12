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

const state = {
  category: "all",
  restaurantId: "",
  veg: "all",
  maxPrice: 500,
  sort: "rating_desc",
  q: "",
};

const foodsById = new Map();
let qtyMap = new Map();
let currentFoods = [];

function syncQtyMap(cart) {
  qtyMap = new Map();
  for (const item of cart.items || []) {
    qtyMap.set(item.food_item_id, item.quantity);
  }
}

function renderGrid() {
  const grid = document.getElementById("menu-food-grid");
  const countEl = document.getElementById("showing-count");
  if (countEl) {
    countEl.textContent = `Showing ${currentFoods.length} dish${currentFoods.length === 1 ? "" : "es"}`;
  }
  if (!grid) return;
  if (!currentFoods.length) {
    grid.innerHTML = `<div class="empty-state" style="grid-column: 1 / -1;">No dishes matched your current filters. Try raising the max-price slider or clearing search.</div>`;
    return;
  }
  grid.innerHTML = currentFoods
    .map((f) => renderFoodCardHtml(f, qtyMap.get(f.id) || 0))
    .join("");
}

async function loadMenuFoods() {
  const params = new URLSearchParams();
  if (state.category && state.category !== "all") params.set("category", state.category);
  if (state.restaurantId) params.set("restaurant_id", state.restaurantId);
  if (state.veg && state.veg !== "all") params.set("veg", state.veg);
  if (state.maxPrice < 500) params.set("max_price", String(state.maxPrice));
  if (state.q.trim()) params.set("q", state.q.trim());
  params.set("sort", state.sort);

  try {
    const res = await apiRequest(`/api/foods?${params.toString()}`);
    currentFoods = res.foods || [];
    foodsById.clear();
    currentFoods.forEach((f) => foodsById.set(f.id, f));

    const dsaEl = document.getElementById("active-dsa-label");
    if (dsaEl && res.dsa_used) dsaEl.textContent = res.dsa_used;

    renderGrid();
  } catch (err) {
    showToast(err.message || "Error loading menu", "error");
  }
}

async function initMenu() {
  initParticles();
  renderNavbar("menu");
  renderFooter();

  const urlParams = new URLSearchParams(window.location.search);
  if (urlParams.get("category")) state.category = urlParams.get("category");
  if (urlParams.get("restaurant_id")) state.restaurantId = urlParams.get("restaurant_id");
  if (urlParams.get("q")) state.q = urlParams.get("q");

  const searchInput = document.getElementById("menu-search-input");
  const restSelect = document.getElementById("menu-restaurant-select");
  const sortSelect = document.getElementById("menu-sort-select");
  const priceSlider = document.getElementById("max-price-slider");
  const priceVal = document.getElementById("max-price-val");

  if (searchInput) searchInput.value = state.q;

  try {
    const [catRes, restRes, cart] = await Promise.all([
      apiRequest("/api/categories"),
      apiRequest("/api/restaurants"),
      fetchCartState(),
    ]);
    syncQtyMap(cart);

    const pillsBar = document.getElementById("menu-category-pills");
    if (pillsBar) {
      const cats = [{ name: "All", slug: "all" }, ...(catRes.categories || [])];
      pillsBar.innerHTML = cats
        .map(
          (c) => `
            <button class="cat-pill ${state.category === c.slug ? "active" : ""}" type="button" data-slug="${escapeHtml(c.slug)}">
              ${escapeHtml(c.name)}
            </button>
          `
        )
        .join("");

      pillsBar.addEventListener("click", (e) => {
        const btn = e.target.closest(".cat-pill");
        if (!btn) return;
        state.category = btn.dataset.slug;
        pillsBar.querySelectorAll(".cat-pill").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        loadMenuFoods();
      });
    }

    if (restSelect) {
      (restRes.restaurants || []).forEach((r) => {
        const opt = document.createElement("option");
        opt.value = String(r.id);
        opt.textContent = r.name;
        restSelect.appendChild(opt);
      });
      restSelect.value = state.restaurantId;
      restSelect.addEventListener("change", () => {
        state.restaurantId = restSelect.value;
        loadMenuFoods();
      });
    }
  } catch (err) {
    showToast(err.message || "Failed to initialize filters", "error");
  }

  let debounceTimer = null;
  if (searchInput) {
    searchInput.addEventListener("input", () => {
      clearTimeout(debounceTimer);
      debounceTimer = setTimeout(() => {
        state.q = searchInput.value;
        loadMenuFoods();
      }, 220);
    });
  }

  const vegGroup = document.getElementById("veg-toggle-group");
  if (vegGroup) {
    vegGroup.addEventListener("click", (e) => {
      const btn = e.target.closest(".veg-btn");
      if (!btn) return;
      state.veg = btn.dataset.veg;
      vegGroup.querySelectorAll(".veg-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      loadMenuFoods();
    });
  }

  if (sortSelect) {
    sortSelect.addEventListener("change", () => {
      state.sort = sortSelect.value;
      loadMenuFoods();
    });
  }

  if (priceSlider && priceVal) {
    priceSlider.addEventListener("input", () => {
      state.maxPrice = Number(priceSlider.value);
      priceVal.textContent = `₹${state.maxPrice}`;
    });
    priceSlider.addEventListener("change", loadMenuFoods);
  }

  const resetBtn = document.getElementById("reset-filters-btn");
  if (resetBtn) {
    resetBtn.addEventListener("click", () => {
      state.category = "all";
      state.restaurantId = "";
      state.veg = "all";
      state.maxPrice = 500;
      state.sort = "rating_desc";
      state.q = "";
      if (searchInput) searchInput.value = "";
      if (restSelect) restSelect.value = "";
      if (sortSelect) sortSelect.value = "rating_desc";
      if (priceSlider) priceSlider.value = "500";
      if (priceVal) priceVal.textContent = "₹500";
      document.querySelectorAll(".cat-pill").forEach((b) => {
        b.classList.toggle("active", b.dataset.slug === "all");
      });
      document.querySelectorAll(".veg-btn").forEach((b) => {
        b.classList.toggle("active", b.dataset.veg === "all");
      });
      loadMenuFoods();
    });
  }

  const grid = document.getElementById("menu-food-grid");
  bindFoodGridActions(grid, foodsById, (updatedCart) => {
    syncQtyMap(updatedCart);
    renderGrid();
  });

  loadMenuFoods();
}

initMenu();
