# Share shallow probe exits within a local code budget

- **Status**: Implemented
- **Date**: 2027-01-02
- **Tier**: Light

## Overview

Share the later steps of shallow ring scans. Bound specialization by
the size of the code it adds to the ordinary restart.

## Motivation

Short and low-collision searches rarely reach the third word. Separate
four-word tails can consume code space for the same later probes.

## Impact

Limit changes to serial x86-64 Lazy Multipass grouped probes. Preserve
access order, independent sampling, feedback lifetime and dWasm behavior.

## Checklist

- [x] Compare branch alternatives on sparse and mixed scans.
- [x] Test guards, scalar handoff and code limits.
- [x] Verify dMIR, execution controls and unrelated workloads.
