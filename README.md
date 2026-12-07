# EscrowWitness

**Is this USDC escrow on Base funded for this GenLayer contract, on these terms? GenLayer validators read the escrow on
Base themselves, from two RPC operators, and record what it holds, so any contract can ask
`check_binding(escrow, deal_id, court, terms, min_balance, refund_not_before, max_age_minutes)`.**

A GenLayer contract that judges something (a delivery, a podcast read, a bug fix) can leave the money where the payer
already keeps it: in USDC on Base. The payer funds an escrow there that names the GenLayer contract as its court and
pays out only what the court orders. Before the court accepts such a deal it must know the escrow is real, funded,
bound to it and to the exact terms, and will not go back to the payer too early. A normal contract cannot read another
chain, and an oracle that reads it for you is one more party to trust.

- **Two operators, one answer.** Every validator sends the same batch (chain id, the escrow's runtime code, its
  `deals(bytes32)` record) to `sepolia.base.org` and to Allnodes' `base-sepolia-rpc.publicnode.com`. Both must answer
  for Base Sepolia, and with identical bytes; otherwise the reading is `unreadable` and decides nothing.
- **At a settled block.** Both read the same block tag, fixed at deployment: `finalized` (no reorg can undo it; on Base
  Sepolia it trails the chain by hours at the moment) or `safe` (already posted to L1; about 20 minutes).
- **The code, not just the answer.** Anyone can deploy a contract whose `deals()` returns whatever it likes, or a copy
  of the escrow over a fake token. The escrow's runtime code (which embeds the token address) must hash to one of the
  sha256 code hashes fixed at deployment, so only the audited escrow over Circle's USDC counts.
- **Code decides everything.** No model is involved: the record is nine words decoded the same way by every validator,
  and the contract's equivalence check is exact equality.
- **Built to be called.** `check_binding` and `is_bound` are deterministic views. A consumer contract has no nondet step
  of its own; it only says how fresh a reading it needs. [`EscrowedJobs`](contracts/escrowed_jobs.py) is a working one.

The escrow it reads is [ReadEscrow](https://github.com/bars26/genlayer-readproof/blob/main/evm/src/ReadEscrow.sol)
(Base Sepolia [`0xd9ee…8f29`](https://sepolia.basescan.org/address/0xd9ee1e081740c824f52552ce9c14e1be828d8f29)):
any GenLayer contract can be a deal's court, the whole budget is funded at opening, a relayer brings the court's
payment orders (each paid once, never above the price), and after the refund date anyone can send the rest back.

## Live run

On GenLayer Studio, 7 December 2026, against real ReadEscrow deals on Base Sepolia. Every call is in
[docs/REPRODUCTION.md](docs/REPRODUCTION.md). EscrowWitness (`safe` head):
[`0x65Ca…07bC`](https://explorer-studio.genlayer.com/address/0x65Ca44167e381a129de7F671a197F8305Cc907bC),
EscrowedJobs:
[`0xA186…64d5`](https://explorer-studio.genlayer.com/address/0xA18639A2DcAbff6383507E2782F4694A065964d5).
Their deployed code is identical to this repository (`node scripts/verify-code.mjs <address> [file]`).

Run on 2026-12-07 on GenLayer Studio, reading the safe head of Base Sepolia. Every step, with its transactions, is in [docs/REPRODUCTION.md](docs/REPRODUCTION.md).

- EscrowWitness: [`0x65Ca44167e381a129de7F671a197F8305Cc907bC`](https://explorer-studio.genlayer.com/address/0x65Ca44167e381a129de7F671a197F8305Cc907bC)
- EscrowedJobs: [`0xA18639A2DcAbff6383507E2782F4694A065964d5`](https://explorer-studio.genlayer.com/address/0xA18639A2DcAbff6383507E2782F4694A065964d5)
- ReadEscrow on Base Sepolia: [`0xd9ee1e081740c824f52552ce9c14e1be828d8f29`](https://sepolia.basescan.org/address/0xd9ee1e081740c824f52552ce9c14e1be828d8f29)

| Step | Result |
|---|---|
| ReadProof deal with one read paid | `found`, one order counted |
| ReadProof's Podnews deal | `found` |
| A refunded deal | `found`, bound but balance 0 |
| ReadProof's Bradbury deal | `found`, names the Bradbury court |
| USDC's own contract | `unknown_code`: other code than the escrow |
| An address without code | `unknown_code`: no code |
| A deal id the escrow never saw | `no_deal` |
| Posting a job before any reading | refused: no reading of this deal |
| New deal (0.1 USDC × 2) witnessed | `found`, balance 200000 |
| Posting with a different brief | refused: funded for other terms |
| A stranger posting the job | refused: only the sponsor |
| The sponsor posting the job | `job_0` |
| A second job on the same deal | refused: already funds `job_0` |
| Award one slot | `order_0`, paid on Base by the relayer |
| Witness after the payout | `found`, orders 1, balance 100000 |

## Contract

[`contracts/escrow_witness.py`](contracts/escrow_witness.py)

| Call | Who | What happens |
|---|---|---|
| `witness(escrow, deal_id)` | anyone | Validators read the deal from both operators and store the result. One reading per deal every five minutes. |
| `check_binding(escrow, deal_id, court, terms, min_balance, refund_not_before, max_age_minutes)` | view | `{ok, why, record, read_at}`: the deal names `court`, commits to `terms` (empty: any), holds at least `min_balance`, returns no earlier than `refund_not_before`, read within `max_age_minutes` (0: any age). |
| `is_bound(...)` | view | The same, as a boolean. |
| `get_deal(escrow, deal_id)` | view | The latest reading and the latest `found` reading, with their times. |
| `list_readings(escrow, deal_id)` | view | The last 16 readings of one deal, newest first. |
| `list_deals(start, limit)` / `stats()` | view | Every deal read so far (25 at a time); counts per outcome, the code hashes and the head. |

### Outcomes

| Both operators | Outcome | Consumers see |
|---|---|---|
| answer for Base Sepolia, same bytes, known code, a deal with this id | `found` | the record |
| same, but the id has no deal | `no_deal` | not bound |
| the address has other code, or none | `unknown_code` | not bound |
| one fails, answers for another chain, or they differ | `unreadable` | the last `found` record, if any, with its age |

A `no_deal` or `unknown_code` reading replaces an older record; an `unreadable` one does not, so a flaky RPC cannot
erase a deal, and the reading's age (which the consumer bounds) keeps it honest.

### Using it from another contract

```python
w = gl.get_contract_at(Address(ESCROW_WITNESS))
b = json.loads(w.view().check_binding(ESCROW, deal_id, my_address, terms_hash, 0, now + 14 * 86400, 60))
if not b["ok"]:
    raise gl.vm.UserError(b["why"])
price, slots = b["record"]["price"], b["record"]["slots"]
```

`EscrowedJobs` is a job board on that pattern: the poster funds a ReadEscrow deal naming the board as court and
committing to sha256 of the brief, then `post_job(deal_id, brief)` accepts it only if the witness (read within the hour)
says it is bound, fully funded, untouched and open for 14 more days, and only from the deal's sponsor (a GenLayer
account and a Base account made from one key share the address). `award(job_id, to)` records a payment order that the
deal's relayer carries to `ReadEscrow.settle()`.

## Run it

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/genvm-lint check contracts/escrow_witness.py
.venv/bin/genvm-lint check contracts/escrowed_jobs.py
.venv/bin/python -m pytest tests/direct -q        # 68 tests on real recorded Base answers
```

Deploy and run the demo against Studio (the demo needs test ETH and USDC on Base Sepolia for its keys):

```bash
npm install
node scripts/deploy.mjs contracts/escrow_witness.py <sha256 of ReadEscrow's runtime code> safe
node scripts/deploy.mjs contracts/escrowed_jobs.py <witness> 0xd9ee1e081740c824f52552ce9c14e1be828d8f29
node scripts/demo.mjs <witness> <jobs>
node scripts/reproduction.mjs                    # docs/REPRODUCTION.md
```

ReadEscrow's runtime code on Base Sepolia hashes to
`706cb069367f1da1a4bb5d71f82250451a3ce171fc82367bd5be5d00047e80ae` (sha256 of `eth_getCode`).

## Limits

- **Base Sepolia, one escrow ABI.** The RPCs, the chain id and the `deals(bytes32)` layout are constants; another chain
  or escrow means another deployment with other constants and code hashes.
- **Two operators are not a light client.** They are independent companies, and both must agree at a settled head, but
  validators still trust that at least one of them reports Base honestly.
- **A record is a snapshot.** Between readings the escrow can pay out or refund. Consumers bound the age they accept;
  the escrow itself never pays more than its orders allow, whatever the snapshot says.
- **Studio only** so far; readings cost the caller's fees.

## Credits

Built with GenLayer Studio, genlayer-js, viem and genlayer-testing-suite. The escrow and the binding check come from
[ReadProof](https://github.com/bars26/genlayer-readproof) v2. MIT License.
