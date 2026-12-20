# Protocol 30 Testnet RPC evidence

The [November 4 Action run](https://github.com/StellarCanary/ProtocolCanary-Action/actions/runs/41810837579)
reported `protocolVersion = 30` on Testnet, while the pinned Protocol 29
fixture expected 29. The Futurenet Protocol 29 check passed in that run.
The [Bell upgrade guide](https://stellar.org/blog/developers/bell-protocol-30-upgrade-guide)
records the Testnet upgrade date.

This candidate uses `getVersionInfo` to check one Protocol 30 Testnet
version field. Its exact live request, response, UTC timestamp, host,
network identity and verification record must come from the existing
read-only tool, not from a mocked test or a manually invented record.

```bash
python3 tools/evidence/capture_live.py protocol-30 \
  --endpoint soroban-testnet.stellar.org \
  --output-dir protocol-30/evidence/live/testnet \
  --require-matched
python3 tools/validate/validate.py protocol-30 \
  --evidence protocol-30/evidence/live/testnet/records
```

The capture tool calls only approved read-only methods, checks the Testnet
network passphrase, and refuses mismatched results. A captured version
number is evidence only for that endpoint and timestamp. It is not
proof that Protocol 30's XDR and other features work.

## Health and fee-stats response shapes

The same run checks two response shapes:

| Fixture | Fields proved |
| --- | --- |
| `p30-rpc-health-shape` | `status` equals `healthy`; `latestLedger`, `oldestLedger`, `ledgerRetentionWindow` are integers |
| `p30-rpc-fee-stats-shape` | `sorobanInclusionFee` and `inclusionFee` are objects; `latestLedger` is an integer |

No ledger number, fee value or timestamp is pinned, nothing inside the fee
distributions is checked, and a matching shape is not Protocol 30
compatibility.

## Paged response shapes

The same run checks one bounded page of two more methods:

| Fixture | Request | Checked |
| --- | --- | --- |
| `p30-rpc-get-ledgers-bounded-page` | `getLedgers`, cursor `4294967294`, limit 2 | `ledgers` is an array, the ledger bounds and close times are integers, `cursor` is the request's cursor |
| `p30-rpc-get-transactions-bounded-page` | `getTransactions`, cursor `9223372032559808512`, limit 2 | `transactions` is an array, the ledger bounds and close times are integers, `cursor` is the request's cursor |

Both cursors are past the chain tip, so the endpoint answers with an empty page
that echoes the cursor. This keeps the request valid: a fixed `startLedger`
would leave Testnet's seven-day retention window and fail the weekly run. The
cost is that the live captures contain no ledger or transaction, so they say
nothing about the fields of those records. Non-empty pages and cursor
follow-ups are tested only against the local mock. `getNetwork` in the same
run supplies the observed protocol, because these responses carry none.

These are response-shape checks, not evidence of Protocol 30 compatibility.
The request bounds are in [Scheduled live verification](live-verification.md#bounds-on-the-paged-methods).

As of 2026-12-19 the engine validates a `get-transactions` request but cannot
execute the fixture
([Protocol-Canary #854](https://github.com/StellarCanary/Protocol-Canary/issues/854)):
an engine run of this pack with RPC checks enabled rejects it as unsupported.
The capture tool does not depend on the engine.

Do not change or rewrite Protocol 29 evidence. The upstream version
matrix includes Protocol 30.

## Action weekly live workflow

[ProtocolCanary-Action PR #554](https://github.com/StellarCanary/ProtocolCanary-Action/pull/554),
merged on 2026-11-05 at 07:53 UTC, split the Action's weekly live workflow
into two separate network checks with their own fixture pins:

- **Testnet, Protocol 30 RPC identity.** The leg checks out this repository
  at commit `9feb1a85f64cd43201685fe233bf9ef15a38a752` (the merge of this
  repository's PR #489) and runs `protocol-30/`. It asserts only that
  Testnet's `getVersionInfo` reports `protocolVersion = 30`. That commit is
  not a released fixture pack.
- **Futurenet, Protocol 29.** The leg keeps the published Protocol 29 pack,
  `fixtures-p29-v0.1.1` (commit `347ad6846d46b7bdf605a299501354563d79f2d9`),
  because Futurenet reported Protocol 29 when the PR was merged.

The first run after the merge,
[run 41990892418](https://github.com/StellarCanary/ProtocolCanary-Action/actions/runs/41990892418)
(manual dispatch on `main` at the merge commit, 2026-11-05 07:57 UTC),
succeeded: the "Live canary (Protocol 30 testnet)" and "Live canary
(Protocol 29 futurenet)" jobs both passed.

These are two independent RPC checks, one per network. Neither is evidence
of full Protocol 30 compatibility: they do not verify Protocol 30 XDR,
Soroban or transaction behaviour, and they make no claim about Mainnet.
The run does not change the verification records in this repository.
This page records that one run; later scheduled results are in the
[workflow's run history](https://github.com/StellarCanary/ProtocolCanary-Action/actions/workflows/weekly-live.yml).
