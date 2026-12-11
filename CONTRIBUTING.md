# Contributing

Read [AGENTS.md](AGENTS.md) and the current status in [PLAN.md](PLAN.md).
The reviewed game-code scope is matching and humanised. Maintain readable source,
exact bytes and explicit ownership when making changes. Sony PsyQ/SDK recovery
is outside the completion target.

Use the pinned environment through `./dev.sh`. Before an implementation commit,
run `./dev.sh ./Build check-all` using your own JP disc and `./dev.sh ./Build test`.
Record new source provenance, exact spans and unresolved differences. Keep useful
identity and layout evidence in the maintained documentation; completed task
logs and rejected experiments can remain in Git history. A preserved original
span or a partially matching draft does not count as recovered C. Do not add or
run game runtime tests, emulator playthroughs or capture/replay validation.

Keep disc images, extracted executables, assets, BIOS, captured RAM, emulator
states, compiler outputs and disassembly in ignored local directories. Do not
attach them to issues, pull requests, releases or Actions artifacts. Share source,
hashes, addresses and text metadata instead. Before publishing commits, run:

```sh
./dev.sh python3 tools/check_publication.py --history
./dev.sh gitleaks git . --log-opts=--all --redact
```

The publication guard scans the Git index and reachable history, including
deleted files. It deliberately allows only text blobs and rejects private input
paths. `.gitleaksignore` contains one reviewed prose false positive, restricted
to its exact historical commit and line.

Public CI needs no original game files. It checks publication hygiene, secrets,
workflow syntax, build-tool tests, Python formatting and compilation of every
manifest-owned source unit with the pinned toolchain. Exact retail matching is
checked locally with `check-all`; public CI compilation alone does not prove it.

The `jp_report` Actions artifact contains only an objdiff v2 `report.json`, as
in [Tenchu 1](https://github.com/Fuuzetsu/tenchu-decomp). Its per-image categories
count manifest-owned matching game C against the reviewed game-code regions.
SDK code is excluded; assembly, drafts and unknown gaps receive no C credit.
This is committed matching metadata, not a humanisation or complete data-ownership
score. Registering this repository with a decomp.dev instance is separate from
producing the report.
