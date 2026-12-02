# MockTools Desktop implementation plan

Planning date: November 12, 2026. Status: standalone five-tool PoC implemented and validated on Apple Silicon macOS; Windows build workflow supplied, not yet run.

## Objective and decisions

Deliver a useful Rust/Tauri desktop version of the existing MockTools application, then build a separate SOC investigation copilot section on the same tool foundation.

- Confirmed platforms: macOS and Windows.
- Delivered first milestone: five working tools and a functional desktop interface in `desktop/`. See `desktop/README.md` for run instructions and actual validation coverage.
- Confirmed operating mode: standalone and offline. This is a working usability/functionality PoC for eventual transfer to the workplace SocTools application.
- Accounts, teams, roles, authentication, enterprise policy, and production security hardening are outside the PoC. They are optional future work, not prerequisites for completion.
- Retain basic native app boundaries, input validation, and avoidance of sensitive input persistence. Prioritize working analyst tools and reusable code.
- Preserve the existing visual identity, categories, favorites, search, command palette, and themes while adapting tool modals to a persistent desktop workspace.
- Finish the desktop tool migration before implementing the AI harness.

## Findings from the source

The source is in `mocktools/`. It arrived as a nested Git repository with modified and untracked files. On December 2, 2026, the user requested removing that nested Git metadata and initializing the repository at `moctools-desktop/` for GitHub publication. Preserve the current web source as the migration reference; the new repository tracks both it and `desktop/`.

The app uses Django templates, Bootstrap, vanilla JavaScript, and MongoDB. It is not an existing React application that can simply be packaged. Templates depend on Django rendering, and most tool actions depend on Python endpoints.

The registry contains 16 entries: seven implemented tools and nine placeholders. An existing `/api/v1/` layer supplies token authentication, current-user lookup, tool discovery, and several tool endpoints. It could support a future connected mode, but does not establish complete desktop feature parity by itself.

Current fonts, Bootstrap, and icons include remote dependencies. Bundle required assets locally for offline use. CyberChef is already vendored, but requires a separate compatibility check for workers, dynamic assets, WebAssembly, and desktop security policy.

Rust and Cargo are available through `~/.cargo/bin`; that directory was absent from this shell's PATH during inspection. Node/npm and Xcode Command Line Tools are present. Verify environment configuration before scaffolding. Windows builds and runtime checks need Windows infrastructure.

## Recommended architecture

| Layer | Proposed implementation | Purpose |
| --- | --- | --- |
| Desktop host | Tauri 2 and Rust | Windows, menus, application lifecycle, packaging |
| Interface | React, TypeScript, Vite | Reusable tool views and later investigation workspace |
| Tool engine | Rust modules independent of Tauri commands | Local execution, validation, testable behavior |
| Application bridge | Explicit typed Tauri commands | Consistent requests, results, and errors |
| Persistence | SQLite through Rust, with migrations | Settings, favorites, and execution metadata |
| Desktop integrations | Narrow clipboard and file-dialog access | Copy results and save exports explicitly |

React is a recommendation for managing the growing interface, rather than a dependency inherited from the source. Reuse suitable CSS tokens and assets, and translate Django-dependent markup into components.

Tauri expects a static frontend; Django templates cannot be used as its bundled frontend without retaining a server. The recommended standalone design ports tool behavior to Rust and removes the need to run Django, MongoDB, or a local HTTP server on the user's computer. See [Tauri frontend configuration](https://v2.tauri.app/start/frontend/).

Suggested layout, created only after planning review:

```text
moctools-desktop/
  mocktools/                 existing web source/reference
  DESKTOP_PLAN.md
  desktop/                  new desktop project
    src/
      app/
      components/
      features/tools/
      features/settings/
      lib/                  typed bridge and tool metadata
    src-tauri/
      src/commands/
      src/tools/
      src/storage/
      capabilities/
    tests/
```

Keep input/output types separate from UI components. Tool metadata should include stable identifiers, input definitions, output shape, execution limits, and whether an operation uses the network or changes state. This gives the later harness a defined tool interface without building an agent framework now.

## Scope and migration order

| Existing feature | First usable desktop build | Subsequent desktop completion |
| --- | --- | --- |
| Dashboard, categories, search, favorites | Include | Refine based on use |
| Themes and command palette | Include; preserve existing theme choices where practical | Complete any documented visual differences |
| Base64 | Include standard/URL-safe encode and decode | Optional binary/file workflow later |
| Hash generator | Include existing digest algorithms and keyed modes | File hashing can follow |
| JWT decoder | Include structured header/payload and time claims | Signature verification is a separate future feature |
| Password generator | Include options, batch generation, OS randomness | Additional policies later |
| Regex tester | Include matches, captures, flags, highlighting | Document engine differences |
| Color picker | Defer until five-tool build works | Port existing supported conversions and palette behavior |
| CyberChef | Test integration early | Bundle and validate before claiming tool parity |
| Nine placeholder tools | Keep out of the initial usable catalog | Prioritize individually after migration |
| Accounts, teams, roles, administration | Excluded from PoC | Optional future integration only |
| Activity history | Local metadata only; clear-history control | Investigation evidence history later |
| AI investigations | Future phase | Begin after desktop migration acceptance |

The first usable build and completed migration are separate checkpoints. A five-tool build is not full parity with the existing web application.

## Desktop interface

- Sidebar: Tools, Favorites, Activity, and Settings.
- Searchable tool catalog with the existing category and theme language.
- Persistent tool workspace with input, options, results, copy, clear, and explicit export controls.
- Preserve current input while navigating between tools during a session; sensitive values stay in memory by default.
- Cmd+K on macOS and Ctrl+K on Windows; correct platform labels and native edit behavior.
- Usable empty, loading, validation, error, and success states; keyboard navigation and visible focus.
- Resizable layout with readable code/text results, window-state restoration, and no unreachable controls at the agreed minimum size.

Do not add an inactive AI chat panel to the first release. Add the Investigations section when its workflows work.

## Behavioral decisions and boundaries

- Use known-answer fixtures to compare Rust output against the current Python behavior, including Unicode and malformed input. Document deliberate corrections instead of reproducing bugs silently.
- Base64: cover missing padding, standard versus URL-safe alphabets, invalid encodings, and non-UTF-8 decoded data. The initial text workflow should clearly explain unsupported binary output.
- Hashing: retain MD5, SHA-1, SHA-256, SHA-512, and BLAKE2b for analysis compatibility. Distinguish HMAC from keyed BLAKE2b. The current spec truncates BLAKE2b keys to 64 bytes; propose rejecting oversized keys with a clear message rather than silently truncating them.
- JWT: decoding and expiry display must explicitly say the signature has not been verified. Render decoded content as data.
- Passwords: use OS-backed cryptographic randomness, guarantee selected character requirements, validate incompatible options, and exclude generated values from history/logging.
- Regex: recommended Rust `regex` engine has syntax differences from Python, including unsupported lookaround/backreferences. Label the engine and document the supported subset. Convert match offsets correctly for Unicode highlighting in JavaScript. Apply input and match-count limits. Exact Python compatibility would require a separately selected engine and revised scope.
- Run expensive operations outside the UI thread. Set explicit input/output limits and consistent errors. Add progress/cancellation only where operations warrant it.
- Store settings and sanitized activity metadata in the OS application-data directory. Do not save raw JWTs, passwords, HMAC keys, or pasted investigation content automatically.
- Define native command permissions explicitly, including custom application commands. Permit only the operations required by each window. See [Tauri capabilities](https://v2.tauri.app/security/capabilities/).
- Keep CyberChef in an isolated view with no access to privileged app commands. Verify actual isolation and asset loading on both platforms before release.

## Delivery milestones

1. **Establish the standalone project.** Retain MockTools as the working product name, verify build tools, choose supported OS versions/architectures, and create the sibling desktop project without changing web source. Default build targets: macOS Apple Silicon and Intel; Windows x64. Windows ARM64 is a later target unless requested.
2. **Build one complete path.** Implement the desktop shell and Base64 end to end: catalog selection, typed command, Rust validation/execution, result rendering, copy, theme, and persisted favorite. Produce a development build on macOS and a Windows CI build early.
3. **Deliver the five-tool preview.** Add hashes, JWT, passwords, and regex; finish search, command palette, activity/settings, exports, and useful error states. Run behavioral and UI checks. This is the first version ready for hands-on review.
4. **Complete the remaining implemented tools.** Port Color Picker and integrate CyberChef after its early feasibility test. Record resolved behavioral differences and finish theme/workflow coverage. If CyberChef needs more work, label the five-tool release accurately and finish integration before declaring tool migration complete.
5. **Package and validate the PoC.** Produce an unsigned macOS `.app`/`.dmg` and Windows installer using platform-specific builds. Exercise packaged applications on available systems, including offline startup and restart persistence. Windows verification may require a separate runner/device; record its actual status. Signing, notarization, enterprise controls, and production distribution are later concerns. See [Tauri distribution](https://v2.tauri.app/distribute/) and [platform prerequisites](https://v2.tauri.app/start/prerequisites/).
6. **Begin SOC investigation design and implementation.** Start only after the desktop migration checkpoint is accepted. Add cases, evidence, notes, timeline, a model-provider adapter, and controlled execution of registered tools.

Use milestone acceptance rather than a fixed calendar estimate while CyberChef compatibility is being evaluated.

## Verification and acceptance

- Rust unit tests: known hash/HMAC vectors, Base64 edge cases, JWT malformed structures and timestamps, password constraints, and regex captures/Unicode offsets/limits.
- Persistence tests: favorites/settings survive restart, schema migrations work, and sensitive content never enters ordinary execution history.
- UI tests: navigation, search/filtering, command palette, validation, successful results, and preference persistence. Browser tests complement native checks; they do not establish packaged desktop compatibility.
- Platform checks: native copy/paste, dialogs, keyboard shortcuts, window sizing, packaged asset loading, and install/launch on both macOS and Windows.
- Offline checks: launch and run all promised local tools with networking disabled; verify fonts/icons and CyberChef assets load locally.
- Build checks: TypeScript/lint/frontend build, Rust formatting/lint/tests, and native packaging jobs on macOS and Windows. Track any unavailable Windows runtime verification explicitly.

The first usable local PoC is complete when all five tools work through Rust commands in a navigable interface, preferences persist, and available native/offline checks pass. Include a Windows build workflow and record whether it has actually run. Desktop tool migration is complete when Color Picker and CyberChef also pass their checks. Accounts and teams are not acceptance requirements.

## Later SOC copilot direction

Build a case workspace around evidence and analyst decisions: observable extraction, enrichment, timelines, hypothesis tracking, tool results, and source-linked findings. Reuse the Rust tool engine through a structured runner. Select the model/provider and any external security integrations during that phase.

Model output may propose actions; the application validates inputs and permissions before execution. Network submission, evidence sharing, and state-changing actions need clear user controls. Treat imported evidence as untrusted data, store credentials in OS-backed secret storage, and record which evidence and tool results support each finding. Start with analyst-driven workflows before adding automation.

## Optional connected-mode work

The user has confirmed macOS and Windows, standalone operation, and PoC scope. No operating-mode decision remains open.

If connected mode is requested in the future, plan it separately: inspect the API contracts and deployment, define local versus team-granted tool policy, authenticate through Rust, store tokens in the OS credential store, handle expiry/revocation and offline access explicitly, and extend server endpoints for any missing team/admin workflows. Existing endpoint coverage is not assumed to include all team/admin workflows.

The original web application remains a reference; implement the PoC in the sibling `desktop/` directory.
