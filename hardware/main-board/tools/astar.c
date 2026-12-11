/* Grid A* for single-sided boards with wire jumpers.
   Layer 0 = F.Cu tracks (8 directions, bend penalties, no U-turns / 135 deg turns).
   Layer 1 = jumper wire on the component side: straight line only, entered/left at via cells.
   State = (layer*N + cell)*9 + dir, dir 8 = "no direction yet". */
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

typedef struct { float f; int s; } HN;
static HN *heap = 0; static int hn = 0, hcap = 0;
static void hpush(float f, int s) {
    if (hn >= hcap) { hcap = hcap ? hcap * 2 : 1 << 16; heap = realloc(heap, hcap * sizeof(HN)); }
    int i = hn++;
    while (i > 0) { int p = (i - 1) / 2; if (heap[p].f <= f) break; heap[i] = heap[p]; i = p; }
    heap[i].f = f; heap[i].s = s;
}
static HN hpop(void) {
    HN top = heap[0]; HN last = heap[--hn]; int i = 0;
    for (;;) {
        int l = 2 * i + 1; if (l >= hn) break;
        int r = l + 1; int c = (r < hn && heap[r].f < heap[l].f) ? r : l;
        if (heap[c].f >= last.f) break;
        heap[i] = heap[c]; i = c;
    }
    heap[i] = last; return top;
}
static const int DX[8] = {1, 1, 0, -1, -1, -1, 0, 1};
static const int DY[8] = {0, 1, 1, 1, 0, -1, -1, -1};

static int W_, bx0_, by0_, bx1_, by1_;
static inline float heur(int c) {
    int x = c % W_, y = c / W_;
    int dx = x < bx0_ ? bx0_ - x : (x > bx1_ ? x - bx1_ : 0);
    int dy = y < by0_ ? by0_ - y : (y > by1_ ? y - by1_ : 0);
    int mn = dx < dy ? dx : dy, mx = dx < dy ? dy : dx;
    return (float)(mx - mn) + 1.41421356f * (float)mn;
}

int route(int W, int H, const uint8_t *freeF, const uint8_t *freeB, const uint8_t *viaOK,
          const float *costF, const uint8_t *src, const uint8_t *dst,
          int bx0, int by0, int bx1, int by1,
          float b45, float b90, float viacost, float bmult, int maxexp,
          int *out, int maxout)
{
    int N = W * H; long S = 2L * N * 9;
    float *g = malloc(S * sizeof(float)); int *par = malloc(S * sizeof(int)); uint8_t *closed = calloc(S, 1);
    for (long i = 0; i < S; i++) g[i] = 1e30f;
    W_ = W; bx0_ = bx0; by0_ = by0; bx1_ = bx1; by1_ = by1; hn = 0;
    for (int c = 0; c < N; c++) if (src[c]) { int s = c * 9 + 8; g[s] = 0; par[s] = -1; hpush(heur(c), s); }
    int found = -1, nexp = 0;
    while (hn > 0) {
        HN t = hpop(); int s = t.s;
        if (closed[s]) continue; closed[s] = 1;
        if (++nexp > maxexp) break;
        int dir = s % 9, lc = s / 9, layer = lc / N, c = lc % N, x = c % W, y = c / W;
        float gs = g[s];
        if (layer == 0 && dst[c]) { found = s; break; }
        if (viaOK[c]) {                                   /* change layer through a jumper hole */
            int s2 = ((1 - layer) * N + c) * 9 + 8; float g2 = gs + viacost;
            if (!closed[s2] && g2 < g[s2]) { g[s2] = g2; par[s2] = s; hpush(g2 + heur(c), s2); }
        }
        for (int d = 0; d < 8; d++) {
            if (layer == 1 && dir != 8 && d != dir) continue;      /* jumper wires stay straight */
            int nx = x + DX[d], ny = y + DY[d];
            if (nx < 0 || ny < 0 || nx >= W || ny >= H) continue;
            int c2 = ny * W + nx; float step = (d & 1) ? 1.41421356f : 1.0f, g2;
            if (layer == 0) {
                if (!freeF[c2]) continue;
                g2 = gs + step * (1.0f + costF[c2]);
                if (dir != 8 && d != dir) {
                    int dd = abs(d - dir); if (dd > 4) dd = 8 - dd;
                    if (dd == 1) g2 += b45; else if (dd == 2) g2 += b90; else continue;
                }
            } else {
                if (!freeB[c2]) continue;
                g2 = gs + step * bmult;
            }
            int s2 = (layer * N + c2) * 9 + d;
            if (closed[s2] || g2 >= g[s2]) continue;
            g[s2] = g2; par[s2] = s; hpush(g2 + heur(c2), s2);
        }
    }
    int n = 0;
    if (found >= 0) { int s = found; while (s >= 0 && n < maxout) { out[n++] = s / 9; s = par[s]; } }
    free(g); free(par); free(closed);
    return found >= 0 ? n : -1;
}
