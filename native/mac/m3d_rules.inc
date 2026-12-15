/* Melee's Rules panel, option artwork, arrows, highlight and SIS font. The
 * original seven-row artwork is reused for rules and additional-rule pages.
 * Item Switch opens the game's unmodified item grid and frequency control. */
#include "pc/m3d_menu.h"
#include <stdio.h>
#include <melee/lb/lb_00B0.h>
#include <sysdolphin/baselib/dobj.h>
/* Text stays in fixed columns inside the native artwork. SIS fitting caps
 * long values at 6.6 world units, leaving both arrows unobstructed. */
static HSD_GObj* big_rules_object;
static HSD_JObj* big_rules_parts[7][17];
static HSD_Text *big_rules_text[7],*big_rules_value[7];
static int big_rules_lines[7];
static void big_rules_destroy(void* unused) {
    for(int i=0;i<7;i++)if(big_rules_text[i]){HSD_SisLib_803A5CC4(big_rules_text[i]);big_rules_text[i]=NULL;}
    for(int i=0;i<7;i++)if(big_rules_value[i]){HSD_SisLib_803A5CC4(big_rules_value[i]);big_rules_value[i]=NULL;}
    big_rules_object=NULL;
}
static void big_rules_frame(HSD_GObj* object) {
    for(int i=0;i<7;i++) {
        HSD_JObj** p=big_rules_parts[i];int selected=mn_804A04F0.hovered_selection==i;
        if(i>=m3d_MenuRuleCount()){HSD_JObjSetFlagsAll(p[0],JOBJ_HIDDEN);big_rules_text[i]->hidden=big_rules_value[i]->hidden=1;continue;}
        HSD_JObjClearFlagsAll(p[0],JOBJ_HIDDEN);big_rules_text[i]->hidden=big_rules_value[i]->hidden=0;
        HSD_JObjReqAnimAll(p[2],selected?25:0);HSD_JObjAnimAll(p[2]);
        HSD_JObjSetFlagsAll(p[7],JOBJ_HIDDEN); /* replace only baked-in words */
        if(selected){HSD_JObjClearFlagsAll(p[16],JOBJ_HIDDEN);}else HSD_JObjSetFlagsAll(p[16],JOBJ_HIDDEN);
        int field=m3d_MenuRule(i);
        if(selected&&(field<100||field==107||field==108))HSD_JObjClearFlagsAll(p[13],JOBJ_HIDDEN);else HSD_JObjSetFlagsAll(p[13],JOBJ_HIDDEN);
        HSD_JObjSetFlagsAll(p[8],JOBJ_HIDDEN);
        Vec3 pos;lb_8000B1CC(p[7],NULL,&pos);
        HSD_Text* text=big_rules_text[i];text->pos_x=pos.x;text->pos_y=-pos.y-.5f;text->pos_z=pos.z;
        HSD_SisLib_803A70A0(text,big_rules_lines[i],"%s",m3d_MenuRuleLabel(i));
        HSD_Text* value=big_rules_value[i];value->pos_x=pos.x+13.3f;value->pos_y=text->pos_y;value->pos_z=pos.z;
        HSD_SisLib_803A70A0(value,0,"%s",m3d_MenuRuleValue(i));
        GXColor color=selected?(GXColor){40,40,40,255}:(GXColor){255,210,80,255};HSD_SisLib_803A74F0(text,big_rules_lines[i],&color);
        GXColor foreground=selected?(GXColor){255,255,255,255}:(GXColor){255,210,80,255};HSD_SisLib_803A74F0(value,0,&foreground);
    }
}
static HSD_GObj* big_rules_build(void) {
    HSD_GObj* g=GObj_Create(6,7,0x80);big_rules_object=g;
    HSD_JObj* root=HSD_JObjLoadJoint(DP(HSD_Joint,MenMainConRl_Top.joint));
    HSD_GObjObject_80390A70(g,HSD_GObj_JObjKind,root);GObj_SetupGXLink(g,HSD_GObj_JObjCallback,4,0x80);
    HSD_JObjAddAnimAll(root,DP(HSD_AnimJoint,MenMainConRl_Top.animjoint),DP(HSD_MatAnimJoint,MenMainConRl_Top.matanim_joint),DP(HSD_ShapeAnimJoint,MenMainConRl_Top.shapeanim_joint));
    HSD_JObjReqAnimAll(root,0);HSD_JObjAnimAll(root);
    HSD_JObj* slots[10];for(int i=0;i<10;i++)lb_80011E24(root,&slots[i],i,-1);
    for(int i=0;i<7;i++) {
        HSD_JObj* slot=slots[mn_803EC600[i]];HSD_JObjReqAnim(slot,7);HSD_JObjAnim(slot);
        HSD_JObj* cursor=HSD_JObjLoadJoint(DP(HSD_Joint,MenMainCursorRl_Top.joint));
        HSD_JObjAddAnimAll(cursor,DP(HSD_AnimJoint,MenMainCursorRl_Top.animjoint),DP(HSD_MatAnimJoint,MenMainCursorRl_Top.matanim_joint),DP(HSD_ShapeAnimJoint,MenMainCursorRl_Top.shapeanim_joint));
        HSD_JObjReqAnimAll(cursor,0);HSD_JObjAnimAll(cursor);
        for(int j=0;j<17;j++)lb_80011E24(cursor,&big_rules_parts[i][j],j,-1);
        HSD_JObjAddChild(slot,cursor);
        HSD_Text* text=big_rules_text[i]=HSD_SisLib_803A6754(0,mn_804D6BB4);text->default_kerning=1;
        text->font_size.x=text->font_size.y=.026f;text->box_size_x=8.0f/.026f;text->default_fitting=1;big_rules_lines[i]=HSD_SisLib_803A6B98(text,0,0," ");
        text=big_rules_value[i]=HSD_SisLib_803A6754(0,mn_804D6BB4);text->default_kerning=1;text->font_size.x=text->font_size.y=.026f;text->box_size_x=6.6f/.026f;text->default_fitting=1;text->default_alignment=1;HSD_SisLib_803A6B98(text,0,0," ");
    }
    GObj_InitUserData(g,0,big_rules_destroy,(void*)1);HSD_GObj_SetupProc(g,big_rules_frame,0);big_rules_frame(g);
    fprintf(stderr,"M3D MENU RULES native_scene=1 native_panel=1 rows=7\n");return g;
}
static void big_rules_input(unsigned buttons) {
    mn_804A04F0.buttons=buttons;
    if(buttons&MenuInput_Back){sfxBack();if(m3d_MenuRuleBack()){mn_804A04F0.hovered_selection=0;return;}HSD_GObjFree(big_rules_object);mn_80229894(MENU_KIND_MAIN,0,3);return;}
    int count=m3d_MenuRuleCount();
    if(buttons&MenuInput_Up){mn_804A04F0.hovered_selection=(mn_804A04F0.hovered_selection+count-1)%count;sfxMove();}
    else if(buttons&MenuInput_Down){mn_804A04F0.hovered_selection=(mn_804A04F0.hovered_selection+1)%count;sfxMove();}
    else if(buttons&(MenuInput_Left|MenuInput_Right))m3d_MenuRuleAdjust(mn_804A04F0.hovered_selection,buttons&MenuInput_Left?-1:1);
    else if(buttons&MenuInput_StartButton)m3d_MenuContinue();
    else if(buttons&(MenuInput_Confirm|MenuInput_AButton)) {
        int old_field=m3d_MenuRule(mn_804A04F0.hovered_selection);
        if(m3d_MenuRuleActivate(mn_804A04F0.hovered_selection)) {
            HSD_GObjFree(big_rules_object);mnItemSw_802358C0();HSD_GObjFree(HSD_GObj_CurrentInvokedProcGObj);return;
        }if(old_field>=100&&old_field!=107&&old_field!=108)mn_804A04F0.hovered_selection=0;
    }
}
