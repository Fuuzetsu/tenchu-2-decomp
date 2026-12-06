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
    int actor_index, selection, index;
    int slots = 0;
    unsigned short page;
    char path[64];
    RECT rect;
    FilePack *saved_pack = PackedFiles;
    short image_dx, image_dy, clut_dx, clut_dy;

    if (CurrentMap == GAME_MAP_LABOR_SHORTAGE)
    {
        for (definition = ActorDefinitions; definition->kind != ACTOR_KIND_VILLAGE_GIRL; definition++)
            ;
        definition->model_name = LaborShortageVillageGirlModel;
    }
    memset(ActorTextureKinds, 0, sizeof(ActorTextureKinds));
    for (actor_index = -1;
         actor_index == -1 ||
         (selection = MapActorKinds[CurrentMap][CurrentCharacter][actor_index]) != -1;
         actor_index++)
    {
        if (actor_index == -1)
            selection = CurrentCharacter;
        for (definition = ActorDefinitions; definition->kind != selection; definition++)
            ;
        if (definition->model)
            continue;
        sprintf(path, ModelFileFormat, ActorDirectory, definition->model_name);
        definition->model = LoadFile(path);
        model = CreateModelInstance(definition->model);
        FreeModelInstance(model);
        /* Retail still reads this freed temporary's header before any new allocation. */
        if (UsesRelocatedActorTextures(definition->kind) && slots < ACTOR_TEXTURE_SLOT_COUNT)
        {
            clut_dx = ActorTexturePlacements[slots].clut_x -
                      ActorTexturePlacements[ACTOR_TEXTURE_SLOT_COUNT - 1].clut_x;
            clut_dy = ActorTexturePlacements[slots].clut_y -
                      ActorTexturePlacements[ACTOR_TEXTURE_SLOT_COUNT - 1].clut_y;
            page = GetTPage(0, 0, ActorTexturePlacements[slots].image_x,
                           ActorTexturePlacements[slots].image_y);
            face = model->header->faces;
            for (selection = 0; selection < model->header->face_count; selection++)
            {
                image_dx = clut_dx + (face[selection].palette & 0x3f) * 16;
                image_dy = clut_dy + ((short)face[selection].palette >> 6);
                face[selection].palette = (image_dx >> 4) | (image_dy << 6);
                face[selection].texture_page =
                    page | (face[selection].texture_page & ~ACTOR_TEXTURE_PAGE_LOCATION_MASK);
                if (!(slots & 1))
                    for (index = 0; index < 4; index++)
                        face[selection].uv[index][1] += ACTOR_TEXTURE_ROW_HEIGHT;
            }
            ActorTextureKinds[slots++] = definition->kind;
        }
        for (index = 0; ActorDefinitions[index].kind != -1; index++)
        {
            alias = &ActorDefinitions[index];
            if (strcmp(definition->model_name, alias->model_name) == 0)
                alias->model = definition->model;
        }
    }
    for (actor_index = -1;
         actor_index == -1 ||
         (selection = MapActorKinds[CurrentMap][CurrentCharacter][actor_index]) != -1;
         actor_index++)
    {
        if (actor_index == -1)
            selection = CurrentCharacter;
        else if (actor_index == 0)
        {
            sprintf(path, ActorPackFormat, ActorPackDirectory,
                    ActorPackPrefixes[CurrentCharacter], CurrentMap);
            LoadFilePack(path);
        }
        for (definition = ActorDefinitions; definition->kind != selection; definition++)
            ;
        selection = ACTOR_TEXTURE_SLOT_COUNT;
        if (UsesRelocatedActorTextures(definition->kind))
        {
            for (selection = 0; selection < ACTOR_TEXTURE_SLOT_COUNT; selection++)
                if (ActorTextureKinds[selection] == definition->kind)
                    break;
            if (selection == ACTOR_TEXTURE_SLOT_COUNT)
                continue;
            ActorTextureKinds[selection] = 0;
            image_dx = ActorTexturePlacements[selection].image_x -
                       ActorTexturePlacements[ACTOR_TEXTURE_SLOT_COUNT - 1].image_x;
            image_dy = ActorTexturePlacements[selection].image_y -
                       ActorTexturePlacements[ACTOR_TEXTURE_SLOT_COUNT - 1].image_y;
            clut_dx = ActorTexturePlacements[selection].clut_x -
                      ActorTexturePlacements[ACTOR_TEXTURE_SLOT_COUNT - 1].clut_x;
            clut_dy = ActorTexturePlacements[selection].clut_y -
                      ActorTexturePlacements[ACTOR_TEXTURE_SLOT_COUNT - 1].clut_y;
        }
        sprintf(path, ActorArchiveFormat, ActorDirectory, definition->model_name);
        archive = RelocatePointerBundle(LoadFile(path));
        for (index = 0; index < (int)(archive->count & ~POINTER_BUNDLE_RELOCATED); index++)
        {
            image = LoadTimImage((unsigned long *)archive->entries[index]);
            if (selection != ACTOR_TEXTURE_SLOT_COUNT)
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
