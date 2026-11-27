#include "story_playback.h"

int GetStoryGlyphPosition(short *x, short *y)
{
    short column, row;

    column = StoryCaptionGlyphCounts[StoryCaptionPage] %
                 (StoryCaptionRegions[StoryCaptionPage].w / 4) * 4 +
             StoryCaptionRegions[StoryCaptionPage].x;
    row = StoryCaptionRegions[StoryCaptionPage].y +
          StoryCaptionGlyphCounts[StoryCaptionPage] /
              (StoryCaptionRegions[StoryCaptionPage].w / 4) * 16;
    StoryCaptionGlyphCounts[StoryCaptionPage]++;
    *x = column;
    *y = row;
    return StoryCaptionGlyphCounts[StoryCaptionPage];
}
