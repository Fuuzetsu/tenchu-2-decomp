#include "gpu_packets.h"
#include "screen_effect.h"

void PrepareScreenBlend(int depth)
{
    unsigned char *packet = GsGetWorkBase();
    DR_TPAGE *page;
    POLY_F4 *quad;

    SetDrawStp((DR_STP *)packet, 0);
    addPrim(CurrentOrderingTable->org + depth, packet);
    page = (DR_TPAGE *)(packet + sizeof(DR_STP));
    quad = (POLY_F4 *)(page + 1);
    setPolyF4(quad);
    setSemiTrans(quad, 1);
    setXYWH(quad, -SCREEN_BLEND_WIDTH / 2, -SCREEN_BLEND_HEIGHT / 2,
            SCREEN_BLEND_WIDTH, SCREEN_BLEND_HEIGHT);
    setRGB0(quad, 0, 0, 0);
    setDrawTPage(page, 0, 1, getTPage(2, 1, 0, 0));
    MargePrim(page, quad);
    addPrim(CurrentOrderingTable->org + depth, page);
    packet = (unsigned char *)(quad + 1);
    SetDrawStp((DR_STP *)packet, 1);
    addPrim(CurrentOrderingTable->org + depth, packet);
    GsSetWorkBase(packet + sizeof(DR_STP));
}
