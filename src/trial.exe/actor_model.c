#include "trial_actor.h"
#include "file.h"
#include "graphics.h"

int sprintf(char *destination, const char *format, ...);

ModelHeader *LoadTrialActorModel(short kind, char *name)
{
    char path[64];
    RECT rectangle;
    PointerBundle *archive;
    GsIMAGE *image;
    void *data;
    ModelInstance *model;
    ModelFace *faces;
    short fixed;
    int i, vertex;
    unsigned short page;
    short clut_dx, clut_dy, image_x, image_y;

    switch (kind)
    {
    case 0:
    case 1:
    case 2:
    case 0x80:
    case 0x81:
    case 0x82:
    case 0xf8:
    case 0xf9:
        fixed = 1;
        break;
    default:
        fixed = 0;
        break;
    }
    if (TrialActorTextureSlot >= 0)
    {
        sprintf(path, ActorArchiveFormat, ActorDirectory, name);
        data = LoadFile(path);
        archive = RelocatePointerBundle(data);
        for (i = 0; i < (int)(archive->count & 0x7fffffff); i++)
        {
            data = archive->entries[i];
            image = LoadTimImage(data);
            if (!fixed)
            {
                rectangle.x = ActorTexturePlacements[TrialActorTextureSlot].image_x +
                              (image->px - ActorTexturePlacements[0].image_x);
                rectangle.y = ActorTexturePlacements[TrialActorTextureSlot].image_y +
                              (image->py - ActorTexturePlacements[0].image_y);
                rectangle.w = image->pw;
                rectangle.h = image->ph;
                LoadImage(&rectangle, image->pixel);
                rectangle.x = ActorTexturePlacements[TrialActorTextureSlot].clut_x +
                              (image->cx - ActorTexturePlacements[0].clut_x);
                rectangle.y = ActorTexturePlacements[TrialActorTextureSlot].clut_y +
                              (image->cy - ActorTexturePlacements[0].clut_y);
                rectangle.w = image->cw;
                rectangle.h = image->ch;
                LoadImage(&rectangle, image->clut);
                DrawSync(0);
            }
        }
        FreePointerBundle(archive);
    }
    sprintf(path, ModelFileFormat, ActorDirectory, name);
    data = LoadFile(path);
    model = CreateModelInstance(data);
    FreeModelInstance(model);
    if (fixed)
        return data;
    /* Retail reads the freed temporary before another allocation occurs. */
    faces = model->header->faces;
    page = GetTPage(0, 0, ActorTexturePlacements[TrialActorTextureSlot].image_x,
                    ActorTexturePlacements[TrialActorTextureSlot].image_y);
    clut_dx = ActorTexturePlacements[TrialActorTextureSlot].clut_x -
              ActorTexturePlacements[0].clut_x;
    clut_dy = ActorTexturePlacements[TrialActorTextureSlot].clut_y -
              ActorTexturePlacements[0].clut_y;
    for (i = 0; i < model->header->face_count; i++)
    {
        image_x = clut_dx + (faces[i].palette & 0x3f) * 16;
        image_y = clut_dy + ((short)faces[i].palette >> 6);
        faces[i].palette = (image_x >> 4) | (image_y << 6);
        faces[i].texture_page = page | (faces[i].texture_page & ~31);
        if (TrialActorTextureSlot & 1)
            for (vertex = 0; vertex < 4; vertex++)
                faces[i].uv[vertex][1] += 128;
    }
    TrialActorTextureSlot--;

    return data;
}
