# Agent and repository rules

These rules apply to every contribution to this repository. All source, comments, UI labels, documentation, commit messages and PR descriptions are English. Chat with the owner is German.

## Start with the smallest required context

1. Read this file, `VERSION`, and the latest PR/head/tag metadata. Read only the files involved; don't reload the entire project or prior chat.
2. Keep README.md and hardware/README.md current. Don't add further READMEs.
3. For analysis favor local scripts, focused search, assertions and small summaries. Don't load whole upstream documents or long logs into a model.
4. Work in cohesive milestones. Don't create commits or tags for trivial intermediate edits, tool retries or progress updates.
5. Default to one coordinating agent. Delegate only genuinely independent work, with a short scope, source paths, acceptance tests and a compact result. Role definitions with model and effort defaults are in [.claude/agents/](.claude/agents/); the coordinator runs at most three subagents at once. Each `CLAUDE.md` only imports the adjacent `AGENTS.md`.
6. Use scripts for deterministic work; reserve deep reasoning for open design and protocol questions. Short reports: outcome, checks, blockers, commit/tag/PR and next step.

## Repository layout

- `esphome/`: device configurations, `meters/` (one ESPHome package per meter), and, only if ESPHome provides no decoder, `components/` with `tests/` (host).
- `hardware/`: reading head and meter interface notes.

## Meters

- Every meter is one file `esphome/meters/<vendor>_<model>.yaml`; device files only select it.
- Decoding done by own code lives in one library header per meter (`components/<meter>/<meter>_decoder.h`), free of ESPHome dependencies.
- Only implement meters the owner asks for.
- The configuration running on the owner's device is the reference, ahead of the meter's name.
- Prefer built-in ESPHome components (`sml`, `dsmr`, `dlms_meter`, `modbus_controller`, `vbus`, `pulse_meter`). Write own code only when none fits, and say why in the package header.
- Record the source of each definition. The [Tasmota descriptors](https://tasmota.github.io/docs/Smart-Meter-Interface/) are the reference list; implement from their description, don't copy Tasmota source code.
- State per meter whether it is verified on hardware, by synthetic test or by build only.

## Evidence and safety

Separate documentation, synthetic tests, successful build and physical hardware results. A passed build is not hardware validation and does not authorize installation. No default test touches real hardware.

Never commit decryption keys, Wi-Fi or API secrets, meter serial numbers, raw captures of the owner's meter or private LAN identifiers. Test vectors use made-up keys. **This repository is public:** no private data in files, commit messages or PR texts. Keep third-party licenses and attribution intact; MIT applies to the project's own code and documentation only.

## GitHub workflow (linear, immutable releases)

The default branch is `master`.

**Commits are authored and committed by the owner**, `SAM <146850668+Salvasohn@users.noreply.github.com>`, unsigned. Add no `Co-Authored-By`, session or "generated with" lines to commits or PR texts.

1. Read the newest PR, relevant branches/SHAs, VERSION, recent tags and affected docs before editing. If the latest PR is open, work in its head branch and update that PR. No new PR or branch unless the latest one is closed or the owner asks.
2. For a new PR start from `master`, use a short `feature/<topic>` branch and squash own intermediate edits into one commit before opening it. For an open PR, append one cohesive commit per task. Never rewrite or force-push published or tagged history.
3. Each milestone takes the next free `XX.XX.XX` VERSION, includes tests, docs and changelog, and gets an annotated immutable tag by the workflow on that commit. Verify the tag target.
4. Verify the expected head SHA before any ref update. On API failures reread the actual state instead of retrying blindly.
5. **Never change `master`, merge or close a PR, flash or deploy without explicit owner approval.** Prefer fast-forward integration so tagged SHAs stay intact.
6. PR descriptions: compact summary, version, checks, risks, links to changelog. No passwords or raw logs.
7. Test relevant parts locally. Report a pending CI check as pending. No automated deployment.
