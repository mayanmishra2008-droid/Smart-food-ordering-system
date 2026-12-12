import {
  clearAllCart,
  escapeHtml,
  fetchCartState,
  formatINR,
  initParticles,
  renderFooter,
  renderNavbar,
  showToast,
  updateCartItemQty,
} from "./common.js";

function renderCart(cart) {
  const listEl = document.getElementById("cart-items-list");
  const subEl = document.getElementById("cart-subtotal");
  const delEl = document.getElementById("cart-delivery");
  const totalEl = document.getElementById("cart-total");
  const freeNoteEl = document.getElementById("cart-free-note");
  const checkoutBtn = document.getElementById("proceed-checkout-btn");

  const items = cart.items || [];
  if (subEl) subEl.textContent = formatINR(cart.subtotal);
  if (delEl) {
    delEl.textContent = cart.delivery_fee === 0 && cart.subtotal > 0 ? "FREE" : formatINR(cart.delivery_fee);
    delEl.style.color = cart.delivery_fee === 0 && cart.subtotal > 0 ? "var(--veg-green)" : "";
  }
  if (totalEl) totalEl.textContent = formatINR(cart.final_payable);

  const threshold = cart.free_delivery_threshold || 499;
  if (freeNoteEl) {
    if (cart.subtotal === 0) {
      freeNoteEl.textContent = `Free delivery on orders ₹${threshold} and above.`;
    } else if (cart.subtotal >= threshold) {
      freeNoteEl.textContent = "🎉 Free delivery unlocked!";
    } else {
      freeNoteEl.textContent = `Add ₹${(threshold - cart.subtotal).toFixed(0)} more for FREE delivery.`;
    }
  }

  if (checkoutBtn) {
    if (!items.length) {
      checkoutBtn.classList.add("disabled");
      checkoutBtn.setAttribute("aria-disabled", "true");
      checkoutBtn.style.pointerEvents = "none";
      checkoutBtn.style.opacity = "0.5";
    } else {
      checkoutBtn.classList.remove("disabled");
      checkoutBtn.removeAttribute("aria-disabled");
      checkoutBtn.style.pointerEvents = "auto";
      checkoutBtn.style.opacity = "1";
    }
  }

  if (!listEl) return;
  if (!items.length) {
    listEl.innerHTML = `
      <div class="card empty-state">
        <h3 style="margin-bottom: 8px;">Your SmartBite cart is empty</h3>
        <p style="margin-bottom: 18px;">Explore our Haldwani kitchens and add delicious dishes to get started.</p>
        <a class="btn btn-primary" href="/menu.html">Explore Menu →</a>
      </div>
    `;
    return;
  }

  listEl.innerHTML = items
    .map(
      (item) => `
        <div class="cart-item">
          <img src="${escapeHtml(item.image_url || "/assets/images/north-indian.png")}" alt="${escapeHtml(item.name)}" />
          <div>
            <h3 style="font-size: 1.04rem; font-weight: 700;">${escapeHtml(item.name)}</h3>
            <div style="font-size: 0.84rem; color: var(--accent-amber);">${escapeHtml(item.restaurant_name || "")}</div>
            <div style="font-size: 0.84rem; color: var(--text-muted); margin-top: 4px;">Unit Price: ${formatINR(item.price)}</div>
          </div>
          <div class="qty-stepper">
            <button class="qty-btn cart-dec" type="button" data-food-id="${item.food_item_id}" data-qty="${item.quantity}">-</button>
            <span class="qty-val">${item.quantity}</span>
            <button class="qty-btn cart-inc" type="button" data-food-id="${item.food_item_id}" data-qty="${item.quantity}">+</button>
          </div>
          <div style="text-align: right;">
            <div style="font-weight: 800; font-size: 1.08rem;">${formatINR(item.line_total)}</div>
            <button class="btn btn-danger btn-sm cart-remove" type="button" data-food-id="${item.food_item_id}" style="margin-top: 6px;">Remove</button>
          </div>
        </div>
      `
    )
    .join("");
}

async function initCart() {
  initParticles();
  renderNavbar("cart");
  renderFooter();

  try {
    const cart = await fetchCartState();
    renderCart(cart);
  } catch (err) {
    showToast(err.message || "Could not load cart", "error");
  }

  const listEl = document.getElementById("cart-items-list");
  if (listEl) {
    listEl.addEventListener("click", async (e) => {
      const dec = e.target.closest(".cart-dec");
      const inc = e.target.closest(".cart-inc");
      const rem = e.target.closest(".cart-remove");
      try {
        if (dec || inc) {
          const btn = dec || inc;
          const fid = Number(btn.dataset.foodId);
          const cur = Number(btn.dataset.qty);
          const updated = await updateCartItemQty(fid, inc ? cur + 1 : cur - 1);
          renderCart(updated);
        } else if (rem) {
          const fid = Number(rem.dataset.foodId);
          const updated = await updateCartItemQty(fid, 0);
          showToast("Item removed from cart", "info");
          renderCart(updated);
        }
      } catch (err) {
        showToast(err.message || "Error updating cart", "error");
      }
    });
  }

  const clearBtn = document.getElementById("clear-cart-btn");
  if (clearBtn) {
    clearBtn.addEventListener("click", async () => {
      try {
        const updated = await clearAllCart();
        renderCart(updated);
        showToast("Cart cleared", "info");
      } catch (err) {
        showToast(err.message || "Failed to clear cart", "error");
      }
    });
  }
}

initCart();
