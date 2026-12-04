#include "story_playback.h"

GsIMAGE *ApplyStoryFaceTexture(void *image, int model)
{
    RECT rect;
    short texture_slot = -1;
    short slot = STORY_CHARACTER_TEXTURE_SLOTS - 1;

    StoryFaceUploadCount++;
    /* Later catalog models use a remapped texture slot. */
    if (model > STORY_MODEL_TATUMARU) {
        for (slot = STORY_CHARACTER_TEXTURE_SLOTS - 1; slot >= 0; slot--) {
            if (model == StoryTextureModels[slot]) {
                texture_slot = slot;
                break;
            }
        }
    }
    if (slot < 0)
        return 0;
    DecodeStoryFaceImage((unsigned long *)image + 1, &StoryFaceImage, texture_slot);
    rect.x = StoryFaceImage.px;
    rect.y = StoryFaceImage.py;
    rect.w = StoryFaceImage.pw;
    rect.h = StoryFaceImage.ph;
    LoadImage(&rect, StoryFaceImage.pixel);
    StoryFaceImage.pmode &= 3;
    return &StoryFaceImage;
}
