---
name: primary-source-oss-review
description: >-
  Use before implementing a new feature, adopting an open-source library, or
  reviewing a technical announcement URL to run an OSS-first 3-option evaluation
  (Direct Integration / Fork & Extend / Build from Scratch) backed by verified
  primary sources rather than search summaries.
---

# Primary-Source OSS Review & 3-Option Evaluator

Before writing bespoke code from scratch or trusting secondary search summaries, verify whether mature open-source solutions already solve 50-100% of the requirement.

## 4-Step Evaluation Protocol

### Step 1: Inventory Existing Workspace Stack
1. Inspect the repository's existing dependencies (`package.json`, `pyproject.toml`, `pubspec.yaml`, etc.) and extension points before proposing external packages or custom abstractions.
2. Separate what is already supported (`Fit`) from actual measured gaps (`Gap`).

### Step 2: Fetch Primary Metadata (`scripts/oss_repo_snapshot.py`)
Never populate a comparison table from an AI search summary alone. Run [oss_repo_snapshot.py](./scripts/oss_repo_snapshot.py) against candidate GitHub repositories:

```bash
python -B scripts/oss_repo_snapshot.py owner1/repo1 owner2/repo2 --markdown
# Or structured JSON:
python -B scripts/oss_repo_snapshot.py https://github.com/owner1/repo1 --json
```

Also inspect each candidate's actual `LICENSE` file, `README` limitations/conformance notes, and package registry metadata before recommending it.

### Step 3: Score on 5 Axes
Evaluate every candidate using [evaluation-rubric.md](./references/evaluation-rubric.md):
1. Maintenance cadence (`pushed_at`, open issue responsiveness, archived status)
2. Community adoption (`stars`, true `watchers` via `subscribers_count`, `forks`)
3. License compatibility (`MIT` / `Apache-2.0` / `BSD` vs `GPL` / `AGPL`)
4. Setup & dependency footprint
5. Fit-Gap coverage against actual requirements

### Step 4: Present the 3 Options & Wait for Approval
Present a concise decision brief before writing implementation code:
- **Option 1 — Direct Integration**: Use an existing library/CLI unmodified (>= 80% fit).
- **Option 2 — Fork & Extend**: Wrap or customize a mature OSS base (50-80% fit).
- **Option 3 — Build from Scratch**: Justify why existing OSS cannot meet constraints.

Always keep `verified` primary observations distinct from `unverified` or `not-run` items—never fill missing fields with guesses or zeros.
