# MockTools — Developer Documentation

| Document | What it covers |
|----------|---------------|
| [local-setup.md](local-setup.md) | Prerequisites, `.env` config, running the server, seeding data |
| [architecture.md](architecture.md) | App map, request lifecycle, auth, access control layers, template structure, DB collections |
| [teams-access-control.md](teams-access-control.md) | Team data model, how tool access is resolved, granting/revoking access, common pitfalls |
| [testing.md](testing.md) | Running tests, how mongomock works, writing model/view/tool tests, fixtures, coverage |
| [adding-a-tool.md](adding-a-tool.md) | End-to-end guide for implementing a new tool (registry → view → URL → modal → include) |

## Quick-start for new contributors

1. Follow [local-setup.md](local-setup.md) to get a running instance.
2. Read [architecture.md](architecture.md) to understand how the pieces fit together.
3. Read [teams-access-control.md](teams-access-control.md) before touching anything
   related to user permissions or tool visibility.
4. Before writing a new tool, read [adding-a-tool.md](adding-a-tool.md).
5. Before submitting a PR, run the test suite (`pytest tests/ -v`) and add tests for
   any new behaviour. See [testing.md](testing.md) for guidance.
