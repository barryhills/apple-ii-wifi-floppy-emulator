#!/usr/bin/env python3
"""Read the drive's write log (GET /writelog) and show what the Apple sent.

The log holds the raw WRDATA intervals (capture ticks, 75 per us at 150 MHz)
of each write since the log was last cleared (DELETE /writelog). For each
write this prints the track, the interval histogram in microseconds, how far
the intervals sit from whole bit cells, and the cells the firmware's decoder
(firmware/src/wrdec.h, ported below) made of them, so a write the drive
decoded wrongly can be told from one the Apple sent wrongly.

-f runs the intervals through wrdec_filter() first (firmware v0.15.6+ does;
the log always holds the raw intervals), so the result is what that firmware
would write. Pulses narrower than 1/16 us (sub-tick spikes seen on a //e on
2026-12-22) are counted per write either way.

usage: wlog.py writelog.bin [-v] [-f]  (curl -o writelog.bin http://HOST/writelog)
"""
import struct
import sys
from collections import Counter

FRAC = 16


class WrDec:
    """Port of wrdec.h, integer for integer."""

    def __init__(self, tpu):
        self.cell16 = tpu * FRAC * 393 // 100
        self.lo16 = tpu * FRAC * 360 // 100
        self.hi16 = tpu * FRAC * 430 // 100

    def cells(self, ticks):
        t16 = min(ticks, 0x0FFFFFFF) * FRAC
        n = (t16 + self.cell16 // 2) // self.cell16
        n = max(n, 1)
        if n <= 3:
            err = t16 // n - self.cell16
            c = self.cell16 + int(err / 8)           # C truncates toward zero
            self.cell16 = min(max(c, self.lo16), self.hi16)
        return n


def glitch_filter(iv, tpu):
    """Port of wrdec_filter()/wrdec_flush(): a pulse shorter than 1/16 us
    and the interval after it join the interval before it."""
    glitch = tpu // 16
    out, pend, have, merge = [], 0, False, False
    for x in iv:
        if merge:
            pend += x
            merge = False
        elif have and x < glitch:
            pend += x
            merge = True
        else:
            if have:
                out.append(pend)
            pend, have = x, True
    if have:
        out.append(pend)
    return out


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    verbose = '-v' in sys.argv
    filt = '-f' in sys.argv
    d = open(sys.argv[1], 'rb').read()
    magic, ver, tpu, nw, ni = struct.unpack_from('<5I', d, 0)
    if magic != 0x474F4C57 or ver != 1:
        sys.exit('not a version 1 write log')
    writes = [struct.unpack_from('<8I', d, 20 + 32 * k) for k in range(nw)]
    ivs = struct.unpack_from('<%dH' % ni, d, 20 + 32 * nw)
    print(f'{nw} writes, {ni} intervals logged, {tpu} ticks/us')
    t_prev = None
    for k, (trk, q, start, cells, first, count, bits, t_us) in enumerate(writes):
        iv = ivs[first:first + count]
        gap = '' if t_prev is None else f', {(t_us - t_prev) & 0xFFFFFFFF} us after the last'
        t_prev = t_us
        print(f'\nwrite {k}: track {trk} (quarter track {q}), from cell {start} of {cells}, '
              f'{count} intervals logged, {bits} cells written{gap}')
        raw = list(iv[1:])                          # iv[0] = 0: the first edge
        spikes = sum(1 for x in raw if x < tpu // 16)
        if spikes:
            print(f'  {spikes} pulses under 1/16 us (spikes)' + (', filtered' if filt else ''))
        if filt:
            raw = glitch_filter(raw, tpu)
        us = [x / tpu for x in raw]
        if not us:
            continue
        h = Counter(int(u * 2) / 2 for u in us)     # 0.5 us bins
        print('  intervals (us, 0.5 us bins):',
              ' '.join(f'{b:.1f}:{h[b]}' for b in sorted(h)))
        dec = WrDec(tpu)
        ns = [dec.cells(x) for x in raw]
        cell = sum(us) / sum(ns)
        resid = [u / cell - n for u, n in zip(us, ns)]
        worst = max(abs(r) for r in resid)
        bad = sum(1 for r in resid if abs(r) > 0.3)
        print(f'  decoded {sum(ns)} cells, mean cell {cell * 1000:.0f} ns, '
              f'decoder ended at {dec.cell16 / FRAC / tpu * 1000:.0f} ns')
        print(f'  residual from whole cells: worst {worst:.2f} cell, {bad} intervals off by > 0.3 cell')
        # Even/odd intervals separately: a slow edge of one polarity shows as
        # opposite mean residuals.
        ev = [r for i, r in enumerate(resid) if i % 2 == 0]
        od = [r for i, r in enumerate(resid) if i % 2 == 1]
        if ev and od:
            print(f'  mean residual, alternate intervals: {sum(ev) / len(ev):+.3f} / {sum(od) / len(od):+.3f} cell')
        if verbose:
            print('  first 64 intervals (us -> cells):')
            print('   ', ' '.join(f'{u:.2f}>{n}' for u, n in zip(us[:64], ns[:64])))


if __name__ == '__main__':
    main()
