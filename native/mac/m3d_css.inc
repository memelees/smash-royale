/* Included by mncharsel.c: reuse its camera, background, menu model, hand,
 * token and Akaneia's shipped 32-portrait grid. No generated portrait grid. */
#include "pc/m3d_menu.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sysdolphin/baselib/tobj.h>
#include <sysdolphin/baselib/dobj.h>
typedef struct DISC_STRUCT {
    u8 hud,external,state,timer,vs,sp;u16 pad;u32 sfx;float left,right,top,bottom;
} BigCssDiscIcon;
static HSD_Archive* big_css_metadata;
static HSD_JObj *big_css_grid,*big_css_hand,*big_css_token;
static HSD_Text* big_css_caption;
static HSD_JObj* big_css_portraits[2];
static HSD_Text *big_css_panel_names[2],*big_css_panel_headers[2],*big_css_questions[2];
static int big_css_panel,big_css_stride,big_css_external[41];
static int big_css_caption_line,big_css_count,big_css_selected,big_css_hover,big_css_clock,big_css_axis;
static struct {int character;float l,r,t,b;} big_css_icons[40];
static float big_css_x,big_css_y;
static int big_css_local,big_css_humans=1,big_css_ready,big_css_running,big_css_last_visible;
static HSD_JObj *big_css_hands[32],*big_css_tokens[32];
static HSD_Text *big_css_labels[32],*big_css_numbers[32];
static int big_css_label_line[32];
static int big_css_result_visits;
static void big_css_tint(HSD_JObj* j,GXColor c) {
    for(;j;j=j->next){for(HSD_DObj* d=j->u.dobj;d;d=d->next)if(d->mobj&&d->mobj->mat){
        d->mobj->mat->diffuse=c;d->mobj->mat->ambient=c;
        d->mobj->rendermode=(d->mobj->rendermode&~RENDER_DIFFUSE_BITS)|RENDER_DIFFUSE_MAT;
    }if(j->child)big_css_tint(j->child,c);}
}
static void big_css_hide_digit(HSD_JObj* j,int id);
static void big_css_refresh(void);
static void big_css_publish(void) {
    const char* path=getenv("MELEE3D_NATIVE_MENU_OUTPUT");if(!path)return;
    FILE* f=fopen(path,"w");if(f){fprintf(f,"%d %.4f %.4f %d %d %d %d\n",m3d_MenuCharacter(),big_css_x,big_css_y,big_css_ready,m3d_MenuSelection(),m3d_MenuCostume(),m3d_MenuCpuCharacter());fclose(f);}
}
static void big_css_state(bool initial) {
    const char* path=getenv("MELEE3D_NATIVE_MENU_STATE");if(!path)return;
    FILE* f=fopen(path,"r");if(!f)return;int local,humans,running,cpu=-1;char line[256];
    if(!fgets(line,sizeof line,f)||sscanf(line,"%d %d %d %d",&local,&humans,&running,&cpu)<3||local<0||local>=humans||humans<1||humans>32){fclose(f);return;}
    big_css_local=local;big_css_humans=humans;big_css_running=running;int old_cpu=m3d_MenuCpuCharacter();if(local>0)m3d_MenuCpuChoose(cpu);
    /* A snapshot replaces the previous roster. Withdraw departed hands and
     * Ready labels before restoring the peers actually present this time. */
    if(!initial)for(int i=0;i<32;i++)if(i!=local){
        HSD_JObjSetFlagsAll(big_css_hands[i],JOBJ_HIDDEN);HSD_JObjSetFlagsAll(big_css_tokens[i],JOBJ_HIDDEN);
        big_css_numbers[i]->hidden=1;
        HSD_SisLib_803A70A0(big_css_labels[i],big_css_label_line[i],"P%d",i+1);
    }
    int seat,character,ready;float x,y;
    while(fgets(line,sizeof line,f)){int costume=0;if(sscanf(line,"%d %d %d %f %f %d",&seat,&character,&ready,&x,&y,&costume)<5)continue;
        if(seat<0||seat>=humans||(character!=-1&&!m3d_lab_character_name(character))||!isfinite(x)||!isfinite(y)||fabsf(x)>36||fabsf(y)>25)continue;
        if(initial){if(seat==local){m3d_MenuChoose(character);m3d_MenuCostumeSet(costume);}continue;}
        if(seat==local)continue;
        int icon=0;for(int i=0;i<big_css_count;i++)if(big_css_icons[i].character==character||(character==19&&big_css_icons[i].character==18)){icon=i;break;}
        HSD_JObjClearFlagsAll(big_css_hands[seat],JOBJ_HIDDEN);HSD_JObjClearFlagsAll(big_css_tokens[seat],JOBJ_HIDDEN);big_css_hide_digit(big_css_hands[seat],3);big_css_hide_digit(big_css_tokens[seat],4);
        HSD_JObjSetTranslateX(big_css_hands[seat],x-2.7f);HSD_JObjSetTranslateY(big_css_hands[seat],y+2);
        HSD_JObjSetTranslateX(big_css_tokens[seat],(big_css_icons[icon].l+big_css_icons[icon].r)*.5f);
        HSD_JObjSetTranslateY(big_css_tokens[seat],(big_css_icons[icon].t+big_css_icons[icon].b)*.5f);
        big_css_numbers[seat]->hidden=0;big_css_numbers[seat]->pos_x=x-1;big_css_numbers[seat]->pos_y=-y-3;
        HSD_SisLib_803A70A0(big_css_labels[seat],big_css_label_line[seat],"P%d%s",seat+1,ready?" Ready":"");
    }fclose(f);if(!initial&&old_cpu!=m3d_MenuCpuCharacter())big_css_refresh();
}

static void big_css_hide_digit(HSD_JObj* j,int id){HSD_JObj* digit=NULL;lb_80011E24(j,&digit,id,-1);if(digit)HSD_JObjSetFlagsAll(digit,JOBJ_HIDDEN);}
static HSD_JObj* big_css_model(StaticModelDesc* d,int layer) {
    HSD_GObj* g=GObj_Create(4,5,0x80);HSD_JObj* j=HSD_JObjLoadJoint(DP(HSD_Joint,d->joint));
    HSD_GObjObject_80390A70(g,HSD_GObj_JObjKind,j);GObj_SetupGXLink(g,HSD_GObj_JObjCallback,layer,0x80);
    HSD_JObjAddAnimAll(j,DP(HSD_AnimJoint,d->animjoint),DP(HSD_MatAnimJoint,d->matanim_joint),DP(HSD_ShapeAnimJoint,d->shapeanim_joint));
    HSD_JObjReqAnimAll(j,0);HSD_JObjAnimAll(j);
    HSD_ForeachAnim(j,JOBJ_TYPE,ALL_TYPE_MASK,HSD_AObjStopAnim,AOBJ_ARG_AOV,NULL);return j;
}
static void big_css_place(HSD_JObj* j,float x,float y,float scale) {
    HSD_JObjSetTranslateX(j,x);HSD_JObjSetTranslateY(j,y);
    HSD_JObjSetScaleX(j,scale);HSD_JObjSetScaleY(j,scale);HSD_JObjSetScaleZ(j,scale);
}
static const char* big_css_name(int character) {
    const char* n=m3d_lab_character_name(character);
    if(character<0)return "Random";
    if(!n)return "Fighter";
    if(!strcmp(n,"dedede"))return "King Dedede";
    if(!strcmp(n,"gamewatch"))return "Mr. Game & Watch";
    if(!strcmp(n,"iceclimbers"))return "Ice Climbers";
    if(!strcmp(n,"dk"))return "Donkey Kong";
    if(!strcmp(n,"falcon"))return "Captain Falcon";
    if(!strcmp(n,"drmario"))return "Dr. Mario";
    if(!strcmp(n,"younglink"))return "Young Link";
    static char name[32];snprintf(name,sizeof name,"%s",n);if(name[0]>='a'&&name[0]<='z')name[0]-=32;return name;
}
/* The original VS menu supplies its backgrounds and large costume portraits.
 * Attach the same m-ex portrait animation as the shipped donor CSS; no new
 * portrait images, generated panel geometry, or per-CPU counters are needed. */
static HSD_JObj* big_css_restore(int id,float x,float y) {
 HSD_JObj* j=NULL;lb_80011E24(mnCharSel_804D6CC0,&j,id,-1);if(!j)return NULL;
 for(HSD_JObj* p=j;p;p=p->parent)HSD_JObjClearFlags(p,JOBJ_HIDDEN);
 HSD_JObjSetTranslateX(j,x);HSD_JObjSetTranslateY(j,y);HSD_JObjSetScaleX(j,1.65f);return j;
}
static void big_css_panels(int ctx,DiscU32* mex){
 big_css_panel=0;big_css_stride=mex[4].v;
 for(int i=0;i<2;i++){
  float x=i?4:-28;HSD_JObj* background=big_css_restore(41+i,x,-2.5f);
  HSD_JObjSetScaleY(background,.80f);
  animateJoint(mnCharSel_804D6CC0,41+i,TOBJ_MASK,i?7:mnCharSel_804D50D8[big_css_local%4]);
  /* Native portrait bounds are 14.20 by19.00; keep that aspect and centre
   * within the widened frame. Separate native text rows sit above/below it. */
  big_css_portraits[i]=big_css_restore(51+i,x+6.60f,-1.90f);
  HSD_JObjSetScaleX(big_css_portraits[i],.72f);HSD_JObjSetScaleY(big_css_portraits[i],.72f);HSD_JObjSetScaleZ(big_css_portraits[i],.72f);
  HSD_DObjAddAnim(big_css_portraits[i]->u.dobj,DP(HSD_MatAnim,mex[3].v),NULL);
  big_css_panel_headers[i]=HSD_SisLib_803A6754(0,ctx);big_css_panel_headers[i]->default_kerning=1;
  big_css_panel_headers[i]->pos_x=x+1;big_css_panel_headers[i]->pos_y=2.7f;big_css_panel_headers[i]->font_size.x=big_css_panel_headers[i]->font_size.y=.042f;
  HSD_SisLib_803A6B98(big_css_panel_headers[i],0,0," ");
  big_css_panel_names[i]=HSD_SisLib_803A6754(0,ctx);big_css_panel_names[i]->default_kerning=1;
  big_css_panel_names[i]->pos_x=x+1;big_css_panel_names[i]->pos_y=18.6f;big_css_panel_names[i]->font_size.x=big_css_panel_names[i]->font_size.y=.045f;
  HSD_SisLib_803A6B98(big_css_panel_names[i],0,0," ");
  big_css_questions[i]=HSD_SisLib_803A6754(0,ctx);big_css_questions[i]->pos_x=x+9;big_css_questions[i]->pos_y=8;
  big_css_questions[i]->font_size.x=big_css_questions[i]->font_size.y=.16f;HSD_SisLib_803A6B98(big_css_questions[i],0,0,"?");
 }
}
static void big_css_refresh(void) {
 int choice=big_css_panel?m3d_MenuCpuCharacter():m3d_MenuSelection(),icon=-1;
 for(int i=0;i<big_css_count;i++)if(big_css_icons[i].character==choice||(choice==19&&big_css_icons[i].character==18)){icon=i;break;}
 if(icon>=0){big_css_selected=icon;big_css_place(big_css_token,(big_css_icons[icon].l+big_css_icons[icon].r)*.5f,(big_css_icons[icon].t+big_css_icons[icon].b)*.5f,.65f);HSD_JObjClearFlagsAll(big_css_token,JOBJ_HIDDEN);}
 else HSD_JObjSetFlagsAll(big_css_token,JOBJ_HIDDEN);
 for(int i=0;i<2;i++){
  int c=i?m3d_MenuCpuCharacter():m3d_MenuSelection(),costume=i?0:m3d_MenuCostume();
  big_css_questions[i]->hidden=c>=0;
  if(c<0)HSD_JObjSetFlagsAll(big_css_portraits[i],JOBJ_HIDDEN);
  else{HSD_JObjClearFlagsAll(big_css_portraits[i],JOBJ_HIDDEN);animateJoint(mnCharSel_804D6CC0,51+i,TOBJ_MASK,big_css_external[c]+costume*big_css_stride);}
  HSD_SisLib_803A70A0(big_css_panel_names[i],0,"%s",big_css_name(c));
  if(i)HSD_SisLib_803A70A0(big_css_panel_headers[i],0,"%d CPUs",32-big_css_humans);
  else HSD_SisLib_803A70A0(big_css_panel_headers[i],0,"P%d%s",big_css_local+1,big_css_ready?" Ready":"");
  GXColor color=i==big_css_panel?(GXColor){255,215,65,255}:(GXColor){255,255,255,255};HSD_SisLib_803A74F0(big_css_panel_headers[i],0,&color);
 }
 HSD_SisLib_803A70A0(big_css_caption,big_css_caption_line," ");
 fprintf(stderr,"M3D MENU CHOICE character=%d name=%s occupied=1 random=%d costume=%d cpu=%d\n",m3d_MenuCharacter(),m3d_lab_character_name(m3d_MenuCharacter()),m3d_MenuSelection()<0,m3d_MenuCostume(),m3d_MenuCpuCharacter());
}
/* Fill the two half-slot margins of the ten-icon bottom row as one full
 * Random slot. The original32 portraits retain their meshes and spacing. */
static void big_css_random_layout(void){
 float shift=(big_css_icons[0].r-big_css_icons[0].l)*.5f;
 float top=big_css_icons[22].t,bottom=big_css_icons[22].b;
 for(int i=22;i<32;i++){big_css_icons[i].l+=shift;big_css_icons[i].r+=shift;}
 for(int i=32;i>22;i--)big_css_icons[i]=big_css_icons[i-1];
 big_css_icons[22].character=-1;big_css_icons[22].l=big_css_icons[0].l;big_css_icons[22].r=big_css_icons[0].r;big_css_icons[22].t=top;big_css_icons[22].b=bottom;
 if(big_css_selected>=22)big_css_selected++;big_css_count=33;
}
static void big_css_random_tile(int ctx,DiscU32* mex){
 float shift=(big_css_icons[0].r-big_css_icons[0].l)*.5f;
 for(int i=22;i<32;i++){HSD_JObj* j=NULL;lb_80011E24(big_css_grid,&j,i+1,-1);if(j)HSD_JObjSetTranslateX(j,j->translate.x+shift);}
 /* Clone only one native grid frame, then hide its fighter artwork. Native
  * font supplies the question mark and small caption within that same box. */
 HSD_Joint* root=DP(HSD_Joint,mex[0].v);HSD_Joint frame=*DP(HSD_Joint,root->child);frame.next=0;frame.child=0;
 HSD_GObj* g=GObj_Create(4,5,0x80);HSD_JObj* tile=HSD_JObjLoadJoint(&frame);
 HSD_GObjObject_80390A70(g,HSD_GObj_JObjKind,tile);GObj_SetupGXLink(g,HSD_GObj_JObjCallback,1,0x80);
 for(HSD_DObj* d=tile->u.dobj?tile->u.dobj->next:NULL;d;d=d->next)HSD_DObjSetFlags(d,DOBJ_HIDDEN);
 big_css_random_layout();float x=(big_css_icons[22].l+big_css_icons[22].r)*.5f,y=(big_css_icons[22].t+big_css_icons[22].b)*.5f;
 HSD_JObjSetTranslateX(tile,x);HSD_JObjSetTranslateY(tile,tile->translate.y+y-(big_css_icons[0].t+big_css_icons[0].b)*.5f);
 m3d_MenuText((void*)(intptr_t)ctx,"?",x-.65f,-big_css_icons[22].t+1.1f,.085f);
 m3d_MenuText((void*)(intptr_t)ctx,"RANDOM",big_css_icons[22].l+.5f,-big_css_icons[22].b-1.15f,.024f);
 fprintf(stderr,"M3D MENU RANDOM tile=1 index=22 bounds=%.2f,%.2f,%.2f,%.2f\n",big_css_icons[22].l,big_css_icons[22].r,big_css_icons[22].b,big_css_icons[22].t);
}
static void big_css_build(int ctx) {
    big_css_local=0;big_css_humans=1;big_css_ready=big_css_running=0;big_css_last_visible=-1;big_css_selected=0;big_css_state(true);
    big_css_metadata=lbArchive_LoadArchive("MxDt.dat");DiscU32* data=HSD_ArchiveGetPublicAddress(big_css_metadata,"mexData");
    DiscU32* metadata=DP(DiscU32,data[0].v);DiscU32* menu=DP(DiscU32,data[1].v);DiscU32* fighter=DP(DiscU32,data[2].v);
    big_css_count=metadata[3].v;BigCssDiscIcon* source=(BigCssDiscIcon*)((u8*)DP(void,menu[1].v)+220);
    u8* ids=DP(u8,fighter[3].v);
    if(big_css_count!=32){fprintf(stderr,"M3D MENU FAIL unexpected native grid count=%d\n",big_css_count);abort();}
    for(int i=0;i<big_css_count;i++) {
        int kind=ids[source[i].external*3];if(kind>=27)kind+=6;
        int character=-1;for(int c=0;c<41;c++)if(m3d_lab_character_name(c)&&Player_800325C8(c,false)==kind){character=c;break;}
        if(character<0){fprintf(stderr,"M3D MENU FAIL grid character=%d\n",kind);abort();}
        big_css_external[character]=source[i].external;if(character==18)big_css_external[19]=19;
        big_css_icons[i].character=character;big_css_icons[i].l=source[i].left;big_css_icons[i].r=source[i].right;
        big_css_icons[i].t=source[i].top;big_css_icons[i].b=source[i].bottom;
        if(character==m3d_MenuCharacter()||(m3d_MenuCharacter()==19&&character==18))big_css_selected=i;
    }
    /* Hide the retail grid and four-seat panels within the native model.
     * Akaneia's grid replaces only the portrait component, as its m-ex hook does. */
    for(int i=0;i<25;i++){HSD_JObj* j=NULL;lb_80011E24(mnCharSel_804D6CC0,&j,icons[i].joint_id_vs,-1);if(j)HSD_JObjSetFlagsAll(j,JOBJ_HIDDEN);}
    for(int id=0x28;id<=0xAC;id++){HSD_JObj* j=NULL;lb_80011E24(mnCharSel_804D6CC0,&j,id,-1);if(j)HSD_JObjSetFlags(j,JOBJ_HIDDEN);}
    /* Header/menu graphics remain in the game scene. Disable rules/teams/back
     * hotspots through this scene's input path, rather than exposing 4-seat rules. */
    DiscU32* mex=HSD_ArchiveGetPublicAddress(mnCharSel_804D6CD0,"mexSelectChr");
    HSD_GObj* g=GObj_Create(4,5,0x80);big_css_grid=HSD_JObjLoadJoint(DP(HSD_Joint,mex[0].v));
    HSD_GObjObject_80390A70(g,HSD_GObj_JObjKind,big_css_grid);GObj_SetupGXLink(g,HSD_GObj_JObjCallback,1,0x80);
    HSD_JObjAddAnimAll(big_css_grid,DP(HSD_AnimJoint,mex[1].v),DP(HSD_MatAnimJoint,mex[2].v),NULL);
    HSD_JObjReqAnimAll(big_css_grid,0);HSD_JObjAnimAll(big_css_grid);
    HSD_ForeachAnim(big_css_grid,JOBJ_TYPE,ALL_TYPE_MASK,HSD_AObjStopAnim,AOBJ_ARG_AOV,NULL);
    big_css_random_tile(ctx,mex);
    for(int i=0;i<32;i++){
        big_css_hands[i]=big_css_model(&css_models->hand,i==big_css_local?4:3);big_css_tokens[i]=big_css_model(&css_models->token,2);
        big_css_place(big_css_hands[i],0,0,.65f);big_css_place(big_css_tokens[i],0,0,.65f);
        big_css_tint(big_css_hands[i],m3d_MenuColour(i));big_css_tint(big_css_tokens[i],m3d_MenuColour(i));big_css_hide_digit(big_css_hands[i],3);big_css_hide_digit(big_css_tokens[i],4);
        if(i!=big_css_local){HSD_JObjSetFlagsAll(big_css_hands[i],JOBJ_HIDDEN);HSD_JObjSetFlagsAll(big_css_tokens[i],JOBJ_HIDDEN);}
        big_css_numbers[i]=HSD_SisLib_803A6754(0,ctx);big_css_numbers[i]->default_kerning=1;
        big_css_numbers[i]->font_size.x=big_css_numbers[i]->font_size.y=.04f;
        big_css_label_line[i]=HSD_SisLib_803A6B98(big_css_numbers[i],0,0,"P%d",i+1);big_css_labels[i]=big_css_numbers[i];big_css_numbers[i]->hidden=i!=big_css_local;
    }
    big_css_hand=big_css_hands[big_css_local];big_css_token=big_css_tokens[big_css_local];
    big_css_x=(big_css_icons[big_css_selected].l+big_css_icons[big_css_selected].r)*.5f;
    big_css_y=(big_css_icons[big_css_selected].t+big_css_icons[big_css_selected].b)*.5f;
    big_css_place(big_css_hand,big_css_x-2.7f,big_css_y+2,.7f);
    big_css_panels(ctx,mex);
    big_css_caption=HSD_SisLib_803A6754(0,ctx);big_css_caption->default_kerning=1;
    big_css_caption->pos_x=-29;big_css_caption->pos_y=21;big_css_caption->font_size.x=big_css_caption->font_size.y=.055f;
    big_css_caption_line=HSD_SisLib_803A6B98(big_css_caption,0,0," ");
    m3d_MenuText((void*)(intptr_t)ctx,"L / R: Panel   Z: Random   X / Y: Costume   START: Continue",-29,24,.029f);
    if(getenv("MELEE3D_NATIVE_RESULTS_CHECK")){big_css_result_visits++;fprintf(stderr,"M3D RESULTS CSS visit=%d\n",big_css_result_visits);}
    big_css_clock=big_css_axis=0;big_css_hover=big_css_selected;big_css_refresh();big_css_state(false);big_css_publish();
    fprintf(stderr,"M3D MENU CSS native_scene=1 native_grid=32 seats=32 shared_cpus=%d random_tile=1\n",32-big_css_humans);
}
static void big_css_frame(void) {
    HSD_PadStatus* pad=&HSD_PadCopyStatus[0];big_css_clock++;
    if(big_css_clock%6==0)big_css_state(false);
    if(big_css_clock>=30&&big_css_clock%6==0){int visible=0;for(int i=0;i<32;i++)if(!(big_css_hands[i]->flags&JOBJ_HIDDEN))visible++;
        if(visible!=big_css_last_visible){big_css_last_visible=visible;fprintf(stderr,"M3D MENU CURSORS humans=%d visible=%d\n",big_css_humans,visible);}}
    if(big_css_running){big_css_publish();exit(0);}
    float prior_x=big_css_x,prior_y=big_css_y;int prior_character=m3d_MenuSelection(),prior_costume=m3d_MenuCostume(),prior_cpu=m3d_MenuCpuCharacter();
    int dx=(pad->trigger&HSD_PAD_DPADRIGHT)?1:(pad->trigger&HSD_PAD_DPADLEFT)?-1:0;
    int dy=(pad->trigger&HSD_PAD_DPADUP)?-1:(pad->trigger&HSD_PAD_DPADDOWN)?1:0;
    if(dx||dy) {
        int i=(big_css_hover+dx+11*dy+big_css_count)%big_css_count;big_css_hover=i;
        big_css_x=(big_css_icons[i].l+big_css_icons[i].r)*.5f;big_css_y=(big_css_icons[i].t+big_css_icons[i].b)*.5f;
    } else {
        if(abs(pad->stickX)>20)big_css_x+=pad->stickX*.008f;
        if(abs(pad->stickY)>20)big_css_y+=pad->stickY*.008f;
        big_css_x=fmaxf(-33,fminf(33,big_css_x));big_css_y=fmaxf(-22,fminf(19,big_css_y));
        big_css_hover=-1;for(int i=0;i<big_css_count;i++)if(big_css_x>=big_css_icons[i].l&&big_css_x<big_css_icons[i].r&&big_css_y>=big_css_icons[i].b&&big_css_y<big_css_icons[i].t){big_css_hover=i;break;}
    }
    big_css_place(big_css_hand,big_css_x-2.7f,big_css_y+2,.7f);
    big_css_numbers[big_css_local]->pos_x=big_css_x-1;big_css_numbers[big_css_local]->pos_y=-big_css_y-3;
    if(pad->trigger&(HSD_PAD_L|HSD_PAD_R)){big_css_panel=pad->trigger&HSD_PAD_R?1:0;big_css_refresh();sfxMove();}
    if((pad->trigger&HSD_PAD_A)&&big_css_y<-2&&big_css_y>-22){big_css_panel=big_css_x>0?1:0;big_css_refresh();sfxMove();}
    if((pad->trigger&HSD_PAD_A)&&big_css_hover>=0){big_css_selected=big_css_hover;int c=big_css_icons[big_css_selected].character;if(big_css_panel){if(big_css_local==0)m3d_MenuCpuChoose(c);}else m3d_MenuChoose(c);big_css_refresh();sfxForward();}
    if(pad->trigger&HSD_PAD_Z){int c=big_css_panel?m3d_MenuCpuCharacter():m3d_MenuSelection();if((pad->button&HSD_PAD_X)&&(c==18||c==19))c=c==18?19:18;else c=-1;if(big_css_panel){if(big_css_local==0)m3d_MenuCpuChoose(c);}else m3d_MenuChoose(c);big_css_refresh();sfxMove();}
    if(!big_css_panel&&(pad->trigger&(HSD_PAD_X|HSD_PAD_Y))&&!(pad->button&HSD_PAD_Z)){m3d_MenuCostumeChange(pad->trigger&HSD_PAD_Y?-1:1);big_css_refresh();sfxMove();}
    if(prior_character!=m3d_MenuSelection()||prior_costume!=m3d_MenuCostume()||prior_cpu!=m3d_MenuCpuCharacter()||fabsf(prior_x-big_css_x)>.01f||fabsf(prior_y-big_css_y)>.01f){big_css_ready=0;if(big_css_clock%3==0||prior_character!=m3d_MenuSelection()||prior_costume!=m3d_MenuCostume()||prior_cpu!=m3d_MenuCpuCharacter())big_css_publish();}
    int check_rounds=getenv("MELEE3D_NATIVE_MATCH_SOAK")?atoi(getenv("MELEE3D_NATIVE_MATCH_SOAK")):2;
    if(getenv("MELEE3D_NATIVE_RESULTS_CHECK")&&big_css_result_visits>=check_rounds+1&&big_css_clock==30){fprintf(stderr,"M3D RESULTS LOOP PASS rounds=%d\n",check_rounds);fflush(stderr);exit(0);}
    const char* check=getenv("MELEE3D_NATIVE_MENU_CHECK");
    bool scan=check&&!strcmp(check,"roster");
    if(scan&&big_css_clock%3==0&&big_css_clock<=96){int i=big_css_clock/3-1;big_css_selected=i;m3d_MenuChoose(big_css_icons[i].character);big_css_refresh();}
    if(scan&&big_css_clock==99){m3d_MenuChoose(19);big_css_refresh();}
    if(scan&&big_css_clock==102){m3d_MenuChoose(38);for(int i=0;i<big_css_count;i++)if(big_css_icons[i].character==38)big_css_selected=i;big_css_refresh();}
    if(check&&!scan&&big_css_clock==20){int target=atoi(check);for(int i=0;i<big_css_count;i++)if(big_css_icons[i].character==target||(target==19&&big_css_icons[i].character==18)){big_css_selected=i;m3d_MenuChoose(target);big_css_refresh();}}
    if(big_css_clock>25&&((pad->trigger&HSD_PAD_START)||(check&&big_css_clock==(scan?120:45)))) {
        if(getenv("MELEE3D_NATIVE_MENU_STATE")){big_css_ready=!big_css_ready;big_css_publish();big_css_refresh();return;}
        const char* output=getenv("MELEE3D_NATIVE_PICK_FILE");
        if(output){FILE* f=fopen(output,"w");if(!f)exit(2);fprintf(f,"{\"character\":\"%s\"}\n",m3d_lab_character_name(m3d_MenuCharacter()));fclose(f);exit(0);}
        mnCharSel_804D6CB0->vs.start.players[0].ckind=m3d_MenuCharacter();
        mnCharSel_804D6CB0->vs.start.players[0].color=m3d_MenuCostume();
        mnCharSel_804D6CB0->pending_scene_change=0;mnCharSel_804D6CF6=0;gm_801A4B60();sfxForward();
    }
    if((pad->trigger&HSD_PAD_B)||(check&&!strcmp(check,"back")&&big_css_clock==55)){
        if(getenv("MELEE3D_NATIVE_MENU_STATE")){big_css_ready=0;big_css_publish();exit(0);}mnCharSel_804D6CF6=2;gm_801A4B60();sfxBack();}
}
