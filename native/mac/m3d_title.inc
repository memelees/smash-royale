/* Replace the logo within the original title's animated coordinate system.
 * The disc still supplies the background, animation and start prompt. */
#include <sysdolphin/baselib/cobj.h>
#include <sysdolphin/baselib/state.h>
#include <sysdolphin/baselib/tev.h>
#include "m3d_title_mesh.inc"

static HSD_JObj* title_logo_parent(HSD_JObj* root)
{
    for(HSD_JObj* j=root;j;j=j->next) {
        for(HSD_DObj* d=j->u.dobj;d;d=d->next)
            if(d->mobj)for(HSD_TObj* t=d->mobj->tobj;t;t=t->next)
                if(t->imagedesc&&t->imagedesc->width==448&&t->imagedesc->height==128)
                    return j->parent;
        HSD_JObj* found=title_logo_parent(j->child);if(found)return found;
    }
    return NULL;
}
static void title_hide_logo(HSD_JObj* root)
{
    for(HSD_JObj* j=root;j;j=j->next) {
        for(HSD_DObj* d=j->u.dobj;d;d=d->next)d->flags|=DOBJ_HIDDEN;
        title_hide_logo(j->child);
    }
}
static void title_render(HSD_GObj* gobj,intptr_t pass)
{
    HSD_JObj* parent=title_logo_parent(GET_JOBJ(gobj));
    /* The logo group is distinct from the prompt and copyright joints.
     * Hiding drawables preserves its native animation and joint transforms. */
    if(parent)title_hide_logo(parent->child);
    HSD_GObj_JObjCallback(gobj,pass);
    if(pass)return;
    HSD_CObj* camera=HSD_CObjGetCurrent();if(!parent||!camera)return;
    HSD_JObjSetupMatrix(parent);
    Mtx model_view;PSMTXConcat(HSD_CObjGetViewingMtxPtrDirect(camera),parent->mtx,model_view);
    HSD_StateInvalidate(HSD_STATE_ALL);HSD_StateInitTev();
    GXSetFog(GX_FOG_NONE,0,0,0,0,(GXColor){0,0,0,255});
    GXSetNumTexGens(0);GXSetNumChans(1);GXSetNumTevStages(1);
    GXSetTevOrder(GX_TEVSTAGE0,GX_TEXCOORD_NULL,GX_TEXMAP_NULL,GX_COLOR0A0);
    GXSetTevOp(GX_TEVSTAGE0,GX_PASSCLR);
    GXSetChanCtrl(GX_COLOR0A0,GX_DISABLE,GX_SRC_REG,GX_SRC_VTX,0,GX_DF_NONE,GX_AF_NONE);
    GXSetBlendMode(GX_BM_NONE,GX_BL_ONE,GX_BL_ZERO,GX_LO_NOOP);
    GXSetZMode(GX_ENABLE,GX_LEQUAL,GX_ENABLE);GXSetZCompLoc(GX_ENABLE);
    GXSetAlphaCompare(GX_ALWAYS,0,GX_AOP_AND,GX_ALWAYS,0);
    GXSetColorUpdate(GX_ENABLE);GXSetAlphaUpdate(GX_DISABLE);GXSetCullMode(GX_CULL_NONE);
    GXClearVtxDesc();GXSetVtxDesc(GX_VA_POS,GX_DIRECT);GXSetVtxDesc(GX_VA_CLR0,GX_DIRECT);
    GXSetVtxAttrFmt(GX_VTXFMT0,GX_VA_POS,GX_POS_XYZ,GX_F32,0);
    GXSetVtxAttrFmt(GX_VTXFMT0,GX_VA_CLR0,GX_CLR_RGBA,GX_RGBA8,0);
    GXLoadPosMtxImm(model_view,0);GXSetCurrentMtx(0);
    GXBegin(GX_TRIANGLES,GX_VTXFMT0,sizeof title_letter_indices/sizeof *title_letter_indices);
    for(unsigned i=0;i<sizeof title_letter_indices/sizeof *title_letter_indices;i++){
        unsigned k=title_letter_indices[i];
        GXPosition3f32(title_letters[k].x,title_letters[k].y,title_letters[k].z);
        GXColor4u8(title_letters[k].r,title_letters[k].g,title_letters[k].b,255);
    }
    GXEnd();HSD_StateInvalidate(HSD_STATE_ALL);HSD_StateInitTev();
}
void m3d_MenuTitle(void* object)
{
    HSD_GObj* gobj=object;gobj->render_cb=title_render;
    fprintf(stderr,"M3D MENU TITLE native_scene=1 lettering=mesh original_animation=1\n");
}
