#include "story_playback.h"
#include "gpu_packets.h"

int DrawStoryCaption(short x, short y, unsigned long color)
{
    POLY_FT4 *quad = (POLY_FT4 *)GsGetWorkBase();

    setPolyFT4(quad);
    /* The high color byte carries the blend mode and semitransparency bit. */
    setSemiTrans(quad, (color >> 26) & 1);
    setRGB0(quad, color >> 16, color >> 8, color);
    /* Each glyph occupies 16 pixels; the right edge is inclusive. */
    setXY4(quad, x, y, x + (StoryCaptionGlyphCounts[StoryCaptionPage] * 16 - 1), y,
           x, y + 16, x + (StoryCaptionGlyphCounts[StoryCaptionPage] * 16 - 1), y + 16);
    quad->tpage = getTPage(0, color >> 24,
                         StoryCaptionRegions[StoryCaptionPage].x,
                         StoryCaptionRegions[StoryCaptionPage].y);
    quad->clut = getClut(256, 480);
    setUV4(quad,
           ((unsigned char)StoryCaptionRegions[StoryCaptionPage].x & 63) << 2,
           StoryCaptionRegions[StoryCaptionPage].y,
           (((unsigned char)StoryCaptionRegions[StoryCaptionPage].x & 63) << 2) +
               ((StoryCaptionGlyphCounts[StoryCaptionPage] * 16) - 1),
           StoryCaptionRegions[StoryCaptionPage].y,
           ((unsigned char)StoryCaptionRegions[StoryCaptionPage].x & 63) << 2,
           StoryCaptionRegions[StoryCaptionPage].y + 16,
           (((unsigned char)StoryCaptionRegions[StoryCaptionPage].x & 63) << 2) +
               ((StoryCaptionGlyphCounts[StoryCaptionPage] * 16) - 1),
           StoryCaptionRegions[StoryCaptionPage].y + 16);
    addPrim(CurrentOrderingTable->org, quad);
    GsSetWorkBase((unsigned char *)(quad + 1));
    return 0;
}
