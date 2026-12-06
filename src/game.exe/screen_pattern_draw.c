#include "effect.h"
#include "gpu_packets.h"
#include "screen_effect.h"

/* The 36-byte packet template is followed immediately by its moving rectangle.
 * The template is copied into draw memory once for each grid cell. */
typedef struct ScreenBlendScratchpad {
    POLY_G4 quad;
    RECT rectangle;
} ScreenBlendScratchpad;

#define SCREEN_BLEND_SCRATCHPAD ((ScreenBlendScratchpad *)0x1f800000)

void DrawPatternedScreenBlend(short intensity, short pattern, short blend, int depth)
{
    POLY_G4 *quad = &SCREEN_BLEND_SCRATCHPAD->quad;
    RECT *rect = &SCREEN_BLEND_SCRATCHPAD->rectangle;
    POLY_G4 *packet;
    ScreenBlendCell *cell;
    short color[SCREEN_BLEND_CORNER_COUNT];
    short level;
    int row, column, corner;

    if (ScreenBlendPattern != pattern) {
        InitScreenBlendPattern(ScreenBlendCells, pattern);
        ScreenBlendPattern = pattern;
    }
    cell = ScreenBlendCells;
    rect->x = -SCREEN_BLEND_WIDTH / 2;
    rect->y = -SCREEN_BLEND_HEIGHT / 2;
    rect->w = SCREEN_BLEND_CELL_WIDTH;
    rect->h = SCREEN_BLEND_CELL_HEIGHT;
    packet = (POLY_G4 *)GsGetWorkBase();
    for (row = 0; row < SCREEN_BLEND_GRID_HEIGHT; row++) {
        for (column = 0; column < SCREEN_BLEND_GRID_WIDTH; column++) {
            setPolyG4(quad);
            setXYWH(quad, rect->x, rect->y, rect->w, rect->h);
            level = ClampInt(0, 255, intensity - cell->delay * SCREEN_BLEND_DELAY_STEP);
            for (corner = 0; corner < SCREEN_BLEND_CORNER_COUNT; corner++)
                color[corner] = ClampInt(0, 255,
                    level - cell->corner_delay[corner] * SCREEN_BLEND_DELAY_STEP);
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
        rect->x = -SCREEN_BLEND_WIDTH / 2;
        rect->y += rect->h;
    }
    setDrawTPage((DR_TPAGE *)packet, 0, 1, getTPage(0, blend, 0, 0));
    addPrim(CurrentOrderingTable->org + depth, packet);
    GsSetWorkBase((unsigned char *)packet + sizeof(DR_TPAGE));
}
