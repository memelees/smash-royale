/* Sunshine donor art is extracted locally by player_goop.py. Gameplay state
 * stays in simulation ticks; render passes never advance it (replay/net safe). */
static GXTexObj goop_texture[13];static void* goop_pixels[13];static bool goop_art_ready;
static float goop_water_matrix[4096][12];static unsigned goop_water_frames;
static float goop_ripple[21];static GXColor goop_ripple_color;
static _Alignas(32) unsigned char goop_screen[320*240*2];
static struct {Vec3 p,corner[4];float lx,lz;int born,valid,ripple;} goop_steps[192];
static Vec3 goop_last_step[GM_MAX_PLAYERS];static int goop_step_tick[GM_MAX_PLAYERS],goop_step_next;
static unsigned char goop_foot_side[GM_MAX_PLAYERS];
static void goop_reset(void) {
    memset(goop,0,sizeof goop);memset(goop_attrs,0,sizeof goop_attrs);
    memset(goop_steps,0,sizeof goop_steps);memset(goop_step_tick,0,sizeof goop_step_tick);goop_step_next=0;memset(goop_foot_side,0,sizeof goop_foot_side);
}
static void goop_art(void) {
    if(goop_art_ready)return;
    const char* path=getenv("MELEE3D_NATIVE_GOOP_ART");if(!path)return;
    FILE* f=fopen(path,"rb");if(!f)return;unsigned h[3];
    if(fread(h,4,3,f)!=3||memcmp(h,"GPV1",4)||h[1]!=5||h[2]!=13){fclose(f);return;}
    bool valid=true;
    for(int i=0;i<13;i++) {
        unsigned t[6];
        unsigned width=i==0?256:i==1||i==11?32:i==12?64:128,format=i==0?14:i==1||i==11?2:i==10?1:i==12?3:6,size=i==0?43648:i==1||i==11?1024:i==10?21760:i==12?8192:65536;
        if(fread(t,4,6,f)!=6||t[0]!=width||t[1]!=width||t[2]!=format||t[3]>2||t[4]>2||t[5]!=size){valid=false;break;}
        void* pixels=malloc(t[5]);if(!pixels||fread(pixels,1,t[5],f)!=t[5]){free(pixels);valid=false;break;}
        goop_pixels[i]=pixels;
        unsigned levels=i==0?5:i==10?4:1;
        GXInitTexObj(&goop_texture[i],pixels,t[0],t[1],t[2],t[3],t[4],levels>1);
        GXInitTexObjLOD(&goop_texture[i],levels>1?GX_LIN_MIP_LIN:GX_LINEAR,GX_LINEAR,0,levels-1,0,GX_FALSE,GX_FALSE,GX_ANISO_1);
    }
    if(valid&&(fread(goop_ripple,sizeof(float),21,f)!=21||fread(&goop_ripple_color,4,1,f)!=1))valid=false;
    for(int i=0;valid&&i<21;i++)if(!isfinite(goop_ripple[i]))valid=false;
    if(valid&&(goop_ripple[0]<1||goop_ripple[0]>240||goop_ripple[1]<=0||goop_ripple[1]>64||goop_ripple[2]<=0||goop_ripple[2]>64))valid=false;
    if(valid&&(fread(&goop_water_frames,4,1,f)!=1||goop_water_frames<1||goop_water_frames>4096||fread(goop_water_matrix,48,goop_water_frames,f)!=goop_water_frames))valid=false;
    for(unsigned i=0;valid&&i<goop_water_frames;i++)for(int j=0;j<12;j++)if(!isfinite(goop_water_matrix[i][j])||fabsf(goop_water_matrix[i][j])>=1000)valid=false;
    if(fgetc(f)!=EOF)valid=false;fclose(f);
    if(!valid){for(int i=0;i<13;i++){free(goop_pixels[i]);goop_pixels[i]=NULL;}fprintf(stderr,"M3D GOOP ART invalid local bank\n");return;}
    goop_art_ready=true;fprintf(stderr,"M3D GOOP ART Sunshine material=B_RAK_choco2 footprint=P_msm_footmarkj_ia ripple=ms_mari_rakuhamon refraction=1 ready=1\n");
}
/* Polluted water is part of the donor's original water draw. No extra
 * coplanar surface, depth offset, or competing depth write can shimmer. */
void m3d_GoopWaterMaterial(void) {
    float mud=m3d_GoopWater();if(mud<=0)return;goop_art();if(!goop_art_ready)return;
    float* wt=goop_water_matrix[party.tick%goop_water_frames];
    Mtx paint={{wt[0]*.002f,0,wt[1]*.002f,wt[2]},{wt[3]*.002f,0,wt[4]*.002f,wt[5]},{0,0,1,0}};
    Mtx noise={{wt[6]*.002f,0,wt[7]*.002f,wt[8]},{wt[9]*.002f,0,wt[10]*.002f,wt[11]},{0,0,1,0}};
    GXLoadTexObj(&goop_texture[0],GX_TEXMAP1);GXLoadTexObj(&goop_texture[10],GX_TEXMAP2);
    GXLoadTexMtxImm(paint,GX_TEXMTX1,GX_MTX2x4);GXLoadTexMtxImm(noise,GX_TEXMTX2,GX_MTX2x4);
    GXSetNumTexGens(3);GXSetTexCoordGen(GX_TEXCOORD1,GX_TG_MTX2x4,GX_TG_POS,GX_TEXMTX1);GXSetTexCoordGen(GX_TEXCOORD2,GX_TG_MTX2x4,GX_TG_POS,GX_TEXMTX2);
    const float offset[2][3]={{.065f,0,0},{0,.065f,0}};
    GXSetNumIndStages(1);GXSetIndTexOrder(GX_INDTEXSTAGE0,GX_TEXCOORD2,GX_TEXMAP2);GXSetIndTexCoordScale(GX_INDTEXSTAGE0,GX_ITS_1,GX_ITS_1);GXSetIndTexMtx(GX_ITM_0,offset,0);
    GXSetNumTevStages(3);GXSetTevOrder(GX_TEVSTAGE1,GX_TEXCOORD1,GX_TEXMAP1,GX_COLOR_NULL);
    GXSetTevSwapMode(GX_TEVSTAGE1,GX_TEV_SWAP0,GX_TEV_SWAP0);
    GXSetTevIndirect(GX_TEVSTAGE1,GX_INDTEXSTAGE0,GX_ITF_8,GX_ITB_ST,GX_ITM_0,GX_ITW_OFF,GX_ITW_OFF,GX_FALSE,GX_FALSE,GX_ITBA_OFF);
    GXSetTevColor(GX_TEVREG1,(GXColor){180,165,130,255});
    GXSetTevColorIn(GX_TEVSTAGE1,GX_CC_ZERO,GX_CC_TEXC,GX_CC_C1,GX_CC_ZERO);GXSetTevColorOp(GX_TEVSTAGE1,GX_TEV_ADD,GX_TB_ZERO,GX_CS_SCALE_1,GX_TRUE,GX_TEVREG2);
    GXSetTevAlphaIn(GX_TEVSTAGE1,GX_CA_ZERO,GX_CA_ZERO,GX_CA_ZERO,GX_CA_APREV);GXSetTevAlphaOp(GX_TEVSTAGE1,GX_TEV_ADD,GX_TB_ZERO,GX_CS_SCALE_1,GX_TRUE,GX_TEVREG2);
    GXSetTevKColor(GX_KCOLOR0,(GXColor){255,255,255,(unsigned char)(mud*230)});GXSetTevKColorSel(GX_TEVSTAGE2,GX_TEV_KCSEL_K0_A);
    GXSetTevOrder(GX_TEVSTAGE2,GX_TEXCOORD_NULL,GX_TEXMAP_NULL,GX_COLOR_NULL);GXSetTevDirect(GX_TEVSTAGE2);GXSetTevSwapMode(GX_TEVSTAGE2,GX_TEV_SWAP0,GX_TEV_SWAP0);
    GXSetTevColorIn(GX_TEVSTAGE2,GX_CC_CPREV,GX_CC_C2,GX_CC_KONST,GX_CC_ZERO);GXSetTevColorOp(GX_TEVSTAGE2,GX_TEV_ADD,GX_TB_ZERO,GX_CS_SCALE_1,GX_TRUE,GX_TEVPREV);
    GXSetTevAlphaIn(GX_TEVSTAGE2,GX_CA_ZERO,GX_CA_ZERO,GX_CA_ZERO,GX_CA_APREV);GXSetTevAlphaOp(GX_TEVSTAGE2,GX_TEV_ADD,GX_TB_ZERO,GX_CS_SCALE_1,GX_TRUE,GX_TEVPREV);
}
/* Append one stage to the fighter's own material. It uses an unused texture
 * unit and existing UV generation; damage flash, transparency and alpha stay
 * intact. Shared costume material data is never changed. */
void m3d_GoopMaterial(Fighter* f,HSD_TObj* textures) {
    if(!goop_active()||!goop_art_ready||!textures||f->is_metal||f->player_idx>=GM_MAX_PLAYERS)return;
    float coat=goop[f->player_idx].coat;if(coat<.04f||HSD_StateGetNumTevStages()>=16)return;
    unsigned used=0;for(HSD_TObj* t=textures;t;t=t->next)if(t->id<8)used|=1u<<t->id;
    int unit=7;while(unit>=0&&(used&(1u<<unit)))unit--;if(unit<0)return;
    int layer=(int)ceilf(coat*8);if(layer<1)layer=1;if(layer>8)layer=8;
    GXLoadTexObj(&goop_texture[layer+1],unit);
    int stage=HSD_StateAssignTev();GXSetTevDirect(stage);
    GXSetTevOrder(stage,textures->coord,unit,GX_COLOR_NULL);
    GXSetTevSwapMode(stage,GX_TEV_SWAP0,GX_TEV_SWAP0);
    GXSetTevColorIn(stage,GX_CC_CPREV,GX_CC_TEXC,GX_CC_TEXA,GX_CC_ZERO);
    GXSetTevColorOp(stage,GX_TEV_ADD,GX_TB_ZERO,GX_CS_SCALE_1,GX_TRUE,GX_TEVPREV);
    GXSetTevAlphaIn(stage,GX_CA_ZERO,GX_CA_ZERO,GX_CA_ZERO,GX_CA_APREV);
    GXSetTevAlphaOp(stage,GX_TEV_ADD,GX_TB_ZERO,GX_CS_SCALE_1,GX_TRUE,GX_TEVPREV);
}
static void goop_footprint(Fighter* f) {
    int i=f->player_idx;if(goop[i].coat<.08f||f->ground_or_air!=GA_Ground||party.tick-goop_step_tick[i]<10)return;
    Vec3 p=f->cur_pos;float travel=hypotf(p.x-goop_last_step[i].x,p.z-goop_last_step[i].z);
    if(goop_step_tick[i]&&travel<5)return;
    float lx,lz;if(!m3d_GetLane(f,&lx,&lz))return;
    lx*=f->facing_dir;lz*=f->facing_dir;
    float side=(goop_foot_side[i]++&1)?1.6f:-1.6f;p.x-=lz*side;p.z+=lx*side;
    Vec3 corners[4];
    for(int k=0;k<4;k++) {
        float x=k==0||k==3?-2.1f:2.1f,z=k<2?-3.7f:3.7f;
        Vec3 at={p.x+lx*z-lz*x,p.y+3,p.z+lz*z+lx*x};
        if(!goop_floor(&at,&corners[k])||fabsf(corners[k].y-p.y)>5)return;
        corners[k].y+=.30f;
    }
    int n=goop_step_next++%192;goop_steps[n].p=p;goop_steps[n].lx=lx;goop_steps[n].lz=lz;
    goop_steps[n].born=party.tick;goop_steps[n].valid=1;goop_steps[n].ripple=m3d_GoopDepth(&p)>0;
    if(goop_steps[n].ripple)for(int k=0;k<8;k++){
        float angle=k*.785398163f;Vec3 at={p.x+18*cosf(angle),p.y+4,p.z+18*sinf(angle)},floor;
        if(!goop_floor(&at,&floor)||fabsf(floor.y-p.y)>5){goop_steps[n].ripple=0;break;}
    }memcpy(goop_steps[n].corner,corners,sizeof corners);
    goop_last_step[i]=f->cur_pos;goop_step_tick[i]=party.tick;
}
static void goop_explode(Fighter* f,Vec3 world) {
    /* Borrow the native environmental-hit entry and release held fighters
     * through the same cleanup as stage hazards. No direct position writes. */
    HSD_GObj* g=f->gobj;ftCo_ReleaseItemAndVictim(g);ftColl_800788D4(g);
    float dx=world.x-party.storm.x,dz=world.z-party.storm.z,length=hypotf(dx,dz);
    if(length<.001f){dx=1;dz=0;length=1;}
    m3d_SetLane(f,dx/length,dz/length);
    f->dmg.kb_applied=130+fminf(180,goop[f->player_idx].bursts*35.f);
    f->dmg.x1848_kb_angle=65;f->dmg.facing_dir_1=-1;f->dmg.x184c_damaged_hurtbox=0;
    f->dmg.x1854_collpos=world;f->dmg.x1860_element=HitElement_Fire;
    f->dmg.x1838_percentTemp=12;
    ftCo_8008E908(g,0);efSync_Spawn(0x3F3,NULL,&world);
    fprintf(stderr,"M3D GOOP BURST tick=%d slot=%d count=%d vx=%.2f vy=%.2f\n",party.tick,f->player_idx,goop[f->player_idx].bursts,f->x8c_kb_vel.x,f->x8c_kb_vel.y);
}
static void goop_tick(void) {
    if(!goop_active())return;
    for(int i=0;i<GM_MAX_PLAYERS;i++) {
        Fighter* f=pt_fighter(i);int alive=f&&available(i)&&f->motion_id>=14&&!f->is_sleeping;
        if(!alive){m3d_goop_step(&goop[i],0,0,0,0);continue;}
        Vec3 world=f->cur_pos,ground;if(m3d_MapIsActive(f))m3d_MapToWorld(&world);
        int touching=goop_floor(&world,&ground)&&fabsf(world.y-ground.y)<5;
        float depth=m3d_GoopDepth(&world);int outside=depth>0;
        party.outside[i]=outside?party.outside[i]+1:0;
        m3d_goop_step(&goop[i],1,touching,depth,outside);
        m3d_GoopAttributes(f,false);
        HSD_GObj* sub=Player_GetEntityAtIndex(i,1);if(sub)m3d_GoopAttributes(GET_FIGHTER(sub),false);
        if(storm_damage&&m3d_goop_explosive(&goop[i],depth,outside,touching)&&!f->x221C_b6) {
            m3d_goop_burst(&goop[i]);goop_explode(f,world);
        } else if(storm_damage&&party.tick%60==0) {
            float burn=m3d_goop_burn(&goop[i],depth,outside);
            if(burn>0) {
                f->dmg.x1830_percent=fminf(999,f->dmg.x1830_percent+burn);
                Player_SetHPByIndex(i,0,f->dmg.x1830_percent);
                Vec3 flame=world;flame.y+=6*f->x34_scale.y;efSync_Spawn(0x3EA,NULL,&flame);ftCo_800BFFD0(f,11,0);
            }
        }
        /* Do not let environmental percent gains credit the last attacker
         * in the existing playtest/damage-dealt counters. */
        pt_last_pct[i]=f->dmg.x1830_percent;
        goop_footprint(f);
        if(getenv("MELEE3D_NATIVE_GOOP_CHECK")&&party.tick%120==0)
            fprintf(stderr,"M3D GOOP STATE tick=%d slot=%d coat=%.3f exposure=%.2f idle=%d speed=%.3f gravity=%.3f depth=%.2f percent=%.1f\n",party.tick,i,goop[i].coat,goop[i].exposure,goop[i].idle,m3d_goop_speed(&goop[i]),m3d_goop_gravity(&goop[i]),depth,f->dmg.x1830_percent);
    }
}
/* JPA's piecewise linear alpha and scale envelopes, in normalized lifetime. */
static float goop_curve(float t,float in,float out,float first,float base,float last) {
    if(t<in&&in>0)return first+(base-first)*t/in;
    if(t>out&&out<1)return base+(last-base)*(t-out)/(1-out);
    return base;
}
static void goop_render(void) {
    goop_art();if(!goop_art_ready)return;
    GXSetFog(GX_FOG_NONE,0,0,0,0,(GXColor){0,0,0,255});
    GXSetNumTexGens(1);GXSetTexCoordGen(GX_TEXCOORD0,GX_TG_MTX2x4,GX_TG_TEX0,GX_IDENTITY);
    GXSetVtxDesc(GX_VA_TEX0,GX_DIRECT);GXSetVtxAttrFmt(GX_VTXFMT0,GX_VA_TEX0,GX_TEX_ST,GX_F32,0);
    GXSetTevOrder(GX_TEVSTAGE0,GX_TEXCOORD0,GX_TEXMAP0,GX_COLOR0A0);GXSetTevOp(GX_TEVSTAGE0,GX_MODULATE);
    GXSetZMode(GX_TRUE,GX_LEQUAL,GX_FALSE);GXSetBlendMode(GX_BM_BLEND,GX_BL_SRCALPHA,GX_BL_INVSRCALPHA,GX_LO_CLEAR);
    GXLoadTexObj(&goop_texture[0],GX_TEXMAP0);
    Mtx flow={{1,0,0,.045f*sinf(party.tick*.014f)},{0,1,0,.035f*cosf(party.tick*.011f)},{0,0,1,0}};
    GXLoadTexMtxImm(flow,GX_TEXMTX0,GX_MTX2x4);GXSetTexCoordGen(GX_TEXCOORD0,GX_TG_MTX2x4,GX_TG_TEX0,GX_TEXMTX0);
    /* Sunshine's second material texture supplies per-pixel flow distortion.
     * Keeping base UVs linear avoids cracks where the growth edge subdivides
     * one side of a shared triangle edge. */
    GXLoadTexObj(&goop_texture[10],GX_TEXMAP1);GXSetNumTexGens(2);
    Mtx noise={{.573f,.319f,0,party.tick*.00007f},{-.267f,.489f,0,-party.tick*.00005f},{0,0,1,0}};
    GXLoadTexMtxImm(noise,GX_TEXMTX1,GX_MTX2x4);GXSetTexCoordGen(GX_TEXCOORD1,GX_TG_MTX2x4,GX_TG_TEX0,GX_TEXMTX1);
    const float offset[2][3]={{.065f,0,0},{0,.065f,0}};
    GXSetNumIndStages(1);GXSetIndTexOrder(GX_INDTEXSTAGE0,GX_TEXCOORD1,GX_TEXMAP1);
    GXSetIndTexCoordScale(GX_INDTEXSTAGE0,GX_ITS_1,GX_ITS_1);GXSetIndTexMtx(GX_ITM_0,offset,0);
    GXSetTevIndirect(GX_TEVSTAGE0,GX_INDTEXSTAGE0,GX_ITF_8,GX_ITB_ST,GX_ITM_0,GX_ITW_OFF,GX_ITW_OFF,GX_FALSE,GX_FALSE,GX_ITBA_OFF);
    m3d_DelfinoGoop();GXSetNumIndStages(0);GXSetTevDirect(GX_TEVSTAGE0);GXSetNumTexGens(1);GXSetTexCoordGen(GX_TEXCOORD0,GX_TG_MTX2x4,GX_TG_TEX0,GX_IDENTITY);
    GXLoadTexObj(&goop_texture[1],GX_TEXMAP0);
    for(int i=0;i<192;i++)if(goop_steps[i].valid) {
        int age=party.tick-goop_steps[i].born;if(age<0||age>480)continue;
        GXBegin(GX_QUADS,GX_VTXFMT0,4);
        for(int k=0;k<4;k++){Vec3 p=goop_steps[i].corner[k];GXPosition3f32(p.x,p.y,p.z);GXColor4u8(72,39,22,170*(1-age/480.f));GXTexCoord2f32(k==0||k==3?0:1,k<2?0:1);}GXEnd();
    }
    int count=0;for(int i=0;i<192;i++)if(goop_steps[i].valid&&goop_steps[i].ripple&&party.tick>=goop_steps[i].born&&party.tick-goop_steps[i].born<goop_ripple[0])count++;
    if(getenv("MELEE3D_NATIVE_GOOP_CHECK")&&party.tick%120==0)fprintf(stderr,"M3D GOOP FOOTPRINTS tick=%d placed=%d ripples=%d donor=rakuhamon\n",party.tick,goop_step_next,count);
    if(!count)return;
    /* Sunshine swaps the JPA's black framebuffer placeholder for its screen
     * texture. Copy once for every visible ripple, never read pixels to CPU. */
    GXSetTexCopySrc(0,0,640,480);GXSetTexCopyDst(320,240,GX_TF_RGB565,GX_TRUE);
    GXCopyTex(goop_screen,GX_FALSE);GXPixModeSync();GXInvalidateTexAll();
    GXTexObj screen;GXInitTexObj(&screen,goop_screen,320,240,GX_TF_RGB565,GX_CLAMP,GX_CLAMP,GX_FALSE);
    GXInitTexObjLOD(&screen,GX_LINEAR,GX_LINEAR,0,0,0,GX_FALSE,GX_FALSE,GX_ANISO_1);GXLoadTexObj(&screen,GX_TEXMAP0);
    GXLoadTexObj(&goop_texture[12],GX_TEXMAP1);GXLoadTexObj(&goop_texture[11],GX_TEXMAP2);
    HSD_CObj* camera=HSD_CObjGetCurrent();Mtx projection,projected;
    MTXLightPerspective(projection,camera->projection_param.perspective.fov,camera->projection_param.perspective.aspect*pc_widescreen_cobj_scale(camera),.5f,-.5f,.5f,.5f);
    PSMTXConcat(projection,HSD_CObjGetViewingMtxPtr(camera),projected);
    GXLoadTexMtxImm(projected,GX_TEXMTX0,GX_MTX3x4);
    GXSetNumTexGens(3);GXSetTexCoordGen(GX_TEXCOORD0,GX_TG_MTX3x4,GX_TG_POS,GX_TEXMTX0);
    GXSetTexCoordGen(GX_TEXCOORD1,GX_TG_MTX2x4,GX_TG_TEX0,GX_IDENTITY);GXSetTexCoordGen(GX_TEXCOORD2,GX_TG_MTX2x4,GX_TG_TEX0,GX_IDENTITY);
    float matrix[2][3];for(int j=0;j<6;j++)matrix[j/3][j%3]=goop_ripple[14+j];
    GXSetNumIndStages(1);GXSetIndTexOrder(GX_INDTEXSTAGE0,GX_TEXCOORD1,GX_TEXMAP1);GXSetIndTexCoordScale(GX_INDTEXSTAGE0,GX_ITS_1,GX_ITS_1);GXSetIndTexMtx(GX_ITM_0,matrix,(int)goop_ripple[20]);
    GXSetTevIndirect(GX_TEVSTAGE0,GX_INDTEXSTAGE0,GX_ITF_8,GX_ITB_STU,GX_ITM_0,GX_ITW_OFF,GX_ITW_OFF,GX_FALSE,GX_FALSE,GX_ITBA_OFF);
    GXSetNumTevStages(2);GXSetTevOrder(GX_TEVSTAGE0,GX_TEXCOORD0,GX_TEXMAP0,GX_COLOR0A0);GXSetTevOp(GX_TEVSTAGE0,GX_MODULATE);
    GXSetTevOrder(GX_TEVSTAGE1,GX_TEXCOORD2,GX_TEXMAP2,GX_COLOR_NULL);GXSetTevDirect(GX_TEVSTAGE1);GXSetTevSwapMode(GX_TEVSTAGE1,GX_TEV_SWAP0,GX_TEV_SWAP0);
    GXSetTevColorIn(GX_TEVSTAGE1,GX_CC_ZERO,GX_CC_TEXC,GX_CC_CPREV,GX_CC_ZERO);GXSetTevColorOp(GX_TEVSTAGE1,GX_TEV_ADD,GX_TB_ZERO,GX_CS_SCALE_1,GX_TRUE,GX_TEVPREV);
    GXSetTevAlphaIn(GX_TEVSTAGE1,GX_CA_ZERO,GX_CA_TEXA,GX_CA_APREV,GX_CA_ZERO);GXSetTevAlphaOp(GX_TEVSTAGE1,GX_TEV_ADD,GX_TB_ZERO,GX_CS_SCALE_1,GX_TRUE,GX_TEVPREV);
    GXBegin(GX_QUADS,GX_VTXFMT0,count*4);
    for(int i=0;i<192;i++)if(goop_steps[i].valid&&goop_steps[i].ripple) {
        int age=party.tick-goop_steps[i].born;if(age<0||age>=goop_ripple[0])continue;
        float t=age/goop_ripple[0],alpha=goop_curve(t,goop_ripple[3],goop_ripple[4],goop_ripple[5],goop_ripple[6],goop_ripple[7]);
        float sx=2*goop_ripple[1]*goop_curve(t,goop_ripple[8],goop_ripple[9],goop_ripple[10],1,goop_ripple[12]);
        float sz=2*goop_ripple[2]*goop_curve(t,goop_ripple[8],goop_ripple[9],goop_ripple[11],1,goop_ripple[13]);
        Vec3 p=goop_steps[i].p,a=goop_steps[i].corner[0],b=goop_steps[i].corner[1],c=goop_steps[i].corner[3];
        Vec3 u={b.x-a.x,b.y-a.y,b.z-a.z},v={c.x-a.x,c.y-a.y,c.z-a.z};Vec3 normal={u.y*v.z-u.z*v.y,u.z*v.x-u.x*v.z,u.x*v.y-u.y*v.x};
        for(int k=0;k<4;k++) {
            float x=(k==0||k==3?-sx:sx),z=k<2?-sz:sz;
            float wx=p.x+x*goop_steps[i].lz+z*goop_steps[i].lx,wz=p.z-x*goop_steps[i].lx+z*goop_steps[i].lz;
            float y=fabsf(normal.y)>.0001f?a.y-(normal.x*(wx-a.x)+normal.z*(wz-a.z))/normal.y:p.y;
            GXPosition3f32(wx,y+.16f,wz);GXColor4u8(goop_ripple_color.r,goop_ripple_color.g,goop_ripple_color.b,goop_ripple_color.a*m3d_goop_clamp(alpha));GXTexCoord2f32(k==0||k==3?0:1,k<2?0:1);
        }
    }GXEnd();GXSetNumIndStages(0);GXSetTevDirect(GX_TEVSTAGE0);GXSetNumTevStages(1);GXSetNumTexGens(1);
}
