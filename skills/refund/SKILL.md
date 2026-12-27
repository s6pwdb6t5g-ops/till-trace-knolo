# How do partial refunds affect one order?

Use this card for posted credits against captures in the same closed batch. Preserve amounts in minor units and group by original order. Remove identical event replays first.

Add the captures for each order. Subtract each distinct posted refund exactly once. Keep the actual fees in a separate column. Never infer a returned fee from the refunded fraction. If a fee reversal exists, request a model that explicitly supports it before continuing.

Two partial refunds of 200 and 150 against a sale of 1250 leave 900 before fees. With an actual fee of 50 the order contributes 850. A pending refund belongs in the exceptions log until posted. A second order cannot cover an excess refund on this order.

An unmatched refund may refer to an earlier batch. Report MISSING_CAPTURE and request the linked source batch. If cumulative posted refunds exceed the captured amount, report OVER_REFUND. Row order has no effect. If either check fails, withhold the total and keep both source records.

Operator question: Can the credited amount be traced back to a capture without using an unrelated order?
