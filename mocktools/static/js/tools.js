/**
 * tools.js — All tool interactions via fetch(). No page reloads.
 * Covers: modal open, regex tester, password generator, favorites.
 */

// ── CSRF helper ───────────────────────────────────────────────────────────────
function getCsrfToken() {
  const match = document.cookie.match(/csrftoken=([^;]+)/);
  return match ? match[1] : '';
}

function fetchPost(url, formData) {
  formData.append('csrfmiddlewaretoken', getCsrfToken());
  return fetch(url, {
    method:  'POST',
    body:    formData,
    headers: { 'X-CSRFToken': getCsrfToken() },
  }).then(r => r.json());
}

// ── Chip checkbox interactivity ────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', function () {
  document.querySelectorAll('.tf-checkbox-chip').forEach(chip => {
    const cb = chip.querySelector('input[type="checkbox"]');
    if (!cb) return;
    chip.addEventListener('click', function (e) {
      if (e.target === cb) return; // let native handle
      cb.checked = !cb.checked;
      chip.classList.toggle('checked', cb.checked);
    });
    cb.addEventListener('change', function () {
      chip.classList.toggle('checked', cb.checked);
    });
    // Sync initial state
    chip.classList.toggle('checked', cb.checked);
  });
});

// ── Export data store (populated by each tool on successful run) ──────────────
window._tfExportData = {};

// ── TFTools namespace ─────────────────────────────────────────────────────────
window.TFTools = (function () {

  const modals = {};

  function getModal(slug) {
    if (!modals[slug]) {
      const el = document.getElementById(`modal-${slug}`);
      if (!el) return null;
      modals[slug] = new bootstrap.Modal(el, { backdrop: true, keyboard: true });
    }
    return modals[slug];
  }

  function openModal(slug) {
    const m = getModal(slug);
    if (m) m.show();
  }

  // ── Favorites ───────────────────────────────────────────────────────────────
  // gridFavorites and its header are always present in the DOM (hidden when empty).
  // We MOVE the card DOM node directly — btn.closest() gives us the card without
  // any slug lookup that could fail when a card is paginated off-screen.
  let _refreshGrids = null; // set by initSearch

  function toggleFavorite(event, slug, btn) {
    event.stopPropagation();
    const fd = new FormData();
    fd.append('slug', slug);
    fetchPost('/tools/favorite/', fd).then(data => {
      if (!data.success) { TFToast.show(data.error || 'Error', 'danger'); return; }

      const icon    = btn.querySelector('i');
      const card    = btn.closest('.tf-tool-card');
      const gridFav = document.getElementById('gridFavorites');
      const gridAll = document.getElementById('gridAll');
      const secFav  = document.getElementById('tf-favorites');

      if (data.is_favorite) {
        btn.classList.add('is-favorite');
        icon.className = 'bi bi-star-fill';
        btn.title = 'Remove from favorites';
        if (card && gridFav) {
          card.style.removeProperty('display');
          gridFav.appendChild(card);
          gridFav.style.removeProperty('display');
          if (secFav) secFav.style.removeProperty('display');
        }
        TFToast.show('Added to favorites', 'success');
      } else {
        btn.classList.remove('is-favorite');
        icon.className = 'bi bi-star';
        btn.title = 'Add to favorites';
        if (card && gridAll) {
          card.style.removeProperty('display');
          gridAll.appendChild(card);
          if (gridFav && gridFav.querySelectorAll('.tf-tool-card').length === 0) {
            gridFav.style.display = 'none';
            if (secFav) secFav.style.display = 'none';
          }
        }
        TFToast.show('Removed from favorites', 'info');
      }

      if (_refreshGrids) _refreshGrids();
    }).catch(() => TFToast.show('Network error', 'danger'));
  }

  // ══════════════════════════════════════════════════════════════════════════
  // REGEX TESTER
  // ══════════════════════════════════════════════════════════════════════════

  function runRegex() {
    const pattern = document.getElementById('regexPattern').value.trim();
    const input   = document.getElementById('regexInput').value;
    const runBtn  = document.getElementById('regexRunBtn');

    if (!pattern) { TFToast.show('Enter a pattern first.', 'danger'); return; }

    // Collect checked flags
    const flags = [];
    document.querySelectorAll('#regexFlags input:checked').forEach(cb => flags.append
      ? null : flags.push(cb.value));
    // fallback
    document.querySelectorAll('#regexFlags .tf-checkbox-chip input').forEach(cb => {
      if (cb.checked) flags.push(cb.value);
    });

    const fd = new FormData();
    fd.append('pattern',     pattern);
    fd.append('test_string', input);
    flags.forEach(f => fd.append('flags', f));

    runBtn.disabled = true;
    runBtn.innerHTML = '<span class="spinner-border spinner-border-sm"></span> Testing…';

    fetchPost('/tools/regex-tester/', fd).then(data => {
      runBtn.disabled = false;
      runBtn.innerHTML = '<i class="bi bi-play-fill"></i> Test Pattern';

      if (!data.success) {
        document.getElementById('regexHighlighted').innerHTML =
          `<span style="color:#ef4444;">${escHtml(data.error)}</span>`;
        document.getElementById('regexMatches').innerHTML =
          '<span style="color:var(--tf-text-muted);font-size:.85rem;">Fix the error above.</span>';
        document.getElementById('regexStats').style.display = 'none';
        return;
      }

      // Highlighted text
      renderHighlighted(input, data.matches);

      // Match chips
      const mc = document.getElementById('regexMatches');
      if (data.matches.length === 0) {
        mc.innerHTML = '<span style="color:var(--tf-text-muted);font-size:.85rem;">No matches found.</span>';
      } else {
        mc.innerHTML = data.matches.map((m, i) =>
          `<span class="tf-match-chip">
            <strong>#${i + 1}</strong>
            ${escHtml(m.match)}
            <span style="opacity:.6;font-size:.75rem;">[${m.start}:${m.end}]</span>
            ${m.groups.length ? `<span style="opacity:.6;">groups: ${m.groups.map(g => escHtml(g||'∅')).join(', ')}</span>` : ''}
          </span>`
        ).join('');
      }

      // Stats
      document.getElementById('regexStats').style.display = 'block';
      document.getElementById('regexMatchCount').textContent =
        `${data.match_count} match${data.match_count !== 1 ? 'es' : ''}`;
      const fm = document.getElementById('regexFullMatch');
      fm.textContent = data.is_full_match ? 'Full match ✓' : '';
      fm.style.background = data.is_full_match ? 'var(--tf-emerald-soft)' : 'transparent';
      fm.style.color       = data.is_full_match ? 'var(--tf-emerald)' : '';

      TFToast.show(`${data.match_count} match(es) found.`, data.match_count > 0 ? 'success' : 'info');

      window._tfExportData['regex-tester'] = {
        tool: 'Regex Tester',
        timestamp: new Date().toISOString(),
        input: { pattern, test_string: input, flags },
        matches: data.matches,
        match_count: data.match_count,
        is_full_match: data.is_full_match,
      };

      const xbR = document.getElementById('regexExportBtn');
      if (xbR) xbR.disabled = false;
    }).catch(() => {
      runBtn.disabled = false;
      runBtn.innerHTML = '<i class="bi bi-play-fill"></i> Test Pattern';
      TFToast.show('Server error. Try again.', 'danger');
    });
  }

  function renderHighlighted(text, matches) {
    const box = document.getElementById('regexHighlighted');
    if (matches.length === 0) { box.textContent = text || ''; return; }

    // Build non-overlapping segments
    const segments = [];
    let cursor = 0;
    const sorted = [...matches].sort((a, b) => a.start - b.start);

    sorted.forEach(m => {
      if (m.start > cursor) segments.push({ text: text.slice(cursor, m.start), highlight: false });
      if (m.end > cursor) {
        segments.push({ text: text.slice(Math.max(cursor, m.start), m.end), highlight: true });
        cursor = m.end;
      }
    });
    if (cursor < text.length) segments.push({ text: text.slice(cursor), highlight: false });

    box.innerHTML = segments.map(s =>
      s.highlight
        ? `<mark class="tf-highlight">${escHtml(s.text)}</mark>`
        : escHtml(s.text)
    ).join('');
  }

  function regexClear() {
    document.getElementById('regexPattern').value = '';
    document.getElementById('regexInput').value   = '';
    document.getElementById('regexHighlighted').innerHTML =
      '<span style="color:var(--tf-text-muted);">Results appear here…</span>';
    document.getElementById('regexMatches').innerHTML =
      '<span style="color:var(--tf-text-muted);font-size:.85rem;">No matches yet.</span>';
    document.getElementById('regexStats').style.display = 'none';
    // Uncheck all flags
    document.querySelectorAll('#regexFlags .tf-checkbox-chip').forEach(chip => {
      const cb = chip.querySelector('input');
      if (cb) { cb.checked = false; chip.classList.remove('checked'); }
    });
    delete window._tfExportData['regex-tester'];
    const xbR = document.getElementById('regexExportBtn');
    if (xbR) xbR.disabled = true;
  }

  // Live testing on input (debounced 400ms)
  document.addEventListener('DOMContentLoaded', function () {
    let debounceTimer;
    ['regexPattern', 'regexInput'].forEach(id => {
      const el = document.getElementById(id);
      if (el) {
        el.addEventListener('input', () => {
          clearTimeout(debounceTimer);
          debounceTimer = setTimeout(() => {
            if (document.getElementById('regexPattern').value.trim()) runRegex();
          }, 400);
        });
      }
    });

    // Flag chips trigger re-run
    document.querySelectorAll('#regexFlags .tf-checkbox-chip input').forEach(cb => {
      cb.addEventListener('change', () => {
        if (document.getElementById('regexPattern').value.trim()) runRegex();
      });
    });
  });

  // ══════════════════════════════════════════════════════════════════════════
  // PASSWORD GENERATOR
  // ══════════════════════════════════════════════════════════════════════════

  function generatePasswords() {
    const length = document.getElementById('pwdLength').value;
    const count  = document.getElementById('pwdCount').value;
    const genBtn = document.getElementById('pwdGenBtn');

    const getChip = key => {
      const chip = document.querySelector(`[data-key="${key}"]`);
      return chip ? chip.classList.contains('checked') : false;
    };

    const fd = new FormData();
    fd.append('length',            length);
    fd.append('count',             count);
    fd.append('use_upper',         getChip('use_upper')   ? 'true' : 'false');
    fd.append('use_lower',         getChip('use_lower')   ? 'true' : 'false');
    fd.append('use_digits',        getChip('use_digits')  ? 'true' : 'false');
    fd.append('use_symbols',       getChip('use_symbols') ? 'true' : 'false');
    fd.append('exclude_ambiguous', getChip('exclude_ambiguous') ? 'true' : 'false');

    genBtn.disabled = true;
    genBtn.innerHTML = '<span class="spinner-border spinner-border-sm"></span> Generating…';

    fetchPost('/tools/password-generator/', fd).then(data => {
      genBtn.disabled = false;
      genBtn.innerHTML = '<i class="bi bi-key-fill"></i> Generate';

      if (!data.success) { TFToast.show(data.error, 'danger'); return; }

      const list = document.getElementById('pwdList');
      list.innerHTML = data.passwords.map(pwd =>
        `<div class="tf-pwd-entry">
          <span class="tf-pwd-value">${escHtml(pwd)}</span>
          <button class="tf-copy-btn" onclick="TFTools.copyText(event,'${escHtml(pwd)}')" title="Copy">
            <i class="bi bi-clipboard"></i>
          </button>
        </div>`
      ).join('');

      const strengthLabel = entropyLabel(data.entropy_bits);
      document.getElementById('pwdEntropy').innerHTML =
        `Entropy: <strong>${data.entropy_bits} bits</strong> &mdash;
         Charset: <strong>${data.charset_size}</strong> chars &mdash;
         Strength: <strong style="color:${strengthLabel.color};">${strengthLabel.text}</strong>`;

      document.getElementById('pwdResults').style.display = 'block';
      TFToast.show(`${data.passwords.length} password(s) generated.`, 'success');

      window._tfExportData['password-generator'] = {
        tool: 'Password Generator',
        timestamp: new Date().toISOString(),
        settings: {
          length: parseInt(length), count: parseInt(count),
          use_upper: getChip('use_upper'), use_lower: getChip('use_lower'),
          use_digits: getChip('use_digits'), use_symbols: getChip('use_symbols'),
          exclude_ambiguous: getChip('exclude_ambiguous'),
        },
        entropy_bits: data.entropy_bits,
        charset_size: data.charset_size,
        passwords: data.passwords,
      };

      const xbP = document.getElementById('pwdExportBtn');
      if (xbP) xbP.disabled = false;
    }).catch(() => {
      genBtn.disabled = false;
      genBtn.innerHTML = '<i class="bi bi-key-fill"></i> Generate';
      TFToast.show('Server error. Try again.', 'danger');
    });
  }

  function entropyLabel(bits) {
    if (bits < 40)  return { text: 'Very Weak', color: '#ef4444' };
    if (bits < 60)  return { text: 'Weak',      color: '#f97316' };
    if (bits < 80)  return { text: 'Fair',       color: '#eab308' };
    if (bits < 100) return { text: 'Strong',     color: '#22c55e' };
    return              { text: 'Very Strong', color: '#10b981' };
  }

  function pwdClear() {
    document.getElementById('pwdList').innerHTML   = '';
    document.getElementById('pwdEntropy').innerHTML = '';
    document.getElementById('pwdResults').style.display = 'none';
    delete window._tfExportData['password-generator'];
    const xbP = document.getElementById('pwdExportBtn');
    if (xbP) xbP.disabled = true;
  }

  function copyText(event, text) {
    event.stopPropagation();
    navigator.clipboard.writeText(text).then(() => {
      const btn = event.currentTarget;
      btn.innerHTML = '<i class="bi bi-clipboard-check" style="color:var(--tf-emerald);"></i>';
      setTimeout(() => { btn.innerHTML = '<i class="bi bi-clipboard"></i>'; }, 1800);
      TFToast.show('Copied to clipboard!', 'success', 2000);
    });
  }

  // ══════════════════════════════════════════════════════════════════════════
  // HASH GENERATOR
  // ══════════════════════════════════════════════════════════════════════════

  function runHash() {
    const text    = document.getElementById('hashInput').value;
    const hmacKey = document.getElementById('hashHmacKey').value.trim();
    const runBtn  = document.getElementById('hashRunBtn');

    if (!text) { TFToast.show('Enter some text first.', 'danger'); return; }

    const fd = new FormData();
    fd.append('text', text);
    if (hmacKey) fd.append('hmac_key', hmacKey);

    runBtn.disabled = true;
    runBtn.innerHTML = '<span class="spinner-border spinner-border-sm"></span> Hashing…';

    fetchPost('/tools/hash-generator/', fd).then(data => {
      runBtn.disabled = false;
      runBtn.innerHTML = '<i class="bi bi-fingerprint"></i> Hash';

      if (!data.success) { TFToast.show(data.error, 'danger'); return; }

      const label = document.getElementById('hashResultsLabel');
      label.textContent = data.hmac_mode ? 'HMAC Hashes' : 'Hashes';

      const list = document.getElementById('hashList');
      list.innerHTML = Object.entries(data.hashes).map(([algo, hash]) =>
        `<div class="tf-pwd-entry" style="flex-direction:column;align-items:flex-start;gap:4px;">
          <div style="display:flex;justify-content:space-between;width:100%;align-items:center;">
            <span class="tf-form-label" style="margin:0;">${escHtml(algo)}</span>
            <button class="tf-copy-btn" onclick="TFTools.copyText(event,'${escHtml(hash)}')" title="Copy">
              <i class="bi bi-clipboard"></i>
            </button>
          </div>
          <span class="tf-pwd-value" style="font-size:0.78rem;color:var(--tf-text-muted);">${escHtml(hash)}</span>
        </div>`
      ).join('');

      document.getElementById('hashResults').style.display = 'block';
      TFToast.show('Hashes computed.', 'success');

      window._tfExportData['hash-generator'] = {
        tool: 'Hash Generator',
        timestamp: new Date().toISOString(),
        input: text,
        hmac_mode: data.hmac_mode,
        hashes: data.hashes,
      };

      const xbH = document.getElementById('hashExportBtn');
      if (xbH) xbH.disabled = false;
    }).catch(err => {
      runBtn.disabled = false;
      runBtn.innerHTML = '<i class="bi bi-fingerprint"></i> Hash';
      console.error('[Hash Generator]', err);
      TFToast.show('Error: ' + (err && err.message ? err.message : 'Server error. Try again.'), 'danger');
    });
  }

  function hashClear() {
    document.getElementById('hashInput').value   = '';
    document.getElementById('hashHmacKey').value = '';
    document.getElementById('hashList').innerHTML = '';
    document.getElementById('hashResults').style.display = 'none';
    delete window._tfExportData['hash-generator'];
    const xbH = document.getElementById('hashExportBtn');
    if (xbH) xbH.disabled = true;
  }

  // Live hashing on input (debounced)
  document.addEventListener('DOMContentLoaded', function () {
    let hashTimer;
    ['hashInput', 'hashHmacKey'].forEach(id => {
      const el = document.getElementById(id);
      if (el) {
        el.addEventListener('input', () => {
          clearTimeout(hashTimer);
          hashTimer = setTimeout(() => {
            if (document.getElementById('hashInput').value) runHash();
          }, 450);
        });
      }
    });
  });

  // ══════════════════════════════════════════════════════════════════════════
  // BASE64
  // ══════════════════════════════════════════════════════════════════════════

  let _b64Mode    = 'encode';
  let _b64Variant = 'standard';

  function b64SetMode(mode) {
    _b64Mode = mode;
    document.getElementById('b64ModeEncode').classList.toggle('checked', mode === 'encode');
    document.getElementById('b64ModeDecode').classList.toggle('checked', mode === 'decode');
    document.getElementById('b64InputLabel').textContent  = mode === 'encode' ? 'Input Text' : 'Base64 Input';
    document.getElementById('b64OutputLabel').textContent = mode === 'encode' ? 'Encoded'    : 'Decoded Text';
    document.getElementById('b64Input').placeholder       = mode === 'encode' ? 'Enter text to encode…' : 'Paste Base64 to decode…';
    base64Clear();
  }

  function b64SetVariant(variant) {
    _b64Variant = variant;
    document.getElementById('b64VarStandard').classList.toggle('checked', variant === 'standard');
    document.getElementById('b64VarUrlsafe').classList.toggle('checked', variant === 'urlsafe');
    if (document.getElementById('b64Input').value) runBase64();
  }

  function runBase64() {
    const text   = document.getElementById('b64Input').value;
    const runBtn = document.getElementById('b64RunBtn');
    const errEl  = document.getElementById('b64Error');

    if (!text) { base64Clear(); return; }

    const fd = new FormData();
    fd.append('text', text);
    fd.append('mode', _b64Mode);
    fd.append('variant', _b64Variant);

    runBtn.disabled = true;

    fetchPost('/tools/base64/', fd).then(data => {
      runBtn.disabled = false;

      errEl.style.display = 'none';
      if (!data.success) {
        errEl.textContent = data.error;
        errEl.style.display = 'block';
        document.getElementById('b64OutputWrap').style.display = 'none';
        return;
      }

      document.getElementById('b64Output').value = data.result;
      document.getElementById('b64OutputWrap').style.display = 'block';

      window._tfExportData['base64'] = {
        tool: 'Base64',
        timestamp: new Date().toISOString(),
        mode: _b64Mode,
        variant: _b64Variant,
        input: text,
        result: data.result,
      };

      const xbB = document.getElementById('b64ExportBtn');
      if (xbB) xbB.disabled = false;
    }).catch(() => {
      runBtn.disabled = false;
      TFToast.show('Server error. Try again.', 'danger');
    });
  }

  function b64Swap() {
    const output = document.getElementById('b64Output');
    if (!output.value) return;
    const swappedValue = output.value;
    b64SetMode(_b64Mode === 'encode' ? 'decode' : 'encode');
    document.getElementById('b64Input').value = swappedValue;
    runBase64();
  }

  function base64Clear() {
    document.getElementById('b64Input').value = '';
    document.getElementById('b64Output').value = '';
    document.getElementById('b64OutputWrap').style.display = 'none';
    document.getElementById('b64Error').style.display = 'none';
    delete window._tfExportData['base64'];
    const xbB = document.getElementById('b64ExportBtn');
    if (xbB) xbB.disabled = true;
  }

  // Live conversion on input (debounced)
  document.addEventListener('DOMContentLoaded', function () {
    let b64Timer;
    const el = document.getElementById('b64Input');
    if (el) {
      el.addEventListener('input', () => {
        clearTimeout(b64Timer);
        b64Timer = setTimeout(runBase64, 350);
      });
    }
  });

  // ══════════════════════════════════════════════════════════════════════════
  // JWT DECODER
  // ══════════════════════════════════════════════════════════════════════════

  function runJwt() {
    const token  = document.getElementById('jwtInput').value.trim();
    const runBtn = document.getElementById('jwtRunBtn');
    const errEl  = document.getElementById('jwtError');

    if (!token) { TFToast.show('Paste a JWT first.', 'danger'); return; }

    const fd = new FormData();
    fd.append('token', token);

    runBtn.disabled = true;
    runBtn.innerHTML = '<span class="spinner-border spinner-border-sm"></span> Decoding…';

    fetchPost('/tools/jwt-decoder/', fd).then(data => {
      runBtn.disabled = false;
      runBtn.innerHTML = '<i class="bi bi-shield-lock-fill"></i> Decode';

      errEl.style.display = 'none';
      if (!data.success) {
        errEl.textContent = data.error;
        errEl.style.display = 'block';
        document.getElementById('jwtResults').style.display = 'none';
        return;
      }

      document.getElementById('jwtHeader').textContent  = JSON.stringify(data.header, null, 2);
      document.getElementById('jwtPayload').textContent = JSON.stringify(data.payload, null, 2);
      document.getElementById('jwtSignature').textContent = data.signature;

      // Expiry banners
      const expired = document.getElementById('jwtExpiredBanner');
      const valid   = document.getElementById('jwtValidBanner');
      expired.style.display = 'none';
      valid.style.display   = 'none';
      if (data.is_expired)          expired.style.display = 'block';
      else if (data.time_claims.exp) valid.style.display  = 'block';

      // Time claims
      const timeWrap   = document.getElementById('jwtTimeWrap');
      const timeClaims = document.getElementById('jwtTimeClaims');
      const claimLabels = { exp: 'Expires', iat: 'Issued At', nbf: 'Not Before' };
      const entries = Object.entries(data.time_claims);
      if (entries.length) {
        timeClaims.innerHTML = entries.map(([k, v]) =>
          `<div class="tf-pwd-entry" style="flex-direction:column;align-items:flex-start;gap:2px;min-width:220px;flex:1;">
            <span class="tf-form-label" style="margin:0;">${claimLabels[k] || k}</span>
            <span style="font-family:var(--tf-mono);font-size:0.82rem;">${escHtml(v)}</span>
          </div>`
        ).join('');
        timeWrap.style.display = 'block';
      } else {
        timeWrap.style.display = 'none';
      }

      document.getElementById('jwtResults').style.display = 'block';
      TFToast.show('JWT decoded.', 'success');

      window._tfExportData['jwt-decoder'] = {
        tool: 'JWT Decoder',
        timestamp: new Date().toISOString(),
        header: data.header,
        payload: data.payload,
        signature: data.signature,
        time_claims: data.time_claims,
        is_expired: data.is_expired,
      };

      const xbJ = document.getElementById('jwtExportBtn');
      if (xbJ) xbJ.disabled = false;
    }).catch(() => {
      runBtn.disabled = false;
      runBtn.innerHTML = '<i class="bi bi-shield-lock-fill"></i> Decode';
      TFToast.show('Server error. Try again.', 'danger');
    });
  }

  function jwtClear() {
    document.getElementById('jwtInput').value = '';
    document.getElementById('jwtResults').style.display = 'none';
    document.getElementById('jwtError').style.display   = 'none';
    document.getElementById('jwtExpiredBanner').style.display = 'none';
    document.getElementById('jwtValidBanner').style.display   = 'none';
    delete window._tfExportData['jwt-decoder'];
    const xbJ = document.getElementById('jwtExportBtn');
    if (xbJ) xbJ.disabled = true;
  }

  // Live decode on paste/input (debounced)
  document.addEventListener('DOMContentLoaded', function () {
    let jwtTimer;
    const el = document.getElementById('jwtInput');
    if (el) {
      el.addEventListener('input', () => {
        clearTimeout(jwtTimer);
        jwtTimer = setTimeout(() => {
          if (document.getElementById('jwtInput').value.trim()) runJwt();
        }, 400);
      });
    }
  });

  // ── Utilities ────────────────────────────────────────────────────────────────
  function escHtml(str) {
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');
  }

  // ── Tool search + filter + pagination ────────────────────────────────────

  (function initSearch() {
    const searchInput  = document.getElementById('toolSearch');
    const searchClear  = document.getElementById('toolSearchClear');
    const filterChips  = document.querySelectorAll('.tf-filter-chip');
    const noResults    = document.getElementById('toolNoResults');
    const secFavorites = document.querySelector('.tf-section-favorites');
    const secAll       = document.querySelector('.tf-section-all');
    const pageEl       = document.getElementById('toolPagination');

    if (!searchInput) return;

    let pageSize       = 5;
    let activeFilters  = new Set();   // empty = show all
    let currentPage    = 1;

    function getPageNums(page, total) {
      if (total <= 7) return Array.from({ length: total }, (_, i) => i + 1);
      const out = [1];
      if (page > 3) out.push('…');
      for (let i = Math.max(2, page - 1); i <= Math.min(total - 1, page + 1); i++) out.push(i);
      if (page < total - 2) out.push('…');
      out.push(total);
      return out;
    }

    function renderPagination(page, total) {
      if (!pageEl) return;
      if (total <= 1 && document.querySelectorAll('#gridAll .tf-tool-card').length === 0) { pageEl.style.display = 'none'; return; }
      pageEl.style.display = '';
      const nums = getPageNums(page, total);
      let html = '<div class="tf-pagination">';
      html += `<button class="tf-page-btn" data-page="${page - 1}" ${page === 1 ? 'disabled' : ''}><i class="bi bi-chevron-left"></i></button>`;
      nums.forEach(n => {
        if (n === '…') {
          html += '<span class="tf-page-ellipsis">…</span>';
        } else {
          html += `<button class="tf-page-btn${n === page ? ' active' : ''}" data-page="${n}">${n}</button>`;
        }
      });
      html += `<button class="tf-page-btn" data-page="${page + 1}" ${page === total ? 'disabled' : ''}><i class="bi bi-chevron-right"></i></button>`;
      html += '<span class="tf-page-sizer">Show: <select class="tf-page-size-select" data-action="page-size">';
      [5, 10, 15, 20].forEach(n => {
        html += `<option value="${n}"${n === pageSize ? ' selected' : ''}>${n}</option>`;
      });
      html += '</select></span>';
      html += '</div>';
      pageEl.innerHTML = html;
    }

    if (pageEl) {
      pageEl.addEventListener('click', function (e) {
        const btn = e.target.closest('.tf-page-btn');
        if (!btn || btn.disabled) return;
        currentPage = parseInt(btn.dataset.page, 10);
        applyFilters(false);
        const grid = document.getElementById('gridAll');
        if (grid) grid.scrollIntoView({ behavior: 'smooth', block: 'start' });
      });
      pageEl.addEventListener('change', function (e) {
        const sel = e.target.closest('[data-action="page-size"]');
        if (!sel) return;
        pageSize = parseInt(sel.value, 10);
        applyFilters();
      });
    }

    function applyFilters(resetPage) {
      if (resetPage !== false) currentPage = 1;

      const query = searchInput.value.trim().toLowerCase();
      searchClear.style.display = query ? '' : 'none';

      // Favorites grid — no pagination
      const favCards = document.querySelectorAll('#gridFavorites .tf-tool-card');
      favCards.forEach(card => {
        const name     = card.dataset.name     || '';
        const category = card.dataset.category || '';
        const matchesQ = !query || name.includes(query) || category.includes(query);
        const matchesF = activeFilters.size === 0 || activeFilters.has(category);
        card.style.display = (matchesQ && matchesF) ? '' : 'none';
      });

      // All tools grid — collect matches, then paginate
      const allCards = document.querySelectorAll('#gridAll .tf-tool-card');
      const matching = [];
      allCards.forEach(card => {
        const name     = card.dataset.name     || '';
        const category = card.dataset.category || '';
        const matchesQ = !query || name.includes(query) || category.includes(query);
        const matchesF = activeFilters.size === 0 || activeFilters.has(category);
        if (matchesQ && matchesF) matching.push(card);
        card.style.display = 'none';
      });

      const totalPages = Math.max(1, Math.ceil(matching.length / pageSize));
      if (currentPage > totalPages) currentPage = totalPages;
      const start = (currentPage - 1) * pageSize;
      const end   = start + pageSize;
      matching.forEach((card, i) => {
        card.style.display = (i >= start && i < end) ? '' : 'none';
      });

      // Hide section headers when a filter is active; keep favorites header hidden when empty
      const searching = query || activeFilters.size > 0;
      const secFavEl  = document.getElementById('tf-favorites');
      const favGridEl = document.getElementById('gridFavorites');
      const hasFavs   = !!(favGridEl && favGridEl.querySelector('.tf-tool-card'));
      if (secFavEl)  secFavEl.style.display  = (searching || !hasFavs) ? 'none' : '';
      if (favGridEl) favGridEl.style.display  = hasFavs ? '' : 'none';
      if (secAll)    secAll.style.display     = searching ? 'none' : '';

      noResults.style.display = matching.length === 0 ? '' : 'none';
      renderPagination(currentPage, totalPages);
    }

    _refreshGrids = applyFilters;
    searchInput.addEventListener('input', applyFilters);

    searchClear.addEventListener('click', function () {
      searchInput.value = '';
      applyFilters();
      searchInput.focus();
    });

    filterChips.forEach(chip => {
      chip.addEventListener('click', function () {
        const filter = this.dataset.filter;
        if (filter === 'all') {
          activeFilters.clear();
        } else {
          if (activeFilters.has(filter)) {
            activeFilters.delete(filter);
          } else {
            activeFilters.add(filter);
          }
        }
        // Sync active class: "All" is active only when nothing is selected
        filterChips.forEach(c => {
          const f = c.dataset.filter;
          c.classList.toggle('active', f === 'all' ? activeFilters.size === 0 : activeFilters.has(f));
        });
        applyFilters();
      });
    });

    // Run once on load to apply initial pagination
    applyFilters();
  })();

  // ══════════════════════════════════════════════════════════════════════════
  // COLOR PICKER
  // ══════════════════════════════════════════════════════════════════════════

  // ── Color math ────────────────────────────────────────────────────────────

  function _cpLinear(c) {
    c /= 255;
    return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
  }
  function _cpSrgb(c) {
    return Math.min(255, Math.max(0, Math.round(
      (c <= 0.0031308 ? 12.92 * c : 1.055 * Math.pow(c, 1 / 2.4) - 0.055) * 255
    )));
  }

  function _cpRgbToOklab(r, g, b) {
    const l = Math.cbrt(0.4122214708 * _cpLinear(r) + 0.5363325363 * _cpLinear(g) + 0.0514459929 * _cpLinear(b));
    const m = Math.cbrt(0.2119034982 * _cpLinear(r) + 0.6806995451 * _cpLinear(g) + 0.1073969566 * _cpLinear(b));
    const s = Math.cbrt(0.0883024619 * _cpLinear(r) + 0.2817188376 * _cpLinear(g) + 0.6299787005 * _cpLinear(b));
    return [
      0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
      1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
      0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s,
    ];
  }

  function _cpOklabToRgb(L, a, b) {
    const l_ = L + 0.3963377774 * a + 0.2158037573 * b;
    const m_ = L - 0.1055613458 * a - 0.0638541728 * b;
    const s_ = L - 0.0894841775 * a - 1.2914855480 * b;
    const l = l_ * l_ * l_, m = m_ * m_ * m_, s = s_ * s_ * s_;
    return [
      _cpSrgb(+4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s),
      _cpSrgb(-1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s),
      _cpSrgb(-0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s),
    ];
  }

  function _cpRgbToOklch(r, g, b) {
    const [L, a, ob] = _cpRgbToOklab(r, g, b);
    const C = Math.sqrt(a * a + ob * ob);
    let H = Math.atan2(ob, a) * 180 / Math.PI;
    if (H < 0) H += 360;
    return [L, C, H];
  }

  function _cpOklchToRgb(L, C, H) {
    const hr = H * Math.PI / 180;
    return _cpOklabToRgb(L, C * Math.cos(hr), C * Math.sin(hr));
  }

  function _cpRgbToHsl(r, g, b) {
    r /= 255; g /= 255; b /= 255;
    const max = Math.max(r, g, b), min = Math.min(r, g, b);
    const l = (max + min) / 2;
    if (max === min) return [0, 0, Math.round(l * 100)];
    const d = max - min;
    const s = l > 0.5 ? d / (2 - max - min) : d / (max + min);
    let h;
    if      (max === r) h = (g - b) / d + (g < b ? 6 : 0);
    else if (max === g) h = (b - r) / d + 2;
    else                h = (r - g) / d + 4;
    return [Math.round(h / 6 * 360), Math.round(s * 100), Math.round(l * 100)];
  }

  function _cpToHex(r, g, b) {
    return '#' + [r, g, b].map(v => v.toString(16).padStart(2, '0')).join('').toUpperCase();
  }

  function _cpParseHex(hex) {
    hex = hex.replace('#', '');
    if (hex.length === 3) hex = hex.split('').map(c => c + c).join('');
    if (hex.length !== 6) return null;
    const n = parseInt(hex, 16);
    if (isNaN(n)) return null;
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  }

  function _cpLuminance(r, g, b) {
    return 0.2126 * _cpLinear(r) + 0.7152 * _cpLinear(g) + 0.0722 * _cpLinear(b);
  }

  function _cpContrast(r1, g1, b1, r2, g2, b2) {
    const l1 = _cpLuminance(r1, g1, b1), l2 = _cpLuminance(r2, g2, b2);
    return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
  }

  // ── State ─────────────────────────────────────────────────────────────────
  let _cpRgb = [249, 115, 22];

  // ── Core update ───────────────────────────────────────────────────────────
  function cpApply(r, g, b) {
    r = Math.min(255, Math.max(0, Math.round(r)));
    g = Math.min(255, Math.max(0, Math.round(g)));
    b = Math.min(255, Math.max(0, Math.round(b)));
    _cpRgb = [r, g, b];

    const hex     = _cpToHex(r, g, b);
    const hexLow  = hex.toLowerCase();
    const [h, s, l] = _cpRgbToHsl(r, g, b);
    const [L, C, H] = _cpRgbToOklch(r, g, b);

    document.getElementById('cpSwatch').style.background = hex;

    const picker = document.getElementById('cpNativePicker');
    if (picker.value !== hexLow) picker.value = hexLow;

    const hexEl = document.getElementById('cpHex');
    if (hexEl !== document.activeElement) hexEl.value = hex;

    const rEl = document.getElementById('cpR'), gEl = document.getElementById('cpG'), bEl = document.getElementById('cpB');
    if (rEl !== document.activeElement) rEl.value = r;
    if (gEl !== document.activeElement) gEl.value = g;
    if (bEl !== document.activeElement) bEl.value = b;

    document.getElementById('cpHslDisplay').value   = `hsl(${h}, ${s}%, ${l}%)`;
    const hStr = C < 0.001 ? 'none' : H.toFixed(1);
    document.getElementById('cpOklchDisplay').value = `oklch(${L.toFixed(3)} ${C.toFixed(3)} ${hStr})`;

    _cpRenderShades(L, C, H);
    _cpRenderHarmony(L, C, H);
    _cpRenderContrast(r, g, b, hex);
  }

  function _cpRenderShades(L, C, H) {
    const el = document.getElementById('cpShades');
    el.innerHTML = '';
    [0.95, 0.85, 0.75, 0.65, 0.55, 0.45, 0.35, 0.25, 0.15, 0.07].forEach(tL => {
      const [r, g, b] = _cpOklchToRgb(tL, C, H);
      const hex = _cpToHex(r, g, b);
      const sw = document.createElement('div');
      sw.title = hex;
      sw.style.cssText = `width:40px;height:40px;border-radius:6px;background:${hex};cursor:pointer;border:1px solid rgba(128,128,128,0.2);flex-shrink:0;`;
      sw.onclick = () => cpApply(r, g, b);
      el.appendChild(sw);
    });
  }

  function _cpRenderHarmony(L, C, H) {
    const el = document.getElementById('cpHarmony');
    el.innerHTML = '';
    [
      { label: 'Complementary', hDelta: 180 },
      { label: 'Triadic +120',  hDelta: 120 },
      { label: 'Triadic −120',  hDelta: 240 },
      { label: 'Analogous +30', hDelta: 30  },
      { label: 'Analogous −30', hDelta: -30 },
    ].forEach(({ label, hDelta }) => {
      const newH = ((H + hDelta) % 360 + 360) % 360;
      const [r, g, b] = _cpOklchToRgb(L, C, newH);
      const hex = _cpToHex(r, g, b);
      const wrap = document.createElement('div');
      wrap.style.cssText = 'text-align:center;cursor:pointer;';
      wrap.innerHTML = `
        <div style="width:48px;height:48px;border-radius:8px;background:${hex};
                    border:1px solid rgba(128,128,128,0.2);margin:0 auto 4px;" title="${hex}"></div>
        <div style="font-size:0.65rem;color:var(--tf-text-muted);font-family:var(--tf-mono);
                    max-width:64px;line-height:1.2;">${label}</div>`;
      wrap.querySelector('div').onclick = () => cpApply(r, g, b);
      el.appendChild(wrap);
    });
  }

  function _cpRenderContrast(r, g, b, hex) {
    function badges(ratio) {
      function badge(pass, label) {
        const bg = pass ? '#16a34a' : '#dc2626';
        return `<span class="badge" style="background:${bg};color:#fff;font-size:0.65rem;margin-right:3px;">${label} ${pass ? '✓' : '✗'}</span>`;
      }
      return `<span style="font-size:0.72rem;margin-right:6px;">Normal:</span>${badge(ratio >= 4.5, 'AA')}${badge(ratio >= 7.0, 'AAA')}` +
             `<span style="font-size:0.72rem;margin:0 6px 0 10px;">Large:</span>${badge(ratio >= 3.0, 'AA')}${badge(ratio >= 4.5, 'AAA')}`;
    }

    const vw = _cpContrast(r, g, b, 255, 255, 255);
    const vb = _cpContrast(r, g, b, 0, 0, 0);

    document.getElementById('cpContrastWhite').innerHTML = `
      <div style="display:flex;align-items:center;gap:10px;margin-bottom:8px;">
        <div style="width:26px;height:26px;border-radius:5px;background:${hex};border:1px solid #ccc;flex-shrink:0;"></div>
        <span style="color:#111;font-size:0.9rem;">on White</span>
        <span style="margin-left:auto;font-family:var(--tf-mono);font-size:1rem;font-weight:600;color:#111;">${vw.toFixed(2)}:1</span>
      </div>
      <div style="display:flex;flex-wrap:wrap;align-items:center;">${badges(vw)}</div>`;

    document.getElementById('cpContrastBlack').innerHTML = `
      <div style="display:flex;align-items:center;gap:10px;margin-bottom:8px;">
        <div style="width:26px;height:26px;border-radius:5px;background:${hex};border:1px solid #444;flex-shrink:0;"></div>
        <span style="color:#f0f0f0;font-size:0.9rem;">on Black</span>
        <span style="margin-left:auto;font-family:var(--tf-mono);font-size:1rem;font-weight:600;color:#f0f0f0;">${vb.toFixed(2)}:1</span>
      </div>
      <div style="display:flex;flex-wrap:wrap;align-items:center;">${badges(vb)}</div>`;
  }

  // ── Public API ────────────────────────────────────────────────────────────
  function cpFromNative(val) {
    const rgb = _cpParseHex(val);
    if (rgb) cpApply(...rgb);
  }

  function cpFromHex(val) {
    val = val.trim();
    if (!val.startsWith('#')) val = '#' + val;
    if (val.length !== 7 && val.length !== 4) return;
    const rgb = _cpParseHex(val);
    if (rgb) cpApply(...rgb);
  }

  function cpFromRgb() {
    const r = Math.min(255, Math.max(0, parseInt(document.getElementById('cpR').value) || 0));
    const g = Math.min(255, Math.max(0, parseInt(document.getElementById('cpG').value) || 0));
    const b = Math.min(255, Math.max(0, parseInt(document.getElementById('cpB').value) || 0));
    cpApply(r, g, b);
  }

  function cpCopyCss() {
    const [r, g, b] = _cpRgb;
    const hex       = _cpToHex(r, g, b);
    const [h, s, l] = _cpRgbToHsl(r, g, b);
    const [L, C, H] = _cpRgbToOklch(r, g, b);
    const hStr = C < 0.001 ? 'none' : H.toFixed(1);
    const css = `--color: ${hex};\n--color-rgb: ${r}, ${g}, ${b};\n--color-hsl: ${h}, ${s}%, ${l}%;\n--color-oklch: ${L.toFixed(3)} ${C.toFixed(3)} ${hStr};`;
    navigator.clipboard.writeText(css).then(() => TFToast.show('CSS variables copied', 'success'));
  }

  function cpClear() {
    _cpRgb = [249, 115, 22];
    cpApply(..._cpRgb);
  }

  function cpInit() {
    cpApply(_cpRgb[0], _cpRgb[1], _cpRgb[2]);
  }

  // ══════════════════════════════════════════════════════════════════════════
  // SPEC FRAMEWORK — generic handlers for ToolSpec-backed modals
  // ══════════════════════════════════════════════════════════════════════════

  // ── Chip helpers ──────────────────────────────────────────────────────────

  // Called by radio-chip onclick in spec modals.
  function selectChip(labelEl) {
    const radio = labelEl.querySelector('input[type="radio"]');
    if (!radio) return;
    // Uncheck all siblings in same group
    const group = labelEl.closest('[data-tf-chip-group]');
    if (group) {
      group.querySelectorAll('.tf-checkbox-chip').forEach(c => c.classList.remove('checked'));
    }
    radio.checked = true;
    labelEl.classList.add('checked');
    // Trigger auto-run if the modal has data-tf-autorun
    const modal = labelEl.closest('.tf-modal[data-tf-autorun]');
    if (modal) {
      const slug = modal.dataset.tfSpec;
      if (slug) runSpec(slug);
    }
  }

  // Called by checkbox-chip onclick in spec modals (toggle fields).
  function toggleChip(labelEl) {
    const cb = labelEl.querySelector('input[type="checkbox"]');
    if (!cb) return;
    cb.checked = !cb.checked;
    labelEl.classList.toggle('checked', cb.checked);
  }

  // ── FormData collection ───────────────────────────────────────────────────

  function _collectSpecInputs(slug) {
    const modal = document.getElementById(`modal-${slug}`);
    if (!modal) return null;
    const fd = new FormData();
    modal.querySelectorAll('[data-tf-field]').forEach(el => {
      if (el.type === 'radio' && !el.checked) return;
      if (el.type === 'checkbox') {
        fd.append(el.dataset.tfField, el.checked ? 'true' : 'false');
      } else {
        fd.append(el.dataset.tfField, el.value);
      }
    });
    return fd;
  }

  // ── Output renderers ──────────────────────────────────────────────────────

  function _renderSpecOutput(slug, outputType, data) {
    const outEl  = document.getElementById(`spec-output-${slug}`);
    const errEl  = document.getElementById(`spec-error-${slug}`);
    const expBtn = document.getElementById(`spec-export-${slug}`);

    errEl.style.display = 'none';

    if (!data.success) {
      errEl.textContent = data.error || 'Unknown error.';
      errEl.style.display = 'block';
      outEl.style.display = 'none';
      return;
    }

    let html = '';

    if (outputType === 'text_block') {
      const result = String(data.result ?? '');
      html = `
        <label class="tf-form-label">Result</label>
        <div style="position:relative;">
          <textarea class="tf-input" rows="4" readonly
                    style="font-family:var(--tf-mono);font-size:0.82rem;">${escHtml(result)}</textarea>
          <button class="tf-copy-btn" style="position:absolute;top:10px;right:10px;"
                  onclick="TFTools.copyText(event,${JSON.stringify(result)})"
                  title="Copy result">
            <i class="bi bi-clipboard"></i>
          </button>
        </div>`;

    } else if (outputType === 'dict_table') {
      const label = data.hmac_mode ? 'HMAC Hashes' : 'Hashes';
      html = `<label class="tf-form-label">${escHtml(label)}</label>`;
      html += Object.entries(data.hashes || {}).map(([algo, hash]) =>
        `<div class="tf-pwd-entry" style="flex-direction:column;align-items:flex-start;gap:4px;">
          <div style="display:flex;justify-content:space-between;width:100%;align-items:center;">
            <span class="tf-form-label" style="margin:0;">${escHtml(algo)}</span>
            <button class="tf-copy-btn" onclick="TFTools.copyText(event,${JSON.stringify(hash)})" title="Copy">
              <i class="bi bi-clipboard"></i>
            </button>
          </div>
          <span class="tf-pwd-value" style="font-size:0.78rem;color:var(--tf-text-muted);">${escHtml(hash)}</span>
        </div>`
      ).join('');

    } else if (outputType === 'string_list') {
      html = `<label class="tf-form-label">Generated Passwords</label>`;
      html += (data.passwords || []).map(pwd =>
        `<div class="tf-pwd-entry">
          <span class="tf-pwd-value">${escHtml(pwd)}</span>
          <button class="tf-copy-btn" onclick="TFTools.copyText(event,${JSON.stringify(pwd)})" title="Copy">
            <i class="bi bi-clipboard"></i>
          </button>
        </div>`
      ).join('');
      if (data.entropy_bits != null) {
        const sl = entropyLabel(data.entropy_bits);
        html += `<div class="tf-entropy" style="margin-top:10px;">
          Entropy: <strong>${data.entropy_bits} bits</strong> &mdash;
          Charset: <strong>${data.charset_size}</strong> chars &mdash;
          Strength: <strong style="color:${sl.color};">${sl.text}</strong>
        </div>`;
      }
    }

    outEl.innerHTML = html;
    outEl.style.display = 'block';
    if (expBtn) expBtn.disabled = false;
  }

  // ── Main spec runner ──────────────────────────────────────────────────────

  function runSpec(slug) {
    const modal    = document.getElementById(`modal-${slug}`);
    if (!modal) return;
    const runBtn   = document.getElementById(`spec-run-${slug}`);
    const errEl    = document.getElementById(`spec-error-${slug}`);
    const outType  = modal.dataset.tfOutputType || 'text_block';

    const fd = _collectSpecInputs(slug);
    if (!fd) return;

    if (runBtn) {
      runBtn.disabled = true;
      runBtn.dataset.tfOrigHtml = runBtn.innerHTML;
      runBtn.innerHTML = '<span class="spinner-border spinner-border-sm"></span>';
    }
    if (errEl) errEl.style.display = 'none';

    fetchPost(`/tools/run/${slug}/`, fd).then(data => {
      if (runBtn) {
        runBtn.disabled = false;
        runBtn.innerHTML = runBtn.dataset.tfOrigHtml || runBtn.innerHTML;
      }
      _renderSpecOutput(slug, outType, data);

      if (data.success) {
        window._tfExportData[slug] = {
          tool:      slug,
          timestamp: new Date().toISOString(),
          result:    data,
        };
        TFToast.show('Done.', 'success', 1800);
      }
    }).catch(() => {
      if (runBtn) {
        runBtn.disabled = false;
        runBtn.innerHTML = runBtn.dataset.tfOrigHtml || runBtn.innerHTML;
      }
      TFToast.show('Server error. Try again.', 'danger');
    });
  }

  // ── Spec clear ────────────────────────────────────────────────────────────

  function specClear(slug) {
    const modal  = document.getElementById(`modal-${slug}`);
    if (!modal) return;

    // Reset all inputs to defaults via their data-tf-field attributes
    modal.querySelectorAll('[data-tf-field]').forEach(el => {
      if (el.type === 'radio') {
        // leave radio defaults — they are set in HTML; just re-apply checked class
        if (el.checked) {
          const label = el.closest('.tf-checkbox-chip');
          if (label) label.classList.add('checked');
        }
      } else if (el.type === 'checkbox') {
        // checkboxes keep their HTML default (checked attr)
      } else if (el.tagName === 'TEXTAREA' || el.type === 'text') {
        el.value = '';
      }
      // range inputs keep their HTML default value
    });

    const outEl  = document.getElementById(`spec-output-${slug}`);
    const errEl  = document.getElementById(`spec-error-${slug}`);
    const expBtn = document.getElementById(`spec-export-${slug}`);
    if (outEl)  { outEl.innerHTML = ''; outEl.style.display = 'none'; }
    if (errEl)  errEl.style.display = 'none';
    if (expBtn) expBtn.disabled = true;
    delete window._tfExportData[slug];
  }

  // ── Auto-run wiring (debounced input → runSpec) ───────────────────────────

  document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('.tf-modal[data-tf-autorun]').forEach(modalEl => {
      const slug = modalEl.dataset.tfSpec;
      if (!slug) return;
      let timer;
      modalEl.querySelectorAll('[data-tf-field]').forEach(el => {
        if (el.type === 'radio' || el.type === 'checkbox') return; // handled by onclick
        el.addEventListener('input', () => {
          clearTimeout(timer);
          timer = setTimeout(() => runSpec(slug), 400);
        });
      });
    });
  });

  return {
    openModal,
    toggleFavorite,
    runRegex,
    regexClear,
    generatePasswords,
    pwdClear,
    copyText,
    runHash,
    hashClear,
    runBase64,
    base64Clear,
    b64SetMode,
    b64SetVariant,
    b64Swap,
    runJwt,
    jwtClear,
    cpFromNative,
    cpFromHex,
    cpFromRgb,
    cpCopyCss,
    cpClear,
    cpInit,
    // Spec framework
    selectChip,
    toggleChip,
    runSpec,
    specClear,
  };
})();

// ── Color picker: init on modal show ──────────────────────────────────────────
document.addEventListener('DOMContentLoaded', function () {
  const cpEl = document.getElementById('modal-color-picker');
  if (!cpEl) return;
  cpEl.addEventListener('show.bs.modal', function () { TFTools.cpInit(); });
});
