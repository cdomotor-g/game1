/* A height map as few triangles as say the same thing (right-triangulated irregular network, after Evans, Kirkpatrick
   and Townsend 1997): every triangle halves until its long side's middle is within `err` of the map. Where `force` is
   set (the outline) it halves all the way down, so a front and a back made apart meet on the same edges.
   gcc -O3 -shared -fPIC mesh.c -o mesh.so -lm */
#include <math.h>
#include <stdlib.h>
static const float *H; static float *E; static int N; static int *O; static long K; static float ERR;
static void out(int ax, int ay, int bx, int by, int cx, int cy) {
  int mx = (ax + bx) >> 1, my = (ay + by) >> 1;
  if (abs(ax - cx) + abs(ay - cy) > 1 && E[my * N + mx] > ERR) { out(cx, cy, ax, ay, mx, my); out(bx, by, cx, cy, mx, my); }
  else { O[K++] = ay * N + ax; O[K++] = by * N + bx; O[K++] = cy * N + cx; }
}
long rtin(const float *h, const unsigned char *force, int n, float maxerr, int *o) {
  H = h; N = n; O = o; K = 0; ERR = maxerr; E = calloc((size_t)n * n, sizeof(float)); int t = n - 1; long tri = 2L * t * t - 2, par = tri - (long)t * t;
  for (long i = tri - 1; i >= 0; i--) {
    long id = i + 2; int ax = 0, ay = 0, bx = 0, by = 0, cx = 0, cy = 0;
    if (id & 1) bx = by = cx = t; else ax = ay = cy = t;
    while ((id >>= 1) > 1) { int mx = (ax + bx) >> 1, my = (ay + by) >> 1; if (id & 1) { bx = ax; by = ay; ax = cx; ay = cy; } else { ax = bx; ay = by; bx = cx; by = cy; } cx = mx; cy = my; }
    int mx = (ax + bx) >> 1, my = (ay + by) >> 1; size_t m = (size_t)my * n + mx;
    float e = fabsf((h[(size_t)ay * n + ax] + h[(size_t)by * n + bx]) / 2 - h[m]); if (force[m]) e = 1e9f; if (e > E[m]) E[m] = e;
    if (i < par) { size_t l = (size_t)((ay + cy) >> 1) * n + ((ax + cx) >> 1), r = (size_t)((by + cy) >> 1) * n + ((bx + cx) >> 1); if (E[l] > E[m]) E[m] = E[l]; if (E[r] > E[m]) E[m] = E[r]; }
  }
  out(0, 0, t, t, t, 0); out(t, t, 0, 0, 0, t); free(E); return K / 3;
}
