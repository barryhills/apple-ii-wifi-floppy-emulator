#pragma once
#include <stdint.h>

// Disk II write decoding: interval between WRDATA transitions -> bit cells.
// Portable C, no tables (core 1 runs it from RAM); host-tested by
// tools/host/wrdec_test.c.
//
// The controller writes a flux transition (WRDATA toggles) for each 1 bit
// and none for a 0 (tinyDiskII; Beneath Apple DOS ch. 3), so an interval of
// n cells is n-1 zeros and a 1. The //e's write cell is not 4 us: its shift
// rate comes from the 2 MHz Q3 clock (~3.91 us per bit, 8 Q3 cycles; vibr77's
// README gives ~3.958 us). So the cell length is estimated from the data
// (every edge resyncs, as on the real drive): it starts at WRDEC_CELL0 and
// follows the intervals of 1-3 cells, the only ones valid 6-and-2 data has
// (at most two zeros in a row, Beneath Apple DOS ch. 3).
//
// Units: ticks of the capture clock; cell lengths are kept x16 (fixed point).

#define WRDEC_FRAC 16u

typedef struct {
    uint32_t cell16;        // cell length in ticks x16
    uint32_t lo16, hi16;    // clamp for the estimate
    // Glitch filter (wrdec_filter): one interval held back.
    uint32_t glitch;        // intervals shorter than this are not real edges
    uint32_t pend;          // the interval held back, in ticks
    int      have, merge;   // pend is valid; the next interval joins pend
} wrdec_t;

// ticks_per_us: the capture clock. Starts at 3.93 us, clamps to 3.6-4.3 us.
static inline void wrdec_init(wrdec_t *d, uint32_t ticks_per_us)
{
    d->cell16 = ticks_per_us * WRDEC_FRAC * 393u / 100u;
    d->lo16 = ticks_per_us * WRDEC_FRAC * 360u / 100u;
    d->hi16 = ticks_per_us * WRDEC_FRAC * 430u / 100u;
    d->glitch = ticks_per_us / 16u;             // 62 ns
    d->pend = 0;
    d->have = d->merge = 0;
}

// Glitch filter, ahead of wrdec_cells(). On a //e (2026-12-22, write log)
// WRDATA carried pulses narrower than one capture tick (< 13 ns), locked to
// the 4.000 us grid of our own RDDATA and spread evenly over the //e's
// 3.91 us write cells. Each adds two edges, splitting one real interval
// a+s+b into a, s, b, and the decoder counted each piece as a cell. The
// controller never makes two transitions closer than one ~3.9 us cell, so
// an interval shorter than d->glitch (1/16 us) is such a pulse: it and the
// next interval join the interval held back. Real pieces next to a pulse
// can be any length, so the threshold is the pulse width, not the cell.
// Returns 1 and sets *out when an interval is ready; wrdec_flush() at the
// end of the write gives the last one.
static inline int wrdec_filter(wrdec_t *d, uint32_t ticks, uint32_t *out)
{
    if (d->merge) {             // the piece after a pulse closes it, even a
        d->pend += ticks;       // short one (a pulse straddling a real edge)
        d->merge = 0;
        return 0;
    }
    if (d->have && ticks < d->glitch) {
        d->pend += ticks;
        d->merge = 1;
        return 0;
    }
    int ready = d->have;
    *out = d->pend;
    d->pend = ticks;
    d->have = 1;
    return ready;
}

static inline int wrdec_flush(wrdec_t *d, uint32_t *out)
{
    int ready = d->have;
    *out = d->pend;
    d->have = d->merge = 0;
    d->pend = 0;
    return ready;
}

// Cells in this interval (>= 1), updating the estimate.
static inline uint32_t wrdec_cells(wrdec_t *d, uint32_t ticks)
{
    if (ticks > 0x0FFFFFFFu)
        ticks = 0x0FFFFFFFu;                    // keep ticks x16 in 32 bits
    uint32_t t16 = ticks * WRDEC_FRAC;
    uint32_t n = (t16 + d->cell16 / 2) / d->cell16;
    if (n == 0)
        n = 1;                                  // a glitch: still an edge
    if (n <= 3) {
        int32_t err = (int32_t)(t16 / n) - (int32_t)d->cell16;
        int32_t c = (int32_t)d->cell16 + err / 8;   // follow slowly
        if (c < (int32_t)d->lo16) c = (int32_t)d->lo16;
        if (c > (int32_t)d->hi16) c = (int32_t)d->hi16;
        d->cell16 = (uint32_t)c;
    }
    return n;
}
