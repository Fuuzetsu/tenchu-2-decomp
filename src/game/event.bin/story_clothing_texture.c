#include "story_resource.h"

ModelInstance *SetStoryClothingTexture(ModelInstance *model, int identity)
{
    ModelFace *face;
    int slot = 0, index, vertex;
    short clut_x, clut_y, x, y;
    unsigned short page;

    /* Later catalog models use a remapped texture slot. */
    if (identity > STORY_MODEL_TATUMARU) {
        for (index = STORY_CHARACTER_TEXTURE_SLOTS - 1; index >= 0; index--)
            if (identity == StoryTextureModels[index]) {
                slot = index;
                break;
            }
    } else {
        slot = STORY_CHARACTER_TEXTURE_SLOTS;
    }
    face = model->header->faces;
    page = GetTPage(0, 0, StoryTextureRegions[slot].x,
                   StoryTextureRegions[StoryCharacterTextureSlot].y);
    clut_x = StoryTextureRegions[slot].clut_x - StoryTextureRegions[0].clut_x;
    clut_y = StoryTextureRegions[slot].clut_y - StoryTextureRegions[0].clut_y;
    for (index = 0; index < model->header->face_count; index++) {
        x = clut_x + ((face[index].palette & 63) << 4);
        y = clut_y + ((short)face[index].palette >> 6);
        face[index].palette = (x >> 4) | (y << 6);
        face[index].texture_page = page | (face[index].texture_page & ~31);
        if (slot & 1)
            for (vertex = 0; vertex < 4; vertex++)
                face[index].uv[vertex][1] += 128;
    }
    return model;
}
