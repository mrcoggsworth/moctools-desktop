# MockTools Desktop PoC

A standalone Rust/Tauri desktop workspace for trying analyst utilities before moving the useful pieces into SocTools. The original Django application is preserved in the sibling `../mocktools/` directory.

## What works

- Base64: standard and URL-safe encoding/decoding of UTF-8 text, including missing padding.
- Hash Generator: MD5, SHA-1, SHA-256, SHA-512, BLAKE2b, HMAC, and keyed BLAKE2b.
- JWT Decoder: structured header/payload inspection and UTC time claims. Decoding does not verify signatures.
- Password Generator: OS randomness, configurable character sets, 8–128 characters, and batches of up to 20.
- Regex Tester: highlights, positional/group information, named captures, and `i`, `m`, `s`, `x` flags.
- Tool search, category filters, favorites, ten themes, a keyboard command palette, native copy/export, and local activity metadata.

The tools run in Rust. The React interface and its fonts/icons are bundled locally. No Django server, MongoDB, account, model provider, or internet connection is needed to use the packaged app. Installing build dependencies does require network access initially.

Accounts, teams, roles, enterprise access controls, signing, and production deployment are outside this PoC. Color Picker, CyberChef, and the investigation AI harness are subsequent milestones; they are not included in this five-tool build.

## Run in development

Requirements: current stable Rust, Node.js 24 or later, and the [Tauri platform prerequisites](https://v2.tauri.app/start/prerequisites/). On macOS, Xcode Command Line Tools suffice. Windows development needs the Microsoft C++ Build Tools and WebView2.

From this directory:

```sh
npm ci
npm run desktop
```

If Cargo is installed but cannot be found on macOS:

```sh
export PATH="$HOME/.cargo/bin:$PATH"
npm run desktop
```

`npm run dev` starts an interface-only browser preview. It explicitly disables tool execution and does not persist settings; use `npm run desktop` for the functioning Rust application.

## Build a local app

macOS:

```sh
npm run tauri build -- --bundles app,dmg
```

Outputs: `src-tauri/target/release/bundle/macos/MockTools Desktop.app` and the disk image under `src-tauri/target/release/bundle/dmg/`.

Windows, from a Windows development machine:

```powershell
npm run tauri build -- --bundles nsis
```

The installer is placed under `src-tauri/target/release/bundle/nsis/`.

The repository-level workflow at `../.github/workflows/desktop.yml` builds a universal macOS app and a Windows x64 installer. It is configured for `moctools-desktop/` as the repository root and runs commands from `desktop/`. Check its GitHub Actions runs for current build results; the earlier local Apple Silicon checks are listed below.

## Controls and local data

- Cmd+K / Ctrl+K: find and open a tool.
- Cmd+Enter / Ctrl+Enter: run the focused tool form.
- `/`: focus the catalog search when not editing a field.
- Favorites and themes survive restart.
- Inputs and results remain in memory across tool navigation, and are discarded when the app exits. Exporting or copying is always explicit.
- SQLite stores preferences and up to 200 successful runs: tool identifier, timestamp, and duration. Disable recording or clear history in Settings.
- Data is kept in Tauri's OS application-data directory, under the app identifier `dev.mocktools.desktop.poc`. On macOS this is normally `~/Library/Application Support/dev.mocktools.desktop.poc/`.
- The window-state plugin saves window position/size separately in the same application-data area.

## Behavioral differences from the web app

- The regex engine is Rust `regex`. It does not support Python lookaround or backreferences. The Python `a` flag is not offered. Match offsets are converted to UTF-16 positions for correct UI highlighting.
- Base64 is deliberately a text workflow. Decoded binary data that is not UTF-8 produces a clear error. ASCII whitespace is ignored during decoding; malformed data is rejected.
- Empty strings can be encoded and hashed. Keys over 64 UTF-8 bytes are rejected rather than silently truncated for BLAKE2b.
- Keyed BLAKE2b is labeled separately from HMAC.
- Passwords independently satisfy every selected character set; ambiguous-character exclusion matches the source application's set.
- No server-side identities, role checks, or team data are migrated.

## Verification

```sh
npm run check
npm run build
cd src-tauri
cargo fmt --check
cargo clippy --locked --all-targets -- -D warnings
cargo test --locked
```

UI tests, from this directory:

```sh
npx playwright install chromium
npm run test:ui
```

The Rust tests check hash outputs against Python-generated fixtures, Base64 edge cases, JWT structures/time claims, password requirements, regex captures/Unicode offsets/limits, and SQLite persistence/retention. UI tests use a test-only mocked native bridge and exercise navigation and result handling. They complement the packaged app checks rather than proving the native bridge themselves.

Local validation for this version:

- Rust tests: **9 passed**.
- Browser UI tests: **6 passed**.
- TypeScript/frontend production build and Rust formatting/Clippy: **passed**.
- Native Apple Silicon `.app` and `.dmg`: **built successfully**.
- Packaged macOS app: **all five tools executed successfully**, native clipboard reported success, export saved the expected synthetic Base64 result, command palette opened with Cmd+K, and favorites/activity persisted after quitting and reopening.
- The packaged app was tested at `tauri://localhost` without a running Vite server. A system-wide network-disable test was not performed.
- Windows and Intel macOS binaries/runtime: **not verified locally**; a build workflow is supplied for those targets.

## Reuse in SocTools

`src-tauri/src/tools/` contains the tool engine and has no Tauri/UI dependency. Its `execute(tool_id, input)` entry point takes JSON and returns a structured JSON result. Tauri commands in `src-tauri/src/lib.rs` handle dispatch, export, and storage separately. Tool identifiers, UI metadata, and request serialization live in `src/lib/tools.ts`.

The next investigation section can call this same engine through a controlled runner. The current build does not include a model, agent loop, external enrichment, or automated security actions.
