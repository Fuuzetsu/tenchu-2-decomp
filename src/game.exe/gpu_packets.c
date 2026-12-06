#include "gpu_packets.h"

void DrawPointTile(TILE *tile, short blend, int depth)
{
    short semi_transparent = (blend & DRAW_BLEND_ENABLE) > 0;
    unsigned char *packet = GsGetWorkBase();

    setTile1(tile);
    setSemiTrans(tile, semi_transparent);
    *(TILE_1 *)packet = *(TILE_1 *)tile;
    addPrim(CurrentOrderingTable->org + depth, packet);
    if (semi_transparent) {
        DR_TPAGE *page = (DR_TPAGE *)(packet + sizeof(TILE_1));

        setDrawTPage(page, 0, 1, getTPage(0, blend, 0, 0));
        addPrim(CurrentOrderingTable->org + depth, page);
        GsSetWorkBase(packet + sizeof(TILE_1) + sizeof(DR_TPAGE));
    } else {
        GsSetWorkBase(packet + sizeof(TILE_1));
    }
}

void DrawRectangleTile(TILE *tile, short blend, int depth)
{
    short semi_transparent = (blend & DRAW_BLEND_ENABLE) > 0;
    unsigned char *packet = GsGetWorkBase();

    setTile(tile);
    setSemiTrans(tile, semi_transparent);
    *(TILE *)packet = *tile;
    addPrim(CurrentOrderingTable->org + depth, packet);
    if (semi_transparent) {
        DR_TPAGE *page = (DR_TPAGE *)(packet + sizeof(TILE));

        setDrawTPage(page, 0, 1, getTPage(0, blend, 0, 0));
        addPrim(CurrentOrderingTable->org + depth, page);
        GsSetWorkBase(packet + sizeof(TILE) + sizeof(DR_TPAGE));
    } else {
        GsSetWorkBase(packet + sizeof(TILE));
    }
}

void DrawGouraudLine(LINE_G2 *line, short blend, int depth)
{
    unsigned char *packet = GsGetWorkBase();
    DR_TPAGE *page;

    setLineG2(line);
    setSemiTrans(line, blend & DRAW_BLEND_ENABLE);
    *(LINE_G2 *)packet = *line;
    addPrim(CurrentOrderingTable->org + depth, packet);
    /* Lines always publish a texture-page command, even when opaque. The
     * second prepend makes the page execute before the line at this depth. */
    page = (DR_TPAGE *)(packet + sizeof(LINE_G2));
    setDrawTPage(page, 0, 1, getTPage(0, blend, 0, 0));
    addPrim(CurrentOrderingTable->org + depth, page);
    GsSetWorkBase(packet + sizeof(LINE_G2) + sizeof(DR_TPAGE));
}

void DrawTexturePage(short x, short y, int blend, int depth)
{
    DR_TPAGE *page = (DR_TPAGE *)GsGetWorkBase();

    setDrawTPage(page, 0, 1, getTPage(0, blend, x, y));
    addPrim(CurrentOrderingTable->org + depth, page);
    GsSetWorkBase((unsigned char *)(page + 1));
}

void DrawTexturedQuad(POLY_GT4 *quad, int depth, short semi_transparent)
{
    POLY_GT4 *packet = (POLY_GT4 *)GsGetWorkBase();

    setPolyGT4(quad);
    setSemiTrans(quad, semi_transparent);
    *packet = *quad;
    addPrim(CurrentOrderingTable->org + depth, packet);
    GsSetWorkBase((unsigned char *)(packet + 1));
}

void DrawFlatTexturedQuad(POLY_FT4 *quad, int depth, short semi_transparent)
{
    POLY_FT4 *packet = (POLY_FT4 *)GsGetWorkBase();

    setPolyFT4(quad);
    setSemiTrans(quad, semi_transparent);
    *packet = *quad;
    addPrim(CurrentOrderingTable->org + depth, packet);
    GsSetWorkBase((unsigned char *)(packet + 1));
}

void DrawFlatQuad(POLY_F4 *quad, int depth, short semi_transparent)
{
    POLY_F4 *packet = (POLY_F4 *)GsGetWorkBase();

    setPolyF4(quad);
    setSemiTrans(quad, semi_transparent);
    *packet = *quad;
    addPrim(CurrentOrderingTable->org + depth, packet);
    GsSetWorkBase((unsigned char *)(packet + 1));
}
