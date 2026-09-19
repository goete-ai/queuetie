#!/usr/bin/env bash
# Run from another fresh project directory. This script is a documentation example,
# not an automatic task executor, and its messages describe a demonstration only.
set -euo pipefail
: "${QUEUETIE:?Set QUEUETIE to the absolute path of the queuetie executable}"
"$QUEUETIE" init --optional-group 90
"$QUEUETIE" add --sequence delivery --title 'Deliver a reviewed change'
"$QUEUETIE" add --title 'Implement the change' --in-sequence delivery
"$QUEUETIE" add --title 'Review the change' --in-sequence delivery
"$QUEUETIE" add 02.01 --title 'An independent follow-up'
"$QUEUETIE" add 90.01 --title 'An optional experiment'
"$QUEUETIE" status 01.01 --dependencies
"$QUEUETIE" edit 01.01 --priority 10 --dry-run
"$QUEUETIE" edit 01.01 --priority 10
"$QUEUETIE" done 01.01 --message 'First demonstration completion.'
"$QUEUETIE" done 01.02 --no-message
"$QUEUETIE" reopen 01.01 --reason 'Demonstrate correction' --also 01.02
"$QUEUETIE" done 01.01 --message 'First demonstration completion.'
"$QUEUETIE" done 01.02 --no-message
"$QUEUETIE" status 01.01 --history
"$QUEUETIE" defer 02.01 --reason 'Waiting for an external decision'
"$QUEUETIE" undefer 02.01
"$QUEUETIE" remove 02.01
"$QUEUETIE" restore 02.01
"$QUEUETIE" status --state pending
"$QUEUETIE" compare TASKS.md
"$QUEUETIE" sync
"$QUEUETIE" check --generated --strict-evidence
