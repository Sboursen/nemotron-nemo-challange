Package Management
- ONLY use uv, NEVER pip
- Installation: uv add package
- Running tools: uv run tool
- Upgrading: uv add --dev package --upgrade-package package
- FORBIDDEN: uv pip install, @latest syntax

Formatting
- Format: uv run --frozen ruff format *.py
- Check: uv run --frozen ruff check *.py
- Fix: uv run --frozen ruff check *.py --fix
- Sort imports: uv run --frozen ruff check --select I *.py --fix
- Type checking: uv run --frozen mypy *.py

Runtime
- Long-running `procedural_reasoner` runs must always be started with `nohup` and redirected to a log file under `procedural_reasoner/.tmp/logs/`.
- The default `procedural_reasoner` LLM request timeout is 900 seconds.

Git
- `references/tonghuikang` is its own git repository.
- Run git commands from `references/tonghuikang/` when inspecting, diffing, committing, or otherwise managing changes under this tree.
