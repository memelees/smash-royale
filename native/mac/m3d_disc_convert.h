/* SPDX-License-Identifier: GPL-3.0-or-later */
#ifndef M3D_DISC_CONVERT_H
#define M3D_DISC_CONVERT_H
/* melee --convert-disc INPUT OUTPUT: write any disc image nod can read (RVZ,
 * WIA, GCZ, CISO, WBFS, TGC, ISO) as a plain ISO. Used by setup; opens no
 * window. Returns a process exit code. */
int m3d_disc_convert(const char* input, const char* output);
#endif
