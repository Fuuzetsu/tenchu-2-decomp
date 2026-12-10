#include "story_playback.h"

int sprintf(char *destination, const char *format, ...);

ModelHeader *LoadStoryObject(char *name, int load_texture)
{
    char path[64];
    RECT rect;
    PointerBundle *bundle;
    GsIMAGE *image;
    ModelInstance *model;
    void *data;
    ModelFace *face;
    short clut_x, clut_y, x, y;
    int index, vertex;

    if (load_texture) {
        sprintf(path, StoryFaceArchiveFormat, StoryEventDirectory, name);
        data = LoadFile(path);
        bundle = RelocatePointerBundle(data);
        for (index = 0; index < (bundle->count & 0x7fffffff); index++) {
            data = PrepareStoryPaletteImage(
                (unsigned long *)bundle->entries[index]);
            image = data;
            rect.x = image->px + StorySpriteOrigins[StorySpriteSlot][0];
            rect.y = image->py + StorySpriteOrigins[StorySpriteSlot][1];
            rect.w = image->pw;
            rect.h = image->ph;
            LoadImage(&rect, image->pixel);
            rect.x = image->cx + StorySpriteOrigins[StorySpriteSlot][0];
            rect.y = image->cy + StorySpriteOrigins[StorySpriteSlot][1];
            rect.w = image->cw;
            rect.h = image->ch;
            LoadImage(&rect, image->clut);
            DrawSync(0);
        }
        FreePointerBundle(bundle);
    } else {
        /* Reuse the previous allocation; the final decrement restores the cursor. */
        StorySpriteSlot++;
    }
    sprintf(path, StoryModelFormat, StoryEventDirectory, name);
    data = LoadFile(path);
    model = CreateModelInstance(data);
    FreeModelInstance(model);
    /* Retail reads the freed temporary instance while patching its header. */
    face = model->header->faces;
    clut_x = StorySpriteOrigins[StorySpriteSlot][0];
    clut_y = StorySpriteOrigins[StorySpriteSlot][1];
    for (index = 0; index < model->header->face_count; index++) {
        x = clut_x + ((face[index].palette & 63) << 4);
        y = clut_y + ((short)face[index].palette >> 6);
        face[index].palette = (x >> 4) | (y << 6);
        if (StorySpriteSlot & 2)
            for (vertex = 0; vertex < 4; vertex++)
                face[index].uv[vertex][1] += 128;
        if (StorySpriteSlot & 1)
            for (vertex = 0; vertex < 4; vertex++)
                face[index].uv[vertex][0] += 128;
    }
    StorySpriteSlot--;
    return data;
}
