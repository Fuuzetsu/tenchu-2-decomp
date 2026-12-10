#include "actor.h"
#include "file.h"
#include "map_model.h"
#include "memory.h"
#include "model_draw.h"
#include "story.h"

void *memset(void *target, int value, unsigned int size);
void *memcpy(void *destination, const void *source, unsigned int size);
int sprintf(char *destination, const char *format, ...);
char *strcat(char *destination, const char *source);
char *strrchr(const char *string, int character);

void LoadStoryMap(short map)
{
    MapBounds *region;
    short i, entry, count, x, y, z, cell;
    short start_x, end_x, start_y, end_y, start_z, end_z;
    MapLayoutHeader *header;
    MapLayoutCell *layout;
    unsigned char *data;

    InitMapTextureAnimations(map);
    MapAlternateLayout = 1;
    MapAllCellsLoaded = 0;
    MapPresentCells = 0;
    sprintf(MapResourcePath, MapDirectoryFormat, MapStageDirectory, map);
    strrchr(MapResourcePath, '\\')[1] = 0;
    if (CurrentSequence == 16 || CurrentSequence == 17 ||
        CurrentSequence == 186 || CurrentSequence == 117)
        strcat(MapResourcePath, MapAlternateFogFile);
    else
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
        if (CurrentSequence == 16 || CurrentSequence == 17 ||
            CurrentSequence == 186 || CurrentSequence == 117 || CurrentSequence == 26) {
            strrchr(MapResourcePath, '\\')[1] = 0;
            strcat(MapResourcePath, MapAlternateBackgroundFile);
            MapBackground = CreateModelInstance(LoadFile(MapResourcePath));
            MapBackground->root.coord.coord.t[0] = 0;
            MapBackground->root.coord.coord.t[1] = 300;
            MapBackground->root.coord.coord.t[2] = 0;
            strrchr(MapResourcePath, '.')[-2] = 0;
            strcat(MapResourcePath, MapAlternateBackgroundSuffix);
            MapSecondBackground = CreateModelInstance(LoadFile(MapResourcePath));
            MapSecondBackground->root.coord.coord.t[0] = 0;
            MapSecondBackground->root.coord.coord.t[1] = 0;
            MapSecondBackground->root.coord.coord.t[2] = 0;
            if (CurrentSequence == 26) {
                MapSecondBackground->parts[0].rotation.vy = 1800;
                MapSecondBackground->root.coord.flg = 0;
                UpdateModelPart(&MapSecondBackground->parts[0]);
            }
        } else {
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
    }
    region = StoryMapRegions;
    count = 0;
    while (1) {
        if (!region->min_x && !region->max_x)
            break;
        count++;
        region++;
    }
    if (ResidentMap != map || count >= 2) {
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
    for (i = 0; i < 9; i++) {
        if (StoryMapOverrides[i].resource == CurrentResource) {
            if (StoryMapOverrides[i].target == MAP_OVERRIDE_SCRIPT_BOUNDS) {
                StoryScript->bounds.min_x = StoryMapOverrides[i].min_x;
                StoryScript->bounds.min_z = StoryMapOverrides[i].min_z;
                StoryScript->bounds.max_x = StoryMapOverrides[i].max_x;
                StoryScript->bounds.max_z = StoryMapOverrides[i].max_z;
            } else if (StoryMapOverrides[i].target == MAP_OVERRIDE_SECOND_REGION) {
                StoryMapRegions[1].min_x = StoryMapOverrides[i].min_x;
                StoryMapRegions[1].min_z = StoryMapOverrides[i].min_z;
                StoryMapRegions[1].max_x = StoryMapOverrides[i].max_x;
                StoryMapRegions[1].max_z = StoryMapOverrides[i].max_z;
            }
            break;
        }
    }
    start_x = (unsigned int)((short)(StoryScript->bounds.min_x / MAP_COORDINATE_SCALE) - MapOriginX) >> MAP_CELL_SHIFT;
    start_z = (unsigned int)((short)(StoryScript->bounds.min_z / MAP_COORDINATE_SCALE) - MapOriginZ) >> MAP_CELL_SHIFT;
    end_x = (((short)(StoryScript->bounds.max_x / MAP_COORDINATE_SCALE) - MapOriginX) >> MAP_CELL_SHIFT) + 1;
    end_z = (((short)(StoryScript->bounds.max_z / MAP_COORDINATE_SCALE) - MapOriginZ) >> MAP_CELL_SHIFT) + 1;
    if (map == GAME_MAP_GOHDA_CASTLE) {
        start_y = (MapOriginY - (short)(StoryScript->bounds.max_y / MAP_COORDINATE_SCALE)) / MAP_CASTLE_CELL_HEIGHT_UNITS - 1;
        end_y = (MapOriginY - (short)(StoryScript->bounds.min_y / MAP_COORDINATE_SCALE)) / MAP_CASTLE_CELL_HEIGHT_UNITS + 2;
    } else {
        start_y = ((MapOriginY - (short)(StoryScript->bounds.max_y / MAP_COORDINATE_SCALE)) >> MAP_CELL_SHIFT) - 1;
        end_y = ((MapOriginY - (short)(StoryScript->bounds.min_y / MAP_COORDINATE_SCALE)) >> MAP_CELL_SHIFT) + 2;
    }
    if (CurrentSequence == 38)
        end_z++;
    if (start_x < 0)
        start_x = 0;
    if (start_y < 0)
        start_y = 0;
    if (start_z < 0)
        start_z = 0;
    if (end_x > MapCellsX)
        end_x = MapCellsX;
    if (end_y > MapCellsY)
        end_y = MapCellsY;
    if (end_z > MapCellsZ)
        end_z = MapCellsZ;
    if (ResidentMap == map && count < 2) {
        for (x = 0; x < MapCellsX; x++) {
            for (z = 0; z < MapCellsZ; z++) {
                if (z < start_z || z >= end_z || x < start_x || x >= end_x) {
                    for (y = 0; y < MapCellsY; y++) {
                        cell = y + (x * MapPlaneSize + z * MapCellsY);
                        if (!(MapCellSlots[cell] & MAP_CELL_STATUS_MASK))
                            MapCellSlots[cell] = ReleaseMapModel(MapCellSlots[cell] & MAP_CELL_SLOT_MASK);
                    }
                }
            }
        }
    }
    sprintf(MapResourcePath, MapStoryPackFormat, MapPackDirectory, CurrentResource);
    LoadFilePack(MapResourcePath);
    sprintf(MapResourcePath, MapDirectoryFormat, MapStageDirectory, map);
    ResidentMap = map;
    if (count < 2) {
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
    } else {
        region = StoryMapRegions;
        while (1) {
            if (!region->min_x && !region->max_x)
                goto map_cells_loaded;
            start_x = (unsigned int)((short)(region->min_x / MAP_COORDINATE_SCALE) - MapOriginX) >> MAP_CELL_SHIFT;
            start_z = (unsigned int)((short)(region->min_z / MAP_COORDINATE_SCALE) - MapOriginZ) >> MAP_CELL_SHIFT;
            end_x = (unsigned int)((short)(region->max_x / MAP_COORDINATE_SCALE) - MapOriginX) >> MAP_CELL_SHIFT;
            end_z = (unsigned int)((short)(region->max_z / MAP_COORDINATE_SCALE) - MapOriginZ) >> MAP_CELL_SHIFT;
            if (map == GAME_MAP_GOHDA_CASTLE) {
                start_y = (MapOriginY - (short)(region->max_y / MAP_COORDINATE_SCALE)) / MAP_CASTLE_CELL_HEIGHT_UNITS - 1;
                end_y = (MapOriginY - (short)(region->min_y / MAP_COORDINATE_SCALE)) / MAP_CASTLE_CELL_HEIGHT_UNITS + 2;
            } else {
                start_y = ((MapOriginY - (short)(region->max_y / MAP_COORDINATE_SCALE)) >> MAP_CELL_SHIFT) - 1;
                end_y = ((MapOriginY - (short)(region->min_y / MAP_COORDINATE_SCALE)) >> MAP_CELL_SHIFT) + 2;
            }
            if (start_x < 0)
                start_x = 0;
            if (start_y < 0)
                start_y = 0;
            if (start_z < 0)
                start_z = 0;
            if (end_x > MapCellsX)
                end_x = MapCellsX;
            if (end_y > MapCellsY)
                end_y = MapCellsY;
            if (end_z > MapCellsZ)
                end_z = MapCellsZ;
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
            region++;
        }
    }
map_cells_loaded:
    LoadFilePack(0);
    InitMapObjects(map);
    ModelDepthLimit = MapSettings[map].draw_distance >> 4;
    if (CurrentResource == 77 || CurrentResource == 75 || CurrentResource == 104 || CurrentResource == 138)
        ModelDepthLimit += 625;
    else if (CurrentResource == 57 || CurrentResource == 87 || CurrentResource == 132)
        ModelDepthLimit += 312;
    else if (CurrentResource == 23)
        ModelDepthLimit += 500;
}
