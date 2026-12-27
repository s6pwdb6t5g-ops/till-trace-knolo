# Till Trace

A bank reports $15.00. A shop expected $15.20. The export also contains a repeated sale. Which issue should an agent investigate first?

Till Trace combines four short, searchable operating notes with a deterministic Python check. The notes explain which evidence to request. The check handles the arithmetic and returns a signed discrepancy. All records are synthetic. No model, live account or payment access is required.

## Try the example

Run from the repository root with Python 3.9 or later.

```sh
python3 reconcile.py < examples/short.json
python3 -m unittest -v
```

| Step | Minor units | Evidence |
|---|---:|---|
| Captured | 2050 | Count cap1 once and add cap2 |
| Refunded | −350 | Two credits against alpha |
| Fees | −80 | Fee actually charged |
| Reserve change | −100 | One hold, no releases |
| Expected | 1520 | Net amount after deductions |
| Observed | 1500 | Two bank credits |
| Gap | **−20** | Observed minus expected |

The output is `SHORT`. Check the statement for a missing line before attributing the difference to a fee. Removing both bank rows yields `NO_BANK_EVIDENCE` with a null gap. Changing one cap1 amount produces `HOLD` and exit code 2.

## Use the knowledge image

Node 22 or 24 and pnpm 11 are recommended. The first command fetches pinned dependencies. Every subsequent check runs locally. Run these commands on macOS or Linux.

```sh
pnpm install --frozen-lockfile --ignore-scripts
python3 demo.py
python3 demo.py --smoke
```

The first run verifies the shipped image and compares all eight outputs against the saved receipt verification and citation records. The smoke run builds a fresh V5 image under a temporary home, mounts it by digest through the CLI, starts the MCP server over stdio and makes four top-one searches. It checks the source of each hit, exports the corresponding audit receipt, verifies it against the image and requests a citation. It also tests that changing a recorded question invalidates the receipt. The temporary directory is discarded. To make a fresh release in a clean copy without an evidence directory, use `python3 demo.py --build`.

| Question | MCP query | Expected source | Sample verification |
|---|---|---|---|
| Was a sale double-counted? | identical replay | [Replay](skills/retry/SKILL.md) | [Verify](evidence/retry.verify.txt) · [Cite](evidence/retry.cite.txt) |
| Can these credits be combined? | partial refunds | [Refunds](skills/refund/SKILL.md) | [Verify](evidence/refund.verify.txt) · [Cite](evidence/refund.cite.txt) |
| Did the reserve carry forward? | closing reserve | [Reserves](skills/holds/SKILL.md) | [Verify](evidence/holds.verify.txt) · [Cite](evidence/holds.cite.txt) |
| How far off is the payout? | bank deposit short | [Deposits](skills/deposit/SKILL.md) | [Verify](evidence/deposit.verify.txt) · [Cite](evidence/deposit.cite.txt) |

### Verify a receipt independently

```sh
pnpm exec knolo receipt verify evidence/deposit.receipt.json --pack evidence/skills.v5
pnpm exec knolo receipt cite evidence/deposit.receipt.json --pack evidence/skills.v5
```

The [pin](evidence/pin.json) identifies the shipped bytes.

```text
sha256     5ce591e156257ca7394dbb9d056cb6651e118a11bd25753cec7f2514bc37e3dd
stateRoot  sha256-4a720638f6685638d811a99d9384d68cfe9e4054a8ba695e8848bc4e3617e31f
```

A receipt checks the integrity of a retrieval. The source data, business policy and accounting conclusions still require independent evidence.

## Data contract and limits

Supply one normalized, closed batch for one merchant and currency per JSON document. Use a nonempty batch label, currency USD, EUR or CNY, an explicit nonnegative opening_reserve and a nonempty events array. Use integer cents or fen. Every event has a globally unique source id within the batch, a type and a positive amount. A bank credit can be zero. Capture and refund events require an order reference. The other types are fee, hold, release and bank. A repeated ID must have an identical payload. Distinct IDs can have equal values.

The caller must establish batch membership, currency, completeness, cutoff and posted status before normalization. Cross-batch refunds, chargebacks, negative payouts, fee reversals, mixed currencies and pending events need separate review. Never send customer records into this public example or include live ledgers in a shared pack.

## Provenance

An AI coding assistant authored the original notes, fixture, scripts and tests and ran local verification for the Knolo open-source challenge, lane 3. The example uses the published Knolo tools and follows the upstream [pack sharing](https://github.com/HiveForensics-AI/knolo-core/blob/main/docs/guides/pack-share-mount.md) and [receipt](https://github.com/HiveForensics-AI/knolo-core/blob/main/docs/guides/receipt-bundle.md) guides. No customer material or private transcripts are included.

Released under [Apache-2.0](LICENSE).
