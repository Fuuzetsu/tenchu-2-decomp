#include "story_playback.h"

int sprintf(char *destination, const char *format, ...);

ModelHeader *LoadStoryCharacter(short mode, char *name)
{
    char path[64];
    RECT rect;
    PointerBundle *bundle;
    GsIMAGE *image;
    void *data;
    ModelInstance *model;
    ModelFace *face;
    int index, vertex;
    short clut_x, clut_y, x, y;
    unsigned short page;

    if (mode < 0) {
        mode = mode < -1 ? 4 : 0;
        sprintf(path, StoryFaceArchiveFormat, StoryCharacterDirectory, name);
        data = LoadFile(path);
        bundle = RelocatePointerBundle(data);
        for (index = 0; index < (bundle->count & 0x7fffffff); index++) {
            data = bundle->entries[index];
            image = PrepareStoryPaletteImage(data);
            if (!mode) {
                rect.x = image->px;
                rect.y = image->py;
                rect.w = image->pw;
                rect.h = image->ph;
                LoadImage(&rect, image->pixel);
                rect.x = image->cx;
                rect.y = image->cy;
                rect.w = image->cw;
                rect.h = image->ch;
                LoadImage(&rect, image->clut);
                DrawSync(0);
            } else {
                rect.x = StoryTextureRegions[StoryCharacterTextureSlot].x +
                         (image->px - StoryTextureData.characters[0].x);
                rect.y = StoryTextureRegions[StoryCharacterTextureSlot].y +
                         (image->py - StoryTextureRegions[0].y);
                rect.w = image->pw;
                rect.h = image->ph;
                LoadImage(&rect, image->pixel);
                rect.x = StoryTextureRegions[StoryCharacterTextureSlot].clut_x +
                         (image->cx - StoryTextureRegions[0].clut_x);
                rect.y = StoryTextureRegions[StoryCharacterTextureSlot].clut_y +
                         (image->cy - StoryTextureRegions[0].clut_y);
                rect.w = image->cw;
                rect.h = image->ch;
                LoadImage(&rect, image->clut);
                DrawSync(0);
            }
        }
        FreePointerBundle(bundle);
    }
    sprintf(path, StoryModelFormat, StoryCharacterDirectory, name);
    data = LoadFile(path);
    model = CreateModelInstance(data);
    FreeModelInstance(model);
    if (!mode)
        return data;
    /* Retail reads the freed temporary instance while patching its header. */
    face = model->header->faces;
    page = GetTPage(0, 0, StoryTextureRegions[StoryCharacterTextureSlot].x,
                   StoryTextureRegions[StoryCharacterTextureSlot].y);
    clut_x = StoryTextureRegions[StoryCharacterTextureSlot].clut_x -
             StoryTextureRegions[0].clut_x;
    clut_y = StoryTextureRegions[StoryCharacterTextureSlot].clut_y -
             StoryTextureRegions[0].clut_y;
    for (index = 0; index < model->header->face_count; index++) {
        x = clut_x + ((face[index].palette & 63) << 4);
        y = clut_y + ((short)face[index].palette >> 6);
        face[index].palette = (x >> 4) | (y << 6);
        face[index].texture_page = page | (face[index].texture_page & ~31);
        if (StoryCharacterTextureSlot & 1)
            for (vertex = 0; vertex < 4; vertex++)
                face[index].uv[vertex][1] += 128;
    }
    StoryCharacterTextureSlot--;
    return data;
}
