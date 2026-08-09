# Consensus design

## Leader output

The non-deterministic block returns only a bounded JSON object:

```json
{
  "actions": [
    {
      "intent_match": "MATCH|MISMATCH|UNRESOLVED",
      "target_match": "MATCH|MISMATCH|UNRESOLVED",
      "method_match": "MATCH|MISMATCH|UNRESOLVED",
      "arguments_match": "MATCH|MISMATCH|UNRESOLVED",
      "value_scope": "WITHIN_SCOPE|OUT_OF_SCOPE|UNRESOLVED",
      "privilege_effect": "NONE|EXPECTED|UNEXPECTED|UNRESOLVED",
      "ordering_dependency": "CONSISTENT|CONFLICTING|NONE|UNRESOLVED"
    }
  ],
  "explanation": "display-only"
}
```

`explanation` is display-only, bounded, and never compared or used for state.

## Binding rules

For every action:

- If two or more digest-valid pinned sources make incompatible claims about one consequential dimension, that dimension is `UNRESOLVED`. No source kind overrides another within the same version; resolution requires an authority-created version that excludes superseded evidence.
- Any unresolved component requires `intent_match == UNRESOLVED`.
- With no unresolved component, `intent_match == MATCH` only when target, method, arguments, value, privilege, and ordering all pass.
- Any otherwise failed component requires `intent_match == MISMATCH`.

For the ordered vector:

- Any `UNRESOLVED` action/component derives `gate_status = UNRESOLVED`.
- Otherwise, any mismatch, out-of-scope value, conflicting order, or unexpected privilege derives `gate_status = HOLD`.
- Only an all-pass vector derives `gate_status = ALLOW`.

The validator independently fetches every registered source, verifies each raw-byte digest, reconstructs the same bounded evaluation prompt, and compares the complete ordered vector plus derived gate. It then makes a separate conflict-focused model call over the pinned sources and leader vector. The conflict output is a strict ordered array of affected field names. Any audited conflict whose leader field, row intent, or derived gate is not `UNRESOLVED` rejects the transaction. An unavailable conflict audit can validate only an already-`UNRESOLVED` result. Leader-only schema validation or matching coarse answers are insufficient.

## Failure behavior

Malformed model output, wrong vector length, invalid enum, cross-field inconsistency, validator disagreement, or VM failure prevents state mutation. Evidence unavailability or digest mismatch is represented as an all-action `UNRESOLVED` result. A digest-valid semantic conflict makes each affected field, its row's `intent_match`, and the derived gate `UNRESOLVED`. These paths preserve fail-closed behavior while allowing the authority to create a later superseding version.

## Consensus Binding Matrix

| Field | Source | Stored? | Downstream effect | Validator check | Binding mode | Differential test |
|---|---|---:|---|---|---|---|
| `target_match` | proposal + pinned evidence + action | yes | contributes to gate | exact vector plus conflict-only audit | exact | accepted target-only HOLD; rejected same-gate alternate vector; source-conflict UNRESOLVED; correlated ALLOW rejected |
| `method_match` | proposal + ABI/source evidence + calldata | yes | contributes to gate | exact enum and vector equality | exact | accepted method-only HOLD; rejected same-gate alternate vector; source-conflict UNRESOLVED |
| `arguments_match` | proposal + ABI/source evidence + calldata | yes | contributes to gate | exact enum and vector equality | exact | accepted arguments-only HOLD; rejected same-gate alternate vector; source-conflict UNRESOLVED |
| `value_scope` | proposal + action value | yes | contributes to gate | exact enum and vector equality | exact | accepted value-only HOLD; rejected same-gate alternate vector; source-conflict UNRESOLVED |
| `privilege_effect` | proposal + source/proxy evidence | yes | contributes to gate | exact enum and vector equality | exact | accepted privilege-only HOLD; rejected same-gate alternate vector; source-conflict UNRESOLVED |
| `ordering_dependency` | proposal + ordered bundle | yes | contributes to gate | exact enum and vector equality | exact | accepted order-only HOLD; rejected same-gate alternate vector; source-conflict UNRESOLVED |
| `intent_match` | deterministic derivation from row fields | yes | contributes to gate | cross-field invariant | derived | inconsistent row rejected without mutation |
| action row position | ordered bundle | yes | selects affected action | exact ordered-vector equality | exact | same HOLD with mismatch moved between rows is rejected |
| `gate_status` | deterministic derivation from vector | yes | `can_execute` | exact derivation plus conflict fail-closed check | derived | ALLOW/HOLD/UNRESOLVED paths, same-gate different-vector rejection, and conflict-audit rejection with rollback |
| `explanation` | leader model | yes | display only | schema/length only | non-consequential | wording variation |
