#include "actor.h"
#include "file.h"
#include "graphics.h"

void *memset(void *target, int value, unsigned int bytes);
int sprintf(char *destination, const char *format, ...);
int strcmp(const char *first, const char *second);

void LoadActorResources(void)
{
    ActorDefinition *definition, *alias;
    ModelInstance *model;
    ModelFace *face;
    GsIMAGE *image;
    PointerBundle *archive;
    int actor_index, kind, face_index, index, texture_slot;
    int slots = 0;
    unsigned short page;
    char path[64];
    RECT rect;
    FilePack *saved_pack = PackedFiles;
    short image_dx, image_dy, clut_dx, clut_dy;

    if (CurrentMap == 12)
    {
        for (definition = ActorDefinitions; definition->kind != 0x65; definition++)
            ;
        definition->model_name = MapTwelveModelName;
    }
    memset(ActorTextureKinds, 0, sizeof(ActorTextureKinds));
    for (actor_index = -1;
         actor_index == -1 ||
         (kind = MapActorKinds[CurrentMap][CurrentCharacter][actor_index]) != -1;
         actor_index++)
    {
        if (actor_index == -1)
            kind = CurrentCharacter;
        for (definition = ActorDefinitions; definition->kind != kind; definition++)
            ;
        if (definition->model)
            continue;
        sprintf(path, ModelFileFormat, ActorDirectory, definition->model_name);
        definition->model = LoadFile(path);
        model = CreateModelInstance(definition->model);
        FreeModelInstance(model);
        /* Retail still reads this freed temporary's header before any new allocation. */
        if (UsesRelocatedActorTextures(definition->kind) && slots < 6)
        {
            clut_dx = ActorTexturePlacements[slots].clut_x - ActorTexturePlacements[5].clut_x;
            clut_dy = ActorTexturePlacements[slots].clut_y - ActorTexturePlacements[5].clut_y;
            page = GetTPage(0, 0, ActorTexturePlacements[slots].image_x,
                            ActorTexturePlacements[slots].image_y);
            face = model->header->faces;
            for (face_index = 0; face_index < model->header->face_count; face_index++)
            {
                image_dx = clut_dx + (face->palette & 0x3f) * 16;
                image_dy = clut_dy + ((short)face->palette >> 6);
                face->palette = (image_dx >> 4) | (image_dy << 6);
                face->texture_page = page | (face->texture_page & ~31);
                if (!(slots & 1))
                    for (index = 0; index < 4; index++)
                        face->uv[index][1] += 128;
                face++;
            }
            ActorTextureKinds[slots++] = definition->kind;
        }
        for (alias = ActorDefinitions; alias->kind != -1; alias++)
            if (strcmp(definition->model_name, alias->model_name) == 0)
                alias->model = definition->model;
    }
    for (actor_index = -1;
         actor_index == -1 ||
         (kind = MapActorKinds[CurrentMap][CurrentCharacter][actor_index]) != -1;
         actor_index++)
    {
        if (actor_index == -1)
            kind = CurrentCharacter;
        else if (actor_index == 0)
        {
            sprintf(path, ActorPackFormat, ActorPackDirectory,
                    ActorPackPrefixes[CurrentCharacter], CurrentMap);
            LoadFilePack(path);
        }
        for (definition = ActorDefinitions; definition->kind != kind; definition++)
            ;
        texture_slot = 6;
        if (UsesRelocatedActorTextures(definition->kind))
        {
            for (texture_slot = 0; texture_slot < 6; texture_slot++)
                if (ActorTextureKinds[texture_slot] == definition->kind)
                    break;
            if (texture_slot == 6)
                continue;
            ActorTextureKinds[texture_slot] = 0;
            image_dx = ActorTexturePlacements[texture_slot].image_x - ActorTexturePlacements[5].image_x;
            image_dy = ActorTexturePlacements[texture_slot].image_y - ActorTexturePlacements[5].image_y;
            clut_dx = ActorTexturePlacements[texture_slot].clut_x - ActorTexturePlacements[5].clut_x;
            clut_dy = ActorTexturePlacements[texture_slot].clut_y - ActorTexturePlacements[5].clut_y;
        }
        sprintf(path, ActorArchiveFormat, ActorDirectory, definition->model_name);
        archive = RelocatePointerBundle(LoadFile(path));
        for (index = 0; index < (int)(archive->count & 0x7fffffff); index++)
        {
            image = LoadTimImage((unsigned long *)archive->entries[index]);
            if (texture_slot != 6)
            {
                rect.x = image->px + image_dx;
                rect.y = image->py + image_dy;
                rect.w = image->pw;
                rect.h = image->ph;
                LoadImage(&rect, image->pixel);
                rect.x = image->cx + clut_dx;
                rect.y = image->cy + clut_dy;
                rect.w = image->cw;
                rect.h = image->ch;
                LoadImage(&rect, image->clut);
                DrawSync(0);
            }
        }
        if (actor_index == -1)
            FreePointerBundle(archive);
    }
    LoadFilePack(0);
    PackedFiles = saved_pack;
}
