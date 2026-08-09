# Studionet deployment evidence

Evidence captured on 2026-08-10 through GenLayer Studio using `Normal (Full Consensus)`.

## Deployment anchor

- PRE-DEPLOY revision: `GEIG-PREDEPLOY-R3-3abf88b4d75f48f6`
- PRE-DEPLOY package SHA-256: `3abf88b4d75f48f6bd0c3d2c7cd322716a4ccf354a39895208b2ea5fda08d0a4`
- Contract source SHA-256: `341a1674df4ee04dead485963861b1a5b6e508b660653809fba552a1a47b4f1f`
- Network: GenLayer Studionet, Chain ID `61999`
- Authority/deployer: `0x92ec8364dA5B80b3DAAb921f3fBBB5F807DaF2Fe`
- Contract: `0x9918562ed3cdd2ed579b5FA6a78814182E72D01c`
- Deployment transaction: [`0x83b53a63c0856841ee232cc2b3cccf0892e2349e2eb32a870204b5920c703364`](https://explorer-studio.genlayer.com/tx/0x83b53a63c0856841ee232cc2b3cccf0892e2349e2eb32a870204b5920c703364)
- Explorer status: `FINALIZED`
- Consensus result: `Accepted`
- GenVM execution: `SUCCESS`, result code `Return`, return value `null`
- Initial validators: `5`; rotation count: `0`

The explorer's decoded deployment input was extracted and hashed independently. Its 21,456-byte contract source hashes to `341a1674df4ee04dead485963861b1a5b6e508b660653809fba552a1a47b4f1f`, exactly matching the reviewed local contract.

## Live fail-closed journey

The journey intentionally used independently retrievable but irrelevant public evidence to prove the safe `UNRESOLVED` path. It is not evidence of an `ALLOW` decision.

### Registration

- Transaction: [`0x884ddfe520aff41bbcaa37f2cdb9f1e482cda4d31e25f3e37992df6cb6a7e04b`](https://explorer-studio.genlayer.com/tx/0x884ddfe520aff41bbcaa37f2cdb9f1e482cda4d31e25f3e37992df6cb6a7e04b)
- Status: `FINALIZED`
- Proposal: `https://example.com/`
- Proposal SHA-256: `ff67a9d764d6a2367a187734e697f6a53217db9a21c101d410a113ca871a299d`
- Evidence: `https://www.iana.org/domains/example`
- Evidence SHA-256: `4142da6d9cc75147bb23d15b735a5f6a472551177bda1eef62a0096c702d6e53`
- Evidence-manifest SHA-256: `4819bf431ca74405e89117644634658d938e936831b575c32063bc9392852d90`
- Finalized readback: `assessment_version=1`, `lifecycle=REGISTERED`, all anchors matched.

### Bundle commitment

- Transaction: [`0x731948cdb2f36d12d5fe137d3fccd167785747ec6b8dc8fb946f392535b75df9`](https://explorer-studio.genlayer.com/tx/0x731948cdb2f36d12d5fe137d3fccd167785747ec6b8dc8fb946f392535b75df9)
- Status: `FINALIZED`; consensus result: `Accepted`; GenVM execution: `SUCCESS`
- Canonical bundle: `{"actions":[{"calldata":"0x12345678","target":"0x0000000000000000000000000000000000000001","value":"0"}]}`
- Bundle SHA-256: `d3eae46e9279892a90a822056a4336c850db6bee8869c1a6a7cb4314ed883bca`
- Finalized readback: `action_count=1`, `lifecycle=READY`, bundle and digest matched, `gate_status=UNRESOLVED`.

### Assessment

- Transaction: [`0x2c361a92b0d8eab7b1b8400521ba9c39a23bf7801a0a152415d3f99f4577fba4`](https://explorer-studio.genlayer.com/tx/0x2c361a92b0d8eab7b1b8400521ba9c39a23bf7801a0a152415d3f99f4577fba4)
- Status: `FINALIZED`; consensus result: `Accepted`; GenVM execution: `SUCCESS`
- Equivalence output: every consequential field and `intent_match` was `UNRESOLVED`.
- Explanation: `No valid or relevant evidence found in provided sources to verify the action bundle. All fields are unresolved due to lack of declared public semantics or conflicting/irrelevant source content.`
- Finalized readback: `lifecycle=ASSESSED`, stored vector matched the equivalence output, `gate_status=UNRESOLVED`, and `can_execute=false`.

## Evidence boundary

This evidence proves deployment finality, reviewed-source parity, authority initialization, authorized register/submit writes, a live full-consensus assessment, state readback, and fail-closed downstream behavior. Local tests separately cover unauthorized writers, malformed model outputs, per-field differential binding, source conflicts, and rejected-consensus rollback. No Git, push, or submission evidence is claimed here.
