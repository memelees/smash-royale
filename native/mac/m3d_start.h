#ifndef M3D_START_H
#define M3D_START_H

/* Starting the engine's own file, for example after keeping the running game
 * in the Dock, skips the launcher that supplies the player's discs and
 * settings. Open the launcher instead and return nonzero, so this copy ends. */
int m3d_start_launcher(void);

#endif
