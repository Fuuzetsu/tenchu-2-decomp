#include "story_playback.h"

int GetStoryGlyphPosition(short *x, short *y)
{
    short column, row;

    column = StoryCaptionWidths[StoryCaptionPage] %
                 (StoryCaptionRegions[StoryCaptionPage].w / 4) * 4 +
             StoryCaptionRegions[StoryCaptionPage].x;
    row = StoryCaptionRegions[StoryCaptionPage].y +
          StoryCaptionWidths[StoryCaptionPage] /
              (StoryCaptionRegions[StoryCaptionPage].w / 4) * 16;
    StoryCaptionWidths[StoryCaptionPage]++;
    *x = column;
    *y = row;
    return StoryCaptionWidths[StoryCaptionPage];
}
