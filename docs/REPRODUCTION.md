# Live run

Run by `scripts/demo.mjs` on GenLayer Studio, reading Base Sepolia (chain 84532) through two RPC operators.

- witness: [`0x65Ca44167e381a129de7F671a197F8305Cc907bC`](https://explorer-studio.genlayer.com/address/0x65Ca44167e381a129de7F671a197F8305Cc907bC)
- jobs: [`0xA18639A2DcAbff6383507E2782F4694A065964d5`](https://explorer-studio.genlayer.com/address/0xA18639A2DcAbff6383507E2782F4694A065964d5)
- escrow: [`0xd9ee1e081740c824f52552ce9c14e1be828d8f29`](https://sepolia.basescan.org/address/0xd9ee1e081740c824f52552ce9c14e1be828d8f29)

Compare deployed code with this repository: `node scripts/verify-code.mjs <address> <contract file>`. The run comes from [`demo-run.json`](demo-run.json).

## a ReadProof deal with one read paid

2026-12-07 19:08 UTC.

```json
{
 "outcome": "found",
 "record": {
  "balance": 500000,
  "court": "0xeeecd1f439a114005a004a615b37313965237774",
  "orders": 1,
  "price": 500000,
  "refund_after": 1799107200,
  "relayer": "0xd879c461273bf091f15e315e5c8a9126ce9ce174",
  "slots": 2,
  "sponsor": "0xaa722ef5d96bd56fea8320e82f1ae46d3ce52aa8",
  "terms": "0xa544880abb4229feea5d0559b5f093a82a8d2a4b8dc1bee385a38926fc2fb226"
 },
 "bound_to_readproof": {
  "ok": true,
  "read_at": "2026-12-07T19:08:00",
  "record": {
   "balance": 500000,
   "court": "0xeeecd1f439a114005a004a615b37313965237774",
   "orders": 1,
   "price": 500000,
   "refund_after": 1799107200,
   "relayer": "0xd879c461273bf091f15e315e5c8a9126ce9ce174",
   "slots": 2,
   "sponsor": "0xaa722ef5d96bd56fea8320e82f1ae46d3ce52aa8",
   "terms": "0xa544880abb4229feea5d0559b5f093a82a8d2a4b8dc1bee385a38926fc2fb226"
  },
  "why": "bound"
 },
 "bound_to_bradbury_contract": {
  "ok": false,
  "read_at": "2026-12-07T19:08:00",
  "record": {
   "balance": 500000,
   "court": "0xeeecd1f439a114005a004a615b37313965237774",
   "orders": 1,
   "price": 500000,
   "refund_after": 1799107200,
   "relayer": "0xd879c461273bf091f15e315e5c8a9126ce9ce174",
   "slots": 2,
   "sponsor": "0xaa722ef5d96bd56fea8320e82f1ae46d3ce52aa8",
   "terms": "0xa544880abb4229feea5d0559b5f093a82a8d2a4b8dc1bee385a38926fc2fb226"
  },
  "why": "the escrow names another court"
 },
 "other_terms": {
  "ok": false,
  "read_at": "2026-12-07T19:08:00",
  "record": {
   "balance": 500000,
   "court": "0xeeecd1f439a114005a004a615b37313965237774",
   "orders": 1,
   "price": 500000,
   "refund_after": 1799107200,
   "relayer": "0xd879c461273bf091f15e315e5c8a9126ce9ce174",
   "slots": 2,
   "sponsor": "0xaa722ef5d96bd56fea8320e82f1ae46d3ce52aa8",
   "terms": "0xa544880abb4229feea5d0559b5f093a82a8d2a4b8dc1bee385a38926fc2fb226"
  },
  "why": "the escrow was funded for other terms"
 }
}
```

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| reader | `witness("0xd9ee1e081740c824f52552ce9c14e1be828d8f29", "0xe2dcf48a02a72dd49c2f716c88ad7e53b220d2e364cdfb18156c1…` | ACCEPTED / SUCCESS | {"at": "2026-12-07T19:08:00", "by": "0xf9ac7d7484518ebf46978abe914c1ddc2ad2a000", "code_sha256": "706cb069367f1da1a4bb5d71f82250451a3ce171fc82367bd5be5d00047e80ae", "n": 0, "outcome": "found", "record… | [0x10de7f9f…](https://explorer-studio.genlayer.com/tx/0x10de7f9f3ab97c9d41b346c4ce73fc9683a7ca3fedfad6b23e7ae2c90c03b632) |

## ReadProof's Podnews deal

2026-12-07 19:08 UTC.

```json
{
 "outcome": "found",
 "record": {
  "balance": 1000000,
  "court": "0xeeecd1f439a114005a004a615b37313965237774",
  "orders": 0,
  "price": 500000,
  "refund_after": 1797984000,
  "relayer": "0xd879c461273bf091f15e315e5c8a9126ce9ce174",
  "slots": 2,
  "sponsor": "0xaa722ef5d96bd56fea8320e82f1ae46d3ce52aa8",
  "terms": "0x2a8ecc95632e2bd008c75f131781829dccec5b1ba7cf1992ce1f1fded5978392"
 }
}
```

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| reader | `witness("0xd9ee1e081740c824f52552ce9c14e1be828d8f29", "0xbb1a2195261fc3b83e7f661922e99086938a13c0fd93d947345da…` | ACCEPTED / SUCCESS | {"at": "2026-12-07T19:08:11", "by": "0xf9ac7d7484518ebf46978abe914c1ddc2ad2a000", "code_sha256": "706cb069367f1da1a4bb5d71f82250451a3ce171fc82367bd5be5d00047e80ae", "n": 0, "outcome": "found", "record… | [0xbee09a67…](https://explorer-studio.genlayer.com/tx/0xbee09a67201a7bca71aaad89ab3bb4466fc82a2d293f8e3f944bd64775bf58fd) |

## a refunded deal: bound, but empty

2026-12-07 19:08 UTC.

```json
{
 "outcome": "found",
 "record": {
  "balance": 0,
  "court": "0xeeecd1f439a114005a004a615b37313965237774",
  "orders": 0,
  "price": 250000,
  "refund_after": 1796657393,
  "relayer": "0xd879c461273bf091f15e315e5c8a9126ce9ce174",
  "slots": 1,
  "sponsor": "0xaa722ef5d96bd56fea8320e82f1ae46d3ce52aa8",
  "terms": "0xa1512d891117cc2b362c7b44897e5f3b93f8464aaa295eaec7842b6a1a86b61e"
 },
 "bound_any_balance": {
  "ok": true,
  "read_at": "2026-12-07T19:08:20",
  "record": {
   "balance": 0,
   "court": "0xeeecd1f439a114005a004a615b37313965237774",
   "orders": 0,
   "price": 250000,
   "refund_after": 1796657393,
   "relayer": "0xd879c461273bf091f15e315e5c8a9126ce9ce174",
   "slots": 1,
   "sponsor": "0xaa722ef5d96bd56fea8320e82f1ae46d3ce52aa8",
   "terms": "0xa1512d891117cc2b362c7b44897e5f3b93f8464aaa295eaec7842b6a1a86b61e"
  },
  "why": "bound"
 },
 "bound_at_least_1_unit": {
  "ok": false,
  "read_at": "2026-12-07T19:08:20",
  "record": {
   "balance": 0,
   "court": "0xeeecd1f439a114005a004a615b37313965237774",
   "orders": 0,
   "price": 250000,
   "refund_after": 1796657393,
   "relayer": "0xd879c461273bf091f15e315e5c8a9126ce9ce174",
   "slots": 1,
   "sponsor": "0xaa722ef5d96bd56fea8320e82f1ae46d3ce52aa8",
   "terms": "0xa1512d891117cc2b362c7b44897e5f3b93f8464aaa295eaec7842b6a1a86b61e"
  },
  "why": "the escrow holds less than min_balance"
 }
}
```

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| reader | `witness("0xd9ee1e081740c824f52552ce9c14e1be828d8f29", "0xc82917ee5c4cb4773cb09b85e0fe7e75589fe323bbcea7be72f5b…` | ACCEPTED / SUCCESS | {"at": "2026-12-07T19:08:20", "by": "0xf9ac7d7484518ebf46978abe914c1ddc2ad2a000", "code_sha256": "706cb069367f1da1a4bb5d71f82250451a3ce171fc82367bd5be5d00047e80ae", "n": 0, "outcome": "found", "record… | [0xfdfef481…](https://explorer-studio.genlayer.com/tx/0xfdfef4816d816af740716053ab74380bd5037ff07ed0832e1326f4d45859fdc2) |

## ReadProof's Bradbury deal names the Bradbury contract

2026-12-07 19:08 UTC.

```json
{
 "outcome": "found",
 "court": "0x59e0cf63b0797a5b93f9ae23852519db79821803",
 "bound_to_bradbury": {
  "ok": true,
  "read_at": "2026-12-07T19:08:30",
  "record": {
   "balance": 250000,
   "court": "0x59e0cf63b0797a5b93f9ae23852519db79821803",
   "orders": 1,
   "price": 250000,
   "refund_after": 1799193600,
   "relayer": "0xd879c461273bf091f15e315e5c8a9126ce9ce174",
   "slots": 2,
   "sponsor": "0x8a52cd7ee73ea27bfa45bd908607860a24e661f8",
   "terms": "0xa544880abb4229feea5d0559b5f093a82a8d2a4b8dc1bee385a38926fc2fb226"
  },
  "why": "bound"
 }
}
```

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| reader | `witness("0xd9ee1e081740c824f52552ce9c14e1be828d8f29", "0x0d53abbe2310d1a523c01ec7e8c0542e5918c836568fed6e223fc…` | ACCEPTED / SUCCESS | {"at": "2026-12-07T19:08:30", "by": "0xf9ac7d7484518ebf46978abe914c1ddc2ad2a000", "code_sha256": "706cb069367f1da1a4bb5d71f82250451a3ce171fc82367bd5be5d00047e80ae", "n": 0, "outcome": "found", "record… | [0xe5dd084f…](https://explorer-studio.genlayer.com/tx/0xe5dd084f4c0b6615bc69cdd1eb0363b82de70f09b8c28c7b533f3f0fe2aaa06b) |

## not the escrow: USDC's own contract

2026-12-07 19:08 UTC.

```json
{
 "outcome": "unknown_code",
 "why": "the address holds other code than the escrow",
 "code_sha256": "e878b99fc0c17354c86c7edeb999c70c18cfd925abb0958496f027cbad996d28"
}
```

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| reader | `witness("0x036CbD53842c5426634e7929541eC2318f3dCF7e", "0xe2dcf48a02a72dd49c2f716c88ad7e53b220d2e364cdfb18156c1…` | ACCEPTED / SUCCESS | {"at": "2026-12-07T19:08:40", "by": "0xf9ac7d7484518ebf46978abe914c1ddc2ad2a000", "code_sha256": "e878b99fc0c17354c86c7edeb999c70c18cfd925abb0958496f027cbad996d28", "n": 0, "outcome": "unknown_code", … | [0xd47a0ada…](https://explorer-studio.genlayer.com/tx/0xd47a0adabad255ef354ed889ab8edc26941cab551d690d480a4e375d6c222cfe) |

## not the escrow: an address without code

2026-12-07 19:08 UTC.

```json
{
 "outcome": "unknown_code",
 "why": "no code at this address"
}
```

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| reader | `witness("0xAeae4beA777d1F34e8e410b8DC32B031E013335d", "0xe2dcf48a02a72dd49c2f716c88ad7e53b220d2e364cdfb18156c1…` | ACCEPTED / SUCCESS | {"at": "2026-12-07T19:08:50", "by": "0xf9ac7d7484518ebf46978abe914c1ddc2ad2a000", "code_sha256": "", "n": 0, "outcome": "unknown_code", "why": "no code at this address"} | [0x2af3c362…](https://explorer-studio.genlayer.com/tx/0x2af3c3629f6f160d35ff58c997f58128c971b6e1cc559a8f89c5d245931e339e) |

## a deal id the escrow never saw

2026-12-07 19:09 UTC.

```json
{
 "outcome": "no_deal",
 "why": "the escrow has no deal with this id"
}
```

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| reader | `witness("0xd9ee1e081740c824f52552ce9c14e1be828d8f29", "0x624b046bbacb117c9a1ff7d7d4c92792dc5f954a05771d3b835be…` | ACCEPTED / SUCCESS | {"at": "2026-12-07T19:08:59", "by": "0xf9ac7d7484518ebf46978abe914c1ddc2ad2a000", "code_sha256": "706cb069367f1da1a4bb5d71f82250451a3ce171fc82367bd5be5d00047e80ae", "n": 0, "outcome": "no_deal", "why"… | [0xab024297…](https://explorer-studio.genlayer.com/tx/0xab024297086bf107cd4257fab670a76526d9d94150ef7af663e4586d83f98132) |

## open a ReadEscrow deal on Base for EscrowedJobs

2026-12-07 19:09 UTC.

On Base Sepolia: approveTx [0x0ddaa515…](https://sepolia.basescan.org/tx/0x0ddaa515f0e60fb3224de563e00a543bbd531e2b0a05b8f5f198abaf926513a6), openTx [0xf024629f…](https://sepolia.basescan.org/tx/0xf024629fccbfd4ba24b3cc4f0b90dd60777f5463451cd9f0827c41b9214e2f24).

```json
{
 "deal": "0xc8d6e1a8526fa57ec853c424a261ada817598306f17a11679108a140588c77a2",
 "approveTx": "0x0ddaa515f0e60fb3224de563e00a543bbd531e2b0a05b8f5f198abaf926513a6",
 "openTx": "0xf024629fccbfd4ba24b3cc4f0b90dd60777f5463451cd9f0827c41b9214e2f24",
 "sponsor": "0xAa722eF5d96bD56feA8320E82f1Ae46D3cE52aa8",
 "court": "0xA18639A2DcAbff6383507E2782F4694A065964d5",
 "relayer": "0xD879c461273Bf091F15E315e5C8a9126Ce9CE174",
 "terms": "0x6dd285ce4242b17e04e40d02cd6054629de8a3327dd0c7e2caf36e7f75a5cbe8",
 "price": "100000",
 "slots": 2,
 "refundAfter": 1799262547
}
```

## posting before the escrow is witnessed is refused

2026-12-07 19:09 UTC.

```json
{
 "refused": "EscrowWitness: no reading of this deal"
}
```

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| poster | `post_job("0xc8d6e1a8526fa57ec853c424a261ada817598306f17a11679108a1405, "Translate the ReadProof README into Tu…` | ACCEPTED / ERROR | EscrowWitness: no reading of this deal | [0x47b84655…](https://explorer-studio.genlayer.com/tx/0x47b84655295439495126f5630b93c2c8c7ea65a521e70d62bf4320ab2dabe8f3) |

## witness the new deal

2026-12-07 19:15 UTC.

```json
{
 "outcome": "found",
 "record": {
  "balance": 200000,
  "court": "0xa18639a2dcabff6383507e2782f4694a065964d5",
  "orders": 0,
  "price": 100000,
  "refund_after": 1799262547,
  "relayer": "0xd879c461273bf091f15e315e5c8a9126ce9ce174",
  "slots": 2,
  "sponsor": "0xaa722ef5d96bd56fea8320e82f1ae46d3ce52aa8",
  "terms": "0x6dd285ce4242b17e04e40d02cd6054629de8a3327dd0c7e2caf36e7f75a5cbe8"
 }
}
```

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| reader | `witness("0xd9ee1e081740c824f52552ce9c14e1be828d8f29", "0xc8d6e1a8526fa57ec853c424a261ada817598306f17a11679108a…` | ACCEPTED / SUCCESS | {"at": "2026-12-07T19:09:49", "by": "0xf9ac7d7484518ebf46978abe914c1ddc2ad2a000", "code_sha256": "706cb069367f1da1a4bb5d71f82250451a3ce171fc82367bd5be5d00047e80ae", "n": 0, "outcome": "no_deal", "why"… | [0xc41f0297…](https://explorer-studio.genlayer.com/tx/0xc41f02971c86e923b467824e15ab0491f44c5cc0319b5064fa0af4c85bfbee4a) |
| reader | `witness("0xd9ee1e081740c824f52552ce9c14e1be828d8f29", "0xc8d6e1a8526fa57ec853c424a261ada817598306f17a11679108a…` | ACCEPTED / SUCCESS | {"at": "2026-12-07T19:15:11", "by": "0xf9ac7d7484518ebf46978abe914c1ddc2ad2a000", "code_sha256": "706cb069367f1da1a4bb5d71f82250451a3ce171fc82367bd5be5d00047e80ae", "n": 1, "outcome": "found", "record… | [0xa67553b5…](https://explorer-studio.genlayer.com/tx/0xa67553b5b438b6338b86bb1bbef5820051194ad9be2379692065d3084a78124b) |

## a different brief is refused

2026-12-07 19:15 UTC.

```json
{
 "refused": "EscrowWitness: the escrow was funded for other terms"
}
```

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| poster | `post_job("0xc8d6e1a8526fa57ec853c424a261ada817598306f17a11679108a1405, "Translate the ReadProof README into Ge…` | ACCEPTED / ERROR | EscrowWitness: the escrow was funded for other terms | [0xea6930ad…](https://explorer-studio.genlayer.com/tx/0xea6930ad286253b59e0c241070dc5dab032284df795391d0d1fc72fac7df236e) |

## someone other than the sponsor is refused

2026-12-07 19:15 UTC.

```json
{
 "refused": "only the escrow's sponsor can post its job"
}
```

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| stranger | `post_job("0xc8d6e1a8526fa57ec853c424a261ada817598306f17a11679108a1405, "Translate the ReadProof README into Tu…` | ACCEPTED / ERROR | only the escrow's sponsor can post its job | [0x175cd8aa…](https://explorer-studio.genlayer.com/tx/0x175cd8aada935e7b5d41d72584918750920d0ba64328e4645d718ded94072f04) |

## the sponsor posts the job

2026-12-07 19:15 UTC.

```json
{
 "awarded": 0,
 "brief": "Translate the ReadProof README into Turkish, keeping every link and code block as it is.",
 "deal_id": "0xc8d6e1a8526fa57ec853c424a261ada817598306f17a11679108a140588c77a2",
 "id": "job_0",
 "poster": "0xaa722ef5d96bd56fea8320e82f1ae46d3ce52aa8",
 "price": 100000,
 "read_at": "2026-12-07T19:15:11",
 "refund_after": 1799262547,
 "slots": 2,
 "terms": "0x6dd285ce4242b17e04e40d02cd6054629de8a3327dd0c7e2caf36e7f75a5cbe8"
}
```

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| poster | `post_job("0xc8d6e1a8526fa57ec853c424a261ada817598306f17a11679108a1405, "Translate the ReadProof README into Tu…` | ACCEPTED / SUCCESS | job_0 | [0xd4b71397…](https://explorer-studio.genlayer.com/tx/0xd4b713975ff704497be6ebe358943ff567183334953ec1c729a12a27908bf1dc) |

## the same escrow cannot fund a second job

2026-12-07 19:15 UTC.

```json
{
 "refused": "this escrow deal already funds job_0"
}
```

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| poster | `post_job("0xc8d6e1a8526fa57ec853c424a261ada817598306f17a11679108a1405, "Translate the ReadProof README into Tu…` | ACCEPTED / ERROR | this escrow deal already funds job_0 | [0xdfa2c6cd…](https://explorer-studio.genlayer.com/tx/0xdfa2c6cd67b4468c35e4f792952449957491790f30b7a31a035989f57584ff26) |

## award one slot: a payment order

2026-12-07 19:16 UTC.

```json
{
 "total": 1,
 "next": 1,
 "orders": [
  {
   "amount": 100000,
   "deal_id": "0xc8d6e1a8526fa57ec853c424a261ada817598306f17a11679108a140588c77a2",
   "escrow": "0xd9ee1e081740c824f52552ce9c14e1be828d8f29",
   "id": "order_0",
   "job": "job_0",
   "to": "0xaeae4bea777d1f34e8e410b8dc32b031e013335d"
  }
 ]
}
```

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| poster | `award("job_0", "0xAeae4beA777d1F34e8e410b8DC32B031E013335d")` | ACCEPTED / SUCCESS | order_0 | [0x5b19ff2c…](https://explorer-studio.genlayer.com/tx/0x5b19ff2ceffa8d4dd4de91d783a1fe1e9c0cf422c329754e9355bec794c98cc1) |

## the relayer carries the order to ReadEscrow

2026-12-07 19:16 UTC.

On Base Sepolia: settleTx [0x62475d37…](https://sepolia.basescan.org/tx/0x62475d3703c872467a20e934b1d2691318d6d3ccedf57fecfef955ce11db90c7).

```json
{
 "order": {
  "amount": 100000,
  "deal_id": "0xc8d6e1a8526fa57ec853c424a261ada817598306f17a11679108a140588c77a2",
  "escrow": "0xd9ee1e081740c824f52552ce9c14e1be828d8f29",
  "id": "order_0",
  "job": "job_0",
  "to": "0xaeae4bea777d1f34e8e410b8dc32b031e013335d"
 },
 "settleTx": "0x62475d3703c872467a20e934b1d2691318d6d3ccedf57fecfef955ce11db90c7"
}
```

## the witness sees the payout

2026-12-07 19:20 UTC.

```json
{
 "outcome": "found",
 "orders": 1,
 "balance": 100000,
 "still_bound_for_the_rest": {
  "ok": true,
  "read_at": "2026-12-07T19:20:32",
  "record": {
   "balance": 100000,
   "court": "0xa18639a2dcabff6383507e2782f4694a065964d5",
   "orders": 1,
   "price": 100000,
   "refund_after": 1799262547,
   "relayer": "0xd879c461273bf091f15e315e5c8a9126ce9ce174",
   "slots": 2,
   "sponsor": "0xaa722ef5d96bd56fea8320e82f1ae46d3ce52aa8",
   "terms": "0x6dd285ce4242b17e04e40d02cd6054629de8a3327dd0c7e2caf36e7f75a5cbe8"
  },
  "why": "bound"
 }
}
```

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| reader | `witness("0xd9ee1e081740c824f52552ce9c14e1be828d8f29", "0xc8d6e1a8526fa57ec853c424a261ada817598306f17a11679108a…` | ACCEPTED / SUCCESS | {"at": "2026-12-07T19:20:32", "by": "0xf9ac7d7484518ebf46978abe914c1ddc2ad2a000", "code_sha256": "706cb069367f1da1a4bb5d71f82250451a3ce171fc82367bd5be5d00047e80ae", "n": 2, "outcome": "found", "record… | [0x7a3f84d5…](https://explorer-studio.genlayer.com/tx/0x7a3f84d581d9cb7c0bb877507f65a61d3248e1da43625bddc3dd7113792af2aa) |

## stats

2026-12-07 19:20 UTC.

```json
{
 "deals": 8,
 "head": "safe",
 "known_code": [
  "706cb069367f1da1a4bb5d71f82250451a3ce171fc82367bd5be5d00047e80ae"
 ],
 "outcomes": {
  "found": 6,
  "no_deal": 2,
  "unknown_code": 2,
  "unreadable": 0
 },
 "readings": 10
}
```
