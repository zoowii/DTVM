# Select shallow probe exits without growing the restart

- **Status**: Implemented
- **Date**: 2027-01-02
- **Tier**: Light

## Overview

Route key matches by depth. Return to sentinel-first scanning after a
second-slot sentinel when the existing short jump reaches that latch.
Keep the original restart budget and branch widths.

## Motivation

A second-word match can save a sentinel test on the next direct scan.
Deeper matches return to the mixed scan so repeated hits can use
its combined group head. Keep the four-word miss path
in its original order, including its fixed-width key branches. An overflow
into the second group can enter the mixed scan without a head hit. A
later sentinel provides an opportunity to leave that scan.

## Impact

Limit changes to serial x86-64 Lazy Multipass grouped probes. Preserve
access order, independent sampling, feedback lifetime and dWasm behavior.

## Checklist

- [x] Compare branch alternatives on sparse and mixed scans.
- [x] Test guards, scalar handoff and code limits.
- [x] Check outputs against the scalar reference in guarded replay tests.
- [x] Compare normalized dMIR under both bounds configurations.
- [x] Measure repeated third-slot hits in Release.
