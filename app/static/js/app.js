/**
 * QuickLyft — Main JavaScript
 * Handles SocketIO notifications, UI helpers, and shared utilities.
 */

// ─── SocketIO ───────────────────────────────────────────────────────────────
const socket = typeof io !== "undefined" ? io() : null;

if (socket) {
  socket.on("connect", () => {
    console.log("QLyft: socket connected");
  });

  socket.on("new_notification", (data) => {
    showToast(data.title, data.message, data.notification_type);
    updateNotificationBadge();
  });

  socket.on("vehicle_location", (data) => {
    // Picked up by individual page scripts if needed
    window.dispatchEvent(new CustomEvent("ql_vehicle_update", { detail: data }));
  });
}

// ─── Notification badge ─────────────────────────────────────────────────────
function updateNotificationBadge() {
  fetch("/notifications/api/unread-count")
    .then((r) => r.json())
    .then((data) => {
      const badge = document.querySelector(".notif-badge");
      if (badge) {
        badge.textContent = data.count;
        badge.style.display = data.count > 0 ? "inline" : "none";
      }
    })
    .catch(() => {});
}

// ─── Toast notifications ────────────────────────────────────────────────────
function showToast(title, message, type = "system") {
  const colors = {
    booking_update: "#0d6efd",
    weather_alert: "#ffc107",
    tracking_update: "#198754",
    delivery_update: "#0dcaf0",
    emergency: "#dc3545",
    system: "#6c757d",
  };
  const color = colors[type] || colors.system;

  const container = getOrCreateToastContainer();
  const toastId = `toast_${Date.now()}`;
  const toastHtml = `
    <div id="${toastId}" class="toast align-items-center text-white border-0 mb-2" role="alert"
         style="background:${color}; min-width:280px;">
      <div class="d-flex">
        <div class="toast-body">
          <strong>${escapeHtml(title)}</strong><br>
          <small>${escapeHtml(message)}</small>
        </div>
        <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
      </div>
    </div>`;
  container.insertAdjacentHTML("beforeend", toastHtml);
  const toastEl = document.getElementById(toastId);
  const toast = new bootstrap.Toast(toastEl, { delay: 5000 });
  toast.show();
  toastEl.addEventListener("hidden.bs.toast", () => toastEl.remove());
}

function getOrCreateToastContainer() {
  let c = document.getElementById("ql-toast-container");
  if (!c) {
    c = document.createElement("div");
    c.id = "ql-toast-container";
    c.style.cssText =
      "position:fixed;top:70px;right:16px;z-index:9999;display:flex;flex-direction:column;align-items:flex-end;";
    document.body.appendChild(c);
  }
  return c;
}

// ─── Helpers ─────────────────────────────────────────────────────────────────
function escapeHtml(str) {
  const d = document.createElement("div");
  d.textContent = str;
  return d.innerHTML;
}

function haversineKm(lat1, lng1, lat2, lng2) {
  const R = 6371;
  const toRad = (d) => (d * Math.PI) / 180;
  const dLat = toRad(lat2 - lat1);
  const dLng = toRad(lng2 - lng1);
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLng / 2) ** 2;
  return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

function formatJMD(amount) {
  return `JMD ${Number(amount).toLocaleString("en-JM", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;
}

// ─── Confirm dialogs ─────────────────────────────────────────────────────────
document.querySelectorAll("[data-confirm]").forEach((el) => {
  el.addEventListener("click", (e) => {
    if (!confirm(el.dataset.confirm)) e.preventDefault();
  });
});

// ─── Auto-dismiss alerts ─────────────────────────────────────────────────────
setTimeout(() => {
  document.querySelectorAll(".alert.alert-success, .alert.alert-info").forEach((el) => {
    const bsAlert = bootstrap.Alert.getOrCreateInstance(el);
    if (bsAlert) bsAlert.close();
  });
}, 5000);

// ─── Poll notification count every 30s ───────────────────────────────────────
setInterval(updateNotificationBadge, 30000);
document.addEventListener("DOMContentLoaded", updateNotificationBadge);
