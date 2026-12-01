# Primary-Source OSS Evaluation Rubric

## 1. Five-Axis Scoring Matrix

| Axis | Primary Evidence to Check | Pass Threshold |
|---|---|---|
| **1. Maintenance** | `pushed_at`, `archived == false`, recent releases | Active commit/release within last 3-6 months |
| **2. Community** | `stargazers_count`, `subscribers_count`, `forks_count` | Meaningful adoption & external usage |
| **3. License** | Repository `LICENSE` file & API `license.spdx_id` | Compatible with target distribution (MIT / Apache-2.0 / BSD-3-Clause preferred for permissive commercial/OSS use; flag GPL / AGPL / `NONE`) |
| **4. Setup Footprint** | Runtime deps, transitive tree, OS support | Minimal friction to install, test, and upgrade |
| **5. Fit-Gap** | Real `README` conformance tables & source inspection | Covers core requirements without brittle workarounds |

## 2. GitHub REST API `watchers_count` Trap

In GitHub's REST API v3 (`/repos/{owner}/{repo}`):
- `watchers_count` is a **legacy alias equal to `stargazers_count`**.
- **`subscribers_count`** is the **actual count of users watching the repository**.

Always read `subscribers_count` for Watch metrics, as implemented in [oss_repo_snapshot.py](../scripts/oss_repo_snapshot.py).

## 3. Honesty & Verification Rules

- **No zero-filling**: If an API endpoint returns HTTP 403/404/rate-limit or a field is absent, report `"error"` or `null`/`unverified`—never convert unknown values into `0`.
- **No secondary-summary copying**: Exact API signatures, license names, and conformance limits must come from primary docs, schema files, or live repository contents.
- **Visual PoC Gate**: For visual/rendering tools (UI, PDF, video, charts), validate a minimal 1-case rendered artifact visually before committing to full implementation.
