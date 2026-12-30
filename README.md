# OpenCode Benchmarks

A public, synthetic regression suite for offline lesson data. Only invented examples belong here. This repository does not test or access any private app.

## Verification
Open Actions → Offline lesson verification → Run workflow on main. Changes to the test suite or workflow on main also trigger verification. Inspect the job log for named test results and the summary for the exact commit.

## OpenCode handoff
Use a separate checkout of this public repository. Propose generic tests with invented fixtures. Keep private repositories, credentials, user data, proprietary lessons, screenshots and private logs out of this workspace. Never fetch private data in a workflow. Use standard GitHub-hosted Linux runners only. Report the commit, run link, results and limitations. Passing this suite does not certify any downstream product.