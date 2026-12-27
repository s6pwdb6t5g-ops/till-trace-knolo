# Where did the reserve go?

A reserve is a temporary withholding. Record a hold against the current payout and a release in the batch where it is posted. Track the opening balance from the preceding provider statement. This card assumes a single merchant and currency and a complete, closed window.

Closing reserve = opening reserve plus new holds minus releases. Releases increase today's expected payout even if the original sale occurred earlier. Never count the release again as a new sale. With 300 carried in, a new hold of 100 and a release of 250, the reserve closes at 150. Today's payout rises by 150 relative to sales less refunds and fees.

Require an explicit opening value, even when zero. A negative closing reserve means at least one piece of evidence is inconsistent. Report RESERVE_UNDERFLOW, request the previous statement and compare posting windows. Do not clip a negative number to zero.

Operator question: Does the closing reserve agree with the next statement's opening balance?
