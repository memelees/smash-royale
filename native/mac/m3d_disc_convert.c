/* SPDX-License-Identifier: GPL-3.0-or-later
 * Setup's disc converter. See m3d_disc_convert.h. */
#include "m3d_disc_convert.h"

#include <SDL3/SDL_iostream.h>
#include <SDL3/SDL_stdinc.h>
#include <nod.h>
#include <stdio.h>

enum { CONVERT_OK = 0, CONVERT_UNREADABLE = 3, CONVERT_WRITE_FAILED = 4 };
#define CONVERT_CHUNK (4u * 1024u * 1024u)
/* A GameCube disc holds 1.46 GB. Refuse anything that claims to be larger than
 * a dual-layer Wii disc instead of filling the player's drive. */
#define CONVERT_LIMIT (9ull * 1024ull * 1024ull * 1024ull)

static int fail(int code, const char* message) {
    const char* detail = code == CONVERT_UNREADABLE ? nod_error_message() : SDL_GetError();
    fprintf(stdout, "M3D DISC FAIL code=%d %s%s%s\n", code, message, detail && *detail ? ": " : "",
        detail ? detail : "");
    fflush(stdout);
    return code;
}

int m3d_disc_convert(const char* input, const char* output) {
    const NodDiscOptions options = {.preloader_threads = 4};
    NodHandle* disc = NULL;
    if (nod_disc_open(input, &options, &disc) != NOD_RESULT_OK || disc == NULL)
        return fail(CONVERT_UNREADABLE, "not a readable disc image");
    NodDiscHeader header;
    const uint64_t total = nod_disc_size(disc);
    if (nod_disc_header(disc, &header) != NOD_RESULT_OK || total < sizeof header || total > CONVERT_LIMIT) {
        nod_free(disc);
        return fail(CONVERT_UNREADABLE, "unexpected disc contents");
    }
    fprintf(stdout, "M3D DISC id=%.6s number=%u version=%u size=%llu\n", header.game_id,
        (unsigned)header.disc_num, (unsigned)header.disc_version, (unsigned long long)total);
    fflush(stdout);
    int code = CONVERT_OK;
    unsigned reported = 0;
    uint64_t done = 0;
    uint8_t* buffer = SDL_malloc(CONVERT_CHUNK);
    SDL_IOStream* out = buffer ? SDL_IOFromFile(output, "wb") : NULL;
    if (out == NULL)
        code = fail(CONVERT_WRITE_FAILED, "cannot create the converted image");
    while (code == CONVERT_OK && done < total) {
        const uint64_t left = total - done;
        const int64_t read = nod_read(disc, buffer, left < CONVERT_CHUNK ? (size_t)left : CONVERT_CHUNK);
        if (read <= 0) {
            code = fail(CONVERT_UNREADABLE, "the image is damaged or incomplete");
        } else if (SDL_WriteIO(out, buffer, (size_t)read) != (size_t)read) {
            code = fail(CONVERT_WRITE_FAILED, "cannot write the converted image");
        } else {
            done += (uint64_t)read;
            const unsigned percent = (unsigned)(done * 100 / total);
            if (percent != reported) {
                reported = percent;
                fprintf(stdout, "M3D DISC PROGRESS %u\n", percent);
                fflush(stdout);
            }
        }
    }
    /* Closing flushes, so a full disk can still surface here. */
    if (out != NULL && !SDL_CloseIO(out) && code == CONVERT_OK)
        code = fail(CONVERT_WRITE_FAILED, "cannot finish the converted image");
    SDL_free(buffer);
    nod_free(disc);
    if (code == CONVERT_OK) {
        fprintf(stdout, "M3D DISC DONE size=%llu\n", (unsigned long long)done);
        fflush(stdout);
    }
    return code;
}
