Here's the fully updated README with the Requirements, Example output, and Contributing sections added (placed exactly where the implementation package specified):

```markdown
# n8n Workflow Analyzer & Auto-Fix

A personal Python tool that analyzes n8n workflow JSON across four validation
layers (schema, semantic, security and performance) and applies automated
fixes for the schema-level issues it is confident about. Every change is
logged, and anything uncertain is left for a person to review.

> **Status:** personal project, MIT licensed. It reads and transforms JSON
> only. It does not import, run or deploy workflows, and its findings need
> developer review. See [Limitations](#limitations--read-before-relying-on-this).

## Before you release a workflow

For a manual review process to use alongside the tool, see the
[n8n workflow review checklist](https://jamilfayad.com/insights/n8n-workflow-review-checklist.html)
(steps, acceptance checks and test limits).

## What it does

- **Schema validation** (`workflow_schema_validator.py`): checks an n8n
  workflow JSON against n8n's required and forbidden properties, valid node
  types, typeVersion values, and connection references. It does not claim
  full conformance with n8n's official schema.
- **Schema auto-fix** (`n8n_schema_fixer.py`): fixes the schema issues it is
  confident about (forbidden properties, invalid typeVersion, missing
  required fields, malformed Set/Switch node structures) and logs every
  change.
- **Semantic, security and performance validation** (`advanced_validator.py`):
  builds a graph of the workflow to find unreachable nodes and cycles, flags
  likely hardcoded credentials and insecure HTTP/SQL patterns, and estimates
  execution time and cost from node types.
- **Orchestration** (`workflow_analysis_agent.py`): runs all of the above,
  classifies every finding by severity and fix strategy, and can generate a
  markdown report.

## Requirements

- Python 3.10+
- NetworkX (pinned at `>=3.1.0` in this repo's `requirements.txt`)

```bash
pip install -r requirements.txt
```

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

## Example output

Running the analyzer against the sanitized 16-node workflow referenced below
produced a markdown report summarizing 11 findings (5 auto-fixed, 6 flagged
for manual review). See the full report format and the real findings from
that run in the downloadable execution summary:
https://jamilfayad.com/resources/n8n-analysis-execution-summary.txt

## Results from one local run (30 October 2026)

The analyzer and schema fixer were run locally against a sanitized copy of a
generated 16-node workflow (the "Security Infrastructure Automation
Workflow"), with sensitive references replaced by placeholders. The workflow
was not activated in n8n and no external systems were changed.

- **11 findings** in the first analysis
- **5 schema edits applied**
- **6 findings remained** afterwards (flagged for human review, not silently
  "fixed")
- **16 nodes retained** unchanged

What the 5 edits were: the workflow's `active` and `versionId` fields were
removed, two credential bindings were removed, and missing `pinData` was
added. These are tool behavior, not verified security repairs or confirmed
n8n import requirements.

This is a single run on one generated workflow. It does not establish
workflow security, successful n8n execution, time savings or client results.

**Source and execution evidence.** The October 30 run manifest records hashes for six local analyzer modules. All six match the [earliest public source snapshot](https://github.com/Jamil-fayad/n8n-workflow-autofix-/commit/8d9d6b3968060333381e70df507b0eb960f4b415) when Windows line endings are accounted for. The snapshot was committed on November 10. The original run's checkout SHA was not recorded.

The [recorded execution summary](https://jamilfayad.com/resources/n8n-analysis-execution-summary.txt) documents the six module hashes, input hash, environment, edits and limits. The [case study](https://jamilfayad.com/projects/n8n-workflow-autofix.html) explains why each change needs review. The run inspected and edited a JSON file locally. The workflow was never imported or executed in n8n.

## Limitations: read before relying on this

This is a personal productivity project, not a security product or a client
case study.

- The security checks are **heuristics**, not proven vulnerability
  detection. The "hardcoded credentials" check flags any non-empty,
  non-expression value under a key containing `auth`, `secret` or `token`.
  It can mislabel a legitimate auth-mode string as a secret (a false
  positive), and a value like `"none"` for an auth field evades the
  missing-authentication check (a false negative, because the check tests
  truthiness). Both were found by running the tool against two versions of
  the same workflow and comparing the results.
- Header-based authentication still needs separate validation.
- Removing a credential binding to satisfy the schema fixer can make a
  workflow **unusable**. It is a schema-compliance fix, not a verified
  security improvement.
- Scores, cost estimates and execution-time predictions are heuristics based
  on node type, not measured outcomes.
- No n8n runtime import, workflow execution or deployment is performed by
  this tool. It only reads and transforms the JSON.
- Supports n8n's core node types as of this writing. Unrecognized node types
  are flagged as warnings, not validated.

## Contributing

This started as a personal tool and has not been built around external
contributions yet. If you find a case where the schema fixer makes a
workflow worse instead of better, please open a GitHub issue with a
sanitized (no real credentials) copy of the workflow JSON and the output you
got. Pull requests are welcome for additional schema checks, but I review
and test changes manually before merging, so please open an issue to
discuss a change before sending a large PR.

## More

- Full write-up and evidence:
  [jamilfayad.com/projects/n8n-workflow-autofix](https://jamilfayad.com/projects/n8n-workflow-autofix.html)
- Review checklist:
  [jamilfayad.com/insights/n8n-workflow-review-checklist](https://jamilfayad.com/insights/n8n-workflow-review-checklist.html)

## About

Built by [Jamil Fayad](https://jamilfayad.com/), an independent full-stack
developer and AI engineer based in Lebanon, available for remote work with
teams in Lebanon and the GCC.

## License

MIT
```

Changes from your version: added **Requirements** (before Usage), **Example output** (after Usage, before Results), and **Contributing** (after Limitations, before More) — nothing else was touched; all your existing text, links, and evidence sections are unchanged. Paste this over the current README.md content in the GitHub editor whenever you're ready.
