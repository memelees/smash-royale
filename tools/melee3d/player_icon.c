/* Draws the Smash Royale icon: a gold coin with a crown, ray-marched from a
 * few shapes so it stays sharp at every size. player_icon.py runs it.
 *
 * The same program draws the two discs shown in the setup windows.
 *
 *     player_icon SIZE coin|tile|empty|melee|sunshine > raw-rgba
 */
#include <math.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct { float x, y, z; } V;
static V v(float x, float y, float z) { return (V){x, y, z}; }
static V add(V a, V b) { return v(a.x + b.x, a.y + b.y, a.z + b.z); }
static V sub(V a, V b) { return v(a.x - b.x, a.y - b.y, a.z - b.z); }
static V mul(V a, float s) { return v(a.x * s, a.y * s, a.z * s); }
static V tint(V a, V b) { return v(a.x * b.x, a.y * b.y, a.z * b.z); }
static float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static V unit(V a) { return mul(a, 1 / sqrtf(dot(a, a) + 1e-12f)); }
static float clampf(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
static float step_smooth(float a, float b, float x) { x = clampf((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }
static float mix(float a, float b, float t) { return a + (b - a) * t; }
static V blend(V a, V b, float t) { return add(mul(a, 1 - t), mul(b, t)); }

static int size, tile, simple, disc; /* disc: 1 empty slot, 2 Melee, 3 Sunshine */
static float *image; /* premultiplied linear RGBA */

/* --- Shape -------------------------------------------------------------- */

enum { RADIUS_FACE = 80, THICK = 17 }; /* hundredths of the coin's radius */

static float crown(float x, float y) {
    /* Half of a five-point crown, mirrored. */
    static const float p[][2] = {{0, -.40f}, {.50f, -.40f}, {.60f, .17f}, {.315f, -.045f}, {0, .40f}};
    x = fabsf(x);
    float best = 9, inside = 1;
    const int n = 5;
    for (int i = 0; i < n; i++) {
        const float *a = p[i], *b = p[(i + 1) % n];
        float ex = b[0] - a[0], ey = b[1] - a[1], wx = x - a[0], wy = y - a[1];
        if (i != n - 1) { /* the axis of symmetry is not an edge */
            float t = clampf((wx * ex + wy * ey) / (ex * ex + ey * ey), 0, 1);
            best = fminf(best, hypotf(wx - ex * t, wy - ey * t));
        }
        int c1 = y >= a[1], c2 = y < b[1], c3 = ex * wy > ey * wx;
        if ((c1 && c2 && c3) || (!c1 && !c2 && !c3)) inside = -inside;
    }
    float d = inside < 0 ? -best : best;
    d = fminf(d, hypotf(x - .62f, y - .215f) - .075f);
    d = fminf(d, hypotf(x, y - .455f) - .085f);
    if (!simple) d = fmaxf(d, .022f - fabsf(y + .255f)); /* the line above the band */
    return d - .012f;
}

typedef struct { float d; int part; } Hit; /* 0 rim, 1 face, 2 crown */

static Hit scene(V p) {
    float r = hypotf(p.x, p.y), half = THICK / 100.f, face = RADIUS_FACE / 100.f;
    if (simple) face = .85f;
    /* Solid coin with rounded edges. */
    float dx = r - 1 + .035f, dz = fabsf(p.z) - half + .035f;
    float body = fminf(fmaxf(dx, dz), 0) + hypotf(fmaxf(dx, 0), fmaxf(dz, 0)) - .035f;
    /* Recess for the dark face, with a sloped wall. */
    float depth = half - .06f;
    float recess = fmaxf((r - face) * .8f - (p.z - half) * .5f, depth - p.z);
    Hit hit = {fmaxf(body, -recess), 0};
    if (r < face - .01f && p.z < depth + .004f && p.z > 0) hit.part = 1;
    float c = crown(p.x / .92f, (p.y + .02f) / .92f) * .92f;
    float top = p.z - (half + .015f), bevel = .035f;
    float a = fmaxf(c + bevel, 0), b = fmaxf(top + bevel, 0);
    float emblem = fminf(fmaxf(c + bevel, top + bevel), 0) + hypotf(a, b) - bevel;
    emblem = fmaxf(emblem, depth - .02f - p.z);
    if (emblem < hit.d) hit = (Hit){emblem, 2};
    return hit;
}

static V normal(V p) {
    const float e = .0012f;
    return unit(v(scene(v(p.x + e, p.y, p.z)).d - scene(v(p.x - e, p.y, p.z)).d,
                  scene(v(p.x, p.y + e, p.z)).d - scene(v(p.x, p.y - e, p.z)).d,
                  scene(v(p.x, p.y, p.z + e)).d - scene(v(p.x, p.y, p.z - e)).d));
}

static float march(V o, V d, float limit) {
    float t = 0;
    for (int i = 0; i < 160 && t < limit; i++) {
        float h = scene(add(o, mul(d, t))).d;
        if (h < .0004f) return t;
        t += h * .85f;
    }
    return -1;
}

/* --- Light --------------------------------------------------------------- */

static float noise(unsigned n) {
    n = (n << 13) ^ n;
    return 1 - ((n * (n * n * 15731u + 789221u) + 1376312589u) & 0x7fffffffu) / 1073741824.f;
}
static float noise1(float x) {
    float f = floorf(x), t = x - f;
    t = t * t * (3 - 2 * t);
    return mix(noise((unsigned)(int)f), noise((unsigned)(int)f + 1), t);
}

/* A dark studio with a large soft light above and two strips at the sides. */
static V studio(V d) {
    float up = d.y, side = atan2f(d.x, d.z);
    V sky = blend(v(.035f, .035f, .05f), v(.30f, .32f, .38f), step_smooth(-.3f, 1, up));
    float top = step_smooth(.42f, .78f, up) * step_smooth(1.9f, .6f, fabsf(side + .35f));
    float key = step_smooth(.34f, .10f, fabsf(side + .95f)) * step_smooth(-.65f, -.2f, up) * step_smooth(1, .7f, up);
    float rim = step_smooth(.30f, .05f, fabsf(side - 1.55f)) * step_smooth(-.85f, -.4f, up);
    float low = step_smooth(-.35f, -.8f, up) * .35f;
    V c = add(sky, mul(v(1, .97f, .92f), 2.9f * top + 2.7f * key));
    return add(c, add(mul(v(1, .86f, .68f), 1.5f * rim), mul(v(1, .72f, .42f), low)));
}

static V shade(V o, V d, unsigned *seed) {
    float t = march(o, d, 8);
    V p = add(o, mul(d, t));
    int part = scene(p).part;
    V n = normal(p), gold = v(1.f, .66f, .20f);
    float r = hypotf(p.x, p.y), j1 = noise((*seed)++), j2 = noise((*seed)++), j3 = noise((*seed)++);
    float occlusion = 1;
    for (int i = 1; i <= 4; i++) occlusion -= (i * .05f - scene(add(p, mul(n, i * .05f))).d) * (1.8f / i);
    occlusion = clampf(occlusion, .15f, 1);
    V light = unit(v(-.55f, .75f, .75f));
    float shadow = march(add(p, mul(n, .01f)), light, 3) < 0 ? 1 : .25f;
    float rough = .07f;
    if (part == 1) {
        V base = blend(v(.016f, .018f, .030f), v(.040f, .044f, .068f), step_smooth(-.8f, .8f, p.y - p.x * .4f));
        V half = unit(sub(light, d));
        float shine = powf(fmaxf(dot(n, half), 0), 28) * .10f;
        V c = add(mul(base, .35f + 1.1f * shadow * fmaxf(dot(n, light), 0)), mul(v(1, .9f, .75f), shine * shadow));
        /* Warm light thrown by the crown onto the face around it. */
        float near = crown(p.x / .92f, (p.y + .02f) / .92f);
        c = add(c, mul(v(1, .52f, .12f), .20f * expf(-fmaxf(near, 0) * 13)));
        return mul(c, occlusion);
    }
    if (part == 0) {
        int front = n.z > .7f;
        float brushed = front ? noise1(r * 150) : noise1(p.z * 300) * .6f;
        /* A gently domed ring catches the light differently all the way round. */
        float dome = front && r > .8f ? (r - .905f) * 4.2f : 0;
        n = unit(add(n, mul(front ? v(p.x / r, p.y / r, 0) : v(0, 0, 1), dome + brushed * .014f)));
        rough = .09f;
    }
    if (part == 2 && n.z > .8f) n = unit(add(n, v(p.x * .30f + .05f, p.y * .55f + .10f, 0)));
    n = unit(add(n, mul(v(j1, j2, j3), rough)));
    V reflected = sub(d, mul(n, 2 * dot(d, n)));
    float facing = clampf(-dot(d, n), 0, 1), fresnel = powf(1 - facing, 5);
    V c = tint(studio(reflected), blend(gold, v(1, .95f, .85f), fresnel));
    c = add(mul(c, .25f + .75f * occlusion), mul(gold, .05f + .16f * shadow * fmaxf(dot(n, light), 0)));
    if (part == 2) c = add(mul(c, .80f), mul(v(1, .56f, .11f), .40f + .26f * step_smooth(-.4f, .5f, p.y)));
    return c;
}

/* --- Picture ------------------------------------------------------------- */

static float corner(float x, float y, float radius) { /* superellipse, like other Mac icons */
    return powf(powf(fabsf(x) / radius, 5) + powf(fabsf(y) / radius, 5), .2f) - 1;
}

static void pixel(int px, int py, int samples) {
    float *out = image + 4 * (py * size + px);
    unsigned seed = (unsigned)(px * 7919 + py * 104729 + 17);
    float scale = tile ? .57f : .93f, yaw = simple ? .10f : .50f, pitch = simple ? 0 : .16f;
    if (tile && simple) scale = .66f;
    float ca = cosf(yaw), sa = sinf(yaw), cb = cosf(pitch), sb = sinf(pitch);
    V sum = v(0, 0, 0);
    float cover = 0;
    for (int s = 0; s < samples * samples; s++) {
        float fx = (s % samples + .5f + .45f * noise(seed++)) / samples, fy = (s / samples + .5f + .45f * noise(seed++)) / samples;
        float x = 2 * (px + fx) / size - 1, y = 1 - 2 * (py + fy) / size;
        V c = v(0, 0, 0);
        float a = 0;
        if (tile) {
            float edge = corner(x, y, .805f);
            if (edge < 0) {
                float up = (y + .8f) / 1.6f;
                c = blend(v(.006f, .007f, .016f), v(.040f, .050f, .100f), up * up * .55f + up * .45f);
                c = add(c, mul(v(.35f, .17f, .04f), .22f * expf(-3.2f * (x * x + (y + .05f) * (y + .05f)))));
                c = add(c, mul(v(.5f, .55f, .7f), .10f * step_smooth(-.018f, 0, edge) * step_smooth(-.2f, .9f, y)));
                a = 1;
            } else { /* soft shadow beneath the tile */
                float d = corner(x, y + .022f, .805f);
                a = .36f * powf(clampf(1 - d / .085f, 0, 1), 2);
            }
        }
        /* Orthographic view of the turned coin. */
        float shift = simple ? 0 : -.045f;
        V o = v((x - shift * scale) / scale, y / scale, 4), d = v(0, 0, -1);
        if (fabsf(o.x) < 1.25f && fabsf(o.y) < 1.15f) {
            V q = v(o.x, o.y * cb + o.z * sb, -o.y * sb + o.z * cb), e = v(0, d.z * sb, d.z * cb);
            q = v(q.x * ca + q.z * sa, q.y, -q.x * sa + q.z * ca);
            e = v(e.x * ca + e.z * sa, e.y, -e.x * sa + e.z * ca);
            if (march(q, e, 8) > 0) { c = shade(q, e, &seed); a = 1; }
        }
        sum = add(sum, mul(c, a));
        cover += a;
    }
    float w = 1.f / (samples * samples);
    out[0] = sum.x * w; out[1] = sum.y * w; out[2] = sum.z * w; out[3] = cover * w;
}

/* A plain mini disc seen from above: no artwork, just colour and a sheen. */
static void disc_pixel(int px, int py, int samples) {
    float *out = image + 4 * (py * size + px);
    V sum = v(0, 0, 0);
    float cover = 0;
    for (int s = 0; s < samples * samples; s++) {
        float x = 2 * (px + (s % samples + .5f) / samples) / size - 1, y = 1 - 2 * (py + (s / samples + .5f) / samples) / size;
        float r = hypotf(x, y) / .97f, angle = atan2f(y, x), a;
        V c;
        if (r > 1 || r < .13f) continue;
        if (disc == 1) { /* grey with a dashed edge: something belongs here */
            float dash = sinf(angle * 22) > -.25f;
            a = r > .955f ? .55f * dash : r < .165f ? .45f : .10f;
            c = v(.22f, .23f, .27f);
        } else {
            float sheen = powf(.5f + .5f * cosf(2 * (angle - 2.2f)), 6) * .34f + powf(.5f + .5f * cosf(2 * (angle - .6f)), 16) * .16f;
            float up = .5f + .5f * (y * .85f - x * .35f);
            c = disc == 2 ? blend(v(.075f, .010f, .035f), v(.80f, .085f, .030f), up)
                          : blend(v(.010f, .23f, .46f), v(1.f, .56f, .055f), step_smooth(.18f, .82f, up));
            if (r < .30f) c = v(.50f, .51f, .55f);
            if (r < .30f && r > .285f) c = mul(c, .45f);
            if (r > .965f) c = blend(c, v(.8f, .8f, .85f), .45f);
            c = add(c, mul(v(1, 1, 1), sheen * (r < .30f ? .6f : 1)));
            a = 1;
        }
        sum = add(sum, mul(c, a));
        cover += a;
    }
    float w = 1.f / (samples * samples);
    out[0] = sum.x * w; out[1] = sum.y * w; out[2] = sum.z * w; out[3] = cover * w;
}

static int next_row;
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static void *rows(void *samples) {
    for (;;) {
        pthread_mutex_lock(&lock);
        int y = next_row++;
        pthread_mutex_unlock(&lock);
        if (y >= size) return NULL;
        for (int x = 0; x < size; x++) (disc ? disc_pixel : pixel)(x, y, *(int *)samples);
    }
}

static float tone(float x) { x = fmaxf(x, 0); return x < .55f ? x : .55f + .45f * (1 - expf(-(x - .55f) / .45f)); }
static unsigned char encode(float x) { x = clampf(x, 0, 1); return (unsigned char)(255 * (x <= .0031308f ? 12.92f * x : 1.055f * powf(x, 1 / 2.4f) - .055f) + .5f); }

int main(int argc, char **argv) {
    if (argc != 3) return 1;
    size = atoi(argv[1]);
    tile = !strcmp(argv[2], "tile");
    simple = size <= 48;
    disc = !strcmp(argv[2], "empty") ? 1 : !strcmp(argv[2], "melee") ? 2 : !strcmp(argv[2], "sunshine") ? 3 : 0;
    image = calloc((size_t)size * size * 4, sizeof *image);
    int samples = size <= 64 ? 12 : size <= 256 ? 8 : 5;
    pthread_t threads[8];
    for (int i = 0; i < 8; i++) pthread_create(&threads[i], NULL, rows, &samples);
    for (int i = 0; i < 8; i++) pthread_join(threads[i], NULL);
    for (int i = 0; i < size * size; i++) {
        float *p = image + 4 * i, a = fmaxf(p[3], 1e-6f);
        unsigned char out[4] = {encode(tone(p[0] / a)), encode(tone(p[1] / a)), encode(tone(p[2] / a)), (unsigned char)(255 * clampf(p[3], 0, 1) + .5f)};
        fwrite(out, 1, 4, stdout);
    }
    return 0;
}
