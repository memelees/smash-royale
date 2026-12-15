/* SPDX-License-Identifier: GPL-3.0-or-later */
#ifndef M3D_SONIC_RULES_H
#define M3D_SONIC_RULES_H
#include <math.h>

typedef struct {
    float x,y,z; /* Assisted world direction, unit length. */
    float score,distance;
} M3dSonicAim;

/* Sonic's ordinary miss travels forward and down at the same speed. Rank
 * enemies by distance from that unassisted endpoint, rather than proximity
 * to Sonic. A 20-degree acquisition cone cannot pull a dash sideways or
 * backwards; the actual correction is limited to 12 degrees in full 3D. */
static int m3d_sonic_aim(float dx,float dy,float dz,float fx,float fz,
                        float miss_speed,int ticks,float range,M3dSonicAim* aim)
{
    const float inverse_sqrt_two=.7071067811865475f;
    const float acquisition_cos=.9396926207859084f; /* 20 degrees */
    const float maximum_turn=.2094395102393195f; /* 12 degrees */
    float distance=sqrtf(dx*dx+dy*dy+dz*dz),forward=hypotf(fx,fz);
    if(!isfinite(distance)||!isfinite(forward)||distance<1||distance>range||
       forward<.0001f||!isfinite(miss_speed)||miss_speed<=0||ticks<=0)return 0;
    fx/=forward;fz/=forward;
    float bx=fx*inverse_sqrt_two,by=-inverse_sqrt_two,bz=fz*inverse_sqrt_two;
    float tx=dx/distance,ty=dy/distance,tz=dz/distance;
    float dot=bx*tx+by*ty+bz*tz;
    if(dot<acquisition_cos)return 0;
    dot=fminf(1,dot);
    float angle=acosf(dot);
    if(angle>maximum_turn) {
        float side=sinf(angle),a=sinf(angle-maximum_turn)/side,b=sinf(maximum_turn)/side;
        tx=a*bx+b*tx;ty=a*by+b*ty;tz=a*bz+b*tz;
    }
    float ex=dx-fx*miss_speed*ticks,ey=dy+miss_speed*ticks,ez=dz-fz*miss_speed*ticks;
    *aim=(M3dSonicAim){tx,ty,tz,ex*ex+ey*ey+ez*ez,distance};
    return 1;
}
#endif
