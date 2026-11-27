#include "story_playback.h"
#include "effect.h"
#include "gpu_packets.h"
#include "screen_effect.h"

void DrawStoryPresentation(int frame)
{
    unsigned int portrait;
    int age;
    POLY_F4 *quad;
    DR_TPAGE *page;

    switch ((short)(StoryFade.kind - 5)) {
    case 0:
        DrawPatternedScreenBlend(255 - StoryFade.elapsed * 255 / StoryFade.duration, 0, 2, 2);
        if (StoryFade.elapsed++ > StoryFade.duration)
            StoryFade.kind = 0;
        break;
    case 1:
        DrawPatternedScreenBlend(StoryFade.elapsed * 255 / StoryFade.duration, 0, 2, 2);
        if (StoryFade.elapsed++ > StoryFade.duration)
            StoryFade.elapsed = StoryFade.duration;
        break;
    case 2:
        DrawPatternedScreenBlend(255 - StoryFade.elapsed * 255 / StoryFade.duration, 0, 1, 2);
        if (StoryFade.elapsed++ > StoryFade.duration)
            StoryFade.kind = 0;
        break;
    case 3:
        DrawPatternedScreenBlend(StoryFade.elapsed * 255 / StoryFade.duration, 0, 1, 2);
        if (StoryFade.elapsed++ > StoryFade.duration)
            StoryFade.elapsed = StoryFade.duration;
        break;
    case 5:
        StoryFade.elapsed = 0;
        StoryFade.kind = 0;
        break;
    }
    switch (StoryTint.kind) {
    case 27:
        DrawColorScreenBlend(0x104050, 0, 1, 1);
        break;
    case 30:
        DrawColorScreenBlend(StoryTintColor, 0, 1, 1);
        break;
    case 31:
        DrawColorScreenBlend(StoryTintColor, 0, 2, 1);
        break;
    }
    switch (StoryWarp.kind) {
    case 9:
        DrawScreenBlend(128, 0, 0, 4);
        break;
    case 32:
        DrawScreenBlend(96, 0, 1, 4);
        break;
    }
    for (portrait = 0; portrait < 7; portrait++) {
        if (StoryPortraitStates[portrait]) {
            quad = (POLY_F4 *)GsGetWorkBase();
            setPolyF4(quad);
            setSemiTrans(quad, 1);
            age = StoryPortraitStates[portrait];
            if ((unsigned char)age < 9) {
                StoryPortraitSprites[portrait].r = StoryPortraitSprites[portrait].g =
                    StoryPortraitSprites[portrait].b = age * 16 - 1;
                setRGB0(quad, StoryPortraitStates[portrait] * 16 - 1,
                    StoryPortraitStates[portrait] * 16 - 1,
                    StoryPortraitStates[portrait] * 16 - 1);
            } else if ((unsigned char)age >= 83) {
                StoryPortraitSprites[portrait].r = StoryPortraitSprites[portrait].g =
                    StoryPortraitSprites[portrait].b = (90 - age) * 16;
                setRGB0(quad, (90 - StoryPortraitStates[portrait]) * 16,
                    (90 - StoryPortraitStates[portrait]) * 16,
                    (90 - StoryPortraitStates[portrait]) * 16);
            } else {
                StoryPortraitSprites[portrait].r = StoryPortraitSprites[portrait].g =
                    StoryPortraitSprites[portrait].b = 128;
                setRGB0(quad, 128, 128, 128);
            }
            setXY4(quad,
                StoryPortraitSprites[portrait].x - StoryPortraitSprites[portrait].w / 2,
                StoryPortraitSprites[portrait].y - 16,
                StoryPortraitSprites[portrait].x - StoryPortraitSprites[portrait].w / 2 +
                    StoryPortraitSprites[portrait].w,
                StoryPortraitSprites[portrait].y - 16,
                StoryPortraitSprites[portrait].x - StoryPortraitSprites[portrait].w / 2,
                StoryPortraitSprites[portrait].y + 16,
                StoryPortraitSprites[portrait].x - StoryPortraitSprites[portrait].w / 2 +
                    StoryPortraitSprites[portrait].w,
                StoryPortraitSprites[portrait].y + 16);
            addPrim(CurrentOrderingTable->org + 4, quad);
            page = (DR_TPAGE *)(quad + 1);
            setDrawTPage(page, 0, 1, getTPage(0, 2, 0, 0));
            addPrim(CurrentOrderingTable->org + 4, page);
            GsSetWorkBase((unsigned char *)(page + 1));
            DrawSprite(&StoryPortraitSprites[portrait], 3);
            StoryPortraitStates[portrait]++;
            if (StoryPortraitStates[portrait] > 90)
                StoryPortraitStates[portrait] = 0;
        }
    }
    if (StoryCaptionRemaining && !StoryPaused && StoryFrame < StoryScript->duration) {
        StoryCaptionRemaining--;
        DrawStoryCaption(-StoryCaptionGlyphCounts[StoryCaptionPage] * 8, 90, 0x5606060);
        DrawStoryCaption(-StoryCaptionGlyphCounts[StoryCaptionPage] * 8 + 1, 90, 0x5202020);
        DrawStoryCaption(-StoryCaptionGlyphCounts[StoryCaptionPage] * 8, 91, 0x5202020);
    }
}
