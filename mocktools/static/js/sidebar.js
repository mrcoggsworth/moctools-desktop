/**
 * sidebar.js — Collapsible sidebar with localStorage persistence.
 * Also handles mobile hamburger + overlay behaviour.
 */
(function () {
  'use strict';

  document.addEventListener('DOMContentLoaded', function () {
    const sidebar  = document.getElementById('tfSidebar');
    const main     = document.getElementById('tfMain');
    const toggleBtn = document.getElementById('sidebarToggle');
    if (!sidebar) return;

    // ── Desktop collapse ──────────────────────────────────────────────────────
    const STORAGE_KEY = 'tf_sidebar_collapsed';

    function setCollapsed(collapsed) {
      sidebar.classList.toggle('collapsed', collapsed);
      localStorage.setItem(STORAGE_KEY, collapsed ? '1' : '0');
    }

    // Restore state
    if (localStorage.getItem(STORAGE_KEY) === '1') {
      sidebar.classList.add('collapsed');
    }

    if (toggleBtn) {
      toggleBtn.addEventListener('click', function () {
        const isNowCollapsed = !sidebar.classList.contains('collapsed');
        setCollapsed(isNowCollapsed);
      });
    }

    // ── Mobile ────────────────────────────────────────────────────────────────
    // Inject overlay + mobile bar
    const overlay = document.createElement('div');
    overlay.className = 'tf-overlay';
    overlay.id = 'tfOverlay';
    document.body.appendChild(overlay);

    const mobileBar = document.createElement('div');
    mobileBar.className = 'tf-mobile-bar';
    mobileBar.innerHTML = `
      <button id="mobileMenuBtn" style="background:none;border:none;color:#fff;font-size:1.4rem;cursor:pointer;">
        <i class="bi bi-list"></i>
      </button>
      <span style="color:#fff;font-weight:700;font-size:1rem;">
        <i class="bi bi-cpu-fill" style="color:var(--tf-accent);margin-right:6px;"></i>MockTools
      </span>
    `;
    if (main) main.prepend(mobileBar);

    const menuBtn = document.getElementById('mobileMenuBtn');
    if (menuBtn) {
      menuBtn.addEventListener('click', function () {
        sidebar.classList.add('mobile-open');
        overlay.classList.add('active');
      });
    }

    overlay.addEventListener('click', function () {
      sidebar.classList.remove('mobile-open');
      overlay.classList.remove('active');
    });
  });
})();
