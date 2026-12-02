# MockTools Desktop

Standalone Rust/Tauri proof of concept for exploring analyst tools, interface themes, and an eventual SOC investigation agent harness. Useful components can be transferred into SocTools without adopting the original Django application's accounts, teams, or roles.

## Project layout

| Path | Contents |
| --- | --- |
| `desktop/` | Working Tauri 2 application with React/TypeScript UI and local Rust tool engine |
| `mocktools/` | Original Django web application, retained as a migration reference |
| `DESKTOP_PLAN.md` | Migration scope, milestones, and design decisions |
| `.github/workflows/desktop.yml` | macOS universal and Windows x64 build workflow |

The repository is rooted here at `moctools-desktop/`. `mocktools/` is ordinary tracked source, not a nested repository or submodule. Its old Git metadata was backed up locally before removal; previous Git history is not part of this repository.

Local `.env` files, dependencies, build output, test results, and the redundant original ZIP archive are excluded. Example environment configuration is included. The vendored CyberChef assets remain with the web reference for the later offline integration.

## Get the project on another laptop

```sh
git clone https://github.com/mrcoggsworth/moctools-desktop.git
cd moctools-desktop/desktop
npm ci
npm run desktop
```

The private repository requires an authenticated GitHub account with access. Building the app requires Node.js 24 or newer, stable Rust, and the Tauri platform build tools. See [`desktop/README.md`](desktop/README.md) for setup, package commands, controls, behavioral differences, and validation coverage.

## Reuse themes, UI ideas, or tool logic

- `desktop/src/styles.css`: theme variables, layouts, and component styles.
- `desktop/src/lib/tools.ts`: theme choices, tool metadata, and frontend request construction.
- `desktop/src/components/ToolWorkspace.tsx`: common tool input/result workspace.
- `desktop/src/App.tsx`: catalog, navigation, favorites, activity, and settings.
- `desktop/src-tauri/src/tools/`: Rust tool implementations with no UI or Tauri dependency.
- `desktop/src-tauri/src/lib.rs`: Tauri commands connecting the interface to local execution and storage.
- `mocktools/static/css/main.css`: original web application's visual design reference.

## Current functionality

Five tools execute locally: Base64, hashes/HMAC, JWT inspection, password generation, and regex testing. The interface supports search, categories, favorites, ten themes, command-palette navigation, native copy/export, and local preference/activity persistence.

The initial Apple Silicon macOS application and disk image were built and exercised locally. A macOS universal/Windows x64 workflow is included; its runs provide the current cross-platform build status. Earlier local checks passed 9 Rust tests and 6 browser UI tests. No accounts, team/role infrastructure, or model integration is included in this PoC.

## Next development

Finish remaining desktop migration items where useful, then build the investigation agent harness as its own module. The engine should accept a task, call a model, validate requested tool calls, execute registered tools, return observations, and repeat until the task completes or a limit/stop condition is reached. Keep the run loop separate from the UI and model-provider adapters.

The first harness should expose streaming progress, an inspectable event trace, cancellation, bounded iterations, and explicit controls for actions that submit data or change external state. Reuse the existing tool engine; do not give model output unrestricted execution privileges. The harness is planned work and is not implemented in this snapshot.
