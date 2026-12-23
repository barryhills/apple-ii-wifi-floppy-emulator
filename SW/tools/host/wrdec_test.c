// Host test of the write decoder (firmware/src/wrdec.h).
//   cc -O2 -Wall -Wextra -I../../firmware/src -o wrdec_test wrdec_test.c -lm && ./wrdec_test
// Builds DOS-like write streams (self-syncs FF+00, then random valid 6-and-2
// nibbles), turns them into WRDATA edge times at a given write cell with
// random edge jitter, quantizes to capture ticks (75 per us, as on the
// Pico), and checks the decoder recovers every bit after the first edge.
// Every interval goes through wrdec_filter() as in drive.c; the spike runs
// add sub-tick pulses like those seen on a //e (2026-12-22).

#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include "wrdec.h"

static int fails;

static const unsigned char nib[64] = {
    0x96,0x97,0x9a,0x9b,0x9d,0x9e,0x9f,0xa6,0xa7,0xab,0xac,0xad,0xae,0xaf,0xb2,0xb3,
    0xb4,0xb5,0xb6,0xb7,0xb9,0xba,0xbb,0xbc,0xbd,0xbe,0xbf,0xcb,0xcd,0xce,0xcf,0xd3,
    0xd6,0xd7,0xd9,0xda,0xdb,0xdc,0xdd,0xde,0xdf,0xe5,0xe6,0xe7,0xe9,0xea,0xeb,0xec,
    0xed,0xee,0xef,0xf2,0xf3,0xf4,0xf5,0xf6,0xf7,0xf9,0xfa,0xfb,0xfc,0xfd,0xfe,0xff };

#define MAXB 60000
static unsigned char bits[MAXB], got[MAXB];

int cmpu(const void *x, const void *y)
{
    uint32_t a = *(const uint32_t *)x, b = *(const uint32_t *)y;
    return a < b ? -1 : a > b;
}

static void run(double cell_us, double jitter_us, int nbytes, unsigned seed, int spikes)
{
    srand(seed);
    int n = 0;
    for (int i = 0; i < 40; i++)                        // 40 self-syncs
        for (int k = 0; k < 10; k++) bits[n++] = k < 8;
    for (int i = 0; i < nbytes; i++) {
        int b = nib[rand() % 64];
        for (int k = 7; k >= 0; k--) bits[n++] = (unsigned char)(b >> k & 1);
    }
    // Edge times in ticks of 1/75 us (the Pico's capture clock), plus, if
    // spikes, a pulse 1-3 ticks wide on a 4.000 us grid (our RDDATA) on
    // a random half of the read cells, as seen on a //e on 2026-12-22.
    static uint32_t ev[3 * MAXB];
    int ne = 0, first = -1;
    for (int i = 0; i < n; i++) {
        if (!bits[i]) continue;
        if (first < 0) first = i;
        double t = i * cell_us + ((rand() / (double)RAND_MAX) * 2 - 1) * jitter_us;
        ev[ne++] = (uint32_t)lround(t * 75 + 1000);
    }
    if (spikes) {
        double ph = (rand() / (double)RAND_MAX) * 4.0;
        for (double t = ph; t < n * cell_us && ne + 2 < 3 * MAXB; t += 4.0) {
            if (rand() & 1) continue;
            uint32_t a = (uint32_t)lround(t * 75 + 1000);
            ev[ne++] = a;
            ev[ne++] = a + 1 + (uint32_t)(rand() % 3);
        }
        qsort(ev, (size_t)ne, sizeof ev[0], cmpu);
        while (ev[0] < (uint32_t)lround(first * cell_us * 75 + 1000) - 40) { // drop spikes before the write
            for (int k = 1; k < ne; k++) ev[k - 1] = ev[k];
            ne--;
        }
    }
    wrdec_t d;
    wrdec_init(&d, 75);
    int m = 0;
    for (int e = 1; e <= ne; e++) {
        uint32_t iv;
        int ready = e < ne ? wrdec_filter(&d, ev[e] - ev[e - 1], &iv) : wrdec_flush(&d, &iv);
        if (!ready) continue;
        uint32_t c = wrdec_cells(&d, iv);
        for (uint32_t k = 0; k + 1 < c && m < MAXB; k++) got[m++] = 0;
        if (m < MAXB) got[m++] = 1;
    }
    int lastone = n - 1;
    while (!bits[lastone]) lastone--;           // zeros after the last 1 need the write's end
    int bad = 0, cmp = lastone - first;
    if (m < cmp) bad = cmp - m;
    for (int i = 0; i < cmp && i < m; i++)
        if (got[i] != bits[first + 1 + i]) bad++;
    if (m > cmp + 2) bad += m - cmp;
    printf("cell %.3f us, jitter +-%.2f us%s: %d bits, %d wrong, final estimate %.3f us\n",
           cell_us, jitter_us, spikes ? ", spikes" : "", cmp, bad, d.cell16 / 16.0 / 75);
    if (bad) fails++;
}

int main(void)
{
    double cells[] = { 3.85, 3.91, 3.93, 3.958, 4.0, 4.05 };
    for (int i = 0; i < 6; i++) {
        run(cells[i], 0.0, 6000, 1, 0);
        run(cells[i], 0.25, 6000, 2, 0);
        run(cells[i], 0.5, 6000, 3, 0);    // +-0.5 us per edge: 1 us worst-case interval error
        run(cells[i], 0.0, 6000, 4, 1);
        run(cells[i], 0.25, 6000, 5, 1);
    }
    printf("%s (%d failures)\n", fails ? "FAILED" : "all write-decode tests passed", fails);
    return fails != 0;
}
