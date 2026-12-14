/**
 * Shared UI shell: Navbar, Footer, Floating Particles, Toast notifications, and Cart sync.
 */

import { apiRequest, clearAuthSession, getSavedUser, getToken } from "./api.js";

const GUEST_CART_KEY = "smartbite_guest_cart";

export function formatINR(amount) {
  return `₹${Number(amount || 0).toFixed(0)}`;
}

export function assetUrl(url, fallback = "/assets/images/hero-food.png") {
  const path = url || fallback;
  if (path.startsWith("/assets/images/") && !path.includes("?")) {
    return `${path}?v=4`;
  }
  return path;
}

export function escapeHtml(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

export function showToast(message, type = "info") {
  let container = document.getElementById("toast-container");
  if (!container) {
    container = document.createElement("div");
    container.id = "toast-container";
    container.className = "toast-container";
    document.body.appendChild(container);
  }
  const toast = document.createElement("div");
  toast.className = `toast ${type}`;
  toast.textContent = message;
  container.appendChild(toast);
  setTimeout(() => {
    toast.remove();
  }, 3400);
}

// --- Guest + DB Cart State ---
export function getGuestCart() {
  try {
    return JSON.parse(localStorage.getItem(GUEST_CART_KEY) || "[]");
  } catch {
    return [];
  }
}

export function saveGuestCart(items) {
  localStorage.setItem(GUEST_CART_KEY, JSON.stringify(items));
}

export async function syncGuestCartOnLogin() {
  const guest = getGuestCart();
  if (!getToken() || !guest.length) return;
  try {
    await apiRequest("/api/cart/sync", {
      method: "POST",
      body: {
        items: guest.map((g) => ({
          food_item_id: g.food_item_id,
          quantity: g.quantity,
        })),
      },
    });
    localStorage.removeItem(GUEST_CART_KEY);
  } catch {
    // Keep guest cart if sync fails
  }
}

export async function fetchCartState() {
  if (getToken()) {
    try {
      return await apiRequest("/api/cart");
    } catch (err) {
      if (err.status === 401) {
        clearAuthSession();
      }
    }
  }
  const items = getGuestCart();
  const subtotal = items.reduce((sum, i) => sum + Number(i.price) * Number(i.quantity), 0);
  const deliveryFee = subtotal === 0 || subtotal >= 499 ? 0 : 40;
  return {
    items: items.map((i) => ({
      ...i,
      line_total: Number(i.price) * Number(i.quantity),
    })),
    item_count: items.reduce((sum, i) => sum + Number(i.quantity), 0),
    subtotal,
    delivery_fee: deliveryFee,
    free_delivery_threshold: 499,
    final_payable: subtotal + deliveryFee,
  };
}

export async function addItemToCart(food) {
  if (getToken()) {
    const data = await apiRequest("/api/cart/items", {
      method: "POST",
      body: { food_item_id: food.id, quantity: 1 },
    });
    updateCartBadge(data.item_count);
    showToast(`${food.name} added to cart`, "success");
    return data;
  }

  const cart = getGuestCart();
  const existing = cart.find((i) => i.food_item_id === food.id);
  if (existing) {
    existing.quantity += 1;
  } else {
    cart.push({
      food_item_id: food.id,
      name: food.name,
      restaurant_id: food.restaurant_id,
      restaurant_name: food.restaurant_name,
      price: Number(food.price),
      is_veg: Boolean(food.is_veg),
      image_url: food.image_url,
      quantity: 1,
    });
  }
  saveGuestCart(cart);
  const state = await fetchCartState();
  updateCartBadge(state.item_count);
  showToast(`${food.name} added to cart`, "success");
  return state;
}

export async function updateCartItemQty(foodId, quantity) {
  if (getToken()) {
    const data = await apiRequest(`/api/cart/items/${foodId}`, {
      method: "PUT",
      body: { quantity: Math.max(0, quantity) },
    });
    updateCartBadge(data.item_count);
    return data;
  }

  let cart = getGuestCart();
  if (quantity <= 0) {
    cart = cart.filter((i) => i.food_item_id !== foodId);
  } else {
    const target = cart.find((i) => i.food_item_id === foodId);
    if (target) target.quantity = quantity;
  }
  saveGuestCart(cart);
  const state = await fetchCartState();
  updateCartBadge(state.item_count);
  return state;
}

export async function clearAllCart() {
  if (getToken()) {
    const data = await apiRequest("/api/cart", { method: "DELETE" });
    updateCartBadge(0);
    return data;
  }
  localStorage.removeItem(GUEST_CART_KEY);
  updateCartBadge(0);
  return fetchCartState();
}

export function updateCartBadge(count) {
  const badge = document.getElementById("nav-cart-badge");
  if (badge) badge.textContent = String(count ?? 0);
}

// --- Shared Navbar & Footer Renderer ---
export function renderNavbar(activePage) {
  const host = document.getElementById("navbar-mount");
  if (!host) return;

  const user = getSavedUser();
  const links = [
    { id: "home", label: "Home", href: "/index.html" },
    { id: "menu", label: "Explore Food", href: "/menu.html" },
    { id: "restaurants", label: "Restaurants", href: "/restaurants.html" },
    { id: "tracking", label: "Track Order", href: "/tracking.html" },
    { id: "delivery", label: "Smart Delivery", href: "/delivery.html" },
    { id: "admin", label: "Admin", href: "/admin.html" },
  ];

  const navLinksHtml = links
    .map(
      (l) =>
        `<a class="nav-link ${activePage === l.id ? "active" : ""}" href="${l.href}">${l.label}</a>`
    )
    .join("");

  const authHtml = user
    ? `
      <span class="user-chip" title="${escapeHtml(user.email)}">
        <span class="user-avatar">${escapeHtml(user.full_name.charAt(0).toUpperCase())}</span>
        <span>${escapeHtml(user.full_name.split(" ")[0])}</span>
      </span>
      <button class="btn-outline-nav" id="logout-btn" type="button">Logout</button>
    `
    : `<a class="btn-outline-nav" href="/login.html">Login / Sign Up</a>`;

  host.innerHTML = `
    <header class="navbar">
      <div class="container nav-inner">
        <a class="brand" href="/index.html">
          <span class="brand-icon">SB</span>
          <span class="brand-text">Smart<span>Bite</span></span>
        </a>

        <nav class="nav-links" id="nav-links-drawer">
          ${navLinksHtml}
        </nav>

        <div class="nav-actions">
          <a class="cart-pill" href="/cart.html">
            <span>Cart</span>
            <span class="cart-badge" id="nav-cart-badge">0</span>
          </a>
          ${authHtml}
          <button class="mobile-toggle" id="mobile-nav-toggle" type="button" aria-label="Toggle menu">☰</button>
        </div>
      </div>
    </header>
  `;

  const toggleBtn = document.getElementById("mobile-nav-toggle");
  const drawer = document.getElementById("nav-links-drawer");
  if (toggleBtn && drawer) {
    toggleBtn.addEventListener("click", () => drawer.classList.toggle("open"));
  }

  const logoutBtn = document.getElementById("logout-btn");
  if (logoutBtn) {
    logoutBtn.addEventListener("click", () => {
      clearAuthSession();
      showToast("Logged out successfully.", "info");
      window.location.href = "/index.html";
    });
  }

  fetchCartState().then((cart) => updateCartBadge(cart.item_count));
}

export function renderFooter() {
  const host = document.getElementById("footer-mount");
  if (!host) return;
  host.innerHTML = `
    <footer class="footer">
      <div class="container">
        <div class="footer-grid">
          <div>
            <a class="brand" href="/index.html" style="margin-bottom: 10px;">
              <span class="brand-icon">SB</span>
              <span class="brand-text">Smart<span>Bite</span></span>
            </a>
            <p style="margin-top: 10px; max-width: 340px;">
              <strong>Smart Food Ordering and Route Optimization System</strong> — Serving Haldwani, Uttarakhand with real-time Dijkstra delivery routing, Merge Sort menus, Binary Search price filters, and FIFO order queues.
            </p>
          </div>
          <div>
            <h4>Explore</h4>
            <ul>
              <li><a href="/index.html">Home</a></li>
              <li><a href="/menu.html">Explore Food</a></li>
              <li><a href="/restaurants.html">Haldwani Restaurants</a></li>
              <li><a href="/cart.html">Shopping Cart</a></li>
            </ul>
          </div>
          <div>
            <h4>Smart Features</h4>
            <ul>
              <li><a href="/delivery.html">Dijkstra Route Optimizer</a></li>
              <li><a href="/tracking.html">Live Order Tracking</a></li>
              <li><a href="/admin.html">Admin &amp; FIFO Queue</a></li>
              <li><a href="/login.html">Account Login</a></li>
            </ul>
          </div>
          <div>
            <h4>Service Area</h4>
            <p>Haldwani, Nainital District, Uttarakhand (29.22° N, 79.51° E)</p>
            <p>Zones: Kusumkhera, Lamachaur, Bhotia Parao, Mukhani, Kathgodam, Subhash Nagar</p>
          </div>
        </div>
        <div class="footer-bottom">
          <span>© 2026 SmartBite — Smart Food Ordering and Route Optimization System</span>
          <span>BCA Data Structures &amp; Algorithms Mini Project • FastAPI + PostgreSQL + Leaflet</span>
        </div>
      </div>
    </footer>
  `;
}

// --- Floating Particles Background ---
export function initParticles() {
  let canvas = document.getElementById("bg-particles");
  if (!canvas) {
    canvas = document.createElement("canvas");
    canvas.id = "bg-particles";
    document.body.prepend(canvas);
  }
  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  let width = (canvas.width = window.innerWidth);
  let height = (canvas.height = window.innerHeight);

  const particles = Array.from({ length: 34 }, () => ({
    x: Math.random() * width,
    y: Math.random() * height,
    r: 1.2 + Math.random() * 2.4,
    vx: (Math.random() - 0.5) * 0.28,
    vy: -0.15 - Math.random() * 0.35,
    alpha: 0.12 + Math.random() * 0.32,
  }));

  window.addEventListener("resize", () => {
    width = canvas.width = window.innerWidth;
    height = canvas.height = window.innerHeight;
  });

  function tick() {
    ctx.clearRect(0, 0, width, height);
    for (const p of particles) {
      p.x += p.vx;
      p.y += p.vy;
      if (p.y < -10) {
        p.y = height + 10;
        p.x = Math.random() * width;
      }
      if (p.x < -10) p.x = width + 10;
      if (p.x > width + 10) p.x = -10;

      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(249, 155, 42, ${p.alpha})`;
      ctx.fill();
    }
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
}

/**
 * Reusable Food Card renderer with Add-to-Cart / quantity stepper binding.
 */
export function renderFoodCardHtml(food, qtyInCart = 0) {
  const actionHtml =
    qtyInCart > 0
      ? `
        <div class="qty-stepper" data-food-id="${food.id}">
          <button class="qty-btn qty-dec" type="button" data-food-id="${food.id}">-</button>
          <span class="qty-val">${qtyInCart}</span>
          <button class="qty-btn qty-inc" type="button" data-food-id="${food.id}">+</button>
        </div>
      `
      : `<button class="btn btn-primary btn-sm add-cart-btn" type="button" data-food-id="${food.id}">+ Add to Cart</button>`;

  return `
    <article class="food-card">
      <div class="food-thumb">
        <img src="${escapeHtml(assetUrl(food.image_url))}" alt="${escapeHtml(food.name)}" loading="lazy" />
        <span class="badge-top-left">${escapeHtml(food.category_name)}</span>
        <span class="veg-indicator ${food.is_veg ? "" : "nonveg"}" title="${food.is_veg ? "Veg" : "Non-Veg"}"></span>
        ${food.is_bestseller ? '<span class="badge-bestseller">Bestseller</span>' : ""}
      </div>
      <div class="food-body">
        <div class="food-meta-row">
          <span>${escapeHtml(food.restaurant_name)}</span>
          <span class="rating-pill">★ ${Number(food.rating).toFixed(1)} • ${food.prep_time_min}m</span>
        </div>
        <h3 class="food-title">${escapeHtml(food.name)}</h3>
        <p class="food-desc">${escapeHtml(food.description)}</p>
        <div class="food-footer">
          <span class="price-tag">${formatINR(food.price)}</span>
          <div class="food-action-slot" data-food-id="${food.id}">
            ${actionHtml}
          </div>
        </div>
      </div>
    </article>
  `;
}

export function bindFoodGridActions(container, foodsById, onCartChanged) {
  container.addEventListener("click", async (e) => {
    const addBtn = e.target.closest(".add-cart-btn");
    const incBtn = e.target.closest(".qty-inc");
    const decBtn = e.target.closest(".qty-dec");

    try {
      if (addBtn) {
        const fid = Number(addBtn.dataset.foodId);
        const food = foodsById.get(fid);
        if (!food) return;
        const cart = await addItemToCart(food);
        if (onCartChanged) onCartChanged(cart);
      } else if (incBtn || decBtn) {
        const btn = incBtn || decBtn;
        const fid = Number(btn.dataset.foodId);
        const stepper = btn.closest(".qty-stepper");
        const curQty = Number(stepper.querySelector(".qty-val").textContent || "1");
        const nextQty = incBtn ? curQty + 1 : curQty - 1;
        const cart = await updateCartItemQty(fid, nextQty);
        if (onCartChanged) onCartChanged(cart);
      }
    } catch (err) {
      showToast(err.message || "Could not update cart", "error");
    }
  });
}
