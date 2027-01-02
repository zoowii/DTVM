# Share shallow probe comparisons within a local code budget

- **Status**: Implemented
- **Date**: 2027-01-02
- **Tier**: Light

## Overview

Route key matches by observed depth. Bound the empty-first
path and the restart body by the discounted trial allowance.

## Motivation

A second-word match can save a sentinel test on the next direct scan.
Deeper matches would have to switch back. Keep the four-word miss path
in its original order, including its fixed-width key branches.

## Impact

Limit changes to serial x86-64 Lazy Multipass grouped probes. Preserve
access order, independent sampling, feedback lifetime and dWasm behavior.

## Checklist

- [x] Compare branch alternatives on sparse and mixed scans.
- [x] Test guards, scalar handoff and code limits.
- [x] Verify dMIR, execution controls and unrelated workloads.
