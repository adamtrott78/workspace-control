# Dec-1 Minimum Instant v0 Runtime Activation — COMPLETE

## Final status

**COMPLETE**

The reviewed Instant-first persistent runtime is accepted and live.

## Accepted exact identities

- activation source: `43b52a791dd0cf1c6d64cf0ae55306d070ad374b`
- source tree: `573396479e017dc142d3d4bb22f8debfe88df0b8`
- repaired Windows frontend: `c3b8213a83e36da760ec8bec839081af4246f384`
- live wrapper: `6050e8a942711886c2fce7fc19a8d462bb2f86ad`
- activation artifact SHA-256: `6b5326554cbf9ac6eaf8a9eb8bca71f8613e7a07ba097b7101e414e781ed802f`

## Final live acceptance

Second repaired live attempt:

- `DEC2_ONE_BOUNDED_ATTEMPT_STARTED=2026-12-04T23:11:20Z`
- `DEC2_HUMAN_TERMINAL_REMOTE_READY=PASS`
- Windows `WOP_LIVE_ONLINE=PASS`
- one human `Ctrl+Space -> Ctrl+V -> Enter`
- human Enter immediately minimized Firefox
- `DEC2_DURABLE_COMPLETION=PASS`
- `DEC2_IMMUTABLE_CANDIDATE_CAPTURE=PASS`
- `DEC2_PROCESS_RESTART_RECOVERY=PASS`
- `DEC2_DURABLE_RESTART_RECOVERY=PASS`
- `DEC2_PERSISTENT_SERVICES=PASS`
- `DEC2_ACCEPTED_SUCCESSOR_ACTIVATION=PASS`
- completed at `2026-12-04T23:14:36Z`

Persistent units:

- `workspace-semantic-dec2-postgres.service`
- `workspace-semantic-dec2-instant-v0.service`

Evidence root:

`/home/atrott/.local/state/workspace-semantic-execution/dec2-accepted-successor-43b52a791dd0`

## Real Instant worker result

The ordinary ChatGPT Instant worker published:

- status: `PUBLISHED`
- result: `SUCCESS`
- authority: `PROPOSAL_ONLY`
- executor: `openai-chat-instant-current`
- publication: `worker-result:action:instant-v0-smoke:0`
- process: `instant-v0-smoke`
- candidate commit: `3470dc77f4df71b25bae89f4bd33e2dd28a7fa00`
- candidate path: `worker-results/candidates/instant-v0-smoke.json`
- candidate Git blob: `46f7b1197fbbe543f45915e30adba70a353d5be3`
- immutable source SHA-256: `6374d9f5f122bf04c3f37feb54f4b95f854d6036668a9e6f4cd09da7efbab25e`
- packet/result SHA-256: `d891500603a0aff4edcb0698364dbd17878e9d1f20de71dc1c004a17c9ddd77a`

Workspace Control independently accepted the packet with `validator:instant-v0-packet-echo-v1`; durable action and process states both reached `COMPLETED`.

## Windows acceptance

Offline exact-source proof passed before the final attempt:

- `WOP_LIVE_SOURCE_SHA=43b52a791dd0cf1c6d64cf0ae55306d070ad374b`
- `WOP_LIVE_WRAPPER_BLOB=6050e8a942711886c2fce7fc19a8d462bb2f86ad`
- `WOP_LIVE_FRONTEND_DEV_BLOB=c3b8213a83e36da760ec8bec839081af4246f384`
- `WOP_LIVE_ISOLATED_SOURCE_VERIFICATION=PASS`

Final live path then passed:

- Firefox session reset
- browser adapter connected
- Operator online
- hotkey registered
- exact source/wrapper/frontend provenance
- `WOP_LIVE_ONLINE=PASS`

Physical observation preserved the accepted human-submit behavior: Enter minimized Firefox immediately. After completion, Ctrl+Space reported that nothing needed service. An unsolicited post-submit alert was also observed without a button press; its exact text was not retained, so it is not used as an exact READY-message assertion.

## Authority closure

All bounded live authorizations used during this task are consumed and MUST NOT be replayed.

Historical A7 remains provenance-only and is not an operational dependency.

No paid API fallback or persistent Codex credential was required for acceptance.

The optional subscription-Codex adapter was explicitly non-gating and is **SKIPPED** in this completed task. Any future adapter work must start as a separate reviewed task.

## Final disposition

No blockers. No remaining work for this activation task.

Do not reopen or replay the accepted activation gates unless implementation/runtime identities materially change and a new reviewed task explicitly authorizes that work.
