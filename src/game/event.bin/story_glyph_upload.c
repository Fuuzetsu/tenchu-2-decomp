#include "story_playback.h"

int UploadStoryGlyph(unsigned short code)
{
    RECT rect;
    short x, y;
    unsigned char *glyph;

    GetStoryGlyphPosition(&x, &y);
    rect.x = x;
    rect.y = y;
    rect.w = 4;
    rect.h = 16;
    DrawSync(0);
    if (code <= 0x989e)
        glyph = (unsigned char *)Krom2RawAdd2(code);
    else
        glyph = FindStoryGlyph(code);
    LoadImage(&rect, ExpandStoryGlyph(glyph));
    return 0;
}
