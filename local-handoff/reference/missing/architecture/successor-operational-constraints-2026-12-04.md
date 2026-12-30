# Successor operating constraints — 2026-12-04

Status: dated evidence and proposed design constraints; not execution authority or a production migration decision. Related preparation intake: 73d2685f-d1a7-451b-b309-ae4335214469 (UNDECIDED at submission). Apply README H01–H08.

## Verified public policy

| Finding | Status | Source |
| --- | --- | --- |
| Plus, Pro and Business ChatGPT/Codex allowance converges starting December 2026; token-based, model/task dependent; gradual rollout | Confirmed | [1] |
| Instant chat exempt from shared allowance | Confirmed for chat; extension to every tool or delegated operation unverified | [1], [2] |
| Dots available on Plus since Dec 2 rollout; own daily work limit temporarily extended and may decrease | Confirmed | [3], [4] |
| Plus dot can still chat after daily work limit, but cannot start new tasks in other threads until reset | Confirmed | [3] |
| Dot-started Work/Codex tasks use normal product allowances | Confirmed | [3], [5] |
| Pro/Business Premium direct dot conversations do not consume normal ChatGPT allowance | Confirmed; Plus documentation does not state identical blanket exemption | [5] |
| Dot supports eligible connected plugins, own cloud computer, background agents, and delegation | Confirmed capability; custom MCP availability, direct tool metering, and background-agent accounting on Plus/post-merger require account-specific verification | [5], [6], [7] |
| Plus dots initially predominantly GPT-6.2 Sol | Confirmed, not a fixed model guarantee | [8] |
| Plus/Pro dot daily limits differ | Reported by Engadget quoting product lead; numbers not disclosed | [9] |

Unverified: exact daily dot budget, reset timing, cache weighting, 200–300M Plus / 2–3B Pro token estimates, equivalence to a weekly Codex allowance, and permanence of current extended usage. One October community thread estimates ~3B including cached tokens [10]; not an entitlement or a Plus measurement. Do not budget production on these figures. No evidence establishes every direct plugin operation is free. General plugin guidance says app use can be subject to plan/feature/provider limits [2]. Account rollout and actual remaining usage not inspected.

## Bounded qualification before platform selection

Use supported interfaces, ordinary permitted usage and small representative tasks; do not evade limits, automate unsupported UI flows, or deliberately exhaust anti-abuse safeguards. Record displayed 5-hour/weekly usage before and after, task classification, model if visible, actual calls and outcomes, delayed dashboard changes, completion evidence, human time and source date. Avoid concurrent metered tasks if measuring attribution. A zero visible delta is inconclusive if reporting is coarse or delayed. Do not extrapolate a cap from it.

Compare direct Instant reasoning and one harmless supported read-only plugin operation; direct dot reasoning, one supported read-only plugin operation and one small ordinary background task; direct native agent baseline. Existing Work/Codex delegation is already documented as metered; no need to force expensive testing. Assess completion/quality on identical pinned fixtures, including fresh-session recovery, scoped change and validation, and incomplete-return detection. Stop after bounded pilot, not a new bridge implementation. If metering is ambiguous, treat cost as unknown and consult current official documentation/support rather than assuming exemption. Require repeatable value and reliability before scaling or retaining a legacy adapter. No product-specific exemption is a required system capability.

## Architectural hypotheses (not accepted design)

- Lambda-native agent execution is the default comparison baseline, not a selected vendor. Keep browser Chat, Instant and Dots optional interfaces/adapters where supported and useful; no dependency on their allowances or availability.
- Separate versioned code/config/procedures (ordinary Git is a candidate), live task/lease/queue state (local durable storage, e.g. SQLite if sufficient), artifacts/evidence (filesystem or appropriate store), and authority (OS/process identities, permissions and explicit policy). GitHub is a remote source/backup/PR surface, not inherently a scheduler, task database or authorization oracle. Git commit provenance remains useful. Do not remove required remote CI or audit controls without a validated replacement.
- Evaluate native agent tools, local CLI and sandbox before retaining custom MCP transport, Git runner as execution transport, browser/operator bridge or duplicated state snapshots. Preserve project-specific truth, task recovery, provenance, bounded authority, validation and required human decisions. Do not assume all custom runners are redundant: inventory GPU, CI and workload isolation requirements independently.
- Persistent lightweight workers only for demonstrated recurring jobs; deterministic scripts first, then small models, stronger models when needed. Evaluate per validated completed task: metered cost, context size, operator interventions, failure/recovery cost and maintenance burden.
- Freeze current production; build any replacement in separate unprivileged sandbox, pinned read-only inputs, no production credentials/control sockets, bounded resource/network access and separate promotion approval. No sandbox provisioning or retirement authorized by this record.

## Sources (retrieved 2026-12-04)

1. https://help.openai.com/en/articles/20001625-understanding-chatgpt-and-codex-usage-limits
2. https://help.openai.com/en/articles/20001497-troubleshooting-plugins-and-apps-in-chatgpt
3. https://help.openai.com/en/articles/20001530-getting-started-with-your-dot
4. https://openai.com/index/bringing-dots-to-more-people-in-chatgpt/
5. https://learn.chatgpt.com/docs/dots
6. https://learn.chatgpt.com/docs/dots/computers-and-apps
7. https://learn.chatgpt.com/docs/dots/tasks-and-memory
8. https://deploymentsafety.openai.com/expanding-dots-to-chatgpt-plus
9. https://www.engadget.com/2333031/openai-brings-its-dots-personal-agents-to-users-of-its-20-per-month-plus-tier/
10. https://community.openai.com/t/don-t-stay-on-calls-with-chatgpt-dots-for-long-periods-you-can-hit-the-limit-on-pro-5x/1402443

Recheck mutable vendor policy before implementation or platform commitment. This record does not change task state, existing contracts or authorization.
