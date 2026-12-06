# project-hardness

Static codebase topology, reverse blast-radius analyzer, and task-spec hardener for coding agents.

Before an agent edits an unfamiliar or multi-module repository, [`scripts/hardness.py`](scripts/hardness.py) parses Python AST imports, JavaScript/TypeScript module edges, and PowerShell dot-sourced scripts to write a compact `.agent/` map (`architecture.md`, `constraints.md`, `modules.json`) and turn underspecified prompts into concrete task specs.

Needs: Python 3.10+ (standard library only, zero external packages).

## Example

```bash
# Map this repository in memory without writing files
python3 skills/engineering/project-hardness/scripts/hardness.py scan . --no-write

# Check what depends on a module before changing its interface
python3 skills/engineering/project-hardness/scripts/hardness.py impact . router --json

# Materialize .agent/ and harden a vague requirement into a task spec
python3 skills/engineering/project-hardness/scripts/hardness.py harden . \
  "add strict anchor checking to markdown link validation" --output-dir /tmp/demo-agent
```
