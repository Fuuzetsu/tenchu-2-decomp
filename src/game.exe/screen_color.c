#include "gpu_packets.h"
#include "screen_effect.h"

void DrawColorScreenBlend(unsigned long color, int unused, short blend, int depth)
{
    POLY_F4 *quad = (POLY_F4 *)GsGetWorkBase();
    DR_TPAGE *page;

    setXYWH(quad, -SCREEN_BLEND_WIDTH / 2, -SCREEN_BLEND_HEIGHT / 2,
            SCREEN_BLEND_WIDTH, SCREEN_BLEND_HEIGHT);
    *(unsigned long *)&quad->r0 = color;
    setPolyF4(quad);
    setSemiTrans(quad, 1);
    addPrim(CurrentOrderingTable->org + depth, quad);
    page = (DR_TPAGE *)(quad + 1);
    setDrawTPage(page, 0, 1, getTPage(0, blend, 0, 0));
    addPrim(CurrentOrderingTable->org + depth, page);
    GsSetWorkBase((unsigned char *)(page + 1));
}
