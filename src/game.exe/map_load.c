#include "actor.h"
#include "file.h"
#include "map_model.h"
#include "memory.h"
#include "model_draw.h"
#include "sequence.h"

void *memset(void *target, int value, unsigned int size);
void *memcpy(void *destination, const void *source, unsigned int size);
int sprintf(char *destination, const char *format, ...);
char *strcat(char *destination, const char *source);
char *strrchr(const char *string, int character);

void LoadMissionMap(short map)
{
    short i, entry, x, y, z, cell;
    short start_x, end_x, start_y, end_y, start_z, end_z;
    MapLayoutHeader *header;
    MapLayoutCell *layout;
    unsigned char *data;

    InitMapTextureAnimations(map);
    UpdateMapStreaming(1);
    MapStreamingBusy = 0;
    MapStreamAudioState = MAP_STREAM_AUDIO_IDLE;
    MapStreamTrack = -1;
    MapAlternateLayout = 0;
    MapAllCellsLoaded = 0;
    MapPresentCells = 0;
    sprintf(MapResourcePath, MapDirectoryFormat, MapStageDirectory, map);
    strrchr(MapResourcePath, '\\')[1] = 0;
    strcat(MapResourcePath, MapFogFile);
    if (FileExists(MapResourcePath)) {
        data = LoadFile(MapResourcePath);
        SetModelColors(MODEL_COLOR_OBJECTS, data + MODEL_COLOR_TIM_RGB_OFFSET);
        SetModelColors(MODEL_COLOR_WORLD, data + MODEL_COLOR_TIM_RGB_OFFSET);
        vfree(data);
    } else {
        SetModelColors(MODEL_COLOR_OBJECTS, 0);
        SetModelColors(MODEL_COLOR_WORLD, 0);
    }
    if (MapSettings[map].flags & MAP_BACKDROP) {
        strrchr(MapResourcePath, '\\')[1] = 0;
        strcat(MapResourcePath, MapBackdropFile);
        MapBackdrop = CreateModelInstance(LoadFile(MapResourcePath));
        MapBackdrop->root.coord.coord.t[0] = 0;
        MapBackdrop->root.coord.coord.t[1] = 0;
        MapBackdrop->root.coord.coord.t[2] = 0;
    }
    if (MapSettings[map].flags & MAP_SKY) {
        strrchr(MapResourcePath, '\\')[1] = 0;
        strcat(MapResourcePath, MapBackgroundFile);
        MapBackground = CreateModelInstance(LoadFile(MapResourcePath));
        MapBackground->root.coord.coord.t[1] = 300;
        MapBackground->root.coord.coord.t[0] = 0;
        MapBackground->root.coord.coord.t[2] = 0;
        if (map == GAME_MAP_NINJA_VILLAGE_RAID)
            MapBackground->parts[0].rotation.vy = 0x680;
        else if (map == GAME_MAP_CHERRY_TREE_HILL)
            MapBackground->parts[0].rotation.vy = -0x580;
        MapBackground->root.coord.flg = 0;
        UpdateModelPart(&MapBackground->parts[0]);
        strrchr(MapResourcePath, '.')[-1] = 0;
        strcat(MapResourcePath, MapSecondBackgroundSuffix);
        MapSecondBackground = CreateModelInstance(LoadFile(MapResourcePath));
        MapSecondBackground->root.coord.coord.t[0] = 0;
        MapSecondBackground->root.coord.coord.t[1] = 0;
        MapSecondBackground->root.coord.coord.t[2] = 0;
        if (map == GAME_MAP_SEA_BATTLE || map == GAME_MAP_FINAL_DAWN)
            MapSecondBackground->parts[0].rotation.vy = 0x680;
        else if (map == GAME_MAP_CHERRY_TREE_HILL)
            MapSecondBackground->parts[0].rotation.vy = -0x580;
        MapSecondBackground->root.coord.flg = 0;
        UpdateModelPart(&MapSecondBackground->parts[0]);
    }
    if (ResidentMap != map) {
        memset(MapModelSlots, 0, MAP_MODEL_SLOT_BYTES);
        memset(MapModelData, 0, MAP_MODEL_DATA_BYTES);
        memset(MapCellSlots, 0, MAP_CELL_SLOT_BYTES);
        memset(MapModelScratch, 0, MAP_MODEL_SCRATCH_BYTES);
        memset(MapModelPageOwners, 0xffff, sizeof(MapModelPageOwners));
        for (i = 0; i < MAP_MODEL_SLOTS; i++)
            MapModelSlots[i].first_page = MAP_MODEL_NO_PAGE;
        strrchr(MapResourcePath, '\\')[1] = 0;
        strcat(MapResourcePath, MapLayoutFile);
        layout = LoadFile(MapResourcePath);
        MapCellCount = (unsigned int)vsize(layout) / sizeof(*layout) - MAP_LAYOUT_HEADER_RECORDS;
        header = (MapLayoutHeader *)layout;
        MapOriginX = header->origin_x;
        MapOriginY = header->origin_y;
        MapOriginZ = header->origin_z;
        MapCellsX = header->cells_x;
        MapCellsY = header->cells_y;
        MapCellsZ = header->cells_z;
        MapPlaneSize = MapCellsZ * MapCellsY;
        for (i = 0, entry = MAP_LAYOUT_HEADER_RECORDS; i < MapCellCount; i++, entry++) {
            MapCellSlots[i] = MAP_CELL_ABSENT;
            if (layout[entry].present) {
                MapCellSlots[i] = MAP_CELL_NOT_RESIDENT;
                MapPresentCells++;
            }
        }
        vfree(layout);
    }
    end_x = (unsigned int)((short)(PlayerActor->position->vx / MAP_COORDINATE_SCALE) - MapOriginX) >> MAP_CELL_SHIFT;
    end_z = (unsigned int)((short)(PlayerActor->position->vz / MAP_COORDINATE_SCALE) - MapOriginZ) >> MAP_CELL_SHIFT;
    if (map == GAME_MAP_GOHDA_CASTLE)
        end_y = (MapOriginY - (short)(PlayerActor->position->vy / MAP_COORDINATE_SCALE)) / MAP_CASTLE_CELL_HEIGHT_UNITS;
    else
        end_y = (unsigned int)(MapOriginY - (short)(PlayerActor->position->vy / MAP_COORDINATE_SCALE)) >> MAP_CELL_SHIFT;
    start_x = end_x >= 2 ? end_x - 2 : 0;
    start_y = end_y >= 2 ? end_y - 2 : 0;
    start_z = end_z >= 2 ? end_z - 2 : 0;
    if (start_x == 0)
        end_x = 2;
    if (start_z == 0)
        end_z = 2;
    MapCacheCenterX = end_x;
    MapCacheCenterZ = end_z;
    end_x = end_x + 3 < MapCellsX ? end_x + 3 : MapCellsX;
    end_y = end_y + 3 < MapCellsY ? end_y + 3 : MapCellsY;
    end_z = end_z + 3 < MapCellsZ ? end_z + 3 : MapCellsZ;
    if (end_x == MapCellsX && end_x - 3 >= 0)
        MapCacheCenterX = MapCellsX - 3;
    if (end_z == MapCellsZ && end_z - 3 >= 0)
        MapCacheCenterZ = MapCellsZ - 3;

    if (((SequenceRecords[CurrentSequence].kind & SEQUENCE_OBJECTIVE_MASK) == MISSION_OBJECTIVE_WEAKEN ||
         (SequenceRecords[CurrentSequence].kind & SEQUENCE_OBJECTIVE_MASK) == MISSION_OBJECTIVE_DEFEAT) &&
        CurrentSequence != SEQUENCE_AYAME_QUARANTINE_VILLAGE_FIGHT &&
        CurrentSequence != SEQUENCE_AYAME_FINAL_DAWN_FIGHT) {
        ResidentMap = map;
        InitMapObjects(map);
        ModelDepthLimit = MapSettings[map].draw_distance >> 4;
    } else {
        if (ResidentMap == map &&
            CurrentSequence != SEQUENCE_RIKIMARU_TRAINING_VILLAGE &&
            CurrentSequence != SEQUENCE_AYAME_TRAINING_VILLAGE) {
            for (x = 0; x < MapCellsX; x++) {
                for (z = 0; z < MapCellsZ; z++) {
                    if (z < MapCacheCenterZ - 2 || z >= MapCacheCenterZ + 3 ||
                        x < MapCacheCenterX - 2 || x >= MapCacheCenterX + 3) {
                        for (y = 0; y < MapCellsY; y++) {
                            cell = y + (x * MapPlaneSize + z * MapCellsY);
                            if (!(MapCellSlots[cell] & MAP_CELL_STATUS_MASK))
                                MapCellSlots[cell] = ReleaseMapModel(MapCellSlots[cell] & MAP_CELL_SLOT_MASK);
                        }
                    }
                }
            }
        }
        sprintf(MapResourcePath, MapPackFormat, MapPackDirectory, CurrentSequence);
        LoadFilePack(MapResourcePath);
        sprintf(MapResourcePath, MapDirectoryFormat, MapStageDirectory, map);
        ResidentMap = map;
        if (CurrentSequence == SEQUENCE_RIKIMARU_TRAINING_VILLAGE ||
            CurrentSequence == SEQUENCE_AYAME_TRAINING_VILLAGE) {
            start_x = start_y = start_z = 0;
            end_x = MapCellsX;
            end_z = MapCellsZ;
            end_y = MapCellsY;
        }
        for (x = start_x; x < end_x; x++) {
            for (z = start_z; z < end_z; z++) {
                for (y = start_y; y < end_y; y++) {
                    cell = y + (x * MapPlaneSize + z * MapCellsY);
                    if (!(MapCellSlots[cell] & MAP_CELL_ABSENT_BIT) && (MapCellSlots[cell] & MAP_CELL_STATUS_MASK)) {
                        strrchr(MapResourcePath, '\\')[1] = 0;
                        sprintf(MapResourcePath, MapCellFileFormat, MapResourcePath, cell);
                        FixedFileReadBuffer = 1;
                        FileReadBuffer = MapModelScratch;
                        data = LoadFile(MapResourcePath);
                        if (data) {
                            if (data != MapModelScratch)
                                memcpy(MapModelScratch, data, DiscFile.size);
                            MapCellSlots[cell] = CacheMapModel(DiscFile.size, x, y, z);
                        }
                    }
                }
            }
        }
        LoadFilePack(0);
        InitMapObjects(map);
        ModelDepthLimit = MapSettings[map].draw_distance >> 4;
    }
}
