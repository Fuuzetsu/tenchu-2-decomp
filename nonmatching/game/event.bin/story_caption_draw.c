#include "story_playback.h"
#include "gpu_packets.h"

int DrawStoryCaption(short x, short y, unsigned long color)
{
    POLY_FT4 *quad = (POLY_FT4 *)GsGetWorkBase();

    setPolyFT4(quad);
    setSemiTrans(quad, (color >> 26) & 1);
    setRGB0(quad, color >> 16, color >> 8, color);
    setXY4(quad, x, y, x + (StoryCaptionWidths[StoryCaptionPage] * 16 - 1), y,
           x, y + 16, x + (StoryCaptionWidths[StoryCaptionPage] * 16 - 1), y + 16);
    quad->clut = getClut(256, 480);
    quad->tpage = getTPage(0, color >> 24,
                         StoryCaptionRegions[StoryCaptionPage].x,
                         StoryCaptionRegions[StoryCaptionPage].y);
    setUV4(quad,
           ((unsigned char)StoryCaptionRegions[StoryCaptionPage].x & 63) << 2,
           StoryCaptionRegions[StoryCaptionPage].y,
           (((unsigned char)StoryCaptionRegions[StoryCaptionPage].x & 63) << 2) +
               ((StoryCaptionWidths[StoryCaptionPage] * 16) - 1),
           StoryCaptionRegions[StoryCaptionPage].y,
           ((unsigned char)StoryCaptionRegions[StoryCaptionPage].x & 63) << 2,
           StoryCaptionRegions[StoryCaptionPage].y + 16,
           (((unsigned char)StoryCaptionRegions[StoryCaptionPage].x & 63) << 2) +
               ((StoryCaptionWidths[StoryCaptionPage] * 16) - 1),
           StoryCaptionRegions[StoryCaptionPage].y + 16);
    addPrim(CurrentOrderingTable->org, quad);
    GsSetWorkBase((unsigned char *)(quad + 1));
    return 0;
}
