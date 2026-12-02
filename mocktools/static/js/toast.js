/**
 * toast.js — Bootstrap 5 toast notifications.
 * Usage: TFToast.show('Message', 'success' | 'danger' | 'info')
 */
window.TFToast = (function () {
  function show(message, type = 'info', duration = 3500) {
    const container = document.getElementById('toastContainer');
    if (!container) return;

    const icons = { success: 'bi-check-circle-fill', danger: 'bi-x-circle-fill', info: 'bi-info-circle-fill' };
    const colors = { success: '#10b981', danger: '#ef4444', info: '#6366f1' };

    const id = 'toast-' + Date.now();
    const el = document.createElement('div');
    el.id = id;
    el.className = 'toast align-items-center border-0 text-white';
    el.setAttribute('role', 'alert');
    el.style.cssText = `background:${colors[type] || colors.info};border-radius:10px;`;
    el.innerHTML = `
      <div class="d-flex">
        <div class="toast-body d-flex align-items-center gap-2">
          <i class="bi ${icons[type] || icons.info}"></i>
          <span>${message}</span>
        </div>
        <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
      </div>`;

    container.appendChild(el);
    const t = new bootstrap.Toast(el, { delay: duration });
    t.show();
    el.addEventListener('hidden.bs.toast', () => el.remove());
  }

  return { show };
})();
