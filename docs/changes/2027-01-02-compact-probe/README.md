# Share shallow probe comparisons within a local code budget

- **Status**: Implemented
- **Date**: 2027-01-02
- **Tier**: Light

## Overview

Share the second sentinel test and key-match exits. Bound the empty-first
path and the complete restart by the discounted trial allowance.

## Motivation

Repeating a comparison wastes work. Sharing all later steps changed
branch behavior on sustained misses, so retain the four-word scan.

## Impact

Limit changes to serial x86-64 Lazy Multipass grouped probes. Preserve
access order, independent sampling, feedback lifetime and dWasm behavior.

## Checklist

- [x] Compare branch alternatives on sparse and mixed scans.
- [x] Test guards, scalar handoff and code limits.
- [x] Verify dMIR, execution controls and unrelated workloads.
