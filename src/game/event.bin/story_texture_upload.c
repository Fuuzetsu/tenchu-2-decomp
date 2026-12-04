#include "story_playback.h"

int UploadStoryTextureArchive(void *data)
{
    RECT rect;
    StoryTextureArchive *archive = data;
    PointerBundle *groups = (PointerBundle *)((unsigned int)archive +
                                            (archive->count << 2) + 4);
    PointerBundle *bundle;
    GsIMAGE *image;
    int group, index, slot = STORY_CHARACTER_TEXTURE_SLOTS - 1;

    for (group = 0; group < archive->count; group++) {
        bundle = RelocatePointerBundle((char *)groups +
                                       (unsigned int)groups->entries[group]);
        for (index = 0; index < (bundle->count & 0x7fffffff); index++) {
            image = PrepareStoryPaletteImage((unsigned long *)bundle->entries[index]);
            if (archive->remap[group]) {
                rect.x = (image->px - StoryTextureRegions[0].x) +
                         StoryTextureRegions[slot].x;
                rect.y = (image->py - StoryTextureRegions[0].y) +
                         StoryTextureRegions[slot].y;
                rect.w = image->pw;
                rect.h = image->ph;
                LoadImage(&rect, image->pixel);
                rect.x = (image->cx - StoryTextureRegions[0].clut_x) +
                         StoryTextureRegions[slot].clut_x;
                rect.y = (image->cy - StoryTextureRegions[0].clut_y) +
                         StoryTextureRegions[slot].clut_y;
            } else {
                rect.x = image->px;
                rect.y = image->py;
                rect.w = image->pw;
                rect.h = image->ph;
                LoadImage(&rect, image->pixel);
                rect.x = image->cx;
                rect.y = image->cy;
            }
            rect.w = image->cw;
            rect.h = image->ch;
            LoadImage(&rect, image->clut);
            DrawSync(0);
        }
        if (archive->remap[group])
            slot--;
    }
    return 0;
}
