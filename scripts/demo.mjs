// Live demo: EscrowWitness on GenLayer Studio reading real ReadEscrow deals on Base Sepolia, and the EscrowedJobs
// example consumer with a deal opened for it. Resumable: finished steps are kept in docs/demo-run.json.
//
//   node scripts/demo.mjs <witness> <jobs>
//
// Test keys live outside the repo, in ~/.config/genlayer-demos/: shortleash-keys.json `ops` (holds test ETH and USDC
// on Base Sepolia; the same key is the poster on GenLayer Studio) and readproof-v2-keys.json `relayer`, `show`.

import { existsSync, mkdirSync, readFileSync, writeFileSync } from "fs";
import { homedir } from "os";
import crypto from "crypto";
import { createAccount, generatePrivateKey } from "genlayer-js";
import { createPublicClient, createWalletClient, erc20Abi, http, keccak256, parseAbi, toHex } from "viem";
import { privateKeyToAccount } from "viem/accounts";
import { baseSepolia } from "viem/chains";
import { client, fund, log, read, setContract, sleep, write } from "./studio.mjs";

const [WITNESS, JOBS] = process.argv.slice(2);
if (!/^0x[0-9a-fA-F]{40}$/.test(WITNESS || "") || !/^0x[0-9a-fA-F]{40}$/.test(JOBS || "")) {
  throw new Error("usage: node scripts/demo.mjs <witness> <jobs>");
}

const ESCROW = "0xd9ee1e081740c824f52552ce9c14e1be828d8f29"; // ReadEscrow on Base Sepolia
const USDC = "0x036CbD53842c5426634e7929541eC2318f3dCF7e";
const READPROOF_STUDIO = "0xeEECd1f439A114005A004a615b37313965237774"; // ReadProof v2, court of the deals below
const READPROOF_BRADBURY = "0x59e0cf63b0797a5B93f9aE23852519dB79821803";
const DEALS = {
  paid: "0xe2dcf48a02a72dd49c2f716c88ad7e53b220d2e364cdfb18156c11b77272b4d1", // ReadProof Studio deal_1: one read paid
  podnews: "0xbb1a2195261fc3b83e7f661922e99086938a13c0fd93d947345dabaf0ce41b81", // ReadProof Studio deal_0
  refunded: "0xc82917ee5c4cb4773cb09b85e0fe7e75589fe323bbcea7be72f5b00548f3e270", // refund demo: emptied to the sponsor
  bradbury: "0x0d53abbe2310d1a523c01ec7e8c0542e5918c836568fed6e223fcc8f96f2d68d", // ReadProof on Bradbury
};
const TERMS_PAID = "0xa544880abb4229feea5d0559b5f093a82a8d2a4b8dc1bee385a38926fc2fb226";
const BRIEF = "Translate the ReadProof README into Turkish, keeping every link and code block as it is.";
const termsOf = (s) => "0x" + crypto.createHash("sha256").update(s, "utf8").digest("hex");

const DIR = `${homedir()}/.config/genlayer-demos`;
const json = (f) => JSON.parse(readFileSync(`${DIR}/${f}`, "utf8"));
const OPS = json("shortleash-keys.json").ops.key;
const RELAYER = json("readproof-v2-keys.json").relayer.key;
const SHOW = json("readproof-v2-keys.json").show.address;
const KEYS = `${DIR}/escrowwitness-demo.json`;
const k = existsSync(KEYS) ? JSON.parse(readFileSync(KEYS, "utf8")) : { reader: generatePrivateKey(), stranger: generatePrivateKey() };
writeFileSync(KEYS, JSON.stringify(k), { mode: 0o600 });

const reader = client(createAccount(k.reader));
const stranger = client(createAccount(k.stranger));
const poster = client(createAccount(OPS)); // the same key that funds the escrow on Base
const transport = http("https://sepolia.base.org");
const base = createPublicClient({ chain: baseSepolia, transport });
const baseWallet = (key) => createWalletClient({ chain: baseSepolia, transport, account: privateKeyToAccount(key) });
const escrowAbi = parseAbi([
  "function openDeal(bytes32 salt, address court, address relayer, bytes32 terms, uint128 price, uint32 slots, uint64 refundAfter) returns (bytes32)",
  "function dealId(address sponsor, bytes32 salt) pure returns (bytes32)",
  "function settle(bytes32 id, string order, address to, uint256 amount)",
]);

const OUT = new URL("../docs/demo-run.json", import.meta.url);
mkdirSync(new URL("../docs/", import.meta.url), { recursive: true });
const run = existsSync(OUT) ? JSON.parse(readFileSync(OUT, "utf8")) : { witness: WITNESS, jobs: JOBS, escrow: ESCROW, steps: [] };
if (run.witness !== WITNESS || run.jobs !== JOBS) throw new Error(`docs/demo-run.json is for ${run.witness} / ${run.jobs}`);
const save = () => writeFileSync(OUT, JSON.stringify(run, null, 2));
const done = (name) => run.steps.find((s) => s.name === name);

async function step(name, fn) {
  if (done(name)) return console.log(`skip ${name} (done)`);
  console.log(`\n== ${name}`);
  const before = log.length;
  const note = await fn();
  run.steps.push({ name, at: new Date().toISOString(), note: note ?? null, txs: log.slice(before) });
  save();
}

const W = (c, who, fn, args, opts) => { setContract(WITNESS); return write(c, who, fn, args, 0n, opts); };
const J = (c, who, fn, args, opts) => { setContract(JOBS); return write(c, who, fn, args, 0n, opts); };
const R = async (contract, fn, args) => { setContract(contract); return read(reader, fn, args); };
const witnessed = async (escrow, deal) => {
  await W(reader, "reader", "witness", [escrow, deal]);
  const d = JSON.parse(await R(WITNESS, "get_deal", [escrow, deal]));
  return d.last;
};
const binding = async (deal, court, terms, minBalance = 0, notBefore = 0, age = 0) =>
  JSON.parse(await R(WITNESS, "check_binding", [ESCROW, deal, court, terms, minBalance, notBefore, age]));
async function sent(hash) {
  const rc = await base.waitForTransactionReceipt({ hash });
  if (rc.status !== "success") throw new Error(`reverted on Base: ${hash}`);
  return hash;
}
/** Wait out the witness's five-minute gap for one deal. */
async function gap(deal) {
  const d = JSON.parse(await R(WITNESS, "get_deal", [ESCROW, deal]));
  if (!d) return;
  const ready = Date.parse(`${d.last_at}Z`) + 5 * 60_000 + 20_000;
  if (Date.now() < ready) {
    console.log(`  waiting ${Math.round((ready - Date.now()) / 1000)} s for the five-minute gap`);
    await sleep(ready - Date.now());
  }
}

for (const c of [reader, stranger, poster]) await fund(c.account.address, 20n);
await sleep(3000);

// --- real deals on Base Sepolia -------------------------------------------------------------------------------

await step("a ReadProof deal with one read paid", async () => {
  const r = await witnessed(ESCROW, DEALS.paid);
  const ok = await binding(DEALS.paid, READPROOF_STUDIO, TERMS_PAID, 1, 0, 60);
  const other = await binding(DEALS.paid, READPROOF_BRADBURY, TERMS_PAID);
  const wrongTerms = await binding(DEALS.paid, READPROOF_STUDIO, "0x" + "00".repeat(31) + "01");
  return { outcome: r.outcome, record: r.record, bound_to_readproof: ok, bound_to_bradbury_contract: other, other_terms: wrongTerms };
});

await step("ReadProof's Podnews deal", async () => {
  const r = await witnessed(ESCROW, DEALS.podnews);
  return { outcome: r.outcome, record: r.record };
});

await step("a refunded deal: bound, but empty", async () => {
  const r = await witnessed(ESCROW, DEALS.refunded);
  const any = await binding(DEALS.refunded, r.record?.court ?? READPROOF_STUDIO, "", 0);
  const money = await binding(DEALS.refunded, r.record?.court ?? READPROOF_STUDIO, "", 1);
  return { outcome: r.outcome, record: r.record, bound_any_balance: any, bound_at_least_1_unit: money };
});

await step("ReadProof's Bradbury deal names the Bradbury contract", async () => {
  const r = await witnessed(ESCROW, DEALS.bradbury);
  return { outcome: r.outcome, court: r.record?.court, bound_to_bradbury: await binding(DEALS.bradbury, READPROOF_BRADBURY, "") };
});

await step("not the escrow: USDC's own contract", async () => {
  const r = await witnessed(USDC, DEALS.paid);
  return { outcome: r.outcome, why: r.why, code_sha256: r.code_sha256 };
});

await step("not the escrow: an address without code", async () => {
  const r = await witnessed(SHOW, DEALS.paid);
  return { outcome: r.outcome, why: r.why };
});

await step("a deal id the escrow never saw", async () => {
  const r = await witnessed(ESCROW, "0x" + crypto.randomBytes(32).toString("hex"));
  return { outcome: r.outcome, why: r.why };
});

// --- the example consumer: a deal opened for EscrowedJobs -------------------------------------------------------

await step("open a ReadEscrow deal on Base for EscrowedJobs", async () => {
  const w = baseWallet(OPS);
  const relayer = privateKeyToAccount(RELAYER).address;
  const price = 100000n; // 0.10 USDC
  const slots = 2;
  const refundAfter = BigInt(Math.floor(Date.now() / 1000) + 30 * 86400);
  const salt = keccak256(toHex(`escrowwitness-demo:${JOBS}`));
  const id = await base.readContract({ address: ESCROW, abi: escrowAbi, functionName: "dealId", args: [w.account.address, salt] });
  const approveTx = await sent(await w.writeContract({ address: USDC, abi: erc20Abi, functionName: "approve", args: [ESCROW, price * BigInt(slots)] }));
  const openTx = await sent(await w.writeContract({ address: ESCROW, abi: escrowAbi, functionName: "openDeal",
    args: [salt, JOBS, relayer, termsOf(BRIEF), price, slots, refundAfter] }));
  console.log(`  deal ${id}\n  approve ${approveTx}\n  open ${openTx}`);
  return { deal: id, approveTx, openTx, sponsor: w.account.address, court: JOBS, relayer, terms: termsOf(BRIEF), price: "100000", slots, refundAfter: Number(refundAfter) };
});
const deal = done("open a ReadEscrow deal on Base for EscrowedJobs").note.deal;

await step("posting before the escrow is witnessed is refused", async () => {
  const row = await J(poster, "poster", "post_job", [deal, BRIEF], { expectError: true });
  return { refused: row.refused };
});

await step("witness the new deal", async () => {
  await sleep(30_000); // let Base's safe head pass the opening block (about 20 minutes)
  let r;
  for (let i = 0; i < 6; i++) {
    r = await witnessed(ESCROW, deal);
    if (r.outcome === "found") break;
    console.log(`  ${r.outcome}: waiting for the safe head`);
    await gap(deal);
  }
  return { outcome: r.outcome, record: r.record };
});

await step("a different brief is refused", async () => {
  const row = await J(poster, "poster", "post_job", [deal, BRIEF.replace("Turkish", "German")], { expectError: true });
  return { refused: row.refused };
});

await step("someone other than the sponsor is refused", async () => {
  const row = await J(stranger, "stranger", "post_job", [deal, BRIEF], { expectError: true });
  return { refused: row.refused };
});

await step("the sponsor posts the job", async () => {
  await J(poster, "poster", "post_job", [deal, BRIEF]);
  return JSON.parse(await R(JOBS, "get_job", ["job_0"]));
});

await step("the same escrow cannot fund a second job", async () => {
  const row = await J(poster, "poster", "post_job", [deal, BRIEF], { expectError: true });
  return { refused: row.refused };
});

await step("award one slot: a payment order", async () => {
  await J(poster, "poster", "award", ["job_0", SHOW]);
  return JSON.parse(await R(JOBS, "get_orders", [0, 25]));
});

await step("the relayer carries the order to ReadEscrow", async () => {
  const o = JSON.parse(await R(JOBS, "get_orders", [0, 25])).orders[0];
  const settleTx = await sent(await baseWallet(RELAYER).writeContract({ address: ESCROW, abi: escrowAbi, functionName: "settle",
    args: [o.deal_id, o.id, o.to, BigInt(o.amount)] }));
  console.log(`  settle ${settleTx}`);
  return { order: o, settleTx };
});

await step("the witness sees the payout", async () => {
  await sleep(30_000);
  await gap(deal);
  let r;
  for (let i = 0; i < 6; i++) {
    r = await witnessed(ESCROW, deal);
    if (r.outcome === "found" && r.record.orders === 1) break;
    console.log("  not final yet");
    await gap(deal);
  }
  return { outcome: r.outcome, orders: r.record.orders, balance: r.record.balance,
    still_bound_for_the_rest: await binding(deal, JOBS, termsOf(BRIEF), 100000, 0, 60) };
});

await step("stats", async () => JSON.parse(await R(WITNESS, "stats", [])));
console.log("\ndone: docs/demo-run.json");
