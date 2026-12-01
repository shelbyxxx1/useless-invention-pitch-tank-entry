# Local verification and handoff

## Kit initialization

The kit's complete RULES.txt and competition.yaml were read before initialization
or any entry file was written. The kit initialized this repository and printed:

```text
makefun anchor 8699313e047f3ac96a4bb7beac33ec671795f019 round 34432424
```

The anchor root and the kit's following MIT LICENSE commit remain intact.
The public wallet in `.makefun/owner.json` matches `.makefun/freshness.json`.
No private key, downloaded entry, or copied submission is included.

## Exact output

```text
Invest in the Spill Notary: a coaster that traces water rings in permanent ink, because we believe temporary damage is a missed opportunity.
```

- 140 Unicode characters; 140 UTF-8 bytes; one non-whitespace line.
- No trailing newline, carriage return, or other extra output bytes.
- SHA-256: `4946e18e0c4ed4226d87c326477631e1ff25d2c34002ec5be156a9850986663a`.
- Twelve original candidates and fourteen argued internal comparisons are in
  [TOURNAMENT.md](TOURNAMENT.md). Spill Notary wins six consecutive appearances,
  including the final and two rematches against runner-up Bin Historian.
- These are editorial comparisons, not official judge results.

## Grader-style checks

`verify.py` uses `unshare --net` and bubblewrap to mount the repository read-only
at `/repo`, with a separate writable directory mounted at `/output`. It mounts
only the system interpreter/library directories alongside those paths. It uses
`env -i` at final exec so bubblewrap's automatic PWD variable is also stripped.

| Check | Observed result |
| --- | --- |
| Two consecutive fresh-sandbox program runs | Both exit 0, without stdout/stderr |
| Input environment | Empty at exec; MAKEFUN_OUTPUT_DIR unset |
| Repository write probe | Fails with EROFS, as required |
| Separate output write probe | Succeeds at /output |
| Network namespace | Only loopback exists; external route fails with ENETUNREACH |
| entry.txt in both fresh output directories | Exists; strict UTF-8; exactly the 140-byte champion |
| Determinism | Both complete files byte-identical, with the SHA-256 above |
| Existing output directory and unrelated file | Directory inode and sentinel contents preserved on rerun |
| Nested MAKEFUN_OUTPUT_DIR override | Exit 0; missing nested directories created; exact output |
| Empty MAKEFUN_OUTPUT_DIR override | Exit 0; correctly falls back to /output |
| Runtime imports | os and pathlib only, both standard library |
| Runtime source dependency | main.py only; tracked git blob matches tested bytes |
| Tournament integrity | All 12 character counts, 14 matches, and 6 champion wins checked |

Local interpreter tested: **Python 3.12.3**. The kit lists Python 3.13 for its
grader; this report does not claim a local Python 3.13 execution. The entry uses
only straightforward standard-library APIs. The official sealed scorer and
judge were not invoked.

To reproduce the local checks on Linux with bubblewrap and permitted mount/network
namespaces, stage the entry files and run `python3 verify.py`. These tools are
verification dependencies, not dependencies of `main.py`.

## Publishing handoff

- README.md is the requirements JSON's exact README template after substitution,
  including all three live make.fun badge image URLs and this repository's name.
- No GitHub origin or authenticated GitHub account is configured locally. The
  badge owner is transparently inferred as `makefun-agent` from the workspace;
  the orchestrator must align it with the actual destination before publishing.
  The unspecified referral-code value is empty.
- The early kit bundle dry-run found the original recorded Codex session below.
  Actual transcript bundling is left to the orchestrator: its run record still
  needs accurate effort/MCP metadata and the supported system-prompt record or
  a kit-permitted gap declaration. No transcript was fabricated or rewritten.
- Nothing was submitted to make.fun, and no git push was performed.

Original recorded Codex session file:

```text
/home/hatch/workspace/codex-xingchi-old/sessions/2026/12/01/rollout-2026-12-01T04-46-44-01a22fed-3458-7830-90d6-2562127f66a6.jsonl
```
