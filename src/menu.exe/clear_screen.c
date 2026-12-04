#include "gpu_packets.h"
#include "menu.h"

int abs(int value);

void ClearMenuScreen(int fade)
{
    RECT vram;
    POLY_F4 *quad;
    DR_TPAGE *page;

    if (fade == 0) {
        PresentFrame(0);
        PresentFrame(0);
    } else if (fade == MENU_FADE_CLEAR_VRAM) {
        vram.x = 0;
        vram.y = 0;
        vram.w = 1024;
        vram.h = 512;
        ClearImage(&vram, 0, 0, 0);
        DrawSync(0);
    } else {
        quad = (POLY_F4 *)GsGetWorkBase();
        setPolyF4(quad);
        setSemiTrans(quad, 1);
        quad->x0 = quad->x2 = -160;
        quad->x1 = quad->x3 = 160;
        quad->y0 = quad->y1 = -120;
        quad->y2 = quad->y3 = 120;
        quad->r0 = quad->g0 = quad->b0 = abs(fade);
        page = (DR_TPAGE *)(quad + 1);
        setDrawTPage(page, 0, 1, getTPage(0, 2, 0, 0));
        addPrim(CurrentOrderingTable->org, quad);
        addPrim(CurrentOrderingTable->org, page);
        GsSetWorkBase((unsigned char *)(page + 1));
    }
}
