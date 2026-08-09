# GovernanceExecutionIntentGate

Consensus-gated, advisory verification that an ordered governance execution bundle matches its human-readable authorization.

## Status

Implementation and Studionet deployment are verified. The reviewed source, deployment transaction, live fail-closed journey, and finalized readbacks are recorded in [`docs/studionet-evidence.md`](docs/studionet-evidence.md).

## Scope

The MVP stores a versioned assessment for one public proposal, one bounded evidence manifest, and one bounded ordered action bundle. Validators independently retrieve pinned public evidence and agree on the consequential decision vector. The contract never executes foreign-chain actions, custody assets, or transfers privileges.

Use an ordinary backend when the proposal and effect can be checked deterministically, when evidence is private, or when a trusted reviewer is acceptable. GenLayer is used only for the semantic judgment that must be shared and neutral. ([When to Use GenLayer](https://docs.genlayer.com/developers/intelligent-contracts/when-to-use-genlayer))

## How it works

1. The deployment authority registers a proposal URL/digest and canonical evidence manifest.
2. The same authority submits one canonical ordered `(target, value, calldata)` bundle and its digest.
3. `assess()` fetches the public sources in a non-deterministic block and asks for the bounded decision vector.
4. Validators independently re-evaluate every consequential field, then run a separate conflict-only audit against the pinned sources and leader vector.
5. Deterministic code derives `ALLOW`, `HOLD`, or `UNRESOLVED`; `can_execute` is true only for `ALLOW`.

## Verification so far

The current local baseline has passed:

```text
$env:GENVM_VERSION='v0.3.0-rc7'
genvm-lint check contracts/governance_execution_intent_gate.py  # Lint passed; Validation passed
python -m pytest tests -q                                      # 30 passed
```

The tests cover two-address authorization, authorized version supersession, positive consensus, every consequential field and row position, digest-valid source conflicts, correlated evaluator `ALLOW` rejected by the separate conflict audit, malformed model output, evidence digest failure, and rejected-transaction rollback. A finalized full-consensus Studionet journey complements the local suite and intentionally demonstrates the safe `UNRESOLVED` path; it does not claim a production `ALLOW` decision.

## Downstream anchor requirements

`can_execute()` is not a standalone authorization token. Before relying on it, an integrator must use the expected deployed contract address and verify the `read_assessment()` result against its expected deployment authority, `assessment_version`, proposal digest, evidence-manifest digest, bundle digest, lifecycle, and decision vector. It must reject any anchor mismatch and re-read after a superseding version.

The deployment authority is immutable. Only that address can register or replace the singleton proposal/evidence inputs and submit the bundle. `assess()` is permissionless because it can evaluate only the authority-committed inputs.

## Reusable integrations

- A timelock watcher can require `can_execute()` before recommending execution.
- A treasury/multisig policy service can consume `read_assessment()` and apply its own signer rules.
- An upgrade dashboard can display the pinned proposal/evidence digests and the ordered decision vector.

## Consensus Engineering Lessons

- Bind every stored consequential dimension, not only an aggregate intent label.
- Derive gate status deterministically from the complete ordered vector.
- Treat incompatible claims in any digest-valid pinned sources as `UNRESOLVED`; replace the version to remove superseded evidence.
- Use a distinct conflict-focused validator question so matching coarse evaluations cannot bypass the conflict policy.
- Treat public web documents as hostile, mutable input and verify raw-byte digests.
- Keep evidence and action bounds explicit so validator work is reproducible.
- A malformed model result or validator disagreement must not mutate state.

## Limitations

- The oracle evaluates declared/verified public semantics; it does not prove every hidden runtime effect of arbitrary proxy or delegatecall code.
- Evidence URLs must remain independently retrievable and match their registered digests.
- The MVP is advisory-only and performs no foreign-chain execution, custody, payout, or privilege transfer.

## Repository structure

- `contracts/governance_execution_intent_gate.py` — Intelligent Contract.
- `tests/test_governance_execution_intent_gate.py` — direct and binding tests.
- `samples/demo_bundle.json` — deterministic reproduction input.
- `docs/architecture.md` — state and public API.
- `docs/consensus.md` — validator protocol and binding matrix.
- `docs/studionet-evidence.md` — finalized deployment and live journey evidence.
- `requirements.txt` — pinned test/linter dependencies.
- `gltest.config.yaml` — Studionet test configuration.

## Current deployment

Deployed on GenLayer Studionet (Chain ID `61999`):

- Contract: [`0x9918562ed3cdd2ed579b5FA6a78814182E72D01c`](https://explorer-studio.genlayer.com/address/0x9918562ed3cdd2ed579b5FA6a78814182E72D01c)
- Authority: `0x92ec8364dA5B80b3DAAb921f3fBBB5F807DaF2Fe`
- Deployment transaction: [`0x83b53a63c0856841ee232cc2b3cccf0892e2349e2eb32a870204b5920c703364`](https://explorer-studio.genlayer.com/tx/0x83b53a63c0856841ee232cc2b3cccf0892e2349e2eb32a870204b5920c703364)
- Deployment status: `FINALIZED`; consensus `Accepted`; GenVM execution `SUCCESS`
