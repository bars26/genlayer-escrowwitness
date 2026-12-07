"""Shared helpers for the direct-mode tests: both Base Sepolia RPC operators are mocked with real answers recorded from
the chain (ReadEscrow's runtime code and one of its deals), edited where a test needs another record."""

import hashlib
import json
import os
import re
import sys

WITNESS_PATH = "contracts/escrow_witness.py"
JOBS_PATH = "contracts/escrowed_jobs.py"
NOW = "2026-12-07T20:00:00Z"
RPC_A, RPC_B = "https://sepolia.base.org", "https://base-sepolia-rpc.publicnode.com"
ESCROW = "0xd9ee1e081740c824f52552ce9c14e1be828d8f29"
DEAL = "0xe2dcf48a02a72dd49c2f716c88ad7e53b220d2e364cdfb18156c11b77272b4d1"
_HERE = os.path.dirname(__file__)
CODE = open(os.path.join(_HERE, "..", "fixtures", "readescrow_code.hex")).read().strip()
REAL_DEAL = open(os.path.join(_HERE, "..", "fixtures", "deal_e2dc.hex")).read().strip()
KNOWN = hashlib.sha256(bytes.fromhex(CODE[2:])).hexdigest()
SPONSOR = "0xaa722ef5d96bd56fea8320e82f1ae46d3ce52aa8"
RELAYER = "0xd879c461273bf091f15e315e5c8a9126ce9ce174"
COURT = "0xeeecd1f439a114005a004a615b37313965237774"
TERMS = "0xa544880abb4229feea5d0559b5f093a82a8d2a4b8dc1bee385a38926fc2fb226"
REFUND_AFTER = 0x6B3C3280  # 2027-01-05 00:00 UTC


def word(v) -> str:
    if isinstance(v, str):
        return v[2:].rjust(64, "0")
    return format(v, "064x")


def deal_result(sponsor=SPONSOR, relayer=RELAYER, court=COURT, terms=TERMS, price=500000, slots=2, orders=1,
                refund_after=REFUND_AFTER, balance=500000) -> str:
    return "0x" + "".join(word(v) for v in (sponsor, relayer, court, terms, price, slots, orders, refund_after, balance))


def answer(chain="0x14a34", code=CODE, result=None, errors=()) -> bytes:
    parts = [{"jsonrpc": "2.0", "id": 1, "result": chain}, {"jsonrpc": "2.0", "id": 2, "result": code},
             {"jsonrpc": "2.0", "id": 3, "result": REAL_DEAL if result is None else result}]
    for i in errors:
        parts[i - 1] = {"jsonrpc": "2.0", "id": i, "error": {"code": -32000, "message": "boom"}}
    return json.dumps(parts).encode()


def at(vm, ts):
    vm.warp(ts)
    raw = getattr(sys.modules.get("genlayer.gl"), "message_raw", None)
    if isinstance(raw, dict):
        raw["datetime"] = ts


def serve(vm, a=None, b=None, status_b=200):
    """Mock both operators: `a` and `b` are answer() bytes; b defaults to a; None for b means it fails."""
    vm.clear_mocks()
    a = answer() if a is None else a
    b = a if b is None else b
    vm.mock_web("^" + re.escape(RPC_A) + "$", {"method": "POST", "response": {"status": 200, "headers": {}, "body": a}})
    vm.mock_web("^" + re.escape(RPC_B) + "$", {"method": "POST", "response": {"status": status_b, "headers": {}, "body": b}})
