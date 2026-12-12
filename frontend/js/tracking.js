import { apiRequest } from "./api.js";
import {
  escapeHtml,
  formatINR,
  initParticles,
  renderFooter,
  renderNavbar,
  showToast,
} from "./common.js";

const STEPS = [
  "Order Placed",
  "Confirmed",
  "Preparing",
  "Out for Delivery",
  "Delivered",
];

let mapInstance = null;
let routeLayerGroup = null;
let activeOrderCode = "";

function initMap() {
  if (mapInstance) return;
  mapInstance = L.map("track-map").setView([29.22, 79.515], 13);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "© OpenStreetMap contributors",
    maxZoom: 19,
  }).addTo(mapInstance);
  routeLayerGroup = L.layerGroup().addTo(mapInstance);
}

function drawOrderRoute(delivery) {
  initMap();
  routeLayerGroup.clearLayers();
  if (!delivery || !delivery.path || !delivery.path.length) return;

  const coords = delivery.path.map((n) => [n.lat, n.lon]);
  const poly = L.polyline(coords, {
    color: "#f97316",
    weight: 5,
    opacity: 0.92,
  }).addTo(routeLayerGroup);

  delivery.path.forEach((node, idx) => {
    const isStart = idx === 0;
    const isEnd = idx === delivery.path.length - 1;
    const roleClass = isStart ? "restaurant" : isEnd ? "customer" : "junction";
    const icon = L.divIcon({
      className: "",
      html: `<div class="node-marker-badge ${roleClass}">${escapeHtml(node.id)}</div>`,
      iconSize: [30, 30],
      iconAnchor: [15, 15],
    });
    L.marker([node.lat, node.lon], { icon })
      .bindPopup(`<strong>${escapeHtml(node.name)}</strong><br/>${escapeHtml(node.area || "")}`)
      .addTo(routeLayerGroup);
  });

  mapInstance.fitBounds(poly.getBounds(), { padding: [32, 32] });
}

function renderOrder(order) {
  activeOrderCode = order.order_code;
  document.getElementById("track-result-container").style.display = "block";
  document.getElementById("tr-code").textContent = order.order_code;
  document.getElementById("tr-subtitle").textContent =
    `${order.restaurant_name} → ${order.delivery_address} (Zone ${order.delivery_zone_id})`;

  const badge = document.getElementById("tr-status-badge");
  badge.textContent = order.status;
  badge.classList.toggle("delivered", order.status === "Delivered");

  const currentIdx = Math.max(0, STEPS.indexOf(order.status));
  const timeline = document.getElementById("tr-timeline");
  timeline.innerHTML = STEPS.map((step, idx) => {
    const cls =
      idx < currentIdx || (order.status === "Delivered" && idx === currentIdx)
        ? "done"
        : idx === currentIdx
        ? "current"
        : "";
    return `
      <div class="step-node ${cls}">
        <div class="step-circle">${idx < currentIdx ? "✓" : idx + 1}</div>
        <div style="font-weight: 700; font-size: 0.88rem;">${escapeHtml(step)}</div>
      </div>
    `;
  }).join("");

  const itemsList = document.getElementById("tr-items-list");
  itemsList.innerHTML = (order.items || [])
    .map(
      (i) => `
        <div style="display: flex; justify-content: space-between; padding: 8px 0; border-bottom: 1px solid rgba(255,255,255,0.06);">
          <span>${i.quantity}× ${escapeHtml(i.name)}</span>
          <strong>${formatINR(i.line_total)}</strong>
        </div>
      `
    )
    .join("");

  const payLabel =
    order.payment?.method === "simulated_online"
      ? `Simulated Online Payment (${order.payment.status})`
      : `Cash on Delivery (${order.payment?.status || "pending"})`;

  document.getElementById("tr-meta-box").innerHTML = `
    <div><strong>Customer:</strong> ${escapeHtml(order.customer_name)} (${escapeHtml(order.customer_phone)})</div>
    <div><strong>Payment:</strong> ${escapeHtml(payLabel)}</div>
    <div><strong>Subtotal:</strong> ${formatINR(order.subtotal)} • <strong>Delivery:</strong> ${formatINR(order.delivery_fee)}</div>
    <div style="margin-top: 6px; font-size: 1.05rem; color: var(--accent-orange);"><strong>Total: ${formatINR(order.total_amount)}</strong></div>
  `;

  const statsEl = document.getElementById("tr-route-stats");
  const pathEl = document.getElementById("tr-route-path");
  if (order.delivery) {
    statsEl.textContent = `${order.delivery.distance_km} km • ${order.delivery.eta_minutes} min ETA`;
    pathEl.innerHTML = `<strong>Shortest Path:</strong> ${order.delivery.path
      .map((p) => `${escapeHtml(p.name)} (${escapeHtml(p.id)})`)
      .join(" → ")}`;
    drawOrderRoute(order.delivery);
    setTimeout(() => mapInstance?.invalidateSize(), 120);
  }
}

async function fetchAndShowOrder(code) {
  if (!code) return;
  try {
    const res = await apiRequest(`/api/orders/${encodeURIComponent(code.trim().toUpperCase())}`);
    renderOrder(res.order);
  } catch (err) {
    showToast(err.message || "Order not found", "error");
  }
}

async function initTracking() {
  initParticles();
  renderNavbar("tracking");
  renderFooter();

  const urlParams = new URLSearchParams(window.location.search);
  const initialCode = urlParams.get("order_id");

  try {
    const recentRes = await apiRequest("/api/orders/recent-codes");
    const chipsEl = document.getElementById("recent-order-chips");
    const recent = recentRes.recent || [];
    if (chipsEl && recent.length) {
      chipsEl.innerHTML =
        `<span style="font-size: 0.82rem; color: var(--text-muted); align-self: center;">Recent Orders:</span>` +
        recent
          .map(
            (r) =>
              `<button class="recent-chip" type="button" data-code="${escapeHtml(r.order_code)}">${escapeHtml(r.order_code)} (${escapeHtml(r.status)})</button>`
          )
          .join("");

      chipsEl.addEventListener("click", (e) => {
        const btn = e.target.closest(".recent-chip");
        if (!btn) return;
        document.getElementById("track-order-input").value = btn.dataset.code;
        fetchAndShowOrder(btn.dataset.code);
      });
    }

    if (initialCode) {
      document.getElementById("track-order-input").value = initialCode;
      fetchAndShowOrder(initialCode);
    } else if (recent.length) {
      document.getElementById("track-order-input").value = recent[0].order_code;
      fetchAndShowOrder(recent[0].order_code);
    }
  } catch (err) {
    showToast(err.message || "Could not load recent orders", "error");
  }

  document.getElementById("track-search-form")?.addEventListener("submit", (e) => {
    e.preventDefault();
    const code = document.getElementById("track-order-input").value;
    fetchAndShowOrder(code);
  });

  document.getElementById("refresh-track-btn")?.addEventListener("click", () => {
    if (activeOrderCode) fetchAndShowOrder(activeOrderCode);
  });
}

initTracking();
