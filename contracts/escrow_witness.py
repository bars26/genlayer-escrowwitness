# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
"""EscrowWitness: is this USDC escrow on Base funded for this GenLayer contract, on these terms?

A GenLayer contract that judges something (a delivery, a read, a bug fix) can leave the money on Base: the payer funds
an escrow there that names the GenLayer contract as its court, and the escrow pays only what the court orders. Before
the court accepts such a deal it has to know the escrow is real, funded, bound to it and to the exact terms, and that it
will not return to the payer too early. A normal contract cannot read another chain, and an oracle that reads it for you
is one more party to trust.

Here every validator reads the escrow record itself, from two independent Base Sepolia RPC operators at one block tag
fixed at deployment ("finalized", which no reorg can undo, or "safe", already posted to L1), together with the escrow's
runtime code. The two operators must return the same bytes, and every validator must arrive at the same record, field
for field. The record is stored with the time it was read, and any
GenLayer contract can then ask, in a deterministic view with no nondet step of its own:

    check_binding(escrow, deal_id, court, terms, min_balance, refund_not_before, max_age_minutes)

Code-identity matters as much as the record: anyone can deploy a contract whose deals() returns whatever it likes, or a
copy of the escrow over a fake token. The escrow's runtime code (which embeds the token address) must hash to one of
the code hashes fixed at deployment, so only the audited escrow over Circle's USDC counts.

The reference escrow is ReadEscrow (evm/ReadEscrow.sol in the ReadProof repository), deployed on Base Sepolia at
0xd9ee1e081740c824f52552ce9c14e1be828d8f29 over Circle's test USDC. Its deals(bytes32) returns nine words: sponsor,
relayer, court, terms, price, slots, orders, refund_after, balance.
"""

import hashlib
import json
import re
from dataclasses import dataclass

from genlayer import *

_Err = gl.vm.UserError

RPCS = ("https://sepolia.base.org", "https://base-sepolia-rpc.publicnode.com")  # two operators: Base and Allnodes
CHAIN_ID = "0x14a34"  # 84532, Base Sepolia
DEALS_SELECTOR = "0x81cd872a"  # deals(bytes32)
FIELDS = ("sponsor", "relayer", "court", "terms", "price", "slots", "orders", "refund_after", "balance")
ZERO = "0x" + "0" * 40
HEADS = ("finalized", "safe")
MIN_GAP_SECONDS = 300  # one reading per escrow deal every five minutes
_HISTORY = 16  # readings kept per deal (older ones are overwritten in a ring)
_LIST_MAX = 25
_HEADERS = {"content-type": "application/json",
            "user-agent": "EscrowWitness/1.0 (GenLayer; github.com/bars26/genlayer-escrowwitness)"}

# how a reading came out
FOUND = "found"  # the escrow is known code and has a deal with this id
NO_DEAL = "no_deal"  # known code, but no deal with this id
UNKNOWN_CODE = "unknown_code"  # the address holds other code (or none)
UNREADABLE = "unreadable"  # an RPC failed, answered for another chain, or the two operators disagreed


def _plus(v, n: int) -> u256:
    return u256(int(v) + n)


def _days(day: str) -> int:
    y, m, d = int(day[0:4]), int(day[5:7]), int(day[8:10])
    a = (14 - m) // 12
    yy, mm = y + 4800 - a, m + 12 * a - 3
    return d + (153 * mm + 2) // 5 + 365 * yy + yy // 4 - yy // 100 + yy // 400 - 32045 - 2440588


def seconds(iso: str) -> int:
    """'2026-12-07T18:00:00' -> Unix seconds (UTC)."""
    return _days(iso[:10]) * 86400 + int(iso[11:13]) * 3600 + int(iso[14:16]) * 60 + int(iso[17:19])


def norm_address(raw) -> str:
    a = str(raw or "").strip().lower()
    if not re.match(r"^0x[0-9a-f]{40}$", a):
        raise _Err("addresses must be 0x and 40 hex digits")
    return a


def norm_word(raw, what: str) -> str:
    w = str(raw or "").strip().lower()
    if not re.match(r"^0x[0-9a-f]{64}$", w):
        raise _Err(f"{what} must be 0x and 64 hex digits")
    return w


def decode_deal(result: str) -> dict:
    """The nine words deals(bytes32) returns, as a record. Raises on anything that is not exactly nine words."""
    if not isinstance(result, str) or not re.match(r"^0x[0-9a-fA-F]{576}$", result):
        raise ValueError("not nine words")
    h = result[2:].lower()
    w = [h[64 * i:64 * (i + 1)] for i in range(9)]
    out = {}
    for i, k in enumerate(FIELDS):
        if i < 3:
            if w[i][:24] != "0" * 24:
                raise ValueError("not an address")
            out[k] = "0x" + w[i][24:]
        elif i == 3:
            out[k] = "0x" + w[i]
        else:
            out[k] = int(w[i], 16)
    return out


def code_hash(code: str) -> str:
    """sha256 of the runtime code ('' for an address without code)."""
    if not isinstance(code, str) or not re.match(r"^0x([0-9a-fA-F]{2})*$", code):
        raise ValueError("bad code")
    return hashlib.sha256(bytes.fromhex(code[2:])).hexdigest() if len(code) > 2 else ""


def batch(escrow: str, deal_id: str, head: str = "finalized") -> str:
    return json.dumps([
        {"jsonrpc": "2.0", "id": 1, "method": "eth_chainId", "params": []},
        {"jsonrpc": "2.0", "id": 2, "method": "eth_getCode", "params": [escrow, head]},
        {"jsonrpc": "2.0", "id": 3, "method": "eth_call",
         "params": [{"to": escrow, "data": DEALS_SELECTOR + deal_id[2:]}, head]},
    ])


def parse_answer(body: str) -> tuple:
    """One operator's answer to batch(): (chain id, code, deals() result or "revert"). Raises on RPC errors or missing
    parts; a reverted call is an answer, not an error."""
    got = {r.get("id"): r for r in json.loads(body)}
    out = []
    for i in (1, 2, 3):
        r = got.get(i) or {}
        if i == 3 and "revert" in str((r.get("error") or {}).get("message", "")).lower():
            out.append("revert")  # the address answered, but has no deals(bytes32): judged by its code
            continue
        if "error" in r or not isinstance(r.get("result"), str):
            raise ValueError(f"part {i} failed")
        out.append(r["result"].lower())
    return tuple(out)


def judge(answers: list, known: list, head: str = "finalized") -> dict:
    """What the escrow says, from every operator's answer. Code decides it all; validators must match it exactly."""
    if not answers or any(a is None for a in answers):
        return {"outcome": UNREADABLE, "why": "an RPC operator did not answer"}
    if any(a[0] != CHAIN_ID for a in answers):
        return {"outcome": UNREADABLE, "why": "an RPC operator answered for another chain"}
    if len(set(answers)) != 1:
        return {"outcome": UNREADABLE, "why": "the RPC operators disagree"}
    _, code, result = answers[0]
    h = code_hash(code)
    if h not in known:
        return {"outcome": UNKNOWN_CODE, "code_sha256": h,
                "why": "no code at this address" if not h else "the address holds other code than the escrow"}
    if result == "revert":
        return {"outcome": UNREADABLE, "why": "the escrow's code is known, but its deals() call reverted"}
    rec = decode_deal(result)
    if rec["sponsor"] == ZERO:
        return {"outcome": NO_DEAL, "code_sha256": h, "why": "the escrow has no deal with this id"}
    return {"outcome": FOUND, "code_sha256": h, "record": rec, "why": f"read from the {head} head of Base Sepolia"}


def read_escrow(escrow: str, deal_id: str, known: list, head: str) -> dict:
    """Run by every validator: both operators, the same batch, then judge()."""
    answers = []
    for url in RPCS:
        try:
            res = gl.nondet.web.post(url, body=batch(escrow, deal_id, head), headers=_HEADERS)
            answers.append(parse_answer(res.body.decode("utf-8") if isinstance(res.body, (bytes, bytearray)) else res.body))
        except Exception:
            answers.append(None)
    return judge(answers, known, head)


def binding(rec: dict, read_at: int, now: int, court: str, terms: str, min_balance: int, refund_not_before: int,
            max_age_minutes: int) -> tuple:
    """(ok, why) for a stored record against what a consumer needs. Plain code, run in a view."""
    if rec is None:
        return False, "no reading of this deal"
    if rec.get("outcome") != FOUND:
        return False, f"last reading: {rec.get('outcome')}"
    r = rec["record"]
    if max_age_minutes > 0 and now - read_at > max_age_minutes * 60:
        return False, "the last reading is older than max_age_minutes"
    if r["court"] != court:
        return False, "the escrow names another court"
    if terms and r["terms"] != terms:
        return False, "the escrow was funded for other terms"
    if r["balance"] < min_balance:
        return False, "the escrow holds less than min_balance"
    if r["refund_after"] < refund_not_before:
        return False, "the escrow returns to the sponsor too early"
    return True, "bound"


@allow_storage
@dataclass
class Deal:
    key: str  # "escrow|deal_id"
    n: u256  # order of first reading
    readings: u256
    last_json: str  # the latest reading (judge() result)
    last_at: str  # ISO time of the latest reading
    found_json: str  # the latest FOUND reading, kept when a later reading is unreadable
    found_at: str


class EscrowWitness(gl.Contract):
    known: DynArray[str]  # accepted sha256 hashes of the escrow's runtime code
    head: str  # the block tag read: "finalized" or "safe"
    deals: TreeMap[str, Deal]
    order: TreeMap[str, str]  # "n" -> key
    history: TreeMap[str, str]  # "key/i" -> JSON of reading i (ring of _HISTORY)
    count: u256
    n_readings: u256
    outcomes: TreeMap[str, u256]

    def __init__(self, known_code_sha256: str, head: str):
        """known_code_sha256: comma-separated sha256 hashes (hex, no 0x) of escrow runtime code to accept.
        head: "finalized" (no reorg can undo it; on Base Sepolia it can lag hours) or "safe" (posted to L1; minutes)."""
        if head not in HEADS:
            raise _Err("head must be finalized or safe")
        self.head = head
        hashes = [h.strip().lower() for h in str(known_code_sha256 or "").split(",") if h.strip()]
        if not hashes or not all(re.match(r"^[0-9a-f]{64}$", h) for h in hashes) or len(hashes) > 8:
            raise _Err("give 1 to 8 sha256 code hashes, comma-separated")
        for h in hashes:
            self.known.append(h)
        self.count, self.n_readings = u256(0), u256(0)

    def _now(self) -> str:
        return gl.message_raw["datetime"][:19]

    def _reading(self, escrow: str, deal_id: str) -> dict:
        known, head = list(self.known), self.head

        def run() -> str:
            return json.dumps(read_escrow(escrow, deal_id, known, head), sort_keys=True)

        def validator_fn(leader) -> bool:
            if not isinstance(leader, gl.vm.Return):
                return False
            try:
                return leader.calldata == run()
            except Exception:
                return False

        return json.loads(gl.vm.run_nondet(run, validator_fn))

    @gl.public.write
    def witness(self, escrow: str, deal_id: str) -> str:
        """Anyone: validators read deal `deal_id` of `escrow` on Base Sepolia and store what it holds now. Returns the
        reading. An unreadable reading is stored too, but the last FOUND record stays available to consumers."""
        escrow, deal_id = norm_address(escrow), norm_word(deal_id, "deal_id")
        key = f"{escrow}|{deal_id}"
        now = self._now()
        d = self.deals.get(key)
        if d is not None and seconds(now) - seconds(d.last_at) < MIN_GAP_SECONDS:
            raise _Err(f"this deal was read at {d.last_at.replace('T', ' ')} UTC; read it again five minutes later")
        r = self._reading(escrow, deal_id)
        if d is None:
            d = Deal(key=key, n=self.count, readings=u256(0), last_json="", last_at="", found_json="", found_at="")
            self.order[str(int(self.count))] = key
            self.count = _plus(self.count, 1)
        i = int(d.readings) % _HISTORY
        entry = dict(r, at=now, by=gl.message.sender_address.as_hex.lower(), n=int(d.readings))
        self.history[f"{key}/{i}"] = json.dumps(entry, sort_keys=True)
        d.readings = _plus(d.readings, 1)
        d.last_json, d.last_at = json.dumps(r, sort_keys=True), now
        if r["outcome"] == FOUND:
            d.found_json, d.found_at = d.last_json, now
        elif r["outcome"] in (NO_DEAL, UNKNOWN_CODE):
            d.found_json, d.found_at = "", ""  # a definite answer replaces an older record
        self.deals[key] = d
        self.n_readings = _plus(self.n_readings, 1)
        self.outcomes[r["outcome"]] = _plus(self.outcomes.get(r["outcome"], u256(0)), 1)
        return json.dumps(entry, sort_keys=True)

    def _deal(self, escrow, deal_id):
        try:
            return self.deals.get(f"{norm_address(escrow)}|{norm_word(deal_id, 'deal_id')}")
        except Exception:
            return None

    @gl.public.view
    def check_binding(self, escrow: str, deal_id: str, court: str, terms: str, min_balance: int,
                      refund_not_before: int, max_age_minutes: int) -> str:
        """For consumer contracts. {"ok", "why", "record", "read_at"}: ok when the latest record of this deal (read
        within max_age_minutes; 0 = any age) names `court`, commits to `terms` (empty = any), holds at least
        `min_balance` (USDC units, 6 decimals) and returns to the sponsor no earlier than `refund_not_before` (Unix
        seconds)."""
        d = self._deal(escrow, deal_id)
        rec = json.loads(d.found_json) if d is not None and d.found_json else (
            json.loads(d.last_json) if d is not None else None)
        at = seconds(d.found_at) if d is not None and d.found_json else 0
        c, t = str(court or "").strip().lower(), str(terms or "").strip().lower()
        if not re.match(r"^0x[0-9a-f]{40}$", c):
            return json.dumps({"ok": False, "why": "court must be 0x and 40 hex digits", "record": None, "read_at": ""})
        if t and not re.match(r"^0x[0-9a-f]{64}$", t):
            return json.dumps({"ok": False, "why": "terms must be 0x and 64 hex digits", "record": None, "read_at": ""})
        ok, why = binding(rec, at, seconds(self._now()), c, t, int(min_balance), int(refund_not_before),
                          int(max_age_minutes))
        return json.dumps({"ok": ok, "why": why, "record": (rec or {}).get("record"),
                           "read_at": d.found_at if d is not None else ""}, sort_keys=True)

    @gl.public.view
    def is_bound(self, escrow: str, deal_id: str, court: str, terms: str, min_balance: int, refund_not_before: int,
                 max_age_minutes: int) -> bool:
        return bool(json.loads(self.check_binding(escrow, deal_id, court, terms, min_balance, refund_not_before,
                                                  max_age_minutes))["ok"])

    @gl.public.view
    def get_deal(self, escrow: str, deal_id: str) -> str:
        d = self._deal(escrow, deal_id)
        if d is None:
            return "null"
        return json.dumps({"key": d.key, "readings": int(d.readings), "last": json.loads(d.last_json),
                           "last_at": d.last_at, "found": json.loads(d.found_json) if d.found_json else None,
                           "found_at": d.found_at}, sort_keys=True)

    @gl.public.view
    def list_readings(self, escrow: str, deal_id: str) -> str:
        """The latest readings of one deal (at most 16), newest first."""
        d = self._deal(escrow, deal_id)
        if d is None:
            return "[]"
        n = int(d.readings)
        return json.dumps([json.loads(self.history[f"{d.key}/{i % _HISTORY}"])
                           for i in range(n - 1, max(-1, n - 1 - _HISTORY), -1)])

    @gl.public.view
    def list_deals(self, start: int, limit: int) -> str:
        total = int(self.count)
        a = max(0, int(start))
        b = min(total, a + max(0, min(int(limit), _LIST_MAX)))
        return json.dumps({"total": total, "next": b, "deals": [self.order[str(i)] for i in range(a, b)]})

    @gl.public.view
    def stats(self) -> str:
        return json.dumps({"deals": int(self.count), "readings": int(self.n_readings), "known_code": list(self.known), "head": self.head,
                           "outcomes": {k: int(self.outcomes.get(k, u256(0))) for k in
                                        (FOUND, NO_DEAL, UNKNOWN_CODE, UNREADABLE)}}, sort_keys=True)
