/* Generated typed contracts, from native declarations and original module relocations. */
#include "m3d_native_calls.h"
#include <dolphin/gx.h>
#include <dolphin/gx/GXCull.h>
#include <dolphin/gx/GXGeometry.h>
#include <dolphin/gx/GXLighting.h>
#include <dolphin/gx/GXPixel.h>
#include <dolphin/gx/GXTev.h>
#include <dolphin/gx/GXTransform.h>
#include <melee/db/db.h>
#include <melee/ef/eflib.h>
#include <melee/ft/fighter.h>
#include <melee/ft/ft_0819.h>
#include <melee/ft/ft_081B.h>
#include <melee/ft/ft_084E.h>
#include <melee/ft/ft_0877.h>
#include <melee/ft/ft_0881.h>
#include <melee/ft/ft_0892.h>
#include <melee/ft/ft_0BF0.h>
#include <melee/ft/ftanim.h>
#include <melee/ft/ftcliffcommon.h>
#include <melee/ft/ftcmdscript.h>
#include <melee/ft/ftcolanim.h>
#include <melee/ft/ftcoll.h>
#include <melee/ft/ftcommon.h>
#include <melee/ft/ftdata.h>
#include <melee/ft/ftparts.h>
#include <melee/ft/ftwalkcommon.h>
#include <melee/ft/ftwalljump.h>
#include <melee/ft/kinds/ftCommon/ftCo_0A01.h>
#include <melee/ft/kinds/ftCommon/ftCo_AirCatch.h>
#include <melee/ft/kinds/ftCommon/ftCo_Attack100.h>
#include <melee/ft/kinds/ftCommon/ftCo_AttackAir.h>
#include <melee/ft/kinds/ftCommon/ftCo_CaptureCut.h>
#include <melee/ft/kinds/ftCommon/ftCo_CaptureWaitKirby.h>
#include <melee/ft/kinds/ftCommon/ftCo_CliffJump.h>
#include <melee/ft/kinds/ftCommon/ftCo_Damage.h>
#include <melee/ft/kinds/ftCommon/ftCo_DamageFall.h>
#include <melee/ft/kinds/ftCommon/ftCo_DownBound.h>
#include <melee/ft/kinds/ftCommon/ftCo_Fall.h>
#include <melee/ft/kinds/ftCommon/ftCo_FallAerial.h>
#include <melee/ft/kinds/ftCommon/ftCo_FallSpecial.h>
#include <melee/ft/kinds/ftCommon/ftCo_Jump.h>
#include <melee/ft/kinds/ftCommon/ftCo_JumpAerial.h>
#include <melee/ft/kinds/ftCommon/ftCo_KneeBend.h>
#include <melee/ft/kinds/ftCommon/ftCo_Landing.h>
#include <melee/ft/kinds/ftCommon/ftCo_Lift.h>
#include <melee/ft/kinds/ftCommon/ftCo_Pass.h>
#include <melee/ft/kinds/ftCommon/ftCo_StopWall.h>
#include <melee/ft/kinds/ftCommon/ftCo_Throw.h>
#include <melee/ft/kinds/ftCommon/ftCo_Thrown.h>
#include <melee/ft/kinds/ftCommon/ftCo_Turn.h>
#include <melee/ft/kinds/ftCommon/ftCo_Wait.h>
#include <melee/ft/kinds/ftCommon/ftpickupitem.h>
#include <melee/ft/kinds/ftFox/ftfoxappeals.h>
#include <melee/ft/kinds/ftFox/ftfoxspecialn.h>
#include <melee/ft/kinds/ftFox/ftfoxspecials.h>
#include <melee/ft/kinds/ftKirby/ftkirby.h>
#include <melee/gm/gmvs.h>
#include <melee/gr/grlast.h>
#include <melee/gr/ground.h>
#include <melee/gr/stage.h>
#include <melee/it/it_26B1.h>
#include <melee/it/it_2725.h>
#include <melee/it/itcoll.h>
#include <melee/it/item.h>
#include <melee/it/itgroundcoll.h>
#include <melee/it/ithitbox.h>
#include <melee/it/itmaplib.h>
#include <melee/it/kinds/it_2F28.h>
#include <melee/it/kinds/itfoxlaser.h>
#include <melee/it/kinds/itkirby_2F23.h>
#include <melee/it/kinds/itnesspkflash.h>
#include <melee/it/kinds/itnesspkthunderball.h>
#include <melee/it/kinds/itnesspkthundertrail.h>
#include <melee/lb/lb_00B0.h>
#include <melee/lb/lbanim.h>
#include <melee/mp/mpcoll.h>
#include <melee/mp/mplib.h>
#include <melee/pl/player.h>
#include <melee/pl/plbonuslib.h>
#include <sysdolphin/baselib/aobj.h>
#include <sysdolphin/baselib/cobj.h>
#include <sysdolphin/baselib/displayfunc.h>
#include <sysdolphin/baselib/gobj.h>
#include <sysdolphin/baselib/gobjgxlink.h>
#include <sysdolphin/baselib/jobj.h>
#include <sysdolphin/baselib/pobj.h>
#include <sysdolphin/baselib/random.h>
#include <sysdolphin/baselib/state.h>
#include <sysdolphin/baselib/tev.h>
void m3d_bind_engine(void)
{
    /* lb_8000C1C0: checked against melee/lb/lb_00B0.h. */
    { const struct M3dNativeCall call={0x8000c1c0,(void(*)(void))lb_8000C1C0,M3D_VOID,2,
        {M3D_OBJECT,M3D_OBJECT},{-1,-1},{3,3},0}; m3d_native_register(&call); }
    /* lb_8000C2F8: checked against melee/lb/lb_00B0.h. */
    { const struct M3dNativeCall call={0x8000c2f8,(void(*)(void))lb_8000C2F8,M3D_VOID,2,
        {M3D_OBJECT,M3D_OBJECT},{-1,-1},{3,3},0}; m3d_native_register(&call); }
    /* lb_8000C390: checked against melee/lb/lb_00B0.h. */
    { const struct M3dNativeCall call={0x8000c390,(void(*)(void))lb_8000C390,M3D_VOID,1,
        {M3D_OBJECT},{-1},{3},0}; m3d_native_register(&call); }
    /* lbAnim_8001E8F8: checked against melee/lb/lbanim.h. */
    { const struct M3dNativeCall call={0x8001e8f8,(void(*)(void))lbAnim_8001E8F8,M3D_F32,1,
        {M3D_OBJECT},{-1},{4},0}; m3d_native_register(&call); }
    /* Player_GetPlayerCharacter: checked against melee/pl/player.h. */
    { const struct M3dNativeCall call={0x80032330,(void(*)(void))Player_GetPlayerCharacter,M3D_I32,1,
        {M3D_I32},{-1},{0},0}; m3d_native_register(&call); }
    /* Player_GetPlayerSlotType: checked against melee/pl/player.h. */
    { const struct M3dNativeCall call={0x8003241c,(void(*)(void))Player_GetPlayerSlotType,M3D_I32,1,
        {M3D_I32},{-1},{0},0}; m3d_native_register(&call); }
    /* Player_GetTeam: checked against melee/pl/player.h. */
    { const struct M3dNativeCall call={0x80033370,(void(*)(void))Player_GetTeam,M3D_I32,1,
        {M3D_I32},{-1},{0},0}; m3d_native_register(&call); }
    /* Player_GetHandicap: checked against melee/pl/player.h. */
    { const struct M3dNativeCall call={0x80033798,(void(*)(void))Player_GetHandicap,M3D_I32,1,
        {M3D_I32},{-1},{0},0}; m3d_native_register(&call); }
    /* Player_GetAttackRatio: checked against melee/pl/player.h. */
    { const struct M3dNativeCall call={0x800338f4,(void(*)(void))Player_GetAttackRatio,M3D_F32,1,
        {M3D_I32},{-1},{0},0}; m3d_native_register(&call); }
    /* Player_GetDefenseRatio: checked against melee/pl/player.h. */
    { const struct M3dNativeCall call={0x800339e0,(void(*)(void))Player_GetDefenseRatio,M3D_F32,1,
        {M3D_I32},{-1},{0},0}; m3d_native_register(&call); }
    /* Player_80033BB8: checked against melee/pl/player.h. */
    { const struct M3dNativeCall call={0x80033bb8,(void(*)(void))Player_80033BB8,M3D_I32,1,
        {M3D_I32},{-1},{0},0}; m3d_native_register(&call); }
    /* Player_GetEntity: checked against melee/pl/player.h. */
    { const struct M3dNativeCall call={0x80034110,(void(*)(void))Player_GetEntity,M3D_OBJECT,1,
        {M3D_I32},{-1},{0},1}; m3d_native_register(&call); }
    /* Player_SetHPByIndex: checked against melee/pl/player.h. */
    { const struct M3dNativeCall call={0x80034418,(void(*)(void))Player_SetHPByIndex,M3D_VOID,3,
        {M3D_I32,M3D_I32,M3D_I32},{-1,-1,-1},{0,0,0},0}; m3d_native_register(&call); }
    /* fn_8003E998: checked against melee/pl/plbonuslib.h. */
    { const struct M3dNativeCall call={0x8003e998,(void(*)(void))fn_8003E998,M3D_VOID,2,
        {M3D_I32,M3D_I32},{-1,-1},{0,0},0}; m3d_native_register(&call); }
    /* pl_80040B8C: checked against melee/pl/plbonuslib.h. */
    { const struct M3dNativeCall call={0x80040b8c,(void(*)(void))pl_80040B8C,M3D_VOID,3,
        {M3D_I32,M3D_I32,M3D_I32},{-1,-1,-1},{0,0,0},0}; m3d_native_register(&call); }
    /* mpCollSetFacingDir: checked against melee/mp/mpcoll.h. */
    { const struct M3dNativeCall call={0x800436d8,(void(*)(void))mpCollSetFacingDir,M3D_VOID,2,
        {M3D_OBJECT,M3D_I32},{-1,-1},{8,0},0}; m3d_native_register(&call); }
    /* mpColl_800471F8: checked against melee/mp/mpcoll.h. */
    { const struct M3dNativeCall call={0x800471f8,(void(*)(void))mpColl_800471F8,M3D_U8,1,
        {M3D_OBJECT},{-1},{8},0}; m3d_native_register(&call); }
    /* mpColl_800473CC: checked against melee/mp/mpcoll.h. */
    { const struct M3dNativeCall call={0x800473cc,(void(*)(void))mpColl_800473CC,M3D_U8,1,
        {M3D_OBJECT},{-1},{8},0}; m3d_native_register(&call); }
    /* mpColl_8004B108: checked against melee/mp/mpcoll.h. */
    { const struct M3dNativeCall call={0x8004b108,(void(*)(void))mpColl_8004B108,M3D_U8,1,
        {M3D_OBJECT},{-1},{8},0}; m3d_native_register(&call); }
    /* mpUpdateFloorSkip: checked against melee/mp/mpcoll.h. */
    { const struct M3dNativeCall call={0x8004cbe8,(void(*)(void))mpUpdateFloorSkip,M3D_VOID,1,
        {M3D_OBJECT},{-1},{8},0}; m3d_native_register(&call); }
    /* mpLib_80054ED8: checked against melee/mp/mplib.h. */
    { const struct M3dNativeCall call={0x80054ed8,(void(*)(void))mpLib_80054ED8,M3D_U8,1,
        {M3D_I32},{-1},{0},0}; m3d_native_register(&call); }
    /* efLib_DestroyAll: checked against melee/ef/eflib.h. */
    { const struct M3dNativeCall call={0x8005b880,(void(*)(void))efLib_DestroyAll,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* efLib_PauseAll: checked against melee/ef/eflib.h. */
    { const struct M3dNativeCall call={0x8005ba40,(void(*)(void))efLib_PauseAll,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* efLib_ResumeAll: checked against melee/ef/eflib.h. */
    { const struct M3dNativeCall call={0x8005bac4,(void(*)(void))efLib_ResumeAll,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* Fighter_UpdateModelScale: checked against melee/ft/fighter.h. */
    { const struct M3dNativeCall call={0x80067bb4,(void(*)(void))Fighter_UpdateModelScale,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* Fighter_procCpu: checked against melee/ft/fighter.h. */
    { const struct M3dNativeCall call={0x8006aba0,(void(*)(void))Fighter_procCpu,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* Fighter_TakeDamage_8006CC7C: checked against melee/ft/fighter.h. */
    { const struct M3dNativeCall call={0x8006cc7c,(void(*)(void))Fighter_TakeDamage_8006CC7C,M3D_VOID,2,
        {M3D_OBJECT,M3D_F32},{-1,-1},{2,0},0}; m3d_native_register(&call); }
    /* ftAnim_8006E7B8: checked against melee/ft/ftanim.h. */
    { const struct M3dNativeCall call={0x8006e7b8,(void(*)(void))ftAnim_8006E7B8,M3D_VOID,2,
        {M3D_OBJECT,M3D_I32},{-1,-1},{2,0},0}; m3d_native_register(&call); }
    /* ftAnim_8006E9B4: checked against melee/ft/ftanim.h. */
    { const struct M3dNativeCall call={0x8006e9b4,(void(*)(void))ftAnim_8006E9B4,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftAnim_8006EBA4: checked against melee/ft/ftanim.h. */
    { const struct M3dNativeCall call={0x8006eba4,(void(*)(void))ftAnim_8006EBA4,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftAnim_8006EBE8: checked against melee/ft/ftanim.h. */
    { const struct M3dNativeCall call={0x8006ebe8,(void(*)(void))ftAnim_8006EBE8,M3D_VOID,4,
        {M3D_OBJECT,M3D_F32,M3D_F32,M3D_F32},{-1,-1,-1,-1},{1,0,0,0},0}; m3d_native_register(&call); }
    /* ftAnim_8006EDD0: checked against melee/ft/ftanim.h. */
    { const struct M3dNativeCall call={0x8006edd0,(void(*)(void))ftAnim_8006EDD0,M3D_VOID,4,
        {M3D_OBJECT,M3D_I32,M3D_F32,M3D_F32},{-1,-1,-1,-1},{2,0,0,0},0}; m3d_native_register(&call); }
    /* ftAnim_SetAnimRate: checked against melee/ft/ftanim.h. */
    { const struct M3dNativeCall call={0x8006f190,(void(*)(void))ftAnim_SetAnimRate,M3D_VOID,2,
        {M3D_OBJECT,M3D_F32},{-1,-1},{1,0},0}; m3d_native_register(&call); }
    /* ftAnim_IsFramesRemaining: checked against melee/ft/ftanim.h. */
    { const struct M3dNativeCall call={0x8006f238,(void(*)(void))ftAnim_IsFramesRemaining,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftAnim_8006FE9C: checked against melee/ft/ftanim.h. */
    { const struct M3dNativeCall call={0x8006fe9c,(void(*)(void))ftAnim_8006FE9C,M3D_VOID,4,
        {M3D_OBJECT,M3D_I32,M3D_F32,M3D_F32},{-1,-1,-1,-1},{2,0,0,0},0}; m3d_native_register(&call); }
    /* ftAnim_8006FF74: checked against melee/ft/ftanim.h. */
    { const struct M3dNativeCall call={0x8006ff74,(void(*)(void))ftAnim_8006FF74,M3D_VOID,2,
        {M3D_OBJECT,M3D_I32},{-1,-1},{2,0},0}; m3d_native_register(&call); }
    /* ftAnim_800704F0: checked against melee/ft/ftanim.h. */
    { const struct M3dNativeCall call={0x800704f0,(void(*)(void))ftAnim_800704F0,M3D_VOID,3,
        {M3D_OBJECT,M3D_I32,M3D_F32},{-1,-1,-1},{1,0,0},0}; m3d_native_register(&call); }
    /* ftAnim_ApplyPartAnim: checked against melee/ft/ftanim.h. */
    { const struct M3dNativeCall call={0x80070b88,(void(*)(void))ftAnim_ApplyPartAnim,M3D_VOID,4,
        {M3D_OBJECT,M3D_I32,M3D_I32,M3D_F32},{-1,-1,-1,-1},{1,0,0,0},0}; m3d_native_register(&call); }
    /* ftAnim_80070C48: checked against melee/ft/ftanim.h. */
    { const struct M3dNativeCall call={0x80070c48,(void(*)(void))ftAnim_80070C48,M3D_VOID,2,
        {M3D_OBJECT,M3D_I32},{-1,-1},{1,0},0}; m3d_native_register(&call); }
    /* ftAnim_80070CC4: checked against melee/ft/ftanim.h. */
    { const struct M3dNativeCall call={0x80070cc4,(void(*)(void))ftAnim_80070CC4,M3D_VOID,2,
        {M3D_OBJECT,M3D_I32},{-1,-1},{1,0},0}; m3d_native_register(&call); }
    /* ftAnim_80070FB4: checked against melee/ft/ftanim.h. */
    { const struct M3dNativeCall call={0x80070fb4,(void(*)(void))ftAnim_80070FB4,M3D_VOID,3,
        {M3D_OBJECT,M3D_I32,M3D_I32},{-1,-1,-1},{1,0,0},0}; m3d_native_register(&call); }
    /* ftParts_80074A4C: checked against melee/ft/ftparts.h. */
    { const struct M3dNativeCall call={0x80074a4c,(void(*)(void))ftParts_80074A4C,M3D_VOID,3,
        {M3D_OBJECT,M3D_I32,M3D_I32},{-1,-1,-1},{1,0,0},0}; m3d_native_register(&call); }
    /* ftParts_GetBoneIndex: checked against melee/ft/ftparts.h. */
    { const struct M3dNativeCall call={0x8007500c,(void(*)(void))ftParts_GetBoneIndex,M3D_I32,2,
        {M3D_OBJECT,M3D_I32},{-1,-1},{2,0},0}; m3d_native_register(&call); }
    /* ftPartSetRotX: checked against melee/ft/ftparts.h. */
    { const struct M3dNativeCall call={0x8007592c,(void(*)(void))ftPartSetRotX,M3D_VOID,3,
        {M3D_OBJECT,M3D_I32,M3D_F32},{-1,-1,-1},{2,0,0},0}; m3d_native_register(&call); }
    /* ftPartSetRotY: checked against melee/ft/ftparts.h. */
    { const struct M3dNativeCall call={0x80075af0,(void(*)(void))ftPartSetRotY,M3D_VOID,3,
        {M3D_OBJECT,M3D_I32,M3D_F32},{-1,-1,-1},{2,0,0},0}; m3d_native_register(&call); }
    /* ftPartSetRotZ: checked against melee/ft/ftparts.h. */
    { const struct M3dNativeCall call={0x80075cb4,(void(*)(void))ftPartSetRotZ,M3D_VOID,3,
        {M3D_OBJECT,M3D_I32,M3D_F32},{-1,-1,-1},{2,0,0},0}; m3d_native_register(&call); }
    /* ftPartGetRotX: checked against melee/ft/ftparts.h. */
    { const struct M3dNativeCall call={0x80075e78,(void(*)(void))ftPartGetRotX,M3D_F32,2,
        {M3D_OBJECT,M3D_I32},{-1,-1},{2,0},0}; m3d_native_register(&call); }
    /* ftPartGetRotZ: checked against melee/ft/ftparts.h. */
    { const struct M3dNativeCall call={0x80075f48,(void(*)(void))ftPartGetRotZ,M3D_F32,2,
        {M3D_OBJECT,M3D_I32},{-1,-1},{2,0},0}; m3d_native_register(&call); }
    /* ftColl_8007891C: checked against melee/ft/ftcoll.h. */
    { const struct M3dNativeCall call={0x8007891c,(void(*)(void))ftColl_8007891C,M3D_VOID,3,
        {M3D_OBJECT,M3D_OBJECT,M3D_F32},{-1,-1,-1},{1,1,0},0}; m3d_native_register(&call); }
    /* ftColl_80079AB0: checked against melee/ft/ftcoll.h. */
    { const struct M3dNativeCall call={0x80079ab0,(void(*)(void))ftColl_80079AB0,M3D_F32,7,
        {M3D_OBJECT,M3D_OBJECT,M3D_U32,M3D_F32,M3D_F32,M3D_F32,M3D_F32},{-1,-1,-1,-1,-1,-1,-1},{2,12,0,0,0,0,0},0}; m3d_native_register(&call); }
    /* ftColl_8007ABD0: checked against melee/ft/ftcoll.h. */
    { const struct M3dNativeCall call={0x8007abd0,(void(*)(void))ftColl_8007ABD0,M3D_VOID,3,
        {M3D_OBJECT,M3D_U32,M3D_OBJECT},{-1,-1,-1},{12,0,1},0}; m3d_native_register(&call); }
    /* ftColl_8007AEF8: checked against melee/ft/ftcoll.h. */
    { const struct M3dNativeCall call={0x8007aef8,(void(*)(void))ftColl_8007AEF8,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftColl_8007AF10: checked against melee/ft/ftcoll.h. */
    { const struct M3dNativeCall call={0x8007af10,(void(*)(void))ftColl_8007AF10,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftColl_8007AFF8: checked against melee/ft/ftcoll.h. */
    { const struct M3dNativeCall call={0x8007aff8,(void(*)(void))ftColl_8007AFF8,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftColl_8007B62C: checked against melee/ft/ftcoll.h. */
    { const struct M3dNativeCall call={0x8007b62c,(void(*)(void))ftColl_8007B62C,M3D_VOID,2,
        {M3D_OBJECT,M3D_I32},{-1,-1},{1,0},0}; m3d_native_register(&call); }
    /* ftColl_8007B868: checked against melee/ft/ftcoll.h. */
    { const struct M3dNativeCall call={0x8007b868,(void(*)(void))ftColl_8007B868,M3D_I32,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftColl_8007B8CC: checked against melee/ft/ftcoll.h. */
    { const struct M3dNativeCall call={0x8007b8cc,(void(*)(void))ftColl_8007B8CC,M3D_VOID,2,
        {M3D_OBJECT,M3D_OBJECT},{-1,-1},{2,1},0}; m3d_native_register(&call); }
    /* ftCommon_CalcGroundAccel_Deaccel: checked against melee/ft/ftcommon.h. */
    { const struct M3dNativeCall call={0x8007c930,(void(*)(void))ftCommon_CalcGroundAccel_Deaccel,M3D_VOID,2,
        {M3D_OBJECT,M3D_F32},{-1,-1},{2,0},0}; m3d_native_register(&call); }
    /* ftCommon_CalcGroundAccel_DashRun: checked against melee/ft/ftcommon.h. */
    { const struct M3dNativeCall call={0x8007c98c,(void(*)(void))ftCommon_CalcGroundAccel_DashRun,M3D_VOID,4,
        {M3D_OBJECT,M3D_F32,M3D_F32,M3D_F32},{-1,-1,-1,-1},{2,0,0,0},0}; m3d_native_register(&call); }
    /* ftCommon_SetSelfMovementFromGroundedMovement: checked against melee/ft/ftcommon.h. */
    { const struct M3dNativeCall call={0x8007cb74,(void(*)(void))ftCommon_SetSelfMovementFromGroundedMovement,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCommon_CalcSelfAccel_Deaccel: checked against melee/ft/ftcommon.h. */
    { const struct M3dNativeCall call={0x8007ce94,(void(*)(void))ftCommon_CalcSelfAccel_Deaccel,M3D_VOID,2,
        {M3D_OBJECT,M3D_F32},{-1,-1},{2,0},0}; m3d_native_register(&call); }
    /* ftCommon_CalcSelfAccel_DeaccelQuickAir: checked against melee/ft/ftcommon.h. */
    { const struct M3dNativeCall call={0x8007cf58,(void(*)(void))ftCommon_CalcSelfAccel_DeaccelQuickAir,M3D_U8,1,
        {M3D_OBJECT},{-1},{2},0}; m3d_native_register(&call); }
    /* ftCommon_CalcSelfAccel_AccelToVelClampedFrom: checked against melee/ft/ftcommon.h. */
    { const struct M3dNativeCall call={0x8007d174,(void(*)(void))ftCommon_CalcSelfAccel_AccelToVelClampedFrom,M3D_VOID,5,
        {M3D_OBJECT,M3D_F32,M3D_F32,M3D_F32,M3D_F32},{-1,-1,-1,-1,-1},{2,0,0,0,0},0}; m3d_native_register(&call); }
    /* ftCommon_CalcSelfAccel_Drift: checked against melee/ft/ftcommon.h. */
    { const struct M3dNativeCall call={0x8007d268,(void(*)(void))ftCommon_CalcSelfAccel_Drift,M3D_VOID,1,
        {M3D_OBJECT},{-1},{2},0}; m3d_native_register(&call); }
    /* ftCommon_CalcSelfAccel_DriftSimple: checked against melee/ft/ftcommon.h. */
    { const struct M3dNativeCall call={0x8007d344,(void(*)(void))ftCommon_CalcSelfAccel_DriftSimple,M3D_VOID,4,
        {M3D_OBJECT,M3D_F32,M3D_F32,M3D_F32},{-1,-1,-1,-1},{2,0,0,0},0}; m3d_native_register(&call); }
    /* ftCommon_CalcSelfAccel_DriftSimple_NoFriction: checked against melee/ft/ftcommon.h. */
    { const struct M3dNativeCall call={0x8007d3a8,(void(*)(void))ftCommon_CalcSelfAccel_DriftSimple_NoFriction,M3D_VOID,4,
        {M3D_OBJECT,M3D_F32,M3D_F32,M3D_F32},{-1,-1,-1,-1},{2,0,0,0},0}; m3d_native_register(&call); }
    /* ftCommon_ClampSelfVelX: checked against melee/ft/ftcommon.h. */
    { const struct M3dNativeCall call={0x8007d440,(void(*)(void))ftCommon_ClampSelfVelX,M3D_VOID,2,
        {M3D_OBJECT,M3D_F32},{-1,-1},{2,0},0}; m3d_native_register(&call); }
    /* ftCommon_ClampAirDrift: checked against melee/ft/ftcommon.h. */
    { const struct M3dNativeCall call={0x8007d468,(void(*)(void))ftCommon_ClampAirDrift,M3D_VOID,1,
        {M3D_OBJECT},{-1},{2},0}; m3d_native_register(&call); }
    /* ftCommon_Fall: checked against melee/ft/ftcommon.h. */
    { const struct M3dNativeCall call={0x8007d494,(void(*)(void))ftCommon_Fall,M3D_VOID,3,
        {M3D_OBJECT,M3D_F32,M3D_F32},{-1,-1,-1},{2,0,0},0}; m3d_native_register(&call); }
    /* ftCommon_CheckFallFast: checked against melee/ft/ftcommon.h. */
    { const struct M3dNativeCall call={0x8007d528,(void(*)(void))ftCommon_CheckFallFast,M3D_U8,1,
        {M3D_OBJECT},{-1},{2},0}; m3d_native_register(&call); }
    /* ftCommon_UnlockECB: checked against melee/ft/ftcommon.h. */
    { const struct M3dNativeCall call={0x8007d5bc,(void(*)(void))ftCommon_UnlockECB,M3D_VOID,1,
        {M3D_OBJECT},{-1},{2},0}; m3d_native_register(&call); }
    /* ftCommon_8007D5D4: checked against melee/ft/ftcommon.h. */
    { const struct M3dNativeCall call={0x8007d5d4,(void(*)(void))ftCommon_8007D5D4,M3D_VOID,1,
        {M3D_OBJECT},{-1},{2},0}; m3d_native_register(&call); }
    /* ftCommon_8007D60C: checked against melee/ft/ftcommon.h. */
    { const struct M3dNativeCall call={0x8007d60c,(void(*)(void))ftCommon_8007D60C,M3D_VOID,1,
        {M3D_OBJECT},{-1},{2},0}; m3d_native_register(&call); }
    /* ftCommon_8007D6A4: checked against melee/ft/ftcommon.h. */
    { const struct M3dNativeCall call={0x8007d6a4,(void(*)(void))ftCommon_8007D6A4,M3D_VOID,1,
        {M3D_OBJECT},{-1},{2},0}; m3d_native_register(&call); }
    /* ftCommon_8007D7FC: checked against melee/ft/ftcommon.h. */
    { const struct M3dNativeCall call={0x8007d7fc,(void(*)(void))ftCommon_8007D7FC,M3D_VOID,1,
        {M3D_OBJECT},{-1},{2},0}; m3d_native_register(&call); }
    /* ftCommon_8007D92C: checked against melee/ft/ftcommon.h. */
    { const struct M3dNativeCall call={0x8007d92c,(void(*)(void))ftCommon_8007D92C,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCommon_UpdateFacing: checked against melee/ft/ftcommon.h. */
    { const struct M3dNativeCall call={0x8007d9fc,(void(*)(void))ftCommon_UpdateFacing,M3D_VOID,1,
        {M3D_OBJECT},{-1},{2},0}; m3d_native_register(&call); }
    /* ftCommon_8007DB24: checked against melee/ft/ftcommon.h. */
    { const struct M3dNativeCall call={0x8007db24,(void(*)(void))ftCommon_8007DB24,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCommon_8007DB58: checked against melee/ft/ftcommon.h. */
    { const struct M3dNativeCall call={0x8007db58,(void(*)(void))ftCommon_8007DB58,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCommon_InitGrab: checked against melee/ft/ftcommon.h. */
    { const struct M3dNativeCall call={0x8007dbcc,(void(*)(void))ftCommon_InitGrab,M3D_VOID,3,
        {M3D_OBJECT,M3D_U8,M3D_F32},{-1,-1,-1},{2,0,0},0}; m3d_native_register(&call); }
    /* ftCommon_GrabMash: checked against melee/ft/ftcommon.h. */
    { const struct M3dNativeCall call={0x8007dc08,(void(*)(void))ftCommon_GrabMash,M3D_U8,2,
        {M3D_OBJECT,M3D_F32},{-1,-1},{2,0},0}; m3d_native_register(&call); }
    /* ftCommon_8007E2FC: checked against melee/ft/ftcommon.h. */
    { const struct M3dNativeCall call={0x8007e2fc,(void(*)(void))ftCommon_8007E2FC,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCommon_8007EBAC: checked against melee/ft/ftcommon.h. */
    { const struct M3dNativeCall call={0x8007ebac,(void(*)(void))ftCommon_8007EBAC,M3D_VOID,3,
        {M3D_OBJECT,M3D_U32,M3D_U32},{-1,-1,-1},{2,0,0},0}; m3d_native_register(&call); }
    /* ftCommon_8007EE0C: checked against melee/ft/ftcommon.h. */
    { const struct M3dNativeCall call={0x8007ee0c,(void(*)(void))ftCommon_8007EE0C,M3D_VOID,2,
        {M3D_OBJECT,M3D_I32},{-1,-1},{2,0},0}; m3d_native_register(&call); }
    /* ftCommon_8007F824: checked against melee/ft/ftcommon.h. */
    { const struct M3dNativeCall call={0x8007f824,(void(*)(void))ftCommon_8007F824,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCliffCommon_80081298: checked against melee/ft/ftcliffcommon.h. */
    { const struct M3dNativeCall call={0x80081298,(void(*)(void))ftCliffCommon_80081298,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCliffCommon_80081370: checked against melee/ft/ftcliffcommon.h. */
    { const struct M3dNativeCall call={0x80081370,(void(*)(void))ftCliffCommon_80081370,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftWallJump_8008169C: checked against melee/ft/ftwalljump.h. */
    { const struct M3dNativeCall call={0x8008169c,(void(*)(void))ftWallJump_8008169C,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ft_80081A00: checked against melee/ft/ft_0819.h. */
    { const struct M3dNativeCall call={0x80081a00,(void(*)(void))ft_80081A00,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ft_80081D0C: checked against melee/ft/ft_081B.h. */
    { const struct M3dNativeCall call={0x80081d0c,(void(*)(void))ft_80081D0C,M3D_I32,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ft_CheckGroundAndLedge: checked against melee/ft/ft_081B.h. */
    { const struct M3dNativeCall call={0x800822a4,(void(*)(void))ft_CheckGroundAndLedge,M3D_U8,2,
        {M3D_OBJECT,M3D_I32},{-1,-1},{1,0},0}; m3d_native_register(&call); }
    /* ft_80082708: checked against melee/ft/ft_081B.h. */
    { const struct M3dNativeCall call={0x80082708,(void(*)(void))ft_80082708,M3D_I32,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ft_800827A0: checked against melee/ft/ft_081B.h. */
    { const struct M3dNativeCall call={0x800827a0,(void(*)(void))ft_800827A0,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ft_80082B1C: checked against melee/ft/ft_081B.h. */
    { const struct M3dNativeCall call={0x80082b1c,(void(*)(void))ft_80082B1C,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ft_80082D40: checked against melee/ft/ft_081B.h. */
    { const struct M3dNativeCall call={0x80082d40,(void(*)(void))ft_80082D40,M3D_VOID,2,
        {M3D_OBJECT,M3D_F32},{-1,-1},{1,0},0}; m3d_native_register(&call); }
    /* ft_80082E3C: checked against melee/ft/ft_081B.h. */
    { const struct M3dNativeCall call={0x80082e3c,(void(*)(void))ft_80082E3C,M3D_OBJECT,1,
        {M3D_OBJECT},{-1},{1},1}; m3d_native_register(&call); }
    /* ft_80084104: checked against melee/ft/ft_081B.h. */
    { const struct M3dNativeCall call={0x80084104,(void(*)(void))ft_80084104,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ft_800843FC: checked against melee/ft/ft_081B.h. */
    { const struct M3dNativeCall call={0x800843fc,(void(*)(void))ft_800843FC,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ft_80084DB0: checked against melee/ft/ft_081B.h. */
    { const struct M3dNativeCall call={0x80084db0,(void(*)(void))ft_80084DB0,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ft_80084EEC: checked against melee/ft/ft_084E.h. */
    { const struct M3dNativeCall call={0x80084eec,(void(*)(void))ft_80084EEC,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ft_80084F3C: checked against melee/ft/ft_084E.h. */
    { const struct M3dNativeCall call={0x80084f3c,(void(*)(void))ft_80084F3C,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ft_80084FA8: checked against melee/ft/ft_084E.h. */
    { const struct M3dNativeCall call={0x80084fa8,(void(*)(void))ft_80084FA8,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ft_80085134: checked against melee/ft/ft_084E.h. */
    { const struct M3dNativeCall call={0x80085134,(void(*)(void))ft_80085134,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ft_80085154: checked against melee/ft/ft_084E.h. */
    { const struct M3dNativeCall call={0x80085154,(void(*)(void))ft_80085154,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ft_800851C0: checked against melee/ft/ft_084E.h. */
    { const struct M3dNativeCall call={0x800851c0,(void(*)(void))ft_800851C0,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftData_80085CD8: checked against melee/ft/ftdata.h. */
    { const struct M3dNativeCall call={0x80085cd8,(void(*)(void))ftData_80085CD8,M3D_VOID,3,
        {M3D_OBJECT,M3D_OBJECT,M3D_I32},{-1,-1,-1},{2,2,0},0}; m3d_native_register(&call); }
    /* ftData_80085E50: checked against melee/ft/ftdata.h. */
    { const struct M3dNativeCall call={0x80085e50,(void(*)(void))ftData_80085E50,M3D_OBJECT,2,
        {M3D_OBJECT,M3D_I32},{-1,-1},{2,0},4}; m3d_native_register(&call); }
    /* ft_PlaySFX: checked against melee/ft/ft_0877.h. */
    { const struct M3dNativeCall call={0x80088148,(void(*)(void))ft_PlaySFX,M3D_VOID,4,
        {M3D_OBJECT,M3D_I32,M3D_U8,M3D_U8},{-1,-1,-1,-1},{2,0,0,0},0}; m3d_native_register(&call); }
    /* ft_800881D8: checked against melee/ft/ft_0881.h. */
    { const struct M3dNativeCall call={0x800881d8,(void(*)(void))ft_800881D8,M3D_VOID,4,
        {M3D_OBJECT,M3D_I32,M3D_U8,M3D_U8},{-1,-1,-1,-1},{2,0,0,0},0}; m3d_native_register(&call); }
    /* ft_80088328: checked against melee/ft/ft_0881.h. */
    { const struct M3dNativeCall call={0x80088328,(void(*)(void))ft_80088328,M3D_VOID,4,
        {M3D_OBJECT,M3D_I32,M3D_U8,M3D_U8},{-1,-1,-1,-1},{2,0,0,0},0}; m3d_native_register(&call); }
    /* ft_80088478: checked against melee/ft/ft_0881.h. */
    { const struct M3dNativeCall call={0x80088478,(void(*)(void))ft_80088478,M3D_VOID,4,
        {M3D_OBJECT,M3D_I32,M3D_U8,M3D_U8},{-1,-1,-1,-1},{2,0,0,0},0}; m3d_native_register(&call); }
    /* ft_80088770: checked against melee/ft/ft_0881.h. */
    { const struct M3dNativeCall call={0x80088770,(void(*)(void))ft_80088770,M3D_VOID,1,
        {M3D_OBJECT},{-1},{2},0}; m3d_native_register(&call); }
    /* ft_800892A0: checked against melee/ft/ft_0881.h. */
    { const struct M3dNativeCall call={0x800892a0,(void(*)(void))ft_800892A0,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ft_8008A1FC: checked against melee/ft/ft_0892.h. */
    { const struct M3dNativeCall call={0x8008a1fc,(void(*)(void))ft_8008A1FC,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ft_8008A2BC: checked against melee/ft/ft_0892.h. */
    { const struct M3dNativeCall call={0x8008a2bc,(void(*)(void))ft_8008A2BC,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCo_Wait_IASA: checked against melee/ft/kinds/ftCommon/ftCo_Wait.h. */
    { const struct M3dNativeCall call={0x8008a4d4,(void(*)(void))ftCo_Wait_IASA,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCo_AttackAir_CheckItemThrowInput: checked against melee/ft/kinds/ftCommon/ftCo_AttackAir.h. */
    { const struct M3dNativeCall call={0x8008cd68,(void(*)(void))ftCo_AttackAir_CheckItemThrowInput,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCo_Damage_CalcKnockback: checked against melee/ft/kinds/ftCommon/ftCo_Damage.h. */
    { const struct M3dNativeCall call={0x8008d930,(void(*)(void))ftCo_Damage_CalcKnockback,M3D_VOID,1,
        {M3D_OBJECT},{-1},{2},0}; m3d_native_register(&call); }
    /* ftCo_8008E908: checked against melee/ft/kinds/ftCommon/ftCo_Damage.h. */
    { const struct M3dNativeCall call={0x8008e908,(void(*)(void))ftCo_8008E908,M3D_VOID,2,
        {M3D_OBJECT,M3D_F32},{-1,-1},{1,0},0}; m3d_native_register(&call); }
    /* ftCo_80090780: checked against melee/ft/kinds/ftCommon/ftCo_DamageFall.h. */
    { const struct M3dNativeCall call={0x80090780,(void(*)(void))ftCo_80090780,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftpickupitem_800948A8: checked against melee/ft/kinds/ftCommon/ftpickupitem.h. */
    { const struct M3dNativeCall call={0x800948a8,(void(*)(void))ftpickupitem_800948A8,M3D_VOID,2,
        {M3D_OBJECT,M3D_OBJECT},{-1,-1},{1,1},0}; m3d_native_register(&call); }
    /* ftCo_80096900: checked against melee/ft/kinds/ftCommon/ftCo_FallSpecial.h. */
    { const struct M3dNativeCall call={0x80096900,(void(*)(void))ftCo_80096900,M3D_VOID,6,
        {M3D_OBJECT,M3D_I32,M3D_I32,M3D_U8,M3D_F32,M3D_F32},{-1,-1,-1,-1,-1,-1},{1,0,0,0,0,0},0}; m3d_native_register(&call); }
    /* ftCo_800969D8: checked against melee/ft/kinds/ftCommon/ftCo_FallSpecial.h. */
    { const struct M3dNativeCall call={0x800969d8,(void(*)(void))ftCo_800969D8,M3D_VOID,7,
        {M3D_OBJECT,M3D_I32,M3D_I32,M3D_I32,M3D_F32,M3D_F32,M3D_F32},{-1,-1,-1,-1,-1,-1,-1},{1,0,0,0,0,0,0},0}; m3d_native_register(&call); }
    /* ftCo_80096CC8: checked against melee/ft/kinds/ftCommon/ftCo_FallSpecial.h. */
    { const struct M3dNativeCall call={0x80096cc8,(void(*)(void))ftCo_80096CC8,M3D_U8,2,
        {M3D_OBJECT,M3D_I32},{-1,-1},{1,0},0}; m3d_native_register(&call); }
    /* ftCo_8009750C: checked against melee/ft/kinds/ftCommon/ftCo_Lift.h. */
    { const struct M3dNativeCall call={0x8009750c,(void(*)(void))ftCo_8009750C,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCo_8009794C: checked against melee/ft/kinds/ftCommon/ftCo_DownBound.h. */
    { const struct M3dNativeCall call={0x8009794c,(void(*)(void))ftCo_8009794C,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCo_80097D40: checked against melee/ft/kinds/ftCommon/ftCo_DownBound.h. */
    { const struct M3dNativeCall call={0x80097d40,(void(*)(void))ftCo_80097D40,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCo_80099F1C: checked against melee/ft/kinds/ftCommon/ftCo_Pass.h. */
    { const struct M3dNativeCall call={0x80099f1c,(void(*)(void))ftCo_80099F1C,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCo_8009A134: checked against melee/ft/kinds/ftCommon/ftCo_Pass.h. */
    { const struct M3dNativeCall call={0x8009a134,(void(*)(void))ftCo_8009A134,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCo_8009A184: checked against melee/ft/kinds/ftCommon/ftCo_Pass.h. */
    { const struct M3dNativeCall call={0x8009a184,(void(*)(void))ftCo_8009A184,M3D_VOID,4,
        {M3D_OBJECT,M3D_I32,M3D_U32,M3D_F32},{-1,-1,-1,-1},{1,0,0,0},0}; m3d_native_register(&call); }
    /* ftCo_8009B390: checked against melee/ft/kinds/ftCommon/ftCo_CliffJump.h. */
    { const struct M3dNativeCall call={0x8009b390,(void(*)(void))ftCo_8009B390,M3D_VOID,2,
        {M3D_OBJECT,M3D_F32},{-1,-1},{1,0},0}; m3d_native_register(&call); }
    /* ftCo_8009EE30: checked against melee/ft/kinds/ftCommon/ftCo_StopWall.h. */
    { const struct M3dNativeCall call={0x8009ee30,(void(*)(void))ftCo_8009EE30,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCo_IsCpuControlled: checked against melee/ft/kinds/ftCommon/ftCo_0A01.h. */
    { const struct M3dNativeCall call={0x800a2040,(void(*)(void))ftCo_IsCpuControlled,M3D_U8,1,
        {M3D_OBJECT},{-1},{2},0}; m3d_native_register(&call); }
    /* ftCo_800B2790: checked against melee/ft/kinds/ftCommon/ftCo_0A01.h. */
    { const struct M3dNativeCall call={0x800b2790,(void(*)(void))ftCo_800B2790,M3D_VOID,1,
        {M3D_OBJECT},{-1},{2},0}; m3d_native_register(&call); }
    /* ftCo_800B2AFC: checked against melee/ft/kinds/ftCommon/ftCo_0A01.h. */
    { const struct M3dNativeCall call={0x800b2afc,(void(*)(void))ftCo_800B2AFC,M3D_VOID,1,
        {M3D_OBJECT},{-1},{2},0}; m3d_native_register(&call); }
    /* ftCo_800B33B0: checked against melee/ft/kinds/ftCommon/ftCo_0A01.h. */
    { const struct M3dNativeCall call={0x800b33b0,(void(*)(void))ftCo_800B33B0,M3D_VOID,1,
        {M3D_OBJECT},{-1},{2},0}; m3d_native_register(&call); }
    /* ftCo_800B3E04: checked against melee/ft/ftcmdscript.h. */
    { const struct M3dNativeCall call={0x800b3e04,(void(*)(void))ftCo_800B3E04,M3D_VOID,1,
        {M3D_OBJECT},{-1},{2},0}; m3d_native_register(&call); }
    /* ftCo_800B462C: checked against melee/ft/ftcmdscript.h. */
    { const struct M3dNativeCall call={0x800b462c,(void(*)(void))ftCo_800B462C,M3D_VOID,1,
        {M3D_OBJECT},{-1},{2},0}; m3d_native_register(&call); }
    /* ftCo_800B463C: checked against melee/ft/ftcmdscript.h. */
    { const struct M3dNativeCall call={0x800b463c,(void(*)(void))ftCo_800B463C,M3D_VOID,2,
        {M3D_OBJECT,M3D_U8},{-1,-1},{2,0},0}; m3d_native_register(&call); }
    /* ftCo_800B46B8: checked against melee/ft/ftcmdscript.h. */
    { const struct M3dNativeCall call={0x800b46b8,(void(*)(void))ftCo_800B46B8,M3D_VOID,3,
        {M3D_OBJECT,M3D_U8,M3D_U8},{-1,-1,-1},{2,0,0},0}; m3d_native_register(&call); }
    /* ftCo_800B49F4: checked against melee/ft/ftcmdscript.h. */
    { const struct M3dNativeCall call={0x800b49f4,(void(*)(void))ftCo_800B49F4,M3D_VOID,1,
        {M3D_OBJECT},{-1},{2},0}; m3d_native_register(&call); }
    /* ftCo_800BD620: checked against melee/ft/kinds/ftCommon/ftCo_CaptureWaitKirby.h. */
    { const struct M3dNativeCall call={0x800bd620,(void(*)(void))ftCo_800BD620,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCo_800BF228: checked against melee/ft/ft_0BF0.h. */
    { const struct M3dNativeCall call={0x800bf228,(void(*)(void))ftCo_800BF228,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCo_800BFFD0: checked against melee/ft/ftcolanim.h. */
    { const struct M3dNativeCall call={0x800bffd0,(void(*)(void))ftCo_800BFFD0,M3D_U8,3,
        {M3D_OBJECT,M3D_I32,M3D_I32},{-1,-1,-1},{2,0,0},0}; m3d_native_register(&call); }
    /* ftCo_800C3A14: checked against melee/ft/kinds/ftCommon/ftCo_AirCatch.h. */
    { const struct M3dNativeCall call={0x800c3a14,(void(*)(void))ftCo_800C3A14,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCo_800C97A8: checked against melee/ft/kinds/ftCommon/ftCo_Turn.h. */
    { const struct M3dNativeCall call={0x800c97a8,(void(*)(void))ftCo_800C97A8,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCo_Jump_GetInput: checked against melee/ft/kinds/ftCommon/ftCo_Jump.h. */
    { const struct M3dNativeCall call={0x800cae80,(void(*)(void))ftCo_Jump_GetInput,M3D_I32,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCo_Jump_CheckInput: checked against melee/ft/kinds/ftCommon/ftCo_Jump.h. */
    { const struct M3dNativeCall call={0x800caed0,(void(*)(void))ftCo_Jump_CheckInput,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCo_800CB110: checked against melee/ft/kinds/ftCommon/ftCo_Jump.h. */
    { const struct M3dNativeCall call={0x800cb110,(void(*)(void))ftCo_800CB110,M3D_VOID,3,
        {M3D_OBJECT,M3D_U8,M3D_F32},{-1,-1,-1},{1,0,0},0}; m3d_native_register(&call); }
    /* ftCo_KneeBend_Check_ShortHop: checked against melee/ft/kinds/ftCommon/ftCo_KneeBend.h. */
    { const struct M3dNativeCall call={0x800cb59c,(void(*)(void))ftCo_KneeBend_Check_ShortHop,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ft_800CB6EC: checked against melee/ft/kinds/ftCommon/ftCo_JumpAerial.h. */
    { const struct M3dNativeCall call={0x800cb6ec,(void(*)(void))ft_800CB6EC,M3D_VOID,2,
        {M3D_OBJECT,M3D_I32},{-1,-1},{2,0},0}; m3d_native_register(&call); }
    /* ftCo_800CB870: checked against melee/ft/kinds/ftCommon/ftCo_JumpAerial.h. */
    { const struct M3dNativeCall call={0x800cb870,(void(*)(void))ftCo_800CB870,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCo_JumpAerial_Enter_Basic: checked against melee/ft/kinds/ftCommon/ftCo_JumpAerial.h. */
    { const struct M3dNativeCall call={0x800cbbc0,(void(*)(void))ftCo_JumpAerial_Enter_Basic,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftNs_JumpAerial_Phys_Cb: checked against melee/ft/kinds/ftCommon/ftCo_JumpAerial.h. */
    { const struct M3dNativeCall call={0x800cc654,(void(*)(void))ftNs_JumpAerial_Phys_Cb,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCo_Fall_Enter: checked against melee/ft/kinds/ftCommon/ftCo_Fall.h. */
    { const struct M3dNativeCall call={0x800cc730,(void(*)(void))ftCo_Fall_Enter,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCo_Fall_IASA_Inner: checked against melee/ft/kinds/ftCommon/ftCo_Fall.h. */
    { const struct M3dNativeCall call={0x800ccaac,(void(*)(void))ftCo_Fall_IASA_Inner,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCo_FallAerial_Enter: checked against melee/ft/kinds/ftCommon/ftCo_FallAerial.h. */
    { const struct M3dNativeCall call={0x800ccda8,(void(*)(void))ftCo_FallAerial_Enter,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCo_LandingFallSpecial_Enter: checked against melee/ft/kinds/ftCommon/ftCo_Landing.h. */
    { const struct M3dNativeCall call={0x800d5cb0,(void(*)(void))ftCo_LandingFallSpecial_Enter,M3D_VOID,3,
        {M3D_OBJECT,M3D_U8,M3D_F32},{-1,-1,-1},{1,0,0},0}; m3d_native_register(&call); }
    /* ftCo_JumpAerialF1_Anim: checked against melee/ft/kinds/ftCommon/ftCo_Attack100.h. */
    { const struct M3dNativeCall call={0x800d7590,(void(*)(void))ftCo_JumpAerialF1_Anim,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCo_JumpAerialF1_IASA: checked against melee/ft/kinds/ftCommon/ftCo_Attack100.h. */
    { const struct M3dNativeCall call={0x800d7614,(void(*)(void))ftCo_JumpAerialF1_IASA,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCo_JumpAerialF1_Phys: checked against melee/ft/kinds/ftCommon/ftCo_Attack100.h. */
    { const struct M3dNativeCall call={0x800d7634,(void(*)(void))ftCo_JumpAerialF1_Phys,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCo_JumpAerialF1_Coll: checked against melee/ft/kinds/ftCommon/ftCo_Attack100.h. */
    { const struct M3dNativeCall call={0x800d767c,(void(*)(void))ftCo_JumpAerialF1_Coll,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCo_800DA698: checked against melee/ft/kinds/ftCommon/ftCo_Attack100.h. */
    { const struct M3dNativeCall call={0x800da698,(void(*)(void))ftCo_800DA698,M3D_VOID,2,
        {M3D_OBJECT,M3D_U8},{-1,-1},{1,0},0}; m3d_native_register(&call); }
    /* ftCo_800DB464: checked against melee/ft/kinds/ftCommon/ftCo_Attack100.h. */
    { const struct M3dNativeCall call={0x800db464,(void(*)(void))ftCo_800DB464,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCo_CaptureCut_Enter: checked against melee/ft/kinds/ftCommon/ftCo_CaptureCut.h. */
    { const struct M3dNativeCall call={0x800dc750,(void(*)(void))ftCo_CaptureCut_Enter,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCo_800DC920: checked against melee/ft/kinds/ftCommon/ftCo_Throw.h. */
    { const struct M3dNativeCall call={0x800dc920,(void(*)(void))ftCo_800DC920,M3D_VOID,2,
        {M3D_OBJECT,M3D_OBJECT},{-1,-1},{1,1},0}; m3d_native_register(&call); }
    /* ftCo_800DCFD4: checked against melee/ft/kinds/ftCommon/ftCo_Throw.h. */
    { const struct M3dNativeCall call={0x800dcfd4,(void(*)(void))ftCo_800DCFD4,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCo_800DD168: checked against melee/ft/kinds/ftCommon/ftCo_Throw.h. */
    { const struct M3dNativeCall call={0x800dd168,(void(*)(void))ftCo_800DD168,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftCo_800DE2CC: checked against melee/ft/kinds/ftCommon/ftCo_Throw.h. */
    { const struct M3dNativeCall call={0x800de2cc,(void(*)(void))ftCo_800DE2CC,M3D_VOID,2,
        {M3D_OBJECT,M3D_OBJECT},{-1,-1},{1,1},0}; m3d_native_register(&call); }
    /* ftCo_800DE7C0: checked against melee/ft/kinds/ftCommon/ftCo_Thrown.h. */
    { const struct M3dNativeCall call={0x800de7c0,(void(*)(void))ftCo_800DE7C0,M3D_VOID,3,
        {M3D_OBJECT,M3D_OBJECT,M3D_U8},{-1,-1,-1},{1,1,0},0}; m3d_native_register(&call); }
    /* ftWalkCommon_800DFC70: checked against melee/ft/ftwalkcommon.h. */
    { const struct M3dNativeCall call={0x800dfc70,(void(*)(void))ftWalkCommon_800DFC70,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftWalkCommon_800DFCA4: checked against melee/ft/ftwalkcommon.h. */
    { const struct M3dNativeCall call={0x800dfca4,(void(*)(void))ftWalkCommon_800DFCA4,M3D_VOID,11,
        {M3D_OBJECT,M3D_I32,M3D_U32,M3D_F32,M3D_F32,M3D_F32,M3D_F32,M3D_F32,M3D_F32,M3D_F32,M3D_F32},{-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1},{1,0,0,0,0,0,0,0,0,0,0},0}; m3d_native_register(&call); }
    /* ftWalkCommon_800DFDDC: checked against melee/ft/ftwalkcommon.h. */
    { const struct M3dNativeCall call={0x800dfddc,(void(*)(void))ftWalkCommon_800DFDDC,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftWalkCommon_800E0060: checked against melee/ft/ftwalkcommon.h. */
    { const struct M3dNativeCall call={0x800e0060,(void(*)(void))ftWalkCommon_800E0060,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftFx_AppealS_Anim: checked against melee/ft/kinds/ftFox/ftfoxappeals.h. */
    { const struct M3dNativeCall call={0x800e5b18,(void(*)(void))ftFx_AppealS_Anim,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftFx_AppealS_IASA: checked against melee/ft/kinds/ftFox/ftfoxappeals.h. */
    { const struct M3dNativeCall call={0x800e5c38,(void(*)(void))ftFx_AppealS_IASA,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftFx_AppealS_Phys: checked against melee/ft/kinds/ftFox/ftfoxappeals.h. */
    { const struct M3dNativeCall call={0x800e5c3c,(void(*)(void))ftFx_AppealS_Phys,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftFx_AppealS_Coll: checked against melee/ft/kinds/ftFox/ftfoxappeals.h. */
    { const struct M3dNativeCall call={0x800e5c5c,(void(*)(void))ftFx_AppealS_Coll,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftFx_SpecialNLoop_Anim: checked against melee/ft/kinds/ftFox/ftfoxspecialn.h. */
    { const struct M3dNativeCall call={0x800e6368,(void(*)(void))ftFx_SpecialNLoop_Anim,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftFx_SpecialNEnd_Anim: checked against melee/ft/kinds/ftFox/ftfoxspecialn.h. */
    { const struct M3dNativeCall call={0x800e65bc,(void(*)(void))ftFx_SpecialNEnd_Anim,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftFx_SpecialAirNLoop_Anim: checked against melee/ft/kinds/ftFox/ftfoxspecialn.h. */
    { const struct M3dNativeCall call={0x800e6740,(void(*)(void))ftFx_SpecialAirNLoop_Anim,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftFx_SpecialAirNEnd_Anim: checked against melee/ft/kinds/ftFox/ftfoxspecialn.h. */
    { const struct M3dNativeCall call={0x800e69bc,(void(*)(void))ftFx_SpecialAirNEnd_Anim,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftFx_SpecialNLoop_IASA: checked against melee/ft/kinds/ftFox/ftfoxspecialn.h. */
    { const struct M3dNativeCall call={0x800e6adc,(void(*)(void))ftFx_SpecialNLoop_IASA,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftFx_SpecialNEnd_IASA: checked against melee/ft/kinds/ftFox/ftfoxspecialn.h. */
    { const struct M3dNativeCall call={0x800e6b04,(void(*)(void))ftFx_SpecialNEnd_IASA,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftFx_SpecialAirNLoop_IASA: checked against melee/ft/kinds/ftFox/ftfoxspecialn.h. */
    { const struct M3dNativeCall call={0x800e6b30,(void(*)(void))ftFx_SpecialAirNLoop_IASA,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftFx_SpecialAirNEnd_IASA: checked against melee/ft/kinds/ftFox/ftfoxspecialn.h. */
    { const struct M3dNativeCall call={0x800e6b58,(void(*)(void))ftFx_SpecialAirNEnd_IASA,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftFx_SpecialNLoop_Phys: checked against melee/ft/kinds/ftFox/ftfoxspecialn.h. */
    { const struct M3dNativeCall call={0x800e6b7c,(void(*)(void))ftFx_SpecialNLoop_Phys,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftFx_SpecialNEnd_Phys: checked against melee/ft/kinds/ftFox/ftfoxspecialn.h. */
    { const struct M3dNativeCall call={0x800e6b9c,(void(*)(void))ftFx_SpecialNEnd_Phys,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftFx_SpecialAirNLoop_Phys: checked against melee/ft/kinds/ftFox/ftfoxspecialn.h. */
    { const struct M3dNativeCall call={0x800e6bdc,(void(*)(void))ftFx_SpecialAirNLoop_Phys,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftFx_SpecialAirNEnd_Phys: checked against melee/ft/kinds/ftFox/ftfoxspecialn.h. */
    { const struct M3dNativeCall call={0x800e6bfc,(void(*)(void))ftFx_SpecialAirNEnd_Phys,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftFx_SpecialNLoop_Coll: checked against melee/ft/kinds/ftFox/ftfoxspecialn.h. */
    { const struct M3dNativeCall call={0x800e6c3c,(void(*)(void))ftFx_SpecialNLoop_Coll,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftFx_SpecialNEnd_Coll: checked against melee/ft/kinds/ftFox/ftfoxspecialn.h. */
    { const struct M3dNativeCall call={0x800e6c5c,(void(*)(void))ftFx_SpecialNEnd_Coll,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftFx_SpecialAirNLoop_Coll: checked against melee/ft/kinds/ftFox/ftfoxspecialn.h. */
    { const struct M3dNativeCall call={0x800e6c9c,(void(*)(void))ftFx_SpecialAirNLoop_Coll,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftFx_SpecialAirNEnd_Coll: checked against melee/ft/kinds/ftFox/ftfoxspecialn.h. */
    { const struct M3dNativeCall call={0x800e6cbc,(void(*)(void))ftFx_SpecialAirNEnd_Coll,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftFx_SpecialS_Anim: checked against melee/ft/kinds/ftFox/ftfoxspecials.h. */
    { const struct M3dNativeCall call={0x800ea294,(void(*)(void))ftFx_SpecialS_Anim,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftFx_SpecialS_IASA: checked against melee/ft/kinds/ftFox/ftfoxspecials.h. */
    { const struct M3dNativeCall call={0x800ea3f4,(void(*)(void))ftFx_SpecialS_IASA,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftFx_SpecialS_Phys: checked against melee/ft/kinds/ftFox/ftfoxspecials.h. */
    { const struct M3dNativeCall call={0x800ea47c,(void(*)(void))ftFx_SpecialS_Phys,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftFx_SpecialS_Coll: checked against melee/ft/kinds/ftFox/ftfoxspecials.h. */
    { const struct M3dNativeCall call={0x800ea5ec,(void(*)(void))ftFx_SpecialS_Coll,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* ftKb_SpecialN_800EEEC4: checked against melee/ft/kinds/ftKirby/ftkirby.h. */
    { const struct M3dNativeCall call={0x800eeec4,(void(*)(void))ftKb_SpecialN_800EEEC4,M3D_VOID,2,
        {M3D_OBJECT,M3D_I32},{-1,-1},{1,0},0}; m3d_native_register(&call); }
    /* ftKb_SpecialN_800F190C: checked against melee/ft/kinds/ftKirby/ftkirby.h. */
    { const struct M3dNativeCall call={0x800f190c,(void(*)(void))ftKb_SpecialN_800F190C,M3D_VOID,2,
        {M3D_OBJECT,M3D_I32},{-1,-1},{1,0},0}; m3d_native_register(&call); }
    /* ftKb_SpecialN_800F597C: checked against melee/ft/kinds/ftKirby/ftkirby.h. */
    { const struct M3dNativeCall call={0x800f597c,(void(*)(void))ftKb_SpecialN_800F597C,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* gm_8016B0D4: checked against melee/gm/gmvs.h. */
    { const struct M3dNativeCall call={0x8016b0d4,(void(*)(void))gm_8016B0D4,M3D_U8,0,
        {0},{0},{0},0}; m3d_native_register(&call); }
    /* gm_8016B168: checked against melee/gm/gmvs.h. */
    { const struct M3dNativeCall call={0x8016b168,(void(*)(void))gm_8016B168,M3D_U8,0,
        {0},{0},{0},0}; m3d_native_register(&call); }
    /* gm_8016B248: checked against melee/gm/gmvs.h. */
    { const struct M3dNativeCall call={0x8016b248,(void(*)(void))gm_8016B248,M3D_F32,0,
        {0},{0},{0},0}; m3d_native_register(&call); }
    /* Ground_801C53EC: checked against melee/gr/ground.h. */
    { const struct M3dNativeCall call={0x801c53ec,(void(*)(void))Ground_801C53EC,M3D_VOID,1,
        {M3D_U32},{-1},{0},0}; m3d_native_register(&call); }
    /* grLast_8021B2D8: checked against melee/gr/grlast.h. */
    { const struct M3dNativeCall call={0x8021b2d8,(void(*)(void))grLast_8021B2D8,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* Stage_80225194: checked against melee/gr/stage.h. */
    { const struct M3dNativeCall call={0x80225194,(void(*)(void))Stage_80225194,M3D_I32,0,
        {0},{0},{0},0}; m3d_native_register(&call); }
    /* db_80225DD8: checked against melee/db/db.h. */
    { const struct M3dNativeCall call={0x80225dd8,(void(*)(void))db_80225DD8,M3D_VOID,2,
        {M3D_OBJECT,M3D_OBJECT},{-1,-1},{1,1},0}; m3d_native_register(&call); }
    /* Item_80268E5C: checked against melee/it/item.h. */
    { const struct M3dNativeCall call={0x80268e5c,(void(*)(void))Item_80268E5C,M3D_VOID,3,
        {M3D_OBJECT,M3D_I32,M3D_I32},{-1,-1,-1},{1,0,0},0}; m3d_native_register(&call); }
    /* Item_802694CC: checked against melee/it/item.h. */
    { const struct M3dNativeCall call={0x802694cc,(void(*)(void))Item_802694CC,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* Item_8026A8EC: checked against melee/it/item.h. */
    { const struct M3dNativeCall call={0x8026a8ec,(void(*)(void))Item_8026A8EC,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* Item_8026AB54: checked against melee/it/item.h. */
    { const struct M3dNativeCall call={0x8026ab54,(void(*)(void))Item_8026AB54,M3D_VOID,3,
        {M3D_OBJECT,M3D_OBJECT,M3D_I32},{-1,-1,-1},{1,1,0},0}; m3d_native_register(&call); }
    /* Item_8026AE60: checked against melee/it/item.h. */
    { const struct M3dNativeCall call={0x8026ae60,(void(*)(void))Item_8026AE60,M3D_U32,0,
        {0},{0},{0},0}; m3d_native_register(&call); }
    /* Item_8026AE84: checked against melee/it/item.h. */
    { const struct M3dNativeCall call={0x8026ae84,(void(*)(void))Item_8026AE84,M3D_VOID,4,
        {M3D_OBJECT,M3D_I32,M3D_U8,M3D_U8},{-1,-1,-1,-1},{9,0,0,0},0}; m3d_native_register(&call); }
    /* Item_8026B074: checked against melee/it/item.h. */
    { const struct M3dNativeCall call={0x8026b074,(void(*)(void))Item_8026B074,M3D_VOID,1,
        {M3D_OBJECT},{-1},{9},0}; m3d_native_register(&call); }
    /* itIsHeavy: checked against melee/it/it_26B1.h. */
    { const struct M3dNativeCall call={0x8026b2b4,(void(*)(void))itIsHeavy,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* itGetHoldKind: checked against melee/it/it_26B1.h. */
    { const struct M3dNativeCall call={0x8026b320,(void(*)(void))itGetHoldKind,M3D_I32,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* it_8026B3A8: checked against melee/it/it_26B1.h. */
    { const struct M3dNativeCall call={0x8026b3a8,(void(*)(void))it_8026B3A8,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* it_8026B894: checked against melee/it/it_26B1.h. */
    { const struct M3dNativeCall call={0x8026b894,(void(*)(void))it_8026B894,M3D_U8,2,
        {M3D_OBJECT,M3D_OBJECT},{-1,-1},{1,1},0}; m3d_native_register(&call); }
    /* it_8026C220: checked against melee/it/it_26B1.h. */
    { const struct M3dNativeCall call={0x8026c220,(void(*)(void))it_8026C220,M3D_VOID,2,
        {M3D_OBJECT,M3D_OBJECT},{-1,-1},{1,1},0}; m3d_native_register(&call); }
    /* it_8026D9A0: checked against melee/it/itgroundcoll.h. */
    { const struct M3dNativeCall call={0x8026d9a0,(void(*)(void))it_8026D9A0,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* it_8026DAA8: checked against melee/it/itgroundcoll.h. */
    { const struct M3dNativeCall call={0x8026daa8,(void(*)(void))it_8026DAA8,M3D_I32,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* it_8026DD5C: checked against melee/it/itgroundcoll.h. */
    { const struct M3dNativeCall call={0x8026dd5c,(void(*)(void))it_8026DD5C,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* it_8026DFB0: checked against melee/it/itgroundcoll.h. */
    { const struct M3dNativeCall call={0x8026dfb0,(void(*)(void))it_8026DFB0,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* it_8027236C: checked against melee/it/itcoll.h. */
    { const struct M3dNativeCall call={0x8027236c,(void(*)(void))it_8027236C,M3D_OBJECT,1,
        {M3D_OBJECT},{-1},{1},1}; m3d_native_register(&call); }
    /* it_80272460: checked against melee/it/itcoll.h. */
    { const struct M3dNativeCall call={0x80272460,(void(*)(void))it_80272460,M3D_VOID,3,
        {M3D_OBJECT,M3D_U32,M3D_OBJECT},{-1,-1,-1},{12,0,1},0}; m3d_native_register(&call); }
    /* it_802725D4: checked against melee/it/it_2725.h. */
    { const struct M3dNativeCall call={0x802725d4,(void(*)(void))it_802725D4,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* it_80272860: checked against melee/it/it_2725.h. */
    { const struct M3dNativeCall call={0x80272860,(void(*)(void))it_80272860,M3D_VOID,3,
        {M3D_OBJECT,M3D_F32,M3D_F32},{-1,-1,-1},{1,0,0},0}; m3d_native_register(&call); }
    /* it_80272940: checked against melee/it/it_2725.h. */
    { const struct M3dNativeCall call={0x80272940,(void(*)(void))it_80272940,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* it_80272C6C: checked against melee/it/it_2725.h. */
    { const struct M3dNativeCall call={0x80272c6c,(void(*)(void))it_80272C6C,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* it_80272C90: checked against melee/it/it_2725.h. */
    { const struct M3dNativeCall call={0x80272c90,(void(*)(void))it_80272C90,M3D_OBJECT,1,
        {M3D_OBJECT},{-1},{1},3}; m3d_native_register(&call); }
    /* it_80272CC0: checked against melee/it/it_2725.h. */
    { const struct M3dNativeCall call={0x80272cc0,(void(*)(void))it_80272CC0,M3D_OBJECT,2,
        {M3D_OBJECT,M3D_I32},{-1,-1},{1,0},3}; m3d_native_register(&call); }
    /* itColl_BounceOffVictim: checked against melee/it/it_2725.h. */
    { const struct M3dNativeCall call={0x80272db0,(void(*)(void))itColl_BounceOffVictim,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* it_80273030: checked against melee/it/it_2725.h. */
    { const struct M3dNativeCall call={0x80273030,(void(*)(void))it_80273030,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* itColl_BounceOffShield: checked against melee/it/it_2725.h. */
    { const struct M3dNativeCall call={0x80273078,(void(*)(void))itColl_BounceOffShield,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* it_80273130: checked against melee/it/it_2725.h. */
    { const struct M3dNativeCall call={0x80273130,(void(*)(void))it_80273130,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* it_802731E0: checked against melee/it/it_2725.h. */
    { const struct M3dNativeCall call={0x802731e0,(void(*)(void))it_802731E0,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* it_8027321C: checked against melee/it/it_2725.h. */
    { const struct M3dNativeCall call={0x8027321c,(void(*)(void))it_8027321C,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* it_80273408: checked against melee/it/it_2725.h. */
    { const struct M3dNativeCall call={0x80273408,(void(*)(void))it_80273408,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* it_80274658: checked against melee/it/it_2725.h. */
    { const struct M3dNativeCall call={0x80274658,(void(*)(void))it_80274658,M3D_I32,2,
        {M3D_OBJECT,M3D_F32},{-1,-1},{1,0},0}; m3d_native_register(&call); }
    /* it_80275158: checked against melee/it/it_2725.h. */
    { const struct M3dNativeCall call={0x80275158,(void(*)(void))it_80275158,M3D_VOID,2,
        {M3D_OBJECT,M3D_F32},{-1,-1},{1,0},0}; m3d_native_register(&call); }
    /* it_802758D4: checked against melee/it/ithitbox.h. */
    { const struct M3dNativeCall call={0x802758d4,(void(*)(void))it_802758D4,M3D_F32,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* it_80276214: checked against melee/it/itmaplib.h. */
    { const struct M3dNativeCall call={0x80276214,(void(*)(void))it_80276214,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* it_802762B0: checked against melee/it/itmaplib.h. */
    { const struct M3dNativeCall call={0x802762b0,(void(*)(void))it_802762B0,M3D_VOID,1,
        {M3D_OBJECT},{-1},{9},0}; m3d_native_register(&call); }
    /* it_802762BC: checked against melee/it/itmaplib.h. */
    { const struct M3dNativeCall call={0x802762bc,(void(*)(void))it_802762BC,M3D_VOID,1,
        {M3D_OBJECT},{-1},{9},0}; m3d_native_register(&call); }
    /* it_80276308: checked against melee/it/itmaplib.h. */
    { const struct M3dNativeCall call={0x80276308,(void(*)(void))it_80276308,M3D_I32,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* it_8027781C: checked against melee/it/itmaplib.h. */
    { const struct M3dNativeCall call={0x8027781c,(void(*)(void))it_8027781C,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* itFoxLaser_Logic94_Clanked: checked against melee/it/kinds/itfoxlaser.h. */
    { const struct M3dNativeCall call={0x8029ca78,(void(*)(void))itFoxLaser_Logic94_Clanked,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* itFoxLaser_Logic94_Reflected: checked against melee/it/kinds/itfoxlaser.h. */
    { const struct M3dNativeCall call={0x8029ca80,(void(*)(void))itFoxLaser_Logic94_Reflected,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* itFoxLaser_Logic94_Absorbed: checked against melee/it/kinds/itfoxlaser.h. */
    { const struct M3dNativeCall call={0x8029cc4c,(void(*)(void))itFoxLaser_Logic94_Absorbed,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* itFoxLaser_Logic94_ShieldBounced: checked against melee/it/kinds/itfoxlaser.h. */
    { const struct M3dNativeCall call={0x8029cc54,(void(*)(void))itFoxLaser_Logic94_ShieldBounced,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* itFoxLaser_Logic94_HitShield: checked against melee/it/kinds/itfoxlaser.h. */
    { const struct M3dNativeCall call={0x8029ccf0,(void(*)(void))itFoxLaser_Logic94_HitShield,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* itFoxLaser_Logic94_EvtUnk: checked against melee/it/kinds/itfoxlaser.h. */
    { const struct M3dNativeCall call={0x8029ccf8,(void(*)(void))itFoxLaser_Logic94_EvtUnk,M3D_VOID,2,
        {M3D_OBJECT,M3D_OBJECT},{-1,-1},{1,1},0}; m3d_native_register(&call); }
    /* it_802AA810: checked against melee/it/kinds/itnesspkflash.h. */
    { const struct M3dNativeCall call={0x802aa810,(void(*)(void))it_802AA810,M3D_U8,2,
        {M3D_OBJECT,M3D_OBJECT},{-1,-1},{1,8},0}; m3d_native_register(&call); }
    /* it_802AB4B8: checked against melee/it/kinds/itnesspkthunderball.h. */
    { const struct M3dNativeCall call={0x802ab4b8,(void(*)(void))it_802AB4B8,M3D_U8,2,
        {M3D_OBJECT,M3D_OBJECT},{-1,-1},{1,8},0}; m3d_native_register(&call); }
    /* itNesspkthundertrail_UnkMotion0_Coll: checked against melee/it/kinds/itnesspkthundertrail.h. */
    { const struct M3dNativeCall call={0x802ac8a0,(void(*)(void))itNesspkthundertrail_UnkMotion0_Coll,M3D_U8,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* it_802F2810: checked against melee/it/kinds/itkirby_2F23.h. */
    { const struct M3dNativeCall call={0x802f2810,(void(*)(void))it_802F2810,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
    /* it_802F28C8: checked against melee/it/kinds/it_2F28.h. */
    { const struct M3dNativeCall call={0x802f28c8,(void(*)(void))it_802F28C8,M3D_VOID,3,
        {M3D_OBJECT,M3D_I32,M3D_F32},{-1,-1,-1},{1,0,0},0}; m3d_native_register(&call); }
    /* GXSetVtxDesc: checked against dolphin/gx/GXGeometry.h. */
    { const struct M3dNativeCall call={0x8033bf00,(void(*)(void))GXSetVtxDesc,M3D_VOID,2,
        {M3D_I32,M3D_I32},{-1,-1},{0,0},0}; m3d_native_register(&call); }
    /* GXClearVtxDesc: checked against dolphin/gx/GXGeometry.h. */
    { const struct M3dNativeCall call={0x8033c3c8,(void(*)(void))GXClearVtxDesc,M3D_VOID,0,
        {0},{0},{0},0}; m3d_native_register(&call); }
    /* GXSetVtxAttrFmt: checked against dolphin/gx/GXGeometry.h. */
    { const struct M3dNativeCall call={0x8033c414,(void(*)(void))GXSetVtxAttrFmt,M3D_VOID,5,
        {M3D_I32,M3D_I32,M3D_I32,M3D_I32,M3D_U8},{-1,-1,-1,-1,-1},{0,0,0,0,0},0}; m3d_native_register(&call); }
    /* GXSetNumTexGens: checked against dolphin/gx/GXGeometry.h. */
    { const struct M3dNativeCall call={0x8033cb78,(void(*)(void))GXSetNumTexGens,M3D_VOID,1,
        {M3D_U8},{-1},{0},0}; m3d_native_register(&call); }
    /* GXBegin: checked against dolphin/gx/GXGeometry.h. */
    { const struct M3dNativeCall call={0x8033d0dc,(void(*)(void))GXBegin,M3D_VOID,3,
        {M3D_I32,M3D_I32,M3D_U16},{-1,-1,-1},{0,0,0},0}; m3d_native_register(&call); }
    /* GXSetLineWidth: checked against dolphin/gx/GXGeometry.h. */
    { const struct M3dNativeCall call={0x8033d240,(void(*)(void))GXSetLineWidth,M3D_VOID,2,
        {M3D_U8,M3D_I32},{-1,-1},{0,0},0}; m3d_native_register(&call); }
    /* GXSetCullMode: checked against dolphin/gx/GXCull.h. */
    { const struct M3dNativeCall call={0x8033d350,(void(*)(void))GXSetCullMode,M3D_VOID,1,
        {M3D_I32},{-1},{0},0}; m3d_native_register(&call); }
    /* GXSetNumChans: checked against dolphin/gx/GXLighting.h. */
    { const struct M3dNativeCall call={0x8033e55c,(void(*)(void))GXSetNumChans,M3D_VOID,1,
        {M3D_U8},{-1},{0},0}; m3d_native_register(&call); }
    /* GXSetChanCtrl: checked against dolphin/gx/GXLighting.h. */
    { const struct M3dNativeCall call={0x8033e5a8,(void(*)(void))GXSetChanCtrl,M3D_VOID,7,
        {M3D_I32,M3D_U8,M3D_I32,M3D_I32,M3D_U32,M3D_I32,M3D_I32},{-1,-1,-1,-1,-1,-1,-1},{0,0,0,0,0,0,0},0}; m3d_native_register(&call); }
    /* GXSetTevOp: checked against dolphin/gx/GXTev.h. */
    { const struct M3dNativeCall call={0x8033fdc4,(void(*)(void))GXSetTevOp,M3D_VOID,2,
        {M3D_I32,M3D_I32},{-1,-1},{0,0},0}; m3d_native_register(&call); }
    /* GXSetTevClampMode: checked against dolphin/gx/GXTev.h. */
    { const struct M3dNativeCall call={0x80340518,(void(*)(void))GXSetTevClampMode,M3D_VOID,2,
        {M3D_I32,M3D_I32},{-1,-1},{0,0},0}; m3d_native_register(&call); }
    /* GXSetAlphaCompare: checked against dolphin/gx/GXTev.h. */
    { const struct M3dNativeCall call={0x8034051c,(void(*)(void))GXSetAlphaCompare,M3D_VOID,5,
        {M3D_I32,M3D_U8,M3D_I32,M3D_I32,M3D_U8},{-1,-1,-1,-1,-1},{0,0,0,0,0},0}; m3d_native_register(&call); }
    /* GXSetTevOrder: checked against dolphin/gx/GXTev.h. */
    { const struct M3dNativeCall call={0x803405f0,(void(*)(void))GXSetTevOrder,M3D_VOID,4,
        {M3D_I32,M3D_I32,M3D_I32,M3D_I32},{-1,-1,-1,-1},{0,0,0,0},0}; m3d_native_register(&call); }
    /* GXSetNumTevStages: checked against dolphin/gx/GXTev.h. */
    { const struct M3dNativeCall call={0x80340790,(void(*)(void))GXSetNumTevStages,M3D_VOID,1,
        {M3D_U8},{-1},{0},0}; m3d_native_register(&call); }
    /* GXSetBlendMode: checked against dolphin/gx/GXPixel.h. */
    { const struct M3dNativeCall call={0x80340c3c,(void(*)(void))GXSetBlendMode,M3D_VOID,4,
        {M3D_I32,M3D_I32,M3D_I32,M3D_I32},{-1,-1,-1,-1},{0,0,0,0},0}; m3d_native_register(&call); }
    /* GXSetColorUpdate: checked against dolphin/gx/GXPixel.h. */
    { const struct M3dNativeCall call={0x80340d40,(void(*)(void))GXSetColorUpdate,M3D_VOID,1,
        {M3D_U8},{-1},{0},0}; m3d_native_register(&call); }
    /* GXSetAlphaUpdate: checked against dolphin/gx/GXPixel.h. */
    { const struct M3dNativeCall call={0x80340d80,(void(*)(void))GXSetAlphaUpdate,M3D_VOID,1,
        {M3D_U8},{-1},{0},0}; m3d_native_register(&call); }
    /* GXSetZMode: checked against dolphin/gx/GXPixel.h. */
    { const struct M3dNativeCall call={0x80340dc0,(void(*)(void))GXSetZMode,M3D_VOID,3,
        {M3D_U8,M3D_I32,M3D_U8},{-1,-1,-1},{0,0,0},0}; m3d_native_register(&call); }
    /* GXSetZCompLoc: checked against dolphin/gx/GXPixel.h. */
    { const struct M3dNativeCall call={0x80340e38,(void(*)(void))GXSetZCompLoc,M3D_VOID,1,
        {M3D_U8},{-1},{0},0}; m3d_native_register(&call); }
    /* GXSetCurrentMtx: checked against dolphin/gx/GXTransform.h. */
    { const struct M3dNativeCall call={0x80341510,(void(*)(void))GXSetCurrentMtx,M3D_VOID,1,
        {M3D_U32},{-1},{0},0}; m3d_native_register(&call); }
    /* HSD_StateInvalidate: checked against sysdolphin/baselib/state.h. */
    { const struct M3dNativeCall call={0x80361fc4,(void(*)(void))HSD_StateInvalidate,M3D_VOID,1,
        {M3D_I32},{-1},{0},0}; m3d_native_register(&call); }
    /* HSD_StateInitTev: checked against sysdolphin/baselib/tev.h. */
    { const struct M3dNativeCall call={0x803624d8,(void(*)(void))HSD_StateInitTev,M3D_VOID,0,
        {0},{0},{0},0}; m3d_native_register(&call); }
    /* HSD_AObjReqAnim: checked against sysdolphin/baselib/aobj.h. */
    { const struct M3dNativeCall call={0x8036410c,(void(*)(void))HSD_AObjReqAnim,M3D_VOID,2,
        {M3D_OBJECT,M3D_F32},{-1,-1},{11,0},0}; m3d_native_register(&call); }
    /* HSD_AObjSetRate: checked against sysdolphin/baselib/aobj.h. */
    { const struct M3dNativeCall call={0x8036530c,(void(*)(void))HSD_AObjSetRate,M3D_VOID,2,
        {M3D_OBJECT,M3D_F32},{-1,-1},{11,0},0}; m3d_native_register(&call); }
    /* HSD_CObjGetCurrent: checked against sysdolphin/baselib/cobj.h. */
    { const struct M3dNativeCall call={0x8036a288,(void(*)(void))HSD_CObjGetCurrent,M3D_OBJECT,0,
        {0},{0},{0},17}; m3d_native_register(&call); }
    /* HSD_ClearVtxDesc: checked against sysdolphin/baselib/pobj.h. */
    { const struct M3dNativeCall call={0x8036c244,(void(*)(void))HSD_ClearVtxDesc,M3D_VOID,0,
        {0},{0},{0},0}; m3d_native_register(&call); }
    /* HSD_JObjReqAnimAll: checked against sysdolphin/baselib/jobj.h. */
    { const struct M3dNativeCall call={0x8036f8bc,(void(*)(void))HSD_JObjReqAnimAll,M3D_VOID,2,
        {M3D_OBJECT,M3D_F32},{-1,-1},{3,0},0}; m3d_native_register(&call); }
    /* HSD_JObjAnim: checked against sysdolphin/baselib/jobj.h. */
    { const struct M3dNativeCall call={0x80370780,(void(*)(void))HSD_JObjAnim,M3D_VOID,1,
        {M3D_OBJECT},{-1},{3},0}; m3d_native_register(&call); }
    /* HSD_JObjAnimAll: checked against sysdolphin/baselib/jobj.h. */
    { const struct M3dNativeCall call={0x80370928,(void(*)(void))HSD_JObjAnimAll,M3D_VOID,1,
        {M3D_OBJECT},{-1},{3},0}; m3d_native_register(&call); }
    /* HSD_JObjGetDObj: checked against sysdolphin/baselib/jobj.h. */
    { const struct M3dNativeCall call={0x80371bec,(void(*)(void))HSD_JObjGetDObj,M3D_OBJECT,1,
        {M3D_OBJECT},{-1},{3},14}; m3d_native_register(&call); }
    /* HSD_JObjSetFlags: checked against sysdolphin/baselib/jobj.h. */
    { const struct M3dNativeCall call={0x80371d00,(void(*)(void))HSD_JObjSetFlags,M3D_VOID,2,
        {M3D_OBJECT,M3D_U32},{-1,-1},{3,0},0}; m3d_native_register(&call); }
    /* HSD_JObjSetFlagsAll: checked against sysdolphin/baselib/jobj.h. */
    { const struct M3dNativeCall call={0x80371d9c,(void(*)(void))HSD_JObjSetFlagsAll,M3D_VOID,2,
        {M3D_OBJECT,M3D_U32},{-1,-1},{3,0},0}; m3d_native_register(&call); }
    /* HSD_JObjClearFlags: checked against sysdolphin/baselib/jobj.h. */
    { const struct M3dNativeCall call={0x80371f00,(void(*)(void))HSD_JObjClearFlags,M3D_VOID,2,
        {M3D_OBJECT,M3D_U32},{-1,-1},{3,0},0}; m3d_native_register(&call); }
    /* HSD_JObjSetMtxDirtySub: checked against sysdolphin/baselib/jobj.h. */
    { const struct M3dNativeCall call={0x803732e8,(void(*)(void))HSD_JObjSetMtxDirtySub,M3D_VOID,1,
        {M3D_OBJECT},{-1},{3},0}; m3d_native_register(&call); }
    /* HSD_StateInitDirect: checked against sysdolphin/baselib/displayfunc.h. */
    { const struct M3dNativeCall call={0x803738d0,(void(*)(void))HSD_StateInitDirect,M3D_VOID,2,
        {M3D_I32,M3D_U32},{-1,-1},{0,0},0}; m3d_native_register(&call); }
    /* HSD_Randf: checked against sysdolphin/baselib/random.h. */
    { const struct M3dNativeCall call={0x80380528,(void(*)(void))HSD_Randf,M3D_F32,0,
        {0},{0},{0},0}; m3d_native_register(&call); }
    /* HSD_Randi: checked against sysdolphin/baselib/random.h. */
    { const struct M3dNativeCall call={0x80380580,(void(*)(void))HSD_Randi,M3D_I32,1,
        {M3D_I32},{-1},{0},0}; m3d_native_register(&call); }
    /* GObj_Create: checked against sysdolphin/baselib/gobj.h. */
    { const struct M3dNativeCall call={0x803901f0,(void(*)(void))GObj_Create,M3D_OBJECT,3,
        {M3D_U16,M3D_U8,M3D_U8},{-1,-1,-1},{0,0,0},1}; m3d_native_register(&call); }
    /* HSD_GObjGXLink_8039084C: checked against sysdolphin/baselib/gobjgxlink.h. */
    { const struct M3dNativeCall call={0x8039084c,(void(*)(void))HSD_GObjGXLink_8039084C,M3D_VOID,1,
        {M3D_OBJECT},{-1},{1},0}; m3d_native_register(&call); }
}
