#include "file.h"
#include "map_model.h"
#include "memory.h"
#include "sequence.h"

void *memset(void *target, int value, unsigned int bytes);
void *memcpy(void *target, const void *source, unsigned int bytes);
int sprintf(char *target, const char *format, ...);
char *strcat(char *target, const char *source);
char *strrchr(const char *source, int character);
int rand(void);

/* Layout and model archive selection use the same policy independently. */
#define AppendObjectFile(path, map, normal, second, event, second_event) \
    if (MapAlternateLayout) { \
        if (map == GAME_MAP_TRAINING_VILLAGE) { \
            if (CurrentSequence == 17 || CurrentSequence == 117) \
                strcat(path, second_event); \
            else \
                strcat(path, event); \
        } else if (map == GAME_MAP_KEI_RESCUE) { \
            if (CurrentSequence == 120) \
                strcat(path, event); \
            else \
                strcat(path, normal); \
        } else if (map == GAME_MAP_ISLAND_FORT || map == GAME_MAP_SECRET_HARBOR || \
                   map == GAME_MAP_TODA_WAR_CAMP || map == GAME_MAP_GOHDA_CASTLE || \
                   map == GAME_MAP_THIEVES_VILLAGE || map == GAME_MAP_TEMPLE_OF_DREAMS || \
                   map == GAME_MAP_BAMBOO_FOREST || map == GAME_MAP_NINJA_VILLAGE_RAID) \
            strcat(path, event); \
        else \
            strcat(path, normal); \
    } else if (map == GAME_MAP_FINAL_DAWN) { \
        if (CurrentSequence == SEQUENCE_RIKIMARU_FINAL_DAWN_REACH || \
            CurrentSequence == SEQUENCE_RIKIMARU_FINAL_DAWN_WEAKEN || \
            CurrentSequence == SEQUENCE_RIKIMARU_KAGAMI_FIGHT) \
            strcat(path, second); \
        else if (CurrentSequence == SEQUENCE_TATSUMARU_FINAL_DAWN_ELIMINATE || \
                 CurrentSequence == SEQUENCE_TATSUMARU_FINAL_DAWN_FIGHT) \
            strcat(path, event); \
        else \
            strcat(path, normal); \
    } else if (map == GAME_MAP_TODA_WAR_CAMP) { \
        if (CurrentSequence == SEQUENCE_RIKIMARU_TODA_CAMP_REACH || CurrentSequence == SEQUENCE_RIKIMARU_TODA_CAMP_WEAKEN) \
            strcat(path, second); \
        else if (CurrentSequence == SEQUENCE_AYAME_TODA_CAMP_REACH_UNSEEN) \
            strcat(path, second_event); \
        else \
            strcat(path, normal); \
    } else if (CurrentSequence == SEQUENCE_RIKIMARU_SECRET_HARBOR_REACH || \
               CurrentSequence == SEQUENCE_RIKIMARU_YUKI_FIGHT || \
               CurrentSequence == SEQUENCE_RIKIMARU_VILLAGE_DEFENSE || \
               CurrentSequence == SEQUENCE_RIKIMARU_BAMBOO_FOREST_REACH || \
               CurrentSequence == SEQUENCE_RIKIMARU_BYAKKO_FIGHT || \
               CurrentSequence == SEQUENCE_RIKIMARU_KANSEN_CAVERNS_REACH || \
               CurrentSequence == SEQUENCE_AYAME_QUARANTINE_VILLAGE_REACH) \
        strcat(path, second); \
    else \
        strcat(path, normal)

void InitMapObjects(short map)
{
    char path[80];
    short i, row, x, y, z, cell, model_index;
    MapObjectRow *layout;
    int cosine;
    MapObjectBounds *dimensions;
    PointerBundle *archive;
    ModelInstance *model;

    sprintf(path, MapObjectStringFormat, MapObjectStageDirectory);
    strrchr(path, '\\')[1] = 0;
    strcat(path, MapObjectEffectArchive);
    archive = RelocatePointerBundle(LoadFile(path));
    InitEffectSprite(&MapObjectPulseSprite, LoadTimImage((unsigned long *)archive->entries[0]), 5);
    InitEffectSprite(&MapObjectEffectSprites[1], LoadTimImage((unsigned long *)archive->entries[1]), 7);
    InitEffectSprite(&MapObjectEffectSprites[3], LoadTimImage((unsigned long *)archive->entries[2]), 7);
    InitEffectSprite(&MapObjectEffectSprites[0], LoadTimImage((unsigned long *)archive->entries[3]), 7);
    InitEffectSprite(&MapObjectEffectSprites[2], LoadTimImage((unsigned long *)archive->entries[4]), 7);
    InitEffectSprite(&MapObjectFadingSprites[2], LoadTimImage((unsigned long *)archive->entries[5]), 5);
    InitEffectSprite(&MapObjectFadingSprites[1], LoadTimImage((unsigned long *)archive->entries[6]), 5);
    InitEffectSprite(&MapObjectFadingSprites[0], LoadTimImage((unsigned long *)archive->entries[7]), 5);
    FreePointerBundle(archive);
    sprintf(path, MapObjectDirectoryFormat, MapObjectStageDirectory, map);
    strrchr(path, '\\')[1] = 0;
    AppendObjectFile(path, map, MapObjectLayoutFile, MapObjectSecondLayoutFile,
                     MapObjectEventLayoutFile, MapObjectSecondEventLayoutFile);
    layout = LoadFile(path);
    MapObjectModelCount = layout[0].rotation;
    MapStaticObjectCount = layout[0].x;
    MapDynamicObjectCount = layout[0].y;
    MapObjectActionCount = layout[0].z;
    if (MapObjectModelCount > 0) {
        MapObjectModels = valloc(MapObjectModelCount * sizeof(*MapObjectModels));
        strrchr(path, '\\')[1] = 0;
        AppendObjectFile(path, map, MapObjectArchive, MapObjectSecondArchive,
                         MapObjectEventArchive, MapObjectSecondEventArchive);
        archive = RelocatePointerBundle(LoadFile(path));
        for (i = 0; i < (int)(archive->count & 0x7fffffff); i++) {
            model = CreateModelInstance((ModelHeader *)archive->entries[i]);
            MapObjectModels[i] = model;
            x = -32768;
            y = 32767;
            for (row = 0; row < model->header->vertex_count; row++) {
                if (x < model->header->parts[0].vertices[row].vy)
                    x = model->header->parts[0].vertices[row].vy;
                if (y > model->header->parts[0].vertices[row].vy)
                    y = model->header->parts[0].vertices[row].vy;
            }
            MapObjectModels[i]->header->signature = (short)((x - y) / 2);
        }
        MapObjectDimensions = valloc(MapObjectModelCount * sizeof(*MapObjectDimensions));
        memcpy(MapObjectDimensions, layout + 1, MapObjectModelCount * sizeof(*MapObjectDimensions));
    }
    MapStaticObjects = valloc(MapStaticObjectCount * sizeof(*MapStaticObjects));
    memset(MapStaticObjects, 0, MapStaticObjectCount * sizeof(*MapStaticObjects));
    MapDynamicObjects = valloc(MapDynamicObjectCount * sizeof(*MapDynamicObjects));
    memset(MapDynamicObjects, 0, MapDynamicObjectCount * sizeof(*MapDynamicObjects));
    MapObjectActions = valloc(MapObjectActionCount * sizeof(*MapObjectActions));
    memset(MapObjectActions, 0, MapObjectActionCount * sizeof(*MapObjectActions));
    row = MapObjectModelCount + 1;
    for (i = 0; i < MapStaticObjectCount; i++, row++) {
        MapStaticObjects[i].kind = layout[row].parameter;
        if (layout[row].kind == 0)
            MapStaticObjects[i].kind |= MAP_STATIC_EFFECT;
        MapStaticObjects[i].position.vx = layout[row].x * 10;
        MapStaticObjects[i].position.vy = layout[row].y * 10;
        MapStaticObjects[i].position.vz = layout[row].z * 10;
        MapStaticObjects[i].yaw = (unsigned char)layout[row].rotation << 4;
        if (layout[row].kind == 0)
            MapStaticObjects[i].phase = rand() & 63;
        else
            MapStaticObjects[i].phase = (layout[row].rotation & 0xff00) >> 4;
        x = (unsigned int)(MapStaticObjects[i].position.vx / 1000 - MapOriginX) >> 4;
        z = (unsigned int)(MapStaticObjects[i].position.vz / 1000 - MapOriginZ) >> 4;
        if (map == GAME_MAP_GOHDA_CASTLE)
            y = (MapOriginY - MapStaticObjects[i].position.vy / 1000) / 6;
        else
            y = (unsigned int)(MapOriginY - MapStaticObjects[i].position.vy / 1000) >> 4;
        cell = y + (x * MapCellsZ + z) * MapCellsY;
        if (!(MapCellSlots[cell] & MAP_CELL_ABSENT_BIT))
            MapStaticObjects[i].cell = cell;
        else if (cell > 0 && y > 0)
            MapStaticObjects[i].cell = cell - 1;
        else
            MapStaticObjects[i].cell = 0;
    }
    for (i = 0; i < MapDynamicObjectCount; i++, row++) {
        MapDynamicObjects[i].kind = layout[row].kind;
        /* Doors and alarms pack model/action indices into the two bytes. */
        if (MapDynamicObjects[i].kind >= MAP_OBJECT_EXPLOSIVE && MapDynamicObjects[i].kind != MAP_OBJECT_ALARM) {
            model_index = layout[row].parameter;
            MapDynamicObjects[i].state = 0;
            MapDynamicObjects[i].action = 0;
            MapDynamicObjects[i].model = model_index;
        } else {
            MapDynamicObjects[i].model = (unsigned char)layout[row].parameter;
            MapDynamicObjects[i].action = (unsigned short)layout[row].parameter >> 8;
        }
        MapDynamicObjects[i].position.vx = layout[row].x * 10;
        MapDynamicObjects[i].position.vy = layout[row].y * 10;
        MapDynamicObjects[i].position.vz = layout[row].z * 10;
        MapDynamicObjects[i].position.pad = 0;
        MapDynamicObjects[i].yaw = (unsigned char)layout[row].rotation << 4;
        x = ((rsin(MapDynamicObjects[i].yaw + 1024) >> 7) *
             MapObjectDimensions[MapDynamicObjects[i].model].offset_z) >> 5;
        cosine = rcos(MapDynamicObjects[i].yaw + 1024);
        dimensions = MapObjectDimensions;
        z = ((cosine >> 7) * dimensions[MapDynamicObjects[i].model].offset_x) >> 5;
        ((VECTOR *)MapDynamicObjects[i].part.coord.coord.t)->vx = MapDynamicObjects[i].position.vx + x;
        ((VECTOR *)MapDynamicObjects[i].part.coord.coord.t)->vz = MapDynamicObjects[i].position.vz + z;
        if (MapDynamicObjects[i].kind != MAP_OBJECT_ROLLING)
            ((VECTOR *)MapDynamicObjects[i].part.coord.coord.t)->vy = MapDynamicObjects[i].position.vy +
                dimensions[MapDynamicObjects[i].model].offset_y;
        else
            ((VECTOR *)MapDynamicObjects[i].part.coord.coord.t)->vy = MapDynamicObjects[i].position.vy + 500;
        MapDynamicObjects[i].part.rotation.pad = -1;
        MapDynamicObjects[i].part.rotation.vy = MapDynamicObjects[i].yaw;
        x = (unsigned int)(((VECTOR *)MapDynamicObjects[i].part.coord.coord.t)->vx / 1000 - MapOriginX) >> 4;
        z = (unsigned int)(((VECTOR *)MapDynamicObjects[i].part.coord.coord.t)->vz / 1000 - MapOriginZ) >> 4;
        if (map == GAME_MAP_GOHDA_CASTLE)
            y = (MapOriginY - ((VECTOR *)MapDynamicObjects[i].part.coord.coord.t)->vy / 1000) / 6;
        else
            y = (unsigned int)(MapOriginY - ((VECTOR *)MapDynamicObjects[i].part.coord.coord.t)->vy / 1000) >> 4;
        cell = y + (x * MapCellsZ + z) * MapCellsY;
        if (!(MapCellSlots[cell] & MAP_CELL_ABSENT_BIT))
            MapDynamicObjects[i].cell = cell;
        else if (cell > 0 && y > 0)
            MapDynamicObjects[i].cell = cell - 1;
        else
            MapDynamicObjects[i].cell = 0;
    }
    for (i = 0; i < MapObjectActionCount; i++) {
        MapObjectActions[i].kind = layout[row].kind;
        MapObjectActions[i].position.vx = layout[row].x * 10;
        MapObjectActions[i].position.vy = layout[row].y * 10;
        MapObjectActions[i].position.vz = layout[row].z * 10;
        MapObjectActions[i].position.pad = layout[row].rotation;
        MapObjectActions[i].target = layout[row].parameter;
        MapObjectActions[i].state = 0;
        MapObjectActions[i].part.rotation.pad = -1;
        row++;
    }
    vfree(layout);
    MapFlameContact.rotation.pad = -1;
    PreviousMapFlameCollision = -1;
}

#undef AppendObjectFile
