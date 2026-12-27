# Was the same sale counted twice?

Use this card when an event arrives again after a network interruption. The input is a single closed merchant batch, with amounts in integer minor units. Keep the original evidence read-only.

1. Locate the stable source event ID. A checkout order ID alone can cover a capture and several refunds. A row number changes when a file is sorted.
2. Compare the whole normalized event, including kind, order, currency and amount. An identical replay contributes once. Record how many copies were skipped.
3. If the same event ID carries different data, stop and report ID_CONFLICT. Do not keep the last row or the largest amount. Ask for the provider's canonical event record.
4. Different IDs carrying the same amount can be legitimate separate sales. Count both unless an independent record establishes a duplicate.

Worked example. A capture of 1250 arrives twice with ID cap1. A different capture of 1250 arrives with ID cap2. Gross captured is 2500 and the skipped replay count is one. If the second cap1 says 1200 the batch is unresolved. The system must withhold the total.

Operator question: Which source ID was replayed, and what evidence would make it safe to count the second row?
