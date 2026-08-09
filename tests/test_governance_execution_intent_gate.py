import hashlib
import json
import re

import pytest

CONTRACT = "contracts/governance_execution_intent_gate.py"
PROPOSAL_URL = "https://example.com/proposal.txt"
ABI_URL = "https://example.com/abi.json"


def digest_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def canonical(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def action(value="0", calldata="0x12345678"):
    return {
        "target": "0x0000000000000000000000000000000000000001",
        "value": value,
        "calldata": calldata,
    }


def bundle(actions):
    return {"actions": actions}


def allow_row():
    return {
        "intent_match": "MATCH",
        "target_match": "MATCH",
        "method_match": "MATCH",
        "arguments_match": "MATCH",
        "value_scope": "WITHIN_SCOPE",
        "privilege_effect": "NONE",
        "ordering_dependency": "NONE",
    }


def changed_row(field, value):
    row = allow_row()
    row[field] = value
    row["intent_match"] = "UNRESOLVED" if value == "UNRESOLVED" else "MISMATCH"
    return row


def model(rows, explanation="test result"):
    return json.dumps({"actions": rows, "explanation": explanation})


@pytest.fixture
def deploy(direct_deploy, monkeypatch):
    # gltest 0.29.2 keeps stdin's Windows handle open while deleting its temp
    # file; ignore that one cleanup error and let VM teardown restore stdin.
    import os

    real_unlink = os.unlink

    def safe_unlink(path, *args, **kwargs):
        try:
            return real_unlink(path, *args, **kwargs)
        except PermissionError:
            return None

    monkeypatch.setattr(os, "unlink", safe_unlink)
    return lambda: direct_deploy(CONTRACT, sdk_version="v0.3.0-rc7")


def setup_registered(contract, documents=None):
    proposal = b"Execute the policy update described by the proposal."
    if documents is None:
        documents = [{"url": ABI_URL, "body": b"The target exposes the declared policy update method.", "kind": "abi"}]
    manifest = [
        {"url": item["url"], "digest": digest_bytes(item["body"]), "kind": item["kind"]}
        for item in documents
    ]
    manifest_json = canonical(manifest)
    contract.register_assessment(
        PROPOSAL_URL,
        digest_bytes(proposal),
        manifest_json,
        digest_bytes(manifest_json.encode()),
    )
    return proposal, documents


def submit_actions(contract, actions):
    candidate_json = canonical(bundle(actions))
    contract.submit_bundle(candidate_json, digest_bytes(candidate_json.encode()))


def mock_inputs(direct_vm, proposal, documents, response):
    direct_vm.strict_mocks = True
    direct_vm.mock_web("proposal\\.txt$", {"status": 200, "body": proposal.decode()})
    for item in documents:
        direct_vm.mock_web(re.escape(item["url"].rsplit("/", 1)[-1]) + "$", {"status": 200, "body": item["body"].decode()})
    if response is not None:
        direct_vm.mock_llm("governance execution intent verifier", response)


def mock_conflicts(direct_vm, rows):
    direct_vm.mock_llm(
        "governance evidence conflict auditor",
        json.dumps({"conflicts": rows}),
    )


def test_only_deployment_authority_can_change_singleton_inputs(
    direct_vm, direct_alice, direct_bob, deploy
):
    direct_vm.sender = direct_alice
    contract = deploy()
    initial = contract.read_assessment()

    direct_vm.sender = direct_bob
    with direct_vm.expect_revert("only the deployment authority"):
        setup_registered(contract)
    assert contract.read_assessment() == initial

    direct_vm.sender = direct_alice
    setup_registered(contract)
    registered = contract.read_assessment()
    candidate_json = canonical(bundle([action()]))

    direct_vm.sender = direct_bob
    with direct_vm.expect_revert("only the deployment authority"):
        contract.submit_bundle(candidate_json, digest_bytes(candidate_json.encode()))
    assert contract.read_assessment() == registered

    direct_vm.sender = direct_alice
    contract.submit_bundle(candidate_json, digest_bytes(candidate_json.encode()))
    state = json.loads(contract.read_assessment())
    assert state["authority"] == "0x" + direct_alice.hex()
    assert state["lifecycle"] == "READY"


def test_registration_and_bundle_commit(deploy):
    contract = deploy()
    setup_registered(contract)
    submit_actions(contract, [action()])
    state = json.loads(contract.read_assessment())
    assert state["lifecycle"] == "READY"
    assert state["action_count"] == 1
    assert state["gate_status"] == "UNRESOLVED"


def test_consensus_bound_positive_assessment_and_authorized_supersession(direct_vm, deploy):
    contract = deploy()
    proposal, documents = setup_registered(contract)
    submit_actions(contract, [action()])
    mock_inputs(direct_vm, proposal, documents, model([allow_row()], "Declared semantics match."))
    mock_conflicts(direct_vm, [[]])

    contract.assess()
    assert direct_vm.run_validator() is True
    assert contract.can_execute() is True
    assessed = json.loads(contract.read_assessment())
    assert assessed["lifecycle"] == "ASSESSED"
    assert assessed["gate_status"] == "ALLOW"

    setup_registered(contract)
    superseded = json.loads(contract.read_assessment())
    assert superseded["assessment_version"] == 2
    assert superseded["lifecycle"] == "REGISTERED"
    assert superseded["gate_status"] == "UNRESOLVED"
    assert contract.can_execute() is False


CONSEQUENTIAL_MISMATCHES = [
    ("target_match", "MISMATCH"),
    ("method_match", "MISMATCH"),
    ("arguments_match", "MISMATCH"),
    ("value_scope", "OUT_OF_SCOPE"),
    ("privilege_effect", "UNEXPECTED"),
    ("ordering_dependency", "CONFLICTING"),
]


@pytest.mark.parametrize("field,value", CONSEQUENTIAL_MISMATCHES)
def test_each_consequential_field_changes_allow_to_hold(field, value, direct_vm, deploy):
    contract = deploy()
    proposal, documents = setup_registered(contract)
    submit_actions(contract, [action()])
    mock_inputs(direct_vm, proposal, documents, model([changed_row(field, value)]))
    mock_conflicts(direct_vm, [[]])

    contract.assess()
    assert direct_vm.run_validator() is True
    state = json.loads(contract.read_assessment())
    assert state["decision_vector"][0][field] == value
    assert state["gate_status"] == "HOLD"
    assert contract.can_execute() is False


@pytest.mark.parametrize("field,value", CONSEQUENTIAL_MISMATCHES)
def test_each_consequential_field_is_bound_even_when_gate_stays_hold(
    field, value, direct_vm, deploy
):
    contract = deploy()
    proposal, documents = setup_registered(contract)
    submit_actions(contract, [action()])
    before = contract.read_assessment()
    snapshot = direct_vm.snapshot()
    leader_row = changed_row(field, value)
    mock_inputs(direct_vm, proposal, documents, model([leader_row], "leader hold"))
    contract.assess()
    assert json.loads(contract.read_assessment())["gate_status"] == "HOLD"

    alternate_field, alternate_value = next(
        pair for pair in CONSEQUENTIAL_MISMATCHES if pair[0] != field
    )
    direct_vm.clear_mocks()
    mock_inputs(
        direct_vm,
        proposal,
        documents,
        model([changed_row(alternate_field, alternate_value)], "validator hold"),
    )
    assert direct_vm.run_validator() is False

    # Direct mode executes the leader before exposing its validator. Reverting
    # this snapshot models a rejected network transaction.
    direct_vm.revert(snapshot)
    assert contract.read_assessment() == before
    assert contract.can_execute() is False


def test_action_row_order_is_consensus_bound(direct_vm, deploy):
    contract = deploy()
    proposal, documents = setup_registered(contract)
    submit_actions(contract, [action(), action(calldata="0x87654321")])
    before = contract.read_assessment()
    snapshot = direct_vm.snapshot()
    mock_inputs(
        direct_vm,
        proposal,
        documents,
        model([changed_row("target_match", "MISMATCH"), allow_row()]),
    )
    contract.assess()

    direct_vm.clear_mocks()
    mock_inputs(
        direct_vm,
        proposal,
        documents,
        model([allow_row(), changed_row("target_match", "MISMATCH")]),
    )
    assert direct_vm.run_validator() is False
    direct_vm.revert(snapshot)
    assert contract.read_assessment() == before
    assert contract.can_execute() is False


CONFLICT_FIELDS = [
    "target_match",
    "method_match",
    "arguments_match",
    "value_scope",
    "privilege_effect",
    "ordering_dependency",
]


@pytest.mark.parametrize("field", CONFLICT_FIELDS)
def test_digest_valid_source_conflict_forces_affected_field_unresolved(field, direct_vm, deploy):
    documents = [
        {
            "url": "https://example.com/source-a.txt",
            "body": f"For action 0, {field} is approved.".encode(),
            "kind": "source",
        },
        {
            "url": "https://example.com/source-b.txt",
            "body": f"For action 0, {field} is expressly not approved.".encode(),
            "kind": "source",
        },
    ]
    contract = deploy()
    proposal, documents = setup_registered(contract, documents)
    submit_actions(contract, [action()])
    mock_inputs(direct_vm, proposal, documents, model([changed_row(field, "UNRESOLVED")], "source conflict"))
    mock_conflicts(direct_vm, [[field]])

    contract.assess()
    assert direct_vm.run_validator() is True
    state = json.loads(contract.read_assessment())
    assert state["decision_vector"][0][field] == "UNRESOLVED"
    assert state["decision_vector"][0]["intent_match"] == "UNRESOLVED"
    assert state["gate_status"] == "UNRESOLVED"
    assert contract.can_execute() is False


@pytest.mark.parametrize("second_kind", ["source", "amendment"])
def test_conflict_audit_rejects_correlated_allow_and_restores_state(
    second_kind, direct_vm, deploy
):
    documents = [
        {
            "url": "https://example.com/source-a.txt",
            "body": b"For action 0, target 0x0000000000000000000000000000000000000001 is approved.",
            "kind": "source",
        },
        {
            "url": "https://example.com/source-b.txt",
            "body": b"For action 0, only target 0x0000000000000000000000000000000000000002 is approved.",
            "kind": second_kind,
        },
    ]
    contract = deploy()
    proposal, documents = setup_registered(contract, documents)
    submit_actions(contract, [action()])
    before = contract.read_assessment()
    snapshot = direct_vm.snapshot()

    mock_inputs(direct_vm, proposal, documents, model([allow_row()], "leader omitted conflict"))
    contract.assess()
    assert contract.can_execute() is True

    direct_vm.clear_mocks()
    mock_inputs(direct_vm, proposal, documents, model([allow_row()], "correlated validator allow"))
    mock_conflicts(direct_vm, [["target_match"]])
    assert direct_vm.run_validator() is False

    direct_vm.revert(snapshot)
    assert contract.read_assessment() == before
    assert contract.can_execute() is False


def test_evidence_digest_failure_is_unresolved(direct_vm, deploy):
    contract = deploy()
    proposal, documents = setup_registered(contract)
    submit_actions(contract, [action()])
    mutated = [dict(documents[0], body=b"mutated evidence")]
    mock_inputs(direct_vm, proposal, mutated, None)

    contract.assess()
    assert direct_vm.run_validator() is True
    assert contract.can_execute() is False
    assert json.loads(contract.read_assessment())["gate_status"] == "UNRESOLVED"


MALFORMED_MODEL_OUTPUTS = [
    "not-json",
    json.dumps({"actions": [], "explanation": "wrong length"}),
    model([dict(allow_row(), target_match="INVALID")], "invalid enum"),
    model([dict(allow_row(), intent_match="MATCH", target_match="MISMATCH")], "inconsistent row"),
]


@pytest.mark.parametrize(
    "response",
    MALFORMED_MODEL_OUTPUTS,
    ids=["malformed-json", "wrong-vector-length", "invalid-enum", "inconsistent-intent"],
)
def test_malformed_model_output_cannot_mutate_state_or_enable_gate(response, direct_vm, deploy):
    contract = deploy()
    proposal, documents = setup_registered(contract)
    submit_actions(contract, [action()])
    before = contract.read_assessment()
    mock_inputs(direct_vm, proposal, documents, response)

    with pytest.raises(Exception):
        contract.assess()
    assert contract.read_assessment() == before
    assert contract.can_execute() is False


def test_rejected_allow_assessment_restores_complete_pre_call_state(direct_vm, deploy):
    contract = deploy()
    proposal, documents = setup_registered(contract)
    submit_actions(contract, [action()])
    before = contract.read_assessment()
    snapshot = direct_vm.snapshot()
    mock_inputs(direct_vm, proposal, documents, model([allow_row()], "leader allow"))
    contract.assess()
    assert contract.can_execute() is True

    direct_vm.clear_mocks()
    mock_inputs(
        direct_vm,
        proposal,
        documents,
        model([changed_row("target_match", "MISMATCH")], "validator hold"),
    )
    assert direct_vm.run_validator() is False
    direct_vm.revert(snapshot)
    assert contract.read_assessment() == before
    assert contract.can_execute() is False
