#include "effect.h"
#include "gpu_packets.h"
#include "screen_effect.h"

void DrawPatternedScreenBlend(short intensity, short pattern, short blend, int depth)
{
    POLY_G4 *quad = (POLY_G4 *)0x1f800000;
    RECT *rect = (RECT *)0x1f800024;
    POLY_G4 *packet;
    ScreenBlendCell *cell;
    short color[4];
    short level;
    int row, column, corner;

    if (ScreenBlendPattern != pattern) {
        InitScreenBlendPattern(ScreenBlendCells, pattern);
        ScreenBlendPattern = pattern;
    }
    cell = ScreenBlendCells;
    rect->x = -160;
    rect->y = -120;
    rect->w = 40;
    rect->h = 30;
    packet = (POLY_G4 *)GsGetWorkBase();
    for (row = 0; row < SCREEN_BLEND_GRID_HEIGHT; row++) {
        for (column = 0; column < SCREEN_BLEND_GRID_WIDTH; column++) {
            setPolyG4(quad);
            setXYWH(quad, rect->x, rect->y, rect->w, rect->h);
            level = ClampInt(0, 255, intensity - cell->delay * 8);
            for (corner = 0; corner < 4; corner++)
                color[corner] = ClampInt(0, 255, level - cell->corner_delay[corner] * 8);
            setRGB0(quad, color[0], color[0], color[0]);
            setRGB1(quad, color[1], color[1], color[1]);
            setRGB2(quad, color[2], color[2], color[2]);
            setRGB3(quad, color[3], color[3], color[3]);
            setSemiTrans(quad, 1);
            *packet = *quad;
            addPrim(CurrentOrderingTable->org + depth, packet);
            rect->x += rect->w;
            cell++;
            packet++;
        }
        rect->x = -160;
        rect->y += rect->h;
    }
    setDrawTPage((DR_TPAGE *)packet, 0, 1, getTPage(0, blend, 0, 0));
    addPrim(CurrentOrderingTable->org + depth, packet);
    GsSetWorkBase((unsigned char *)packet + sizeof(DR_TPAGE));
}
