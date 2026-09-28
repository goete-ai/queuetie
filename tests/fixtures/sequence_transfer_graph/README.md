# Genuine 25.02 transfer compatibility fixtures

The `legacy-25.02` and `legacy-25.02-retained-claim` directories contain `before`,
`pending`, and `settled` snapshots produced by executing the immutable 25.02
source, not by substituting a current signature or fabricating a pending receipt.
Each directory's `origin.json` records the source ZIP SHA-256, real operation,
review token and old execution origin. The generation harness and command results
are retained under `verification/task-25.03/`.

Source ZIP SHA-256:
`ec1075863a11dbab7325b63625b8623b1f5b63f5dd136ee0d1fafaed28c67b44`.

The first fixture exercises ordinary legacy review/application, exact settled
retry, pending recovery and sync. The second also has an unrelated imported
completed checkbox whose prerequisite is pending. There is intentionally no
managed completion evidence for that legacy checkbox: the test verifies recovery
of an already durable older intent, not qualification of the imported claim.
New uncommitted requests on the same input require explicit 25.03 corrections.

JSON object-key order is not part of the state protocol. Recovery tests compare
all state values, receipts, local generations and histories, plus exact non-state
file bytes. After recovery, an exact settled retry also checks byte and timestamp
preservation. The original fixtures are never regenerated during tests.
