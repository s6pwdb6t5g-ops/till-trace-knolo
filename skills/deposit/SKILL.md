# Why is the bank deposit short?

Reconcile a closed batch to posted bank credits tagged with its exact batch reference. Confirm merchant, currency, settlement window and completeness upstream. An absent bank record is missing evidence. A documented zero credit is a value.

Expected payout = captured sales minus posted refunds minus charged fees minus reserves held plus reserves released. Sum distinct bank credits separately. Report the signed gap as observed bank credits minus expected payout. A negative gap is a shortfall. A positive gap is a surplus. Never create an adjustment to force a match.

Example in cents. Captures 2050, posted refunds 350, charged fees 80 and a reserve held of 100 yield 1520. Credits of 1000 and 500 total 1500. The gap is -20, so ask for the missing settlement line, a dated fee statement or bank posting evidence. Do not tell the merchant that a fee of 20 was charged without a document.

If no bank credit is present, return NO_BANK_EVIDENCE with null observed and gap. If the expected payout is negative, the incoming-credit model cannot settle it. Escalate for debit handling. A zero gap only establishes agreement for the supplied records.
