/**
 * Command Palette — search and open any tool from anywhere.
 * Triggered by Ctrl+K / Cmd+K, sidebar button, or programmatically.
 */
(function () {
  'use strict';

  const backdrop    = document.getElementById('cmdPaletteBackdrop');
  const palette     = document.getElementById('cmdPalette');
  const input       = document.getElementById('cmdPaletteInput');
  const resultsList = document.getElementById('cmdPaletteResults');
  const emptyMsg    = document.getElementById('cmdPaletteEmpty');
  const openBtn     = document.getElementById('cmdPaletteOpen');

  if (!palette) return;

  // Parse tool data injected by the template
  let tools = [];
  try {
    const el = document.getElementById('tfToolsData');
    if (el) tools = JSON.parse(el.textContent);
  } catch (_) {}

  let isOpen = false;
  let activeIndex = -1;
  let filteredTools = [];
  let closeTimer = null;

  // ── Open / Close ───────────────────────────────────────────────────────────
  function openPalette() {
    if (isOpen) return;
    isOpen = true;
    clearTimeout(closeTimer);

    // 1. Make elements visible (display) so transitions can work
    backdrop.style.display = 'block';
    palette.style.display = 'flex';

    // 2. Force a reflow so the browser registers the initial CSS state
    //    (opacity:0 / transform: translateY) before we trigger the transition
    void palette.offsetWidth;

    // 3. Add classes to start the transition
    backdrop.classList.add('tf-palette-backdrop--visible');
    palette.classList.add('tf-palette--open');

    // 4. Reset and populate
    input.value = '';
    renderResults('');
    input.focus();
  }

  function closePalette() {
    if (!isOpen) return;
    isOpen = false;

    palette.classList.remove('tf-palette--open');
    backdrop.classList.remove('tf-palette-backdrop--visible');

    // Hide after transition completes
    closeTimer = setTimeout(() => {
      palette.style.display = 'none';
      backdrop.style.display = 'none';
    }, 200);
  }

  // ── Render ─────────────────────────────────────────────────────────────────
  function escHtml(str) {
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function highlight(text, query) {
    if (!query) return escHtml(text);
    const escaped = query.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    return escHtml(text).replace(new RegExp('(' + escaped + ')', 'gi'), '<mark>$1</mark>');
  }

  function renderResults(query) {
    const q = query.trim().toLowerCase();
    filteredTools = q
      ? tools.filter(t =>
          t.name.toLowerCase().includes(q) ||
          t.category.toLowerCase().includes(q) ||
          t.description.toLowerCase().includes(q)
        )
      : tools.slice();

    activeIndex = filteredTools.length > 0 ? 0 : -1;

    resultsList.innerHTML = filteredTools.map((tool, i) => `
      <li class="tf-palette-item${i === 0 ? ' tf-palette-item--active' : ''}"
          role="option"
          data-index="${i}"
          data-slug="${escHtml(tool.slug)}"
          aria-selected="${i === 0}">
        <span class="tf-palette-item-icon tf-palette-icon--${escHtml(tool.color)}">
          <i class="bi ${escHtml(tool.icon)}"></i>
        </span>
        <span class="tf-palette-item-body">
          <span class="tf-palette-item-name">${highlight(tool.name, q)}</span>
          <span class="tf-palette-item-desc">${highlight(tool.description, q)}</span>
        </span>
        <span class="tf-palette-item-badge tf-palette-badge--${escHtml(tool.color)}">${escHtml(tool.category)}</span>
      </li>
    `).join('');

    if (filteredTools.length > 0) {
      emptyMsg.style.display = 'none';
      resultsList.style.display = '';
    } else {
      emptyMsg.style.display = '';
      resultsList.style.display = 'none';
    }
  }

  function setActive(index) {
    const items = resultsList.querySelectorAll('.tf-palette-item');
    items.forEach((el, i) => {
      el.classList.toggle('tf-palette-item--active', i === index);
      el.setAttribute('aria-selected', i === index);
    });
    activeIndex = index;
    const activeEl = items[index];
    if (activeEl) activeEl.scrollIntoView({ block: 'nearest' });
  }

  function openActiveItem() {
    if (activeIndex < 0 || activeIndex >= filteredTools.length) return;
    const tool = filteredTools[activeIndex];
    closePalette();
    setTimeout(() => {
      if (tool.page_url) {
        window.location.href = tool.page_url;
      } else if (window.TFTools && TFTools.openModal) {
        TFTools.openModal(tool.slug);
      }
    }, 220);
  }

  // ── Keyboard ───────────────────────────────────────────────────────────────
  document.addEventListener('keydown', function (e) {
    if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
      e.preventDefault();
      isOpen ? closePalette() : openPalette();
      return;
    }
    if (!isOpen) return;
    if (e.key === 'Escape') {
      e.stopPropagation();
      closePalette();
    } else if (e.key === 'ArrowDown') {
      e.preventDefault();
      if (filteredTools.length) setActive((activeIndex + 1) % filteredTools.length);
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      if (filteredTools.length) setActive((activeIndex - 1 + filteredTools.length) % filteredTools.length);
    } else if (e.key === 'Enter') {
      e.preventDefault();
      openActiveItem();
    }
  });

  // ── Mouse / touch ──────────────────────────────────────────────────────────
  input.addEventListener('input', function () {
    renderResults(this.value);
  });

  resultsList.addEventListener('click', function (e) {
    const item = e.target.closest('.tf-palette-item');
    if (!item) return;
    activeIndex = parseInt(item.dataset.index, 10);
    openActiveItem();
  });

  resultsList.addEventListener('mousemove', function (e) {
    const item = e.target.closest('.tf-palette-item');
    if (!item) return;
    setActive(parseInt(item.dataset.index, 10));
  });

  backdrop.addEventListener('click', closePalette);
  palette.addEventListener('click', function (e) {
    if (!e.target.closest('.tf-palette-inner')) closePalette();
  });

  if (openBtn) openBtn.addEventListener('click', openPalette);
})();
