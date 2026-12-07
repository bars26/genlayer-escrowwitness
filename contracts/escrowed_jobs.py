# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
"""EscrowedJobs: an example consumer of EscrowWitness.

A small job board whose money stays on Base. A poster funds a ReadEscrow deal on Base Sepolia that names this contract
as its court and commits to sha256 of the job's brief, then posts the job here. The board accepts it only if
EscrowWitness, read within the last hour, says the escrow is bound to this contract and these terms, fully funded,
untouched and open for at least 14 more days. The board never reads Base itself: it trusts one deterministic view of the
witness, so posting is an ordinary transaction with no nondet step.

When the poster awards a slot of the job, the board records a payment order (deal, order id, recipient, amount) that
the escrow's relayer carries to ReadEscrow.settle(), where it can be paid once and never above the price.
"""

import hashlib
import json
import re

from genlayer import *

_Err = gl.vm.UserError
MAX_AGE_MINUTES = 60
MIN_OPEN_DAYS = 14
_LIST_MAX = 25


def brief_terms(brief: str) -> str:
    """What the poster commits to in the escrow: sha256 of the brief's UTF-8 bytes, as 0x and 64 hex digits."""
    return "0x" + hashlib.sha256(brief.encode("utf-8")).hexdigest()


def _iso_seconds(iso: str) -> int:
    y, m, d = int(iso[0:4]), int(iso[5:7]), int(iso[8:10])
    a = (14 - m) // 12
    yy, mm = y + 4800 - a, m + 12 * a - 3
    days = d + (153 * mm + 2) // 5 + 365 * yy + yy // 4 - yy // 100 + yy // 400 - 32045 - 2440588
    return days * 86400 + int(iso[11:13]) * 3600 + int(iso[14:16]) * 60 + int(iso[17:19])


class EscrowedJobs(gl.Contract):
    witness: Address  # the EscrowWitness contract
    escrow: str  # the one ReadEscrow this board accepts (lower-case 0x address)
    jobs: TreeMap[str, str]  # "job_n" -> JSON
    used: TreeMap[str, str]  # deal id -> job id (one job per escrow deal)
    orders: TreeMap[str, str]  # "order_n" -> JSON payment order
    job_count: u256
    order_count: u256

    def __init__(self, witness: str, escrow: str):
        self.witness = Address(witness)
        self.escrow = str(escrow).strip().lower()
        if not re.match(r"^0x[0-9a-f]{40}$", self.escrow):
            raise _Err("escrow must be an address")
        self.job_count, self.order_count = u256(0), u256(0)

    def _binding(self, deal_id: str, terms: str, not_before: int) -> dict:
        """The one place this contract asks the witness: a deterministic view, the same for every validator."""
        me = gl.message.contract_address.as_hex.lower()
        raw = gl.get_contract_at(self.witness).view().check_binding(self.escrow, deal_id, me, terms, 0, not_before,
                                                                   MAX_AGE_MINUTES)
        return json.loads(raw)

    @gl.public.write
    def post_job(self, deal_id: str, brief: str) -> str:
        """The poster (the escrow deal's sponsor) posts the job its escrow funds. Returns the job id."""
        deal_id = str(deal_id or "").strip().lower()
        if not re.match(r"^0x[0-9a-f]{64}$", deal_id):
            raise _Err("deal_id must be 0x and 64 hex digits")
        brief = str(brief or "").strip()
        if not 10 <= len(brief) <= 2000:
            raise _Err("the brief must be 10 to 2000 characters")
        if deal_id in self.used:
            raise _Err(f"this escrow deal already funds {self.used[deal_id]}")
        now = _iso_seconds(gl.message_raw["datetime"][:19])
        b = self._binding(deal_id, brief_terms(brief), now + MIN_OPEN_DAYS * 86400)
        if not b["ok"]:
            raise _Err(f"EscrowWitness: {b['why']}")
        r = b["record"]
        poster = gl.message.sender_address.as_hex.lower()
        if r["sponsor"] != poster:
            raise _Err("only the escrow's sponsor can post its job")
        if r["orders"] != 0 or r["balance"] != r["price"] * r["slots"]:
            raise _Err("the escrow is not fully funded")
        job_id = f"job_{int(self.job_count)}"
        self.jobs[job_id] = json.dumps({"id": job_id, "deal_id": deal_id, "poster": poster, "brief": brief,
                                        "terms": brief_terms(brief), "price": r["price"], "slots": r["slots"],
                                        "awarded": 0, "refund_after": r["refund_after"],
                                        "read_at": b["read_at"]}, sort_keys=True)
        self.used[deal_id] = job_id
        self.job_count = u256(int(self.job_count) + 1)
        return job_id

    @gl.public.write
    def award(self, job_id: str, to: str) -> str:
        """The poster awards one slot to `to` (an address on Base). Records a payment order for the relayer."""
        if job_id not in self.jobs:
            raise _Err("no such job")
        j = json.loads(self.jobs[job_id])
        if gl.message.sender_address.as_hex.lower() != j["poster"]:
            raise _Err("only the poster awards")
        to = str(to or "").strip().lower()
        if not re.match(r"^0x[0-9a-f]{40}$", to) or to == "0x" + "0" * 40:
            raise _Err("to must be an address")
        if j["awarded"] >= j["slots"]:
            raise _Err("every slot of this job is awarded")
        order_id = f"order_{int(self.order_count)}"
        self.orders[order_id] = json.dumps({"id": order_id, "job": job_id, "escrow": self.escrow,
                                            "deal_id": j["deal_id"], "to": to, "amount": j["price"]}, sort_keys=True)
        j["awarded"] += 1
        self.jobs[job_id] = json.dumps(j, sort_keys=True)
        self.order_count = u256(int(self.order_count) + 1)
        return order_id

    @gl.public.view
    def get_job(self, job_id: str) -> str:
        return self.jobs.get(job_id, "null")

    @gl.public.view
    def get_orders(self, start: int, limit: int) -> str:
        total = int(self.order_count)
        a = max(0, int(start))
        b = min(total, a + max(0, min(int(limit), _LIST_MAX)))
        return json.dumps({"total": total, "next": b, "orders": [json.loads(self.orders[f"order_{i}"]) for i in range(a, b)]})

    @gl.public.view
    def config(self) -> str:
        return json.dumps({"witness": self.witness.as_hex, "escrow": self.escrow, "max_age_minutes": MAX_AGE_MINUTES,
                           "min_open_days": MIN_OPEN_DAYS})
