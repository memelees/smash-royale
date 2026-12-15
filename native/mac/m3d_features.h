/* SPDX-License-Identifier: GPL-3.0-or-later */
#ifndef M3D_FEATURES_H
#define M3D_FEATURES_H
/* Release capabilities. Deliberately not overridable by environment variables. */
#define M3D_THEATER_ENABLED 0
/* Spatial play keeps the simulation fixes formerly enabled incidentally by
 * automatic recording. This neither starts a recorder nor enables netplay;
 * unmodified retail offline play keeps its original policy. */
static inline int m3d_gameplay_deterministic(const char* spatial,int online,int recording,int synctest)
{
    return online || recording || synctest ||
           (spatial && spatial[0]=='1' && spatial[1]=='\0');
}
#endif
