/**
 * theme.js — Applies data-bs-theme based on the server-set data-theme attribute.
 * Themes are stored in the database and rendered server-side; this script ensures
 * Bootstrap receives the correct dark/light signal immediately on parse.
 */
(function () {
  'use strict';

  const DARK_THEMES = ['midnight', 'terminal', 'dracula', 'abyss', 'cyberpunk'];
  const theme = document.documentElement.getAttribute('data-theme') || 'ember';
  document.documentElement.setAttribute(
    'data-bs-theme',
    DARK_THEMES.includes(theme) ? 'dark' : 'light'
  );
})();
