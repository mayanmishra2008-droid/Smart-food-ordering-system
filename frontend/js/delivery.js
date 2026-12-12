import { apiRequest } from "./api.js";
import { escapeHtml, initParticles, renderFooter, renderNavbar, showToast } from "./common.js";

let map = null;
let baseLayer = null;
let routeLayer = null;
let graphData = null;

function initMap(center) {
  map = L.map("delivery-map").setView([center.lat, center.lon], 13);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "© OpenStreetMap contributors",
    maxZoom: 19,
  }).addTo(map);
  baseLayer = L.layerGroup().addTo(map);
  routeLayer = L.layerGroup().addTo(map);
}

function drawBaseGraph(data) {
  baseLayer.clearLayers();
  const nodeMap = new Map(data.nodes.map((n) => [n.id, n]));

  // Draw all Haldwani road edges + distance labels
  data.edges.forEach((edge) => {
    const u = nodeMap.get(edge.from);
    const v = nodeMap.get(edge.to);
    if (!u || !v) return;

    L.polyline(
      [
        [u.lat, u.lon],
        [v.lat, v.lon],
      ],
      {
        color: "#94a3b8",
        weight: 2.5,
        opacity: 0.5,
        dashArray: "5 5",
      }
    ).addTo(baseLayer);

    const midLat = (u.lat + v.lat) / 2;
    const midLon = (u.lon + v.lon) / 2;
    L.marker([midLat, midLon], {
      interactive: false,
      icon: L.divIcon({
        className: "",
        html: `<span class="edge-distance-label">${edge.distance_km} km</span>`,
        iconSize: [52, 20],
        iconAnchor: [26, 10],
      }),
    }).addTo(baseLayer);
  });

  // Draw all 16 Haldwani nodes
  data.nodes.forEach((node) => {
    const icon = L.divIcon({
      className: "",
      html: `<div class="node-marker-badge ${escapeHtml(node.type)}">${escapeHtml(node.id)}</div>`,
      iconSize: [30, 30],
      iconAnchor: [15, 15],
    });
    L.marker([node.lat, node.lon], { icon })
      .bindPopup(
        `<strong>[${escapeHtml(node.id)}] ${escapeHtml(node.name)}</strong><br/>Type: ${escapeHtml(node.type)}<br/>${escapeHtml(node.area)}`
      )
      .addTo(baseLayer);
  });
}

function drawShortestRoute(route) {
  routeLayer.clearLayers();
  const coords = route.path.map((n) => [n.lat, n.lon]);
  const highlight = L.polyline(coords, {
    color: "#f97316",
    weight: 6,
    opacity: 0.96,
  }).addTo(routeLayer);

  map.fitBounds(highlight.getBounds(), { padding: [45, 45] });

  document.getElementById("res-distance").textContent = `${route.total_distance_km} km`;
  document.getElementById("res-eta").textContent = `${route.eta_minutes} min`;
  document.getElementById("res-path-summary").innerHTML = `
    <strong>${escapeHtml(route.restaurant_name)} (${escapeHtml(route.origin.id)})</strong> → <strong>${escapeHtml(route.destination.name)} (${escapeHtml(route.destination.id)})</strong><br/>
    <span style="color: var(--accent-gold);">Nodes explored by Dijkstra: ${route.nodes_explored}</span>
  `;

  document.getElementById("res-segments").innerHTML = (route.segments || [])
    .map(
      (s, i) => `
        <div class="segment-item">
          <div>
            <strong>${i + 1}. ${escapeHtml(s.from_node)} → ${escapeHtml(s.to_node)}</strong>
            <div style="color: var(--text-muted); font-size: 0.78rem;">${escapeHtml(s.road_name || `${s.from_name} to ${s.to_name}`)}</div>
          </div>
          <strong style="color: var(--accent-gold); white-space: nowrap;">${s.distance_km} km</strong>
        </div>
      `
    )
    .join("");
}

async function runRouteQuery() {
  const restId = Number(document.getElementById("opt-restaurant").value);
  const zoneId = document.getElementById("opt-zone").value;
  if (!restId || !zoneId) return;

  try {
    const route = await apiRequest("/api/delivery/route", {
      method: "POST",
      body: { restaurant_id: restId, destination_node: zoneId },
    });
    drawShortestRoute(route);
  } catch (err) {
    showToast(err.message || "Could not compute route", "error");
  }
}

async function initDelivery() {
  initParticles();
  renderNavbar("delivery");
  renderFooter();

  try {
    graphData = await apiRequest("/api/delivery/graph");
    initMap(graphData.center);
    drawBaseGraph(graphData);

    const restSelect = document.getElementById("opt-restaurant");
    const zoneSelect = document.getElementById("opt-zone");

    if (restSelect) {
      restSelect.innerHTML = graphData.restaurants
        .map(
          (r) =>
            `<option value="${r.id}">[${escapeHtml(r.graph_node_id)}] ${escapeHtml(r.name)}</option>`
        )
        .join("");

      const urlRest = new URLSearchParams(window.location.search).get("restaurant_id");
      if (urlRest) restSelect.value = urlRest;
    }

    if (zoneSelect) {
      zoneSelect.innerHTML = graphData.customer_zones
        .map(
          (z) =>
            `<option value="${escapeHtml(z.id)}">[${escapeHtml(z.id)}] ${escapeHtml(z.name)} — ${escapeHtml(z.area)}</option>`
        )
        .join("");
    }

    document.getElementById("find-route-btn")?.addEventListener("click", runRouteQuery);
    await runRouteQuery();
  } catch (err) {
    showToast(err.message || "Failed to load Haldwani road graph", "error");
  }
}

initDelivery();
