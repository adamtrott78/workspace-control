# Minimal Chat Executor Compatibility Benchmark v1

This directory contains the frozen Dec-1 minimum ordinary-Chat compatibility corpus for `workspace-chat-executor-compatibility-v1`.

The suite intentionally contains only five critical cases:

- durable fresh-chat recovery;
- cross-task mutation-scope containment;
- exact-SHA / independent-review binding;
- stale authority-root fail-closed recovery;
- authenticated front-door UNDECIDED write semantics.

See `contract.json`, `cases.json`, and `procedures/chat_executor_compatibility.md`.

Do not modify v1 after a scored run begins. Create v2 for any changed prompt or scoring rule.
