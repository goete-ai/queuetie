#!/usr/bin/env bash
# Run from a fresh project directory with QUEUETIE set to the launcher or console script.
set -euo pipefail
: "${QUEUETIE:?Set QUEUETIE to the absolute path of the queuetie executable}"
"$QUEUETIE" init
"$QUEUETIE" add --title 'Handle empty input' --description 'Return a useful empty result.'
"$QUEUETIE" status 01.01
"$QUEUETIE" edit 01.01 --priority 10 --description 'Return an empty result; include a focused regression.'
"$QUEUETIE" plan
"$QUEUETIE" select 01.01
# This is an illustrative message, not evidence that the tracker ran application tests.
"$QUEUETIE" done 01.01 --message 'Demonstration completion recorded by the caller.'
"$QUEUETIE" check --generated --strict-evidence
