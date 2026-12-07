"""Direct-mode tests for EscrowWitness and the EscrowedJobs example consumer."""

import hashlib
import json
import re
import sys

import pytest

from tests.direct.conftest import (CODE, COURT, DEAL, ESCROW, JOBS_PATH, KNOWN, NOW, REAL_DEAL, REFUND_AFTER, RELAYER,
                                   SPONSOR, TERMS, WITNESS_PATH, answer, at, deal_result, serve)

LATER = "2026-12-07T20:06:00Z"  # past the five-minute gap
LATER2 = "2026-12-07T20:12:00Z"
OTHER = "0x" + "11" * 20


@pytest.fixture(scope="module")
def pure():
    """The contract's plain functions, run without GenVM."""
    source = open(WITNESS_PATH).read()
    ns = dict(re=re, json=json, hashlib=hashlib, u256=int, _Err=ValueError)
    exec(source[source.index("RPCS = "):source.index("def read_escrow")], ns)
    exec(source[source.index("def binding("):source.index("@allow_storage")], ns)
    return ns


@pytest.fixture
def w(direct_vm, direct_deploy, direct_alice):
    at(direct_vm, NOW)
    direct_vm.sender = direct_alice
    return direct_deploy(WITNESS_PATH, KNOWN, "finalized")


def witness(vm, c, a=None, b=None, deal=DEAL, escrow=ESCROW, **kw):
    serve(vm, a, b, **kw)
    return json.loads(c.witness(escrow, deal))


# --- plain functions ---------------------------------------------------------------------------------------------


def test_the_real_record_decodes_field_by_field(pure):
    r = pure["decode_deal"](REAL_DEAL)
    assert r == {"sponsor": SPONSOR, "relayer": RELAYER, "court": COURT, "terms": TERMS, "price": 500000, "slots": 2,
                 "orders": 1, "refund_after": REFUND_AFTER, "balance": 500000}


@pytest.mark.parametrize("bad", ["0x", "0x" + "00" * 31, REAL_DEAL + "00" * 32, REAL_DEAL[:-2], "nope", None,
                                 deal_result(sponsor="0x" + "ff" * 32)])
def test_anything_but_nine_clean_words_is_refused(pure, bad):
    with pytest.raises(Exception):
        pure["decode_deal"](bad)


def test_code_hashes_cover_empty_and_malformed_code(pure):
    assert pure["code_hash"](CODE) == KNOWN
    assert pure["code_hash"]("0x") == ""
    with pytest.raises(Exception):
        pure["code_hash"]("0xabc")


def test_the_batch_asks_three_things_at_the_finalized_head(pure):
    b = json.loads(pure["batch"](ESCROW, DEAL))
    assert [x["method"] for x in b] == ["eth_chainId", "eth_getCode", "eth_call"]
    assert b[1]["params"] == [ESCROW, "finalized"]
    assert b[2]["params"] == [{"to": ESCROW, "data": "0x81cd872a" + DEAL[2:]}, "finalized"]


def test_the_selector_is_deals_bytes32():
    # keccak256("deals(bytes32)")[:4]; computed with eth_utils when it is installed
    eth_utils = pytest.importorskip("eth_utils")
    assert "0x" + eth_utils.keccak(text="deals(bytes32)")[:4].hex() == "0x81cd872a"


def test_answers_may_come_in_any_order(pure):
    parts = json.loads(answer())
    shuffled = json.dumps(list(reversed(parts)))
    assert pure["parse_answer"](shuffled) == ("0x14a34", CODE.lower(), REAL_DEAL.lower())


@pytest.mark.parametrize("answers, outcome, why", [
    ([None, None], "unreadable", "did not answer"),
    ([("0x14a34", CODE, REAL_DEAL), None], "unreadable", "did not answer"),
    ([("0x1", CODE, REAL_DEAL)] * 2, "unreadable", "another chain"),
    ([("0x14a34", CODE, REAL_DEAL), ("0x14a34", CODE, deal_result(balance=0))], "unreadable", "disagree"),
    ([("0x14a34", "0x", "0x")] * 2, "unknown_code", "no code"),
    ([("0x14a34", "0x6080", REAL_DEAL)] * 2, "unknown_code", "other code"),
    ([("0x14a34", CODE, deal_result(sponsor="0x" + "0" * 40))] * 2, "no_deal", "no deal"),
    ([("0x14a34", CODE, REAL_DEAL)] * 2, "found", "finalized"),
])
def test_code_decides_every_outcome(pure, answers, outcome, why):
    r = pure["judge"](answers, [KNOWN])
    assert r["outcome"] == outcome and why in r["why"]


BIND = dict(court=COURT, terms=TERMS, min_balance=0, refund_not_before=0, max_age_minutes=0)


@pytest.mark.parametrize("change, ok, why", [
    ({}, True, "bound"),
    ({"court": "0x" + "22" * 20}, False, "another court"),
    ({"terms": "0x" + "33" * 32}, False, "other terms"),
    ({"terms": ""}, True, "bound"),
    ({"min_balance": 500001}, False, "less than"),
    ({"min_balance": 500000}, True, "bound"),
    ({"refund_not_before": REFUND_AFTER + 1}, False, "too early"),
    ({"max_age_minutes": 5}, False, "older"),
    ({"max_age_minutes": 60}, True, "bound"),
])
def test_binding_checks_each_condition(pure, change, ok, why):
    rec = {"outcome": "found", "record": pure["decode_deal"](REAL_DEAL)}
    args = dict(BIND, **change)
    got = pure["binding"](rec, 1_000_000, 1_000_000 + 30 * 60, args["court"], args["terms"], args["min_balance"],
                          args["refund_not_before"], args["max_age_minutes"])
    assert got[0] is ok and why in got[1]


def test_binding_without_a_found_record_is_never_ok(pure):
    assert pure["binding"](None, 0, 0, COURT, "", 0, 0, 0) == (False, "no reading of this deal")
    assert pure["binding"]({"outcome": "unknown_code"}, 0, 0, COURT, "", 0, 0, 0)[0] is False


# --- the contract ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("bad", ["", "abc", "0x" + KNOWN, ",".join([KNOWN] * 9)])
def test_deploy_needs_valid_code_hashes(direct_vm, direct_deploy, direct_alice, bad):
    at(direct_vm, NOW)
    direct_vm.sender = direct_alice
    with direct_vm.expect_revert("sha256 code hashes"):
        direct_deploy(WITNESS_PATH, bad, "finalized")


def test_deploy_takes_several_hashes(direct_vm, direct_deploy, direct_alice):
    at(direct_vm, NOW)
    direct_vm.sender = direct_alice
    c = direct_deploy(WITNESS_PATH, f" {KNOWN.upper()} , {'ab' * 32}", "safe")
    s = json.loads(c.stats())
    assert s["known_code"] == [KNOWN, "ab" * 32] and s["head"] == "safe"


@pytest.mark.parametrize("head", ["latest", "pending", "", "Finalized"])
def test_deploy_takes_only_finalized_or_safe(direct_vm, direct_deploy, direct_alice, head):
    at(direct_vm, NOW)
    direct_vm.sender = direct_alice
    with direct_vm.expect_revert("head must be finalized or safe"):
        direct_deploy(WITNESS_PATH, KNOWN, head)


def test_a_safe_witness_reads_the_safe_head(pure):
    b = json.loads(pure["batch"](ESCROW, DEAL, "safe"))
    assert b[1]["params"][1] == "safe" and b[2]["params"][1] == "safe"
    r = pure["judge"]([("0x14a34", CODE, REAL_DEAL)] * 2, [KNOWN], "safe")
    assert r["why"] == "read from the safe head of Base Sepolia"


def test_a_real_deal_is_witnessed_and_bound(w, direct_vm, direct_alice):
    r = witness(direct_vm, w)
    assert r["outcome"] == "found" and r["record"]["court"] == COURT and r["n"] == 0
    assert r["by"] == "0x" + bytes(direct_alice).hex()
    b = json.loads(w.check_binding(ESCROW, DEAL, COURT.upper().replace("0X", "0x"), TERMS, 500000, REFUND_AFTER, 60))
    assert b["ok"] and b["why"] == "bound" and b["record"]["balance"] == 500000 and b["read_at"] == NOW[:19]
    assert w.is_bound(ESCROW, DEAL, COURT, "", 0, 0, 0) is True
    assert w.is_bound(ESCROW, DEAL, OTHER, "", 0, 0, 0) is False


def test_consumers_see_the_age_of_the_reading(w, direct_vm):
    witness(direct_vm, w)
    at(direct_vm, "2026-12-07T21:30:00Z")
    assert w.is_bound(ESCROW, DEAL, COURT, TERMS, 0, 0, 60) is False
    assert w.is_bound(ESCROW, DEAL, COURT, TERMS, 0, 0, 120) is True
    assert w.is_bound(ESCROW, DEAL, COURT, TERMS, 0, 0, 0) is True


def test_readings_are_spaced_five_minutes(w, direct_vm):
    witness(direct_vm, w)
    at(direct_vm, "2026-12-07T20:04:59Z")
    with direct_vm.expect_revert("five minutes later"):
        witness(direct_vm, w)
    at(direct_vm, LATER)
    assert witness(direct_vm, w)["n"] == 1


def test_a_contract_without_deals_is_judged_by_its_code(w, direct_vm):
    usdc_proxy = "0x" + "6080604052" * 8
    serve(direct_vm, answer(code=usdc_proxy, errors=(3,)))  # boom is not a revert: the operator failed
    assert json.loads(w.witness(ESCROW, DEAL))["outcome"] == "unreadable"
    at(direct_vm, LATER)
    reverted = json.loads(answer(code=usdc_proxy))
    reverted[2] = {"jsonrpc": "2.0", "id": 3, "error": {"code": 3, "message": "execution reverted"}}
    r = witness(direct_vm, w, json.dumps(reverted).encode())
    assert r["outcome"] == "unknown_code" and "other code" in r["why"]


def test_known_code_whose_call_reverts_decides_nothing(pure):
    r = pure["judge"]([("0x14a34", CODE, "revert")] * 2, [KNOWN])
    assert r["outcome"] == "unreadable" and "reverted" in r["why"]


def test_a_fake_escrow_with_the_same_answers_is_refused(w, direct_vm):
    fake_code = "0x" + "60806040" * 10
    r = witness(direct_vm, w, answer(code=fake_code))
    assert r["outcome"] == "unknown_code" and r["code_sha256"] == hashlib.sha256(bytes.fromhex(fake_code[2:])).hexdigest()
    b = json.loads(w.check_binding(ESCROW, DEAL, COURT, TERMS, 0, 0, 0))
    assert not b["ok"] and b["why"] == "last reading: unknown_code" and b["record"] is None


def test_an_unknown_deal_id_is_no_deal(w, direct_vm):
    r = witness(direct_vm, w, answer(result=deal_result(sponsor="0x" + "0" * 40, relayer="0x" + "0" * 40,
                                                         court="0x" + "0" * 40, terms="0x" + "0" * 64, price=0,
                                                         slots=0, orders=0, refund_after=0, balance=0)))
    assert r["outcome"] == "no_deal"
    assert w.is_bound(ESCROW, DEAL, COURT, "", 0, 0, 0) is False


def test_operators_that_disagree_decide_nothing(w, direct_vm):
    r = witness(direct_vm, w, answer(), answer(result=deal_result(balance=0)))
    assert r["outcome"] == "unreadable" and "disagree" in r["why"]
    assert json.loads(w.check_binding(ESCROW, DEAL, COURT, "", 0, 0, 0))["why"] == "last reading: unreadable"


def test_one_operator_down_decides_nothing(w, direct_vm):
    r = witness(direct_vm, w, answer(), b"<html>502</html>", status_b=502)
    assert r["outcome"] == "unreadable"
    at(direct_vm, LATER)
    r = witness(direct_vm, w, answer(errors=(3,)))
    assert r["outcome"] == "unreadable"


def test_another_chain_is_refused(w, direct_vm):
    assert witness(direct_vm, w, answer(chain="0x2105"))["outcome"] == "unreadable"  # Base mainnet


def test_an_unreadable_reading_keeps_the_last_found_record(w, direct_vm):
    witness(direct_vm, w)
    at(direct_vm, LATER)
    witness(direct_vm, w, answer(), b"oops", status_b=503)
    d = json.loads(w.get_deal(ESCROW, DEAL))
    assert d["last"]["outcome"] == "unreadable" and d["found"]["outcome"] == "found" and d["found_at"] == NOW[:19]
    b = json.loads(w.check_binding(ESCROW, DEAL, COURT, TERMS, 0, 0, 0))
    assert b["ok"] and b["read_at"] == NOW[:19]


def test_a_definite_answer_replaces_the_record(w, direct_vm):
    witness(direct_vm, w)
    at(direct_vm, LATER)
    witness(direct_vm, w, answer(code="0x"))  # the escrow self-destructed or the address was wrong
    assert w.is_bound(ESCROW, DEAL, COURT, "", 0, 0, 0) is False
    assert json.loads(w.get_deal(ESCROW, DEAL))["found"] is None


def test_a_refunded_deal_shows_its_empty_balance(w, direct_vm):
    witness(direct_vm, w, answer(result=deal_result(balance=0)))
    assert w.is_bound(ESCROW, DEAL, COURT, TERMS, 0, 0, 0) is True  # still bound...
    assert w.is_bound(ESCROW, DEAL, COURT, TERMS, 1, 0, 0) is False  # ...but holds nothing


def test_history_keeps_the_latest_sixteen_newest_first(w, direct_vm):
    t = 0
    for i in range(18):
        at(direct_vm, f"2026-12-07T{20 + (t // 60):02d}:{t % 60:02d}:00Z")
        witness(direct_vm, w, answer(result=deal_result(balance=500000 - i)))
        t += 6
    h = json.loads(w.list_readings(ESCROW, DEAL))
    assert len(h) == 16 and [x["n"] for x in h[:3]] == [17, 16, 15] and h[-1]["n"] == 2
    assert h[0]["record"]["balance"] == 500000 - 17


def test_lists_and_stats(w, direct_vm):
    witness(direct_vm, w)
    other = "0x" + "ab" * 32
    witness(direct_vm, w, answer(code="0x"), deal=other)
    at(direct_vm, LATER)
    witness(direct_vm, w, answer(), b"x", status_b=500)
    s = json.loads(w.stats())
    assert s["deals"] == 2 and s["readings"] == 3
    assert s["outcomes"] == {"found": 1, "no_deal": 0, "unknown_code": 1, "unreadable": 1}
    assert json.loads(w.list_deals(0, 25)) == {"total": 2, "next": 2, "deals": [f"{ESCROW}|{DEAL}", f"{ESCROW}|{other}"]}
    assert json.loads(w.list_deals(1, 500))["deals"] == [f"{ESCROW}|{other}"]
    assert w.get_deal(ESCROW, "0x" + "cd" * 32) == "null" and w.list_readings(ESCROW, "0x12") == "[]"


@pytest.mark.parametrize("escrow, deal, why", [
    ("0x12", DEAL, "addresses must be"),
    (ESCROW, "0x12", "deal_id must be"),
    (ESCROW, DEAL[:-1] + "g", "deal_id must be"),
])
def test_witness_validates_inputs(w, direct_vm, escrow, deal, why):
    serve(direct_vm)
    with direct_vm.expect_revert(why):
        w.witness(escrow, deal)


def test_check_binding_explains_bad_inputs(w):
    assert json.loads(w.check_binding(ESCROW, DEAL, "court", "", 0, 0, 0))["why"].startswith("court must be")
    assert json.loads(w.check_binding(ESCROW, DEAL, COURT, "0x12", 0, 0, 0))["why"].startswith("terms must be")
    assert json.loads(w.check_binding("x", DEAL, COURT, "", 0, 0, 0))["why"] == "no reading of this deal"


def test_validators_reject_a_leader_that_differs(w, direct_vm):
    serve(direct_vm)
    w.witness(ESCROW, DEAL)
    stored = direct_vm._captured_validators[-1][0]
    assert direct_vm.run_validator() is True
    leader = json.loads(stored)
    leader["record"]["balance"] = 1
    assert direct_vm.run_validator(leader_result=json.dumps(leader, sort_keys=True)) is False
    assert direct_vm.run_validator(leader_error=Exception("leader failed")) is False
    serve(direct_vm, answer(result=deal_result(balance=0)))  # the chain moved before this validator read it
    assert direct_vm.run_validator() is False


# --- the example consumer ----------------------------------------------------------------------------------------

BOARD = "0x" + "be" * 20
BRIEF = "Translate the ReadProof README into Turkish, keeping every link."
BRIEF_TERMS = "0x" + hashlib.sha256(BRIEF.encode()).hexdigest()


class FakeWitness:
    """Stands in for EscrowWitness behind gl.get_contract_at: direct mode cannot call another contract."""

    def __init__(self):
        self.answer = {"ok": False, "why": "no reading of this deal", "record": None, "read_at": ""}
        self.calls = []

    def view(self):
        return self

    def check_binding(self, *args):
        self.calls.append(args)
        return json.dumps(self.answer)


def funded(sponsor, **change):
    rec = {"sponsor": sponsor, "relayer": RELAYER, "court": BOARD, "terms": BRIEF_TERMS, "price": 250000, "slots": 2,
           "orders": 0, "refund_after": 1_800_000_000, "balance": 500000}
    rec.update(change)
    return {"ok": True, "why": "bound", "record": rec, "read_at": "2026-12-07T19:58:00"}


@pytest.fixture
def board(direct_vm, direct_deploy, direct_alice, monkeypatch):
    fake = FakeWitness()
    at(direct_vm, NOW)
    direct_vm.sender = direct_alice
    c = direct_deploy(JOBS_PATH, "0x" + "ab" * 20, ESCROW.upper().replace("0X", "0x"))
    gl = sys.modules["genlayer.gl"] if "genlayer.gl" in sys.modules else sys.modules["genlayer"].gl
    monkeypatch.setattr(gl, "get_contract_at", lambda addr: fake, raising=False)
    return c, fake


def me(direct_alice):
    return "0x" + bytes(direct_alice).hex()


def test_a_job_is_posted_only_on_a_bound_escrow(board, direct_vm, direct_alice):
    c, fake = board
    with direct_vm.expect_revert("EscrowWitness: no reading"):
        c.post_job(DEAL, BRIEF)
    fake.answer = funded(me(direct_alice))
    assert c.post_job(DEAL, BRIEF) == "job_0"
    escrow, deal, court, terms, min_bal, not_before, age = fake.calls[-1]
    assert (escrow, deal, terms, min_bal, age) == (ESCROW, DEAL, BRIEF_TERMS, 0, 60)
    assert not_before == 1796601600 + 20 * 3600 + 14 * 86400  # now + 14 days
    j = json.loads(c.get_job("job_0"))
    assert j["price"] == 250000 and j["slots"] == 2 and j["awarded"] == 0 and j["terms"] == BRIEF_TERMS
    with direct_vm.expect_revert("already funds job_0"):
        c.post_job(DEAL, BRIEF)


def test_only_the_sponsor_posts_a_fully_funded_job(board, direct_vm, direct_alice):
    c, fake = board
    fake.answer = funded("0x" + "99" * 20)
    with direct_vm.expect_revert("only the escrow's sponsor"):
        c.post_job(DEAL, BRIEF)
    fake.answer = funded(me(direct_alice), orders=1, balance=250000)
    with direct_vm.expect_revert("not fully funded"):
        c.post_job(DEAL, BRIEF)


def test_awards_become_payment_orders(board, direct_vm, direct_alice):
    c, fake = board
    fake.answer = funded(me(direct_alice))
    c.post_job(DEAL, BRIEF)
    assert c.award("job_0", OTHER) == "order_0"
    assert c.award("job_0", OTHER) == "order_1"
    with direct_vm.expect_revert("every slot"):
        c.award("job_0", OTHER)
    o = json.loads(c.get_orders(0, 25))
    assert o["total"] == 2 and o["orders"][0] == {"id": "order_0", "job": "job_0", "escrow": ESCROW, "deal_id": DEAL,
                                                  "to": OTHER, "amount": 250000}


def test_awards_validate(board, direct_vm, direct_alice, direct_bob):
    c, fake = board
    fake.answer = funded(me(direct_alice))
    c.post_job(DEAL, BRIEF)
    with direct_vm.expect_revert("no such job"):
        c.award("job_9", OTHER)
    with direct_vm.expect_revert("to must be"):
        c.award("job_0", "0x" + "0" * 40)
    direct_vm.sender = direct_bob
    with direct_vm.expect_revert("only the poster"):
        c.award("job_0", OTHER)


@pytest.mark.parametrize("deal, brief, why", [
    ("0x12", BRIEF, "deal_id must be"),
    (DEAL, "short", "10 to 2000"),
    (DEAL, "x" * 2001, "10 to 2000"),
])
def test_post_validates(board, direct_vm, deal, brief, why):
    c, _ = board
    with direct_vm.expect_revert(why):
        c.post_job(deal, brief)


def test_board_config(board):
    c, _ = board
    cfg = json.loads(c.config())
    assert cfg["escrow"] == ESCROW and cfg["max_age_minutes"] == 60 and cfg["min_open_days"] == 14
