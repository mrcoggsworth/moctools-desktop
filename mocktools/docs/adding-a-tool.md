# Adding a New Tool to MockTools

This guide walks through every step required to add a fully-functional tool. Follow all
steps in order — skipping any one of them will result in a broken or invisible tool.

---

## Overview

Each tool in MockTools consists of five parts that must all be wired together:

| # | What | Where |
|---|------|-------|
| 1 | Registry entry (metadata) | `apps/tools/registry.py` |
| 2 | View function (backend logic) | `apps/tools/views.py` |
| 3 | URL route | `apps/tools/urls.py` |
| 4 | Modal template (UI) | `templates/tools/modal_<slug>.html` |
| 5 | Modal include (renders on every page) | `templates/base.html` |

Tools open in a Bootstrap modal triggered from the dashboard. For tools that need a full
page instead (e.g. embedded iframes like CyberChef), see
[Page-based tools](#page-based-tools) below.

---

## Step 1 — Add a registry entry

Open `apps/tools/registry.py` and add a new dict to the `TOOLS` list.

```python
{
    'slug':        'my-tool',          # kebab-case, URL-safe, used everywhere as the ID
    'name':        'My Tool',          # display name shown on the dashboard card
    'description': 'One sentence describing what the tool does.',
    'icon':        'bi-tools',         # any Bootstrap Icons class (https://icons.getbootstrap.com)
    'category':    'Developer',        # one of: Developer | Security | Design | Utility
    'color':       'indigo',           # 'indigo' or 'emerald' — controls icon background tint
},
```

**Access control** is handled automatically. Admins see all tools. Regular users only see
tools that have been granted to at least one of their team roles. No extra config needed here.

**Stub / coming-soon tools** add `'stub': True` to the entry. The dashboard card will show
a "Coming Soon" badge and the click handler opens a generic placeholder modal — no view,
URL, or modal template needed until the tool is ready.

```python
{
    'slug':        'my-future-tool',
    'name':        'My Future Tool',
    'description': 'What this will eventually do.',
    'icon':        'bi-hourglass-split',
    'category':    'Utility',
    'color':       'emerald',
    'stub':        True,               # renders placeholder modal; no view/URL needed yet
},
```

When you implement the tool later, remove `'stub': True` and follow the remaining steps.

---

## Step 2 — Write the view function

Open `apps/tools/views.py` and add a view. All tool views follow the same pattern:

```python
@csrf_protect
@login_required
@require_http_methods(["POST"])
def my_tool(request):
    # 1. Read and validate inputs
    value = request.POST.get('value', '').strip()
    if not value:
        return _json_error('Value is required.')

    # 2. Do the work
    result = value.upper()  # replace with real logic

    # 3. Write the audit log (required for every tool)
    AuditLog.record(
        user=request.user,
        tool_slug='my-tool',            # must match registry slug exactly
        tool_name='My Tool',            # must match registry name exactly
        inputs={'length': len(value)},  # log metadata, never raw sensitive data
        request=request,
    )

    # 4. Return JSON
    return JsonResponse({'success': True, 'result': result})
```

**Rules:**
- Always use `@csrf_protect`, `@login_required`, and `@require_http_methods(["POST"])`.
- Always call `AuditLog.record()` before returning — this is what populates the activity log.
- Never log raw sensitive input (passwords, plaintext, HMAC keys). Log lengths or flags instead.
- Return `{'success': True, ...}` on success and use `_json_error(msg)` for all error paths.
- The slug and name strings in `AuditLog.record()` must be identical to the registry entry.

### Keeping views.py manageable

As the number of tools grows, split view functions by category into separate modules:

```
apps/tools/
├── views.py          ← thin re-export shim (keeps urls.py unchanged)
└── views/
    ├── __init__.py
    ├── developer.py  ← regex_tester, json_formatter, url_encoder, …
    ├── security.py   ← password_generator, hash_generator, base64_tool, jwt_decoder
    ├── design.py     ← color_picker, lorem_ipsum
    └── utility.py    ← qr_generator, ip_lookup, …
```

`views.py` becomes a one-liner per tool:
```python
from .views.developer import regex_tester, json_formatter
from .views.security  import password_generator, hash_generator
# etc.
```

`urls.py` needs no changes because it still imports from `apps.tools.views`.

---

## Step 3 — Register the URL

Open `apps/tools/urls.py` and add a path:

```python
path('my-tool/', views.my_tool, name='my_tool'),
```

The URL prefix (`/tools/`) is already applied in the root `mocktools/urls.py`.
The full endpoint will be `/tools/my-tool/`.

---

## Step 4 — Create the modal template

Create `templates/tools/modal_my-tool.html` (use the slug as the filename, hyphens are fine).

Use an existing modal as a reference. The minimal structure is:

```html
<!-- ══════════════════════════════ My Tool Modal ══════════════════════════ -->
<div class="modal fade tf-modal" id="modal-my-tool" tabindex="-1"
     aria-labelledby="myToolModalLabel" aria-hidden="true">
  <div class="modal-dialog modal-lg modal-dialog-scrollable">
    <div class="modal-content">

      <div class="modal-header">
        <div class="d-flex align-items-center gap-3">
          <div class="tf-tool-icon indigo" style="width:38px;height:38px;font-size:1.1rem;">
            <i class="bi bi-tools"></i>
          </div>
          <h5 class="modal-title" id="myToolModalLabel">My Tool</h5>
        </div>
        <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
      </div>

      <div class="modal-body">
        <!-- inputs -->
        <div class="mb-3">
          <label class="tf-form-label">Input Value</label>
          <input type="text" id="myToolInput" class="tf-input"
                 placeholder="Enter something…" autocomplete="off">
        </div>

        <!-- output -->
        <div class="mb-3" id="myToolResultWrap" style="display:none;">
          <label class="tf-form-label">Result</label>
          <div id="myToolResult" class="tf-result-box"></div>
        </div>

        <!-- error -->
        <div id="myToolError" class="tf-alert tf-alert-danger" style="display:none;"></div>
      </div>

      <div class="modal-footer gap-2">
        <button class="tf-btn tf-btn-secondary" onclick="myToolClear()">
          <i class="bi bi-x-lg"></i> Clear
        </button>
        <button class="tf-btn tf-btn-primary" onclick="myToolRun()" id="myToolRunBtn">
          <i class="bi bi-play-fill"></i> Run
        </button>
      </div>

    </div>
  </div>
</div>

<script>
function myToolRun() {
  const value = document.getElementById('myToolInput').value.trim();
  if (!value) return;

  const btn = document.getElementById('myToolRunBtn');
  btn.disabled = true;

  const body = new FormData();
  body.append('value', value);
  body.append('csrfmiddlewaretoken', TFTools.csrfToken());

  fetch('/tools/my-tool/', { method: 'POST', body })
    .then(r => r.json())
    .then(data => {
      if (!data.success) {
        document.getElementById('myToolError').textContent = data.error;
        document.getElementById('myToolError').style.display = 'block';
        document.getElementById('myToolResultWrap').style.display = 'none';
        return;
      }
      document.getElementById('myToolError').style.display = 'none';
      document.getElementById('myToolResult').textContent = data.result;
      document.getElementById('myToolResultWrap').style.display = 'block';
    })
    .catch(() => {
      document.getElementById('myToolError').textContent = 'Network error — please try again.';
      document.getElementById('myToolError').style.display = 'block';
    })
    .finally(() => { btn.disabled = false; });
}

function myToolClear() {
  document.getElementById('myToolInput').value = '';
  document.getElementById('myToolResultWrap').style.display = 'none';
  document.getElementById('myToolError').style.display = 'none';
}
</script>
```

**Important naming rules:**
- The modal `id` must be `modal-<slug>` exactly — this is what `TFTools.openModal()` targets.
- All element IDs inside the modal must be unique across the entire page. Prefix them with a
  short tool identifier (e.g. `myTool`, `regexTester`, `hashGen`) to avoid collisions.
- JavaScript functions defined in `<script>` tags are global. Use the same prefix convention.

**Available CSS classes** (defined in `base.html`):

| Class | Purpose |
|-------|---------|
| `tf-input` | Styled text input or textarea |
| `tf-form-label` | Field label |
| `tf-result-box` | Monospace output area |
| `tf-btn tf-btn-primary` | Primary action button |
| `tf-btn tf-btn-secondary` | Secondary / cancel button |
| `tf-alert tf-alert-danger` | Inline error message |
| `tf-tool-icon indigo` / `tf-tool-icon emerald` | Icon badge — match registry `color` |
| `tf-entropy` | Small stat row (used for scores / counts) |
| `modal-xl` / `modal-lg` | Modal width — use `xl` for tools with two-column layouts |

**Getting the CSRF token in JS:**
Use `TFTools.csrfToken()` — it reads the hidden input already rendered by Django.

---

## Step 5 — Include the modal in base.html

Open `templates/base.html` and add the include alongside the other tool modals
(around line 185, inside the authenticated layout block):

```html
{% include "tools/modal_my-tool.html" %}
```

Modals are loaded on every authenticated page so they can be opened from the command
palette and from dashboard cards without a navigation round-trip.

---

## Checklist

Before considering a tool done, verify each item:

- [ ] Registry entry added with correct `slug`, `name`, `icon`, `category`, `color`
- [ ] View function decorated with `@csrf_protect`, `@login_required`, `@require_http_methods(["POST"])`
- [ ] `AuditLog.record()` called on every successful execution
- [ ] Sensitive inputs are NOT logged (only metadata like lengths or flags)
- [ ] URL path added to `apps/tools/urls.py`
- [ ] Modal `id` is `modal-<slug>` (exact match to registry slug)
- [ ] All element/function IDs in the modal are uniquely prefixed
- [ ] `{% include %}` added to `templates/base.html`
- [ ] Tested: tool card appears on dashboard after being granted to a team role
- [ ] Tested: tool can be opened from the command palette (Ctrl+K / Cmd+K)
- [ ] Tested: tool action appears in the user's activity log on their profile page

---

## Page-based tools

Some tools need a full page rather than a modal (e.g. an embedded iframe or a very large
layout). To make a tool page-based:

1. Add `'page_url': '/tools/my-tool/'` to the registry entry.
2. Change the view to handle `GET` (renders the page) and optionally `POST` (API calls).
3. Create a full-page template that extends `base.html`.
4. Skip the modal template and `base.html` include — there is no modal.

The dashboard card's `onclick` handler checks for `page_url` and does
`window.location.href` instead of `TFTools.openModal()` automatically.

---

## Adding export support

If your tool produces tabular data, wire up the standard export menu:

```html
<!-- In the modal footer, before the action buttons -->
<div class="dropdown me-auto">
  <button class="tf-btn tf-btn-secondary tf-export-toggle" type="button"
          id="myToolExportBtn" data-bs-toggle="dropdown" disabled>
    <i class="bi bi-download"></i> Export
  </button>
  <ul class="dropdown-menu tf-export-menu">
    <li><button class="dropdown-item" onclick="TFExport.download('my-tool','json')">
      <i class="bi bi-filetype-json me-2"></i>JSON</button></li>
    <li><button class="dropdown-item" onclick="TFExport.download('my-tool','csv')">
      <i class="bi bi-filetype-csv me-2"></i>CSV</button></li>
  </ul>
</div>
```

Store the last result in `TFExport.store('my-tool', data)` after a successful run so
the export handler has something to serialize. Enable the button by removing `disabled`
after a successful response.

---

## Granting a new tool to users

New tools are **not visible to anyone except admins** until explicitly granted.
To give a team access:

1. Go to **Admin Panel → Teams → [team name]**
2. Under **Tool Access**, enable the new tool for the team
3. Go to **Team Roles** for that team and add the tool to the appropriate role's
   allowed tools list
4. Members assigned that role will now see the tool on their dashboard
