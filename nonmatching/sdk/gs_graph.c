#include "sdk_display.h"

/* Complete initialization/clear backend bodies; matching and compiler
 * attribution remain separate from the verified C behavior. */
void GsConfigureDisplay(unsigned short width, unsigned short height,
                        unsigned short mode, unsigned short dither,
                        unsigned short vram_mode)
{
    ResetGraph(((mode >> 4) & 3) == 3 ? 3 : 0);
    GsDRAWENV.ofs[1] = GsDRAWENV.ofs[0] = 0;
    GsDRAWENV.tw.h = GsDRAWENV.tw.w = GsDRAWENV.tw.y = GsDRAWENV.tw.x = 0;
    GsDRAWENV.tpage = 0;
    GsDRAWENV.dtd = dither;
    GsDRAWENV.dfe = 0;
    GsDRAWENV.isbg = 0;
    PutDrawEnv(&GsDRAWENV);
    GsDISPENV.disp.x = GsDISPENV.disp.y = 0;
    GsDISPENV.disp.w = width;
    GsDISPENV.disp.h = height;
    GsDISPENV.screen.x = GsDISPENV.screen.y = 0;
    GsDISPENV.screen.w = GsDISPENV.screen.h = 0;
    if (GetVideoMode() == 1) {
        GsDISPENV.screen.y = 24;
        GsDISPENV.pad0 = 1;
    }
    /* Other video modes retain pad0, and pad1 is never initialized here. */
    GsDISPENV.isinter = mode & 1;
    PSDGPU = mode & 4;
    GsDISPENV.isrgb24 = vram_mode;
    PutDispEnv(&GsDISPENV);
}

void GsInitGraph2(unsigned short width, unsigned short height,
                  unsigned short mode, unsigned short dither,
                  unsigned short vram_mode)
{
    GsDRAWENV.tpage = 0;
    GsDRAWENV.dtd = dither;
    GsDRAWENV.dfe = 0;
    GsDRAWENV.isbg = 0;
    GsDISPENV.disp.w = width;
    GsDISPENV.disp.h = height;
    GsDISPENV.isinter = mode & 1;
    PSDGPU = mode & 4;
    GsDISPENV.isrgb24 = vram_mode;
    GsResetGraphState(width, height);
}

void GsResetGraphState(unsigned short width, unsigned short height)
{
    volatile long *screen_width = &HWD0;
    volatile long *screen_height = &VWD0;
    int aspect;

    /* Publish and reload the shared dimensions before dividing. In particular,
     * width zero traps with both stores already visible. */
    *screen_width = width;
    *screen_height = height;
    aspect = (*screen_height << 14) / *screen_width;
    GsIDMATRIX.m[0][2] = GsIDMATRIX.m[0][1] = 0;
    GsIDMATRIX.m[1][2] = GsIDMATRIX.m[1][0] = 0;
    GsIDMATRIX.m[2][1] = GsIDMATRIX.m[2][0] = 0;
    GsIDMATRIX.t[2] = GsIDMATRIX.t[1] = GsIDMATRIX.t[0] = 0;
    GsIDMATRIX.m[0][0] = GsIDMATRIX.m[1][1] = GsIDMATRIX.m[2][2] = 4096;
    GsIDMATRIX2 = GsIDMATRIX;
    SdkInitialLightMatrix = GsIDMATRIX;
    SdkInitialLightMatrix.m[2][2] = SdkInitialLightMatrix.m[1][1] =
        SdkInitialLightMatrix.m[0][0] = 0;
    SdkInitialColorMatrix = SdkInitialLightMatrix;
    SdkDisplayOffsetX[0] = SdkDisplayOffsetX[1] = 0;
    SdkDisplayOffsetY[0] = SdkDisplayOffsetY[1] = 0;
    SdkScreenPosition[1] = SdkScreenPosition[0] = 0;
    CLIP2.y = 0;
    GsIDMATRIX2.m[1][1] = aspect / 3;
    CLIP2.x = 0;
    ((GsOT_TAG *)&SdkClearTiles[0])->num = 3;
    SdkClearTiles[0].code = 2;
    ((GsOT_TAG *)&SdkClearTiles[1])->num = 3;
    SdkClearTiles[1].code = 2;
    PSDCNT = 1;
    CLIP2.w = HWD0;
    CLIP2.h = VWD0;
}

void GsSortClear(unsigned char r, unsigned char g, unsigned char b, GsOT *ot)
{
    TILE *tile;

    SdkClearTiles[PSDIDX].r0 = r;
    SdkClearTiles[PSDIDX].g0 = g;
    SdkClearTiles[PSDIDX].b0 = b;
    tile = &SdkClearTiles[PSDIDX];
    tile->x0 = SdkDisplayX[PSDIDX];
    tile->h = VWD0;
    tile->y0 = SdkDisplayY[PSDIDX];
    if (GsDISPENV.isrgb24)
        tile->w = (HWD0 * 3) / 2;
    else
        tile->w = HWD0;
    AddPrim(ot->tag, &SdkClearTiles[PSDIDX]);
}
