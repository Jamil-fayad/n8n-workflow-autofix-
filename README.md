# n8n Workflow Analyzer & Auto-Fix

A personal Python tool that analyzes n8n workflow JSON across four validation
layers — schema, semantic, security, and performance — and applies safe,
automated fixes for schema-level issues.

## About

Built by [Jamil Fayad](https://jamilfayad.com/) — independent full-stack
developer and AI engineer based in Lebanon, working remotely with teams across
the UAE, Saudi Arabia, Qatar, Kuwait, Bahrain and Oman.

Full writeup and evidence: https://jamilfayad.com/projects/n8n-workflow-autofix.html

## What it does

- **Schema validation** (`workflow_schema_validator.py`) — checks an n8n
  workflow JSON against n8n's required/forbidden properties, valid node
  types, typeVersion values, and connection references.
- **Schema auto-fix** (`n8n_schema_fixer.py`) — fixes the schema issues it's
  confident about (forbidden properties, invalid typeVersion, missing
  required fields, malformed Set/Switch node structures) and logs every
  change.
- **Semantic, security and performance validation** (`advanced_validator.py`)
  — builds a graph of the workflow to find unreachable nodes and cycles,
  flags likely hardcoded credentials and insecure HTTP/SQL patterns, and
  predicts execution time/cost from node types.
- **Orchestration** (`workflow_analysis_agent.py`) — runs all of the above,
  classifies every finding by severity and fix strategy, and can generate a
  markdown report.

## Usage

```python
from n8n_workflow_autofix.workflow_analysis_agent import WorkflowAnalysisAgent
import json

with open("my_workflow.json") as f:
    workflow = json.load(f)

agent = WorkflowAnalysisAgent()

before = agent.analyze_workflow(workflow)
fixed, fixes_applied = agent.apply_schema_fixes(workflow)
after = agent.analyze_workflow(fixed)

print(f"{before.total_issues} issues before, {after.total_issues} after")
print(f"{len(fixes_applied)} schema fixes applied")
```

## Real numbers from an actual run

On a test workflow (Security Infrastructure Automation Workflow, 16 nodes):

- **11 findings before** the fix pass
- **5 schema edits applied**
- **6 findings remained after** (flagged for human review, not silently
  "fixed" — see limitations below)
- **16 nodes retained unchanged**

## Limitations — read before relying on this

This is a personal productivity project, not a security product or a client
case study.

- The security checks are **heuristics**, not proven vulnerability detection.
  The "hardcoded credentials" check, for example, flags any non-empty,
  non-expression value under a key containing `auth`/`secret`/`token` — it
  can mislabel a legitimate auth-mode string as a secret (a false positive),
  and a value like `"none"` for an auth field evades it entirely (a false
  negative). Verified by running the tool against two versions of the same
  workflow and comparing results.
- Removing a credential binding to satisfy the schema fixer can make a
  workflow **unusable** — this is a schema-compliance fix, not a verified
  security improvement.
- Scores, cost estimates and execution-time predictions are all heuristics
  based on node type, not measured outcomes.
- No n8n runtime import, workflow execution, or deployment is performed by
  this tool. It only reads and transforms the JSON.
- Supports n8n's core node types as of this writing; unrecognized node types
  are flagged as warnings, not validated.

## License

MIT
