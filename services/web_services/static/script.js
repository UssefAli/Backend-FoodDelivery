const currentPort = window.location.port; 

// 2. Define our environment configurations
const ENV_CONFIG = {
    "5100": { name: "test", offset: 100 },
    "5200": { name: "prod", offset: 200 },
    "5000": { name: "dev", offset: 0 }
};

// 3. Select the active config
const activeEnv = ENV_CONFIG[currentPort];

// 4. Generate PORTS based on the active environment
const PORTS = {
    USER: String(5001 + activeEnv.offset),
    RESTAURANT: String(5002 + activeEnv.offset),
    ORDER: String(5003 + activeEnv.offset),
    PAYMENT: String(5004 + activeEnv.offset)
};

const API = {
    USER_AUTH: `http://127.0.0.1:${PORTS.USER}/user/auth`,
    RESTAURANT_CUSTOMER: `http://127.0.0.1:${PORTS.RESTAURANT}/restaurant/customer`,
    RESTAURANT_OWNER: `http://127.0.0.1:${PORTS.RESTAURANT}/restaurant/owner`,
    ORDER_CUSTOMER: `http://127.0.0.1:${PORTS.ORDER}/order/customer`,
    ORDER_DELIVERY: `http://127.0.0.1:${PORTS.ORDER}/order/delivery`,
    PAYMENT_OWNER: `http://127.0.0.1:${PORTS.PAYMENT}/payment/owner`
};

const ROLE_PATH = { customer: "/dashboard", owner: "/dashboard", delivery: "/dashboard" };
const state = {
    role: "guest",
    ownerRestaurant: null,
    ownerMenuCache: [],
    customerRestaurants: [],
    customerOrders: [],
    deliveryCurrentOrders: [],
    cart: {
        restaurantId: null,
        restaurantName: "",
        items: []
    }
};

function parseJwt(token) {
    if (!token || !token.includes(".")) return null;
    try {
        const payload = token.split(".")[1];
        const base64 = payload.replace(/-/g, "+").replace(/_/g, "/");
        const normalized = decodeURIComponent(
            atob(base64)
                .split("")
                .map((c) => `%${(`00${c.charCodeAt(0).toString(16)}`).slice(-2)}`)
                .join("")
        );
        return JSON.parse(normalized);
    } catch {
        return null;
    }
}

function getAuth() {
    const token = localStorage.getItem("token");
    const payload = parseJwt(token);
    const storedRole = localStorage.getItem("role");
    const role = payload?.role || storedRole || "guest";
    const userId = payload?.user_id || localStorage.getItem("user_id") || "";
    return { token, role, userId };
}

function getOwnerStorageKey() {
    const { userId } = getAuth();
    return `owner_state_${userId || "unknown"}`;
}

function saveOwnerCache() {
    localStorage.setItem(
        getOwnerStorageKey(),
        JSON.stringify({
            restaurant: state.ownerRestaurant,
            menu: state.ownerMenuCache
        })
    );
}

function loadOwnerCache() {
    try {
        const raw = localStorage.getItem(getOwnerStorageKey());
        if (!raw) return;
        const parsed = JSON.parse(raw);
        state.ownerRestaurant = parsed.restaurant || null;
        state.ownerMenuCache = parsed.menu || [];
    } catch {
        state.ownerRestaurant = null;
        state.ownerMenuCache = [];
    }
}

function saveAuth(token) {
    localStorage.setItem("token", token);
    const payload = parseJwt(token);
    if (payload?.role) localStorage.setItem("role", payload.role);
    if (payload?.user_id) localStorage.setItem("user_id", payload.user_id);
}

function clearAuth() {
    localStorage.removeItem("token");
    localStorage.removeItem("role");
    localStorage.removeItem("user_id");
}

function showAlert(message, type = "danger") {
    const container = document.getElementById("global-alert-container");
    if (!container) return;
    const wrapper = document.createElement("div");
    wrapper.className = `toast align-items-center border-0 text-bg-${type}`;
    wrapper.setAttribute("role", "alert");
    wrapper.setAttribute("aria-live", "assertive");
    wrapper.setAttribute("aria-atomic", "true");
    wrapper.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">${message}</div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
        </div>
    `;
    container.appendChild(wrapper);
    const toast = new bootstrap.Toast(wrapper, { delay: 3500 });
    toast.show();
    wrapper.addEventListener("hidden.bs.toast", () => wrapper.remove());
}

function statusPill(status = "") {
    const normalized = status.toString().toLowerCase();
    const css = `status-pill status-${normalized.replaceAll(" ", "_")}`;
    return `<span class="${css}">${normalized.replaceAll("_", " ")}</span>`;
}

function formatClockTime(value) {
    if (!value) return "N/A";
    const trimmed = String(value).trim();
    const asDate = new Date(trimmed);
    if (!Number.isNaN(asDate.getTime())) {
        return asDate.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
    }
    const parts = trimmed.split(":");
    if (parts.length >= 2) {
        const now = new Date();
        now.setHours(Number(parts[0]), Number(parts[1]), 0, 0);
        return now.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
    }
    return trimmed;
}

function formatDateTime(value) {
    if (!value) return "N/A";
    const asDate = new Date(String(value).trim());
    if (!Number.isNaN(asDate.getTime())) {
        return asDate.toLocaleString([], { year: "numeric", month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });
    }
    return String(value);
}

function formatRelativeTime(value) {
    if (!value) return "";
    const trimmed = String(value).trim();
    const parts = trimmed.split(":");
    if (parts.length < 2) return "";
    const date = new Date();
    date.setHours(Number(parts[0]), Number(parts[1]), 0, 0);
    const diffMs = Date.now() - date.getTime();
    const diffMin = Math.max(1, Math.round(diffMs / 60000));
    if (diffMin < 60) return `${diffMin} mins ago`;
    const diffH = Math.round(diffMin / 60);
    return `${diffH}h ago`;
}

async function apiFetch(url, options = {}) {
    const { token } = getAuth();
    const headers = {
        ...(options.headers || {}),
        ...(token ? { Authorization: `Bearer ${token}` } : {})
    };
    if (options.body && !headers["Content-Type"]) headers["Content-Type"] = "application/json";
    const response = await fetch(url, { ...options, headers });
    let payload = {};
    try {
        payload = await response.json();
    } catch {
        payload = {};
    }
    if (!response.ok) {
        throw new Error(payload.error || `Request failed (${response.status})`);
    }
    return payload;
}

function renderNavbar(role) {
    const nav = document.getElementById("nav-links");
    if (!nav) return;
    const guestLinks = `
        <li class="nav-item"><a class="nav-link" href="/">Home</a></li>
        <li class="nav-item"><a class="nav-link" href="/signin">Sign In</a></li>
        <li class="nav-item ms-lg-2"><a class="btn btn-primary rounded-pill px-3" href="/signup">Get Started</a></li>
    `;
    const authLinks = `
        <li class="nav-item"><a class="nav-link" href="/dashboard">Dashboard</a></li>
        <li class="nav-item"><button class="btn btn-link nav-link text-decoration-none" id="openProfileBtn">Profile</button></li>
        <li class="nav-item ms-lg-2"><button class="btn btn-outline-danger rounded-pill px-3" id="logoutBtn">Logout</button></li>
    `;
    nav.innerHTML = role === "guest" ? guestLinks : authLinks;
    const logoutBtn = document.getElementById("logoutBtn");
    if (logoutBtn) logoutBtn.addEventListener("click", logout);
    const profileBtn = document.getElementById("openProfileBtn");
    if (profileBtn) {
        profileBtn.addEventListener("click", () => {
            new bootstrap.Modal(document.getElementById("profileModal")).show();
        });
    }
}

function checkAuth() {
    const page = document.body.dataset.page;
    const { token, role } = getAuth();
    if (!token && page === "dashboard") {
        window.location.href = "/signin";
        return { role: "guest", blocked: true };
    }
    if (token && (page === "signin" || page === "signup")) {
        window.location.href = ROLE_PATH[role] || "/dashboard";
        return { role, blocked: true };
    }
    return { role, blocked: false };
}

function logout() {
    clearAuth();
    localStorage.removeItem(getOwnerStorageKey());
    window.location.href = "/";
}

async function handleSignIn(evt) {
    evt.preventDefault();
    const btn = document.getElementById("signInBtn");
    const btnText = document.getElementById("btnText");
    const spinner = document.getElementById("btnSpinner");
    btn.disabled = true;
    btnText.textContent = "Authenticating...";
    spinner.classList.remove("d-none");
    try {
        const result = await apiFetch(`${API.USER_AUTH}/login`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                email: document.getElementById("email").value,
                password: document.getElementById("password").value
            })
        });
        saveAuth(result.access_token || result.token);
        showAlert("Signed in successfully.", "success");
        window.location.href = "/dashboard";
    } catch (error) {
        showAlert(error.message);
    } finally {
        btn.disabled = false;
        btnText.textContent = "Sign In";
        spinner.classList.add("d-none");
    }
}

async function handleSignUp(evt) {
    evt.preventDefault();
    const btn = document.getElementById("signupBtn");
    const btnText = document.getElementById("btnText");
    const spinner = document.getElementById("btnSpinner");
    btn.disabled = true;
    btnText.textContent = "Creating...";
    spinner.classList.remove("d-none");
    try {
        await apiFetch(`${API.USER_AUTH}/register`, {
            method: "POST",
            body: JSON.stringify({
                name: document.getElementById("name").value,
                email: document.getElementById("email").value,
                password: document.getElementById("password").value,
                phone_number: document.getElementById("phone_number").value,
                role: document.getElementById("role").value
            })
        });
        showAlert("Account created. Please sign in.", "success");
        window.location.href = "/signin";
    } catch (error) {
        showAlert(error.message);
    } finally {
        btn.disabled = false;
        btnText.textContent = "Register";
        spinner.classList.add("d-none");
    }
}

function emptyState(text) {
    return `<p class="fd-muted mb-0">${text}</p>`;
}

async function loadCustomerRestaurants() {
    const grid = document.getElementById("restaurant-grid");
    const loader = document.getElementById("restaurant-loader");
    try {
        const restaurants = await apiFetch(`${API.RESTAURANT_CUSTOMER}/list/active`);
        state.customerRestaurants = restaurants;
        grid.innerHTML = restaurants.length
            ? restaurants
                .map((res) => `
                    <div class="col">
                        <div class="card border-0 h-100 rounded-4 shadow-sm">
                            <div class="card-body">
                                <h6 class="fw-bold mb-2">${res.name}</h6>
                                <p class="fd-muted small mb-3">${res.address}</p>
                                <button class="btn btn-primary btn-sm w-100" onclick="showMenu(${res.restaurant_id}, '${res.name.replace(/'/g, "\\'")}')">View Menu</button>
                            </div>
                        </div>
                    </div>
                `)
                .join("")
            : emptyState("No active restaurants available.");
    } catch (error) {
        grid.innerHTML = emptyState("Could not load restaurants.");
        showAlert(error.message);
    } finally {
        if (loader) loader.classList.add("d-none");
    }
}

async function showMenu(restaurantId, restaurantName) {
    const list = document.getElementById("menu-items-list");
    const title = document.getElementById("modalRestaurantName");
    title.textContent = restaurantName;
    list.innerHTML = `<div class="text-center py-4"><div class="spinner-border spinner-border-sm text-primary"></div></div>`;
    new bootstrap.Modal(document.getElementById("menuModal")).show();
    try {
        const items = await apiFetch(`${API.RESTAURANT_CUSTOMER}/${restaurantId}/menu`);
        list.innerHTML = items.length
            ? items
                .map((item) => `
                    <div class="list-group-item d-flex justify-content-between align-items-center">
                        <div>
                            <div class="fw-semibold">${item.item_name}</div>
                            <small class="fd-muted">${item.description || "No description"}</small>
                            <div class="text-primary fw-semibold">$${Number(item.price).toFixed(2)}</div>
                        </div>
                        <button class="btn btn-outline-primary btn-sm" onclick="placeOrder(${item.item_id})">Order</button>
                    </div>
                `)
                .join("")
            : emptyState("No available menu items.");
    } catch (error) {
        list.innerHTML = emptyState("Failed to load menu.");
        showAlert(error.message);
    }
}

async function placeOrder(menuItemId) {
    const title = document.getElementById("modalRestaurantName").textContent;
    const res = state.customerRestaurants.find((r) => r.name === title);
    if (!res) return;
    if (state.cart.restaurantId && state.cart.restaurantId !== res.restaurant_id) {
        showAlert("Please checkout or clear your cart before ordering from another restaurant.");
        return;
    }
    const itemNode = [...document.querySelectorAll("#menu-items-list .list-group-item")]
        .find((node) => node.innerHTML.includes(`placeOrder(${menuItemId})`));
    const itemName = itemNode?.querySelector(".fw-semibold")?.textContent || "Menu Item";
    const priceText = itemNode?.querySelector(".text-primary")?.textContent?.replace("$", "") || "0";
    const price = Number(priceText) || 0;

    state.cart.restaurantId = res.restaurant_id;
    state.cart.restaurantName = res.name;
    const existing = state.cart.items.find((item) => item.menu_item_id === menuItemId);
    if (existing) existing.quantity += 1;
    else state.cart.items.push({ menu_item_id: menuItemId, name: itemName, price, quantity: 1 });
    renderCart();
    showAlert(`${itemName} added to cart.`, "success");
}

async function loadCustomerOrders() {
    const currentBox = document.getElementById("customer-current-orders");
    try {
        const orders = await apiFetch(`${API.ORDER_CUSTOMER}/orders/current`);
        state.customerOrders = orders;
        
        currentBox.innerHTML = orders.length
            ? orders.map(order => {
                const payLabel = order.payment_method === 'cash_on_delivery' ? '💵 Cash' : '💳 Paid';
                return `
                <div class="card border-0 rounded-4 shadow-sm p-3">
                    <div class="d-flex justify-content-between align-items-start">
                        <div>
                            <h6 class="fw-bold mb-1">Order from ${order.resturant || "Restaurant"}</h6>
                            <div class="small fd-muted">${(order.items || []).length} Items · $${Number(order.total_price).toFixed(2)}</div>
                        </div>
                        ${statusPill(order.status)}
                    </div>
                    <div class="mt-2 d-flex justify-content-between align-items-center">
                        <span class="badge bg-light text-dark fw-normal rounded-pill">${payLabel}</span>
                        <button class="btn btn-link btn-sm p-0 text-decoration-none fw-semibold" onclick="openOrderDetail(${order.order_id})">View Details</button>
                    </div>
                </div>
            `}).join("")
            : emptyState("No active orders found.");
    } catch (error) {
        currentBox.innerHTML = emptyState("Failed to sync orders.");
    }
}

function openOrderDetail(orderId) {
    const order = state.customerOrders.find((entry) => entry.order_id === orderId);
    if (!order) return;
    document.getElementById("orderDetailTitle").textContent = `Order from ${order.resturant || "Restaurant"}`;
    document.getElementById("orderDetailStatus").textContent = `Status: ${(order.status || "").replaceAll("_", " ")}`;
    document.getElementById("orderDetailTime").textContent = `${formatRelativeTime(order.updated_at || order.created_at)} · ${formatClockTime(order.updated_at || order.created_at)}`;
    document.getElementById("orderDetailItems").innerHTML = (order.items || []).length
        ? order.items.map((item) => `
            <div class="d-flex justify-content-between py-2 border-bottom">
                <span>${item.name}</span>
                <span>x${item.quantity}</span>
            </div>
        `).join("")
        : emptyState("No items listed.");
    if ((order.delivery_name || "").trim()) {
        document.getElementById("orderDetailItems").innerHTML += `<div class="small fd-muted mt-3">Delivery: ${order.delivery_name} ${order.delivery_number ? `(${order.delivery_number})` : ""}</div>`;
    }
    new bootstrap.Modal(document.getElementById("orderDetailModal")).show();
}

async function setupRestaurant(evt) {
    evt.preventDefault();
    const payload = {
        name: document.getElementById("restaurantNameInput").value,
        address: document.getElementById("restaurantAddressInput").value
    };
    try {
        if (state.ownerRestaurant) {
            await apiFetch(`${API.RESTAURANT_OWNER}/restaurant`, {
                method: "PUT",
                body: JSON.stringify(payload)
            });
        } else {
            await apiFetch(`${API.RESTAURANT_OWNER}/setup`, {
                method: "POST",
                body: JSON.stringify(payload)
            });
        }
        await fetchOwnerRestaurantFromApi();
        showAlert("Restaurant saved.", "success");
        const modal = bootstrap.Modal.getInstance(document.getElementById("restaurantModal"));
        if (modal) modal.hide();
    } catch (error) {
        showAlert(error.message);
    }
}

async function toggleRestaurantAvailability(evt) {
    try {
        await apiFetch(`${API.RESTAURANT_OWNER}/status`, {
            method: "PATCH",
            body: JSON.stringify({ is_active: evt.target.checked ? "true" : "false" })
        });
        if (state.ownerRestaurant) {
            state.ownerRestaurant.is_active = evt.target.checked;
            saveOwnerCache();
            renderOwnerRestaurantCard();
        }
        showAlert(`Restaurant marked as ${evt.target.checked ? "open" : "closed"}.`, "success");
    } catch (error) {
        evt.target.checked = !evt.target.checked;
        showAlert(error.message);
    }
}

function renderOwnerRestaurantCard() {
    const summary = document.getElementById("owner-restaurant-summary");
    const createBtn = document.getElementById("ownerCreateRestaurantBtn");
    const editBtn = document.getElementById("ownerEditRestaurantBtn");
    const toggle = document.getElementById("restaurantAvailabilitySwitch");
    if (!summary) return;
    if (state.ownerRestaurant) {
        const statusColor = state.ownerRestaurant.is_active ? "bg-success" : "bg-danger";
        const statusText = state.ownerRestaurant.is_active ? "Open" : "Closed";
        summary.innerHTML = `
            <div class="fw-semibold">${state.ownerRestaurant.name}</div>
            <div class="fd-muted">${state.ownerRestaurant.address}</div>
            <div class="mt-2"><span class="badge ${statusColor} rounded-pill">${statusText}</span></div>
        `;
        createBtn?.classList.add("d-none");
        editBtn?.classList.remove("d-none");
        if (toggle) toggle.checked = !!state.ownerRestaurant.is_active;
    } else {
        summary.textContent = "No restaurant found for this owner. Create yours to start receiving orders.";
        createBtn?.classList.remove("d-none");
        editBtn?.classList.add("d-none");
        if (toggle) toggle.checked = false;
    }
}

async function fetchOwnerRestaurantFromApi() {
    try {
        const restaurant = await apiFetch(`${API.RESTAURANT_OWNER}/restaurant`);
        state.ownerRestaurant = restaurant;
        saveOwnerCache();
    } catch (error) {
        if (!error.message.toLowerCase().includes("no restaurant found")) {
            showAlert(error.message);
        }
    }
    renderOwnerRestaurantCard();
}

function renderOwnerMenuCache() {
    const host = document.getElementById("owner-menu-list");
    if (!host) return;
    host.innerHTML = state.ownerMenuCache.length
        ? state.ownerMenuCache.map((item) => `
            <div class="bg-white rounded-4 shadow-sm p-3 mb-2 d-flex justify-content-between align-items-center">
                <div>
                    <strong>${item.name}</strong>
                    <div class="small fd-muted">$${Number(item.price).toFixed(2)}</div>
                </div>
                <div class="d-flex gap-2">
                    <button class="btn btn-sm btn-light" onclick="openEditMenuItem(${item.id})">Edit</button>
                    <button class="btn btn-sm btn-light text-danger" onclick="deleteMenuItem(${item.id})">Delete</button>
                </div>
            </div>
        `).join("")
        : emptyState("Add items to begin menu management.");
}

async function fetchOwnerMenuFromApi() {
    try {
        const items = await apiFetch(`${API.RESTAURANT_OWNER}/menu/items`);
        state.ownerMenuCache = items;
        saveOwnerCache();
    } catch (error) {
        if (!error.message.toLowerCase().includes("no resturant found")) {
            showAlert(error.message);
        }
    }
    renderOwnerMenuCache();
}

function openEditMenuItem(itemId) {
    const item = state.ownerMenuCache.find((entry) => entry.id === itemId);
    if (!item) return;
    document.getElementById("menuItemIdInput").value = item.id;
    document.getElementById("menuItemNameInput").value = item.name;
    document.getElementById("menuItemDescriptionInput").value = item.description || "";
    document.getElementById("menuItemPriceInput").value = item.price;
    new bootstrap.Modal(document.getElementById("menuItemModal")).show();
}

async function saveMenuItem(evt) {
    evt.preventDefault();
    const itemId = document.getElementById("menuItemIdInput").value;
    const payload = {
        name: document.getElementById("menuItemNameInput").value,
        description: document.getElementById("menuItemDescriptionInput").value,
        price: Number(document.getElementById("menuItemPriceInput").value)
    };
    try {
        if (itemId) {
            await apiFetch(`${API.RESTAURANT_OWNER}/menu/items/${itemId}`, { method: "PUT", body: JSON.stringify(payload) });
            showAlert("Menu item updated.", "success");
        } else {
            await apiFetch(`${API.RESTAURANT_OWNER}/menu/items`, { method: "POST", body: JSON.stringify(payload) });
            showAlert("Menu item added.", "success");
        }
        await fetchOwnerMenuFromApi();
        evt.target.reset();
        document.getElementById("menuItemIdInput").value = "";
        const modal = bootstrap.Modal.getInstance(document.getElementById("menuItemModal"));
        if (modal) modal.hide();
    } catch (error) {
        showAlert(error.message);
    }
}

async function deleteMenuItem(itemId) {
    try {
        await apiFetch(`${API.RESTAURANT_OWNER}/menu/items/${itemId}`, { method: "DELETE" });
        await fetchOwnerMenuFromApi();
        showAlert("Menu item deleted.", "success");
    } catch (error) {
        showAlert(error.message);
    }
}

async function loadOwnerPendingOrders() {
    const box = document.getElementById("owner-pending-orders");
    try {
        const orders = await apiFetch(`${API.RESTAURANT_OWNER}/orders/pending`);
        box.innerHTML = orders.length
            ? orders.map((order) => `
                <div class="bg-white rounded-4 shadow-sm p-3 mb-2">
                    <div class="d-flex justify-content-between">
                        <strong>Order for delivery</strong>
                        ${statusPill("pending")}
                    </div>
                    <div class="small fd-muted mb-2">${order.address} · ${formatClockTime(order.created_at)}</div>
                    <div class="d-flex gap-2">
                        <button class="btn btn-outline-success btn-sm" onclick="updateOwnerOrderStatus(${order.order_id}, 'ready')">Ready for Pickup</button>
                    </div>
                </div>
            `).join("")
            : emptyState("No pending orders.");
    } catch (error) {
        box.innerHTML = emptyState("Could not load pending orders.");
        showAlert(error.message);
    }
}

async function updateOwnerOrderStatus(orderId, status) {
    try {
        await apiFetch(`${API.RESTAURANT_OWNER}/order/${orderId}/status`, {
            method: "PATCH",
            body: JSON.stringify({ status })
        });
        showAlert(`Order status updated to ${status}.`, "success");
        await loadOwnerPendingOrders();
    } catch (error) {
        showAlert(error.message);
    }
}

async function loadOwnerTransactions() {
    const tbody = document.getElementById("owner-transactions");
    try {
        const transactions = await apiFetch(`${API.PAYMENT_OWNER}/transactions`);
        const successful = transactions.filter((tx) => (tx.status || "").toLowerCase() === "completed");
        tbody.innerHTML = successful.length
            ? successful.map((tx) => `
                <tr>
                    <td class="text-capitalize">${tx.method}</td>
                    <td>$${Number(tx.amount).toFixed(2)}</td>
                    <td>${formatDateTime(tx["created at"])}</td>
                </tr>
            `).join("")
            : `<tr><td colspan="3" class="fd-muted">No successful transactions found.</td></tr>`;
    } catch (error) {
        tbody.innerHTML = `<tr><td colspan="3" class="fd-muted">Failed to load transactions.</td></tr>`;
        // showAlert(error.message);
    }
}

async function loadDeliveryOrderPool() {
    const pool = document.getElementById("delivery-order-pool");
    try {
        const orders = await apiFetch(`${API.ORDER_DELIVERY}/available`);
        pool.innerHTML = orders.length
            ? orders.map((order) => {
                const isCashOnDelivery = (order.payment_method || "").toLowerCase() === "cash_on_delivery";
                return `
                <div class="bg-white rounded-4 shadow-sm p-3 mb-2">
                    <div class="d-flex justify-content-between">
                        <strong>Pickup from ${order.restaurant_name}</strong>
                        ${statusPill("ready")}
                    </div>
                    <div class="small fd-muted">${order.pickup_address}</div>
                    <div class="small fd-muted mb-2">Drop: ${order.delivery_address} · ${formatRelativeTime(order.ready_since)}</div>
                    ${isCashOnDelivery ? `<div class="small fw-semibold text-danger mb-2">COD: $${Number(order.total_price || 0).toFixed(2)}</div>` : ""}
                    <button class="btn btn-outline-primary btn-sm" onclick="acceptDeliveryOrder(${order.order_id})">Accept Order</button>
                </div>
            `;
            }).join("")
            : emptyState("No orders ready for pickup.");
    } catch (error) {
        pool.innerHTML = emptyState("Could not load ready orders.");
        showAlert(error.message);
    }
}

async function loadDeliveryCurrentOrders() {
    const current = document.getElementById("delivery-current-orders");
    try {
        const orders = await apiFetch(`${API.ORDER_DELIVERY}/orders/current`);
        state.deliveryCurrentOrders = orders;
        
        current.innerHTML = orders.length
            ? orders.map(order => {
                // const isCash = order.payment_method === 'cash_on_delivery' || order.payment_method === 'credit_card';
                const amount = Number(order.total_price || 0).toFixed(2);
                const paymentDisplay = order.payment_method === 'cash_on_delivery'
                    ? `<div class="mt-2 p-2 bg-danger-subtle text-danger rounded-3 small fw-bold">
                        COLLECT CASH: $${amount}
                       </div>` 
                    : `<div class="mt-2 p-2 bg-success-subtle text-success rounded-3 small fw-bold">
                        ✓ Paid via Credit Card
                       </div>`;

                return `
                <div class="card border-0 rounded-4 shadow-sm p-3">
                    <div class="d-flex justify-content-between">
                        <h6 class="fw-bold mb-0">${order.restaurant || "Pickup"}</h6>
                        ${statusPill("out_for_delivery")}
                    </div>
                    <div class="small fd-muted mt-1">To: ${order.delivery || "Customer Address"}</div>
                    
                    <div class="mt-3 border-top pt-2">
                        <div class="small fw-bold text-dark">${order.customer_name || "Customer"}</div>
                        <div class="small fd-muted">${order.customer_number || "No Phone"}</div>
                    </div>

                    ${paymentDisplay}

                    <div class="mt-3 d-grid">
                        <button class="btn btn-success btn-sm rounded-pill fw-bold" onclick="markDelivered(${order.order_id})">Mark as Delivered</button>
                    </div>
                </div>
            `}).join("")
            : emptyState("Ready for a pickup? Accept one on the left.");
    } catch (error) {
        current.innerHTML = emptyState("no active orders.");
    }
}

async function acceptDeliveryOrder(orderId) {
    try {
        await apiFetch(`${API.ORDER_DELIVERY}/${orderId}/accept`, { method: "PATCH" });
        showAlert(`Order #${orderId} accepted.`, "success");
        await Promise.all([loadDeliveryOrderPool(), loadDeliveryCurrentOrders()]);
    } catch (error) {
        showAlert(error.message);
    }
}

async function markDelivered(orderId) {
    try {
        await apiFetch(`${API.ORDER_DELIVERY}/${orderId}/status`, {
            method: "PATCH",
            body: JSON.stringify({ status: "delivered" })
        });
        showAlert(`Order #${orderId} marked delivered.`, "success");
        await Promise.all([loadDeliveryOrderPool(), loadDeliveryCurrentOrders()]);
    } catch (error) {
        showAlert(error.message);
    }
}

function openDeliveryOrderDetail(orderId) {
    const order = state.deliveryCurrentOrders.find((entry) => entry["order id"] === orderId);
    if (!order) return;
    document.getElementById("deliveryDetailTitle").textContent = `Delivery from ${order.restaurant}`;
    document.getElementById("deliveryDetailCustomerName").textContent = order["customer name"] || "N/A";
    document.getElementById("deliveryDetailCustomerNumber").textContent = order["customer number"] || "N/A";
    document.getElementById("deliveryDetailRoute").textContent = `${order.pickup} -> ${order.delivery}`;
    new bootstrap.Modal(document.getElementById("deliveryDetailModal")).show();
}

function cartTotal() {
    return state.cart.items.reduce((sum, item) => sum + item.price * item.quantity, 0);
}

function renderCart() {
    const fab = document.getElementById("cartFab");
    const countNode = document.getElementById("cartFabCount");
    const itemsHost = document.getElementById("cart-items");
    const totalNode = document.getElementById("cart-total");
    if (!fab || !countNode || !itemsHost || !totalNode) return;

    const count = state.cart.items.reduce((sum, item) => sum + item.quantity, 0);
    if (count > 0 && state.role === "customer") fab.classList.remove("d-none");
    else fab.classList.add("d-none");
    countNode.textContent = String(count);
    itemsHost.innerHTML = count
        ? state.cart.items.map((item) => `
            <div class="d-flex justify-content-between align-items-start mb-2 bg-white rounded-4 shadow-sm p-2">
                <div>
                    <div class="fw-semibold">${item.name}</div>
                    <small class="fd-muted">$${item.price.toFixed(2)} x ${item.quantity}</small>
                </div>
                <button class="btn btn-sm btn-light text-danger" onclick="removeFromCart(${item.menu_item_id})">Remove</button>
            </div>
        `).join("")
        : emptyState("Your basket is empty.");
    totalNode.textContent = `$${cartTotal().toFixed(2)}`;
}

function removeFromCart(menuItemId) {
    state.cart.items = state.cart.items.filter((item) => item.menu_item_id !== menuItemId);
    if (!state.cart.items.length) {
        state.cart.restaurantId = null;
        state.cart.restaurantName = "";
    }
    renderCart();
}

async function checkoutCart() {
    if (!state.cart.items.length) {
        showAlert("Your basket is empty.");
        return;
    }
    new bootstrap.Modal(document.getElementById("checkoutModal")).show();
}

async function submitCheckout(evt) {
    evt.preventDefault();
    if (!state.cart.items.length) {
        showAlert("Your basket is empty.");
        return;
    }
    const address = document.getElementById("checkoutAddressInput").value.trim();
    const paymentMethod = document.getElementById("checkoutPaymentInput").value;
    try {
        await apiFetch(`${API.ORDER_CUSTOMER}/orders`, {
            method: "POST",
            body: JSON.stringify({
                delivery_address: address,
                payment_method: paymentMethod,
                items: state.cart.items.map((item) => ({
                    menu_item_id: item.menu_item_id,
                    quantity: item.quantity
                }))
            })
        });
        showAlert(`Order from ${state.cart.restaurantName} placed successfully.`, "success");
        state.cart = { restaurantId: null, restaurantName: "", items: [] };
        renderCart();
        const canvas = bootstrap.Offcanvas.getInstance(document.getElementById("cartCanvas"));
        if (canvas) canvas.hide();
        const checkoutModal = bootstrap.Modal.getInstance(document.getElementById("checkoutModal"));
        if (checkoutModal) checkoutModal.hide();
        await loadCustomerOrders();
    } catch (error) {
        showAlert(error.message);
    }
}

async function submitProfile(evt) {
    evt.preventDefault();
    const body = {
        name: document.getElementById("profileNameInput").value,
        phone_number: document.getElementById("profilePhoneInput").value
    };
    const password = document.getElementById("profilePasswordInput").value.trim();
    if (password) body.password = password;
    try {
        await apiFetch(`${API.USER_AUTH}/profile`, { method: "PUT", body: JSON.stringify(body) });
        showAlert("Profile updated.", "success");
        document.getElementById("profilePasswordInput").value = "";
        const modal = bootstrap.Modal.getInstance(document.getElementById("profileModal"));
        if (modal) modal.hide();
    } catch (error) {
        showAlert(error.message);
    }
}

async function initDashboard() {
    const { role } = getAuth();
    state.role = role;
    if (role === "customer") {
        document.getElementById("customer-dashboard").classList.remove("d-none");
        document.getElementById("cartFab")?.addEventListener("click", () => {
            new bootstrap.Offcanvas(document.getElementById("cartCanvas")).show();
        });
        document.getElementById("checkoutBtn")?.addEventListener("click", checkoutCart);
        await Promise.all([loadCustomerRestaurants(), loadCustomerOrders()]);
        renderCart();
    } else if (role === "owner") {
        document.getElementById("owner-dashboard").classList.remove("d-none");
        loadOwnerCache();
        document.getElementById("restaurantSetupForm").addEventListener("submit", setupRestaurant);
        document.getElementById("menuItemForm").addEventListener("submit", saveMenuItem);
        document.getElementById("restaurantAvailabilitySwitch").addEventListener("change", toggleRestaurantAvailability);
        renderOwnerRestaurantCard();
        renderOwnerMenuCache();
        await Promise.all([fetchOwnerRestaurantFromApi(), fetchOwnerMenuFromApi()]);
        await Promise.all([loadOwnerPendingOrders(), loadOwnerTransactions()]);
    } else if (role === "delivery") {
        document.getElementById("delivery-dashboard").classList.remove("d-none");
        await Promise.all([loadDeliveryOrderPool(), loadDeliveryCurrentOrders()]);
    } else {
        showAlert("Unknown role. Please sign in again.");
        logout();
    }
}

async function refreshRoleData() {
    if (state.role === "customer") {
        await Promise.all([loadCustomerRestaurants(), loadCustomerOrders()]);
    } else if (state.role === "owner") {
        await Promise.all([loadOwnerPendingOrders(), loadOwnerTransactions()]);
    } else if (state.role === "delivery") {
        await Promise.all([loadDeliveryOrderPool(), loadDeliveryCurrentOrders()]);
    }
}

function bindForms() {
    const loginForm = document.getElementById("loginForm");
    if (loginForm) loginForm.addEventListener("submit", handleSignIn);
    const signupForm = document.getElementById("signupForm");
    if (signupForm) signupForm.addEventListener("submit", handleSignUp);
    const profileForm = document.getElementById("profileForm");
    if (profileForm) profileForm.addEventListener("submit", submitProfile);
    const checkoutForm = document.getElementById("checkoutForm");
    if (checkoutForm) checkoutForm.addEventListener("submit", submitCheckout);
    const createRestaurantBtn = document.getElementById("ownerCreateRestaurantBtn");
    if (createRestaurantBtn) {
        createRestaurantBtn.addEventListener("click", () => {
            document.getElementById("restaurantNameInput").value = "";
            document.getElementById("restaurantAddressInput").value = "";
        });
    }
    const editRestaurantBtn = document.getElementById("ownerEditRestaurantBtn");
    if (editRestaurantBtn) {
        editRestaurantBtn.addEventListener("click", () => {
            document.getElementById("restaurantNameInput").value = state.ownerRestaurant?.name || "";
            document.getElementById("restaurantAddressInput").value = state.ownerRestaurant?.address || "";
        });
    }
}

window.showMenu = showMenu;
window.placeOrder = placeOrder;
window.openEditMenuItem = openEditMenuItem;
window.deleteMenuItem = deleteMenuItem;
window.updateOwnerOrderStatus = updateOwnerOrderStatus;
window.acceptDeliveryOrder = acceptDeliveryOrder;
window.markDelivered = markDelivered;
window.removeFromCart = removeFromCart;
window.openOrderDetail = openOrderDetail;
window.openDeliveryOrderDetail = openDeliveryOrderDetail;

document.addEventListener("DOMContentLoaded", async () => {
    const { role, blocked } = checkAuth();
    renderNavbar(role);
    if (blocked) return;
    bindForms();
    if (document.body.dataset.page === "dashboard") {
        await initDashboard();
    }
});