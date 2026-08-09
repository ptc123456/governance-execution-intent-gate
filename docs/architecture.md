# Architecture

## Purpose

GovernanceExecutionIntentGate is an advisory oracle for a queued governance execution bundle. It answers whether the declared target, method, arguments, value, privilege effect, and order are materially consistent with a public proposal and pinned public descriptions.

The result is not a legal ruling and does not prove every emergent runtime effect of arbitrary target code. Proxy/delegatecall behavior is evaluated only when the pinned evidence declares it.

## Evidence boundary

Each assessment registers:

1. One HTTPS proposal URL and its SHA-256 digest.
2. A canonical JSON evidence manifest. Each entry has an HTTPS URL, SHA-256 digest, and semantic kind (`abi`, `source`, `proxy`, or `amendment`).
3. A canonical JSON ordered action bundle containing `target`, decimal-string `value`, and hex `calldata` per action.

The contract rejects malformed or unbounded inputs before any non-deterministic call. An unavailable, oversized, or digest-inconsistent fetch produces only `UNRESOLVED`.

The source-conflict rule is strict: if two or more digest-valid pinned sources make incompatible claims about the same action and consequential dimension, validators must mark that dimension `UNRESOLVED`. No source kind, including `amendment`, overrides a conflicting source within one assessment version. The authority must register a new version that excludes superseded evidence.

Validator logic uses two independent questions: a full-vector re-evaluation and a separate conflict-only audit that receives the pinned sources and leader vector. A validator rejects when the evaluator vectors differ, when the conflict audit is malformed, or when any audited conflict is not represented by `UNRESOLVED` in the affected field, row intent, and gate. If sources cannot be audited, only an `UNRESOLVED` result can validate. Therefore matching evaluator `ALLOW` answers cannot by themselves bypass the conflict policy.

## Authority and downstream consumption

The deployer is stored as the immutable `authority`. Only that address may call `register_assessment` or `submit_bundle`; unauthorized calls revert before mutation. `assess` is permissionless because it cannot alter the authority-committed proposal, evidence manifest, or bundle.

A downstream consumer must bind the expected contract address and verify `authority`, `assessment_version`, proposal digest, evidence-manifest digest, bundle digest, lifecycle, gate, and decision vector from `read_assessment()`. A bare `can_execute()` result is insufficient. When the authority creates a superseding version, prior anchors are stale.

## State machine

`EMPTY -> REGISTERED -> READY -> ASSESSED`

Registering a new proposal/evidence manifest after an assessment starts a new monotonically increasing version and supersedes the previous assessment. A bundle can be submitted only once per version. Assessment is one-shot for the current bundle; a new version is required for replay or refresh.

## Public API

- `register_assessment(proposal_url, proposal_digest, evidence_manifest_json, evidence_manifest_digest)` — authority-only registration of a new evidence/version anchor.
- `submit_bundle(bundle_json, bundle_digest)` — authority-only commitment of one bounded ordered bundle; moves the version to `READY`.
- `assess()` — permissionless evaluation; leader fetches evidence and validators independently repeat and exact-check the decision vector.
- `can_execute() -> bool` — deterministic integrator view; true only for `ALLOW`, but never sufficient without anchor checks.
- `read_assessment() -> str` — deterministic JSON view of authority, all stored anchors, lifecycle, gate, and vector.

## Deterministic safety

No foreign-chain call, value transfer, privilege mutation, or automatic execution is performed. The only downstream effect of consensus is the stored assessment and the `can_execute` oracle result.
