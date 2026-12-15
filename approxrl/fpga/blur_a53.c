/* The blur of apps.smooth16 in software, for the A53 cores of the board
 * (board_trace.py compiles it there with gcc -O3): the 8-bit image padded
 * by two pixels on every side, each pixel scaled to 16 bits (x 257) as the
 * engines do, the 25 coefficients given at run time, exact products summed
 * in 32 bits (the largest sum is 65535 * 65280), the sum divided by
 * DIVISOR and clipped to 8 bits.  The rows are split over `threads`
 * threads. */
#include <stdint.h>

#ifndef DIVISOR
#error "compile with -DDIVISOR=<the divisor of the blur>"
#endif

void blur(const uint8_t *p, const uint32_t *coef, uint8_t *out, int h, int w,
          int threads)
{
    const int wp = w + 4;
#pragma omp parallel for num_threads(threads) schedule(static)
    for (int y = 0; y < h; y++) {
        uint32_t acc[w];
        for (int x = 0; x < w; x++)
            acc[x] = 0;
        for (int dy = 0; dy < 5; dy++)
            for (int dx = 0; dx < 5; dx++) {
                const uint32_t c = coef[5 * dy + dx];
                const uint8_t *r = p + (y + dy) * wp + dx;
                for (int x = 0; x < w; x++)
                    acc[x] += c * (r[x] * 257u);
            }
        for (int x = 0; x < w; x++) {
            const uint32_t v = acc[x] / DIVISOR;
            out[y * w + x] = v > 255 ? 255 : (uint8_t)v;
        }
    }
}
