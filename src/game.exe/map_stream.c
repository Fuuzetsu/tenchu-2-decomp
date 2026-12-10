#include "actor.h"
#include "audio.h"
#include "file.h"
#include "map_model.h"

int abs(int value);
char *strrchr(const char *string, int character);
int sprintf(char *destination, const char *format, ...);

/* Active XA requests a fade before any read or busy-state update. */
static inline void RequestMapCellRead(short cell)
{
    if (XaPlaybackState == XA_STOPPED) {
        strrchr(MapResourcePath, '\\')[1] = 0;
        sprintf(MapResourcePath, MapCellFileFormat, MapResourcePath, cell);
        FixedFileReadBuffer = 1;
        FileReadBuffer = MapModelScratch;
        if (BeginFileRead(MapResourcePath) > 0) {
            MapReadSize = DiscFile.size;
            MapPendingCell = cell;
        }
        if (MapPreviousPendingCell == MapPendingCell && MapPreviousPendingCell == MAP_STREAM_NO_CELL)
            MapStreamingBusy = 0;
        else
            MapStreamingBusy = 1;
        MapPreviousPendingCell = MapPendingCell;
    } else {
        MapStreamAudioState = MAP_STREAM_AUDIO_FADE;
    }
}

void UpdateMapStreaming(short reset)
{
    short x, z, y, cell;
    short end_x, end_z;
    int center_x, center_z;

    if (MissionStats->objective == MISSION_OBJECTIVE_WEAKEN ||
        MissionStats->objective == MISSION_OBJECTIVE_DEFEAT)
        return;
    if (reset) {
        MapPendingCell = MAP_STREAM_NO_CELL;
        MapPreviousPendingCell = MAP_STREAM_NO_CELL;
        return;
    }
    if (MapAllCellsLoaded == 1) {
        MapStreamingBusy = 0;
        return;
    }
    x = ((short)(PlayerActor->position->vx / MAP_COORDINATE_SCALE) - MapOriginX) >> MAP_CELL_SHIFT;
    z = ((short)(PlayerActor->position->vz / MAP_COORDINATE_SCALE) - MapOriginZ) >> MAP_CELL_SHIFT;
    if (x == 0)
        x = 2;
    if (z == 0)
        z = 2;
    if (x >= MapCellsX - 3 && MapCellsX - 3 >= 0)
        x = MapCellsX - 3;
    if (z >= MapCellsZ - 3 && MapCellsZ - 3 >= 0)
        z = MapCellsZ - 3;
    center_x = (MapOriginX + (MapCacheCenterX << MAP_CELL_SHIFT) + MAP_CELL_HALF_UNITS) * MAP_COORDINATE_SCALE;
    center_z = (MapOriginZ + (MapCacheCenterZ << MAP_CELL_SHIFT) + MAP_CELL_HALF_UNITS) * MAP_COORDINATE_SCALE;
    if (!(MapSettings[ResidentMap].flags & MAP_KEEP_CELLS) &&
        (abs(PlayerActor->position->vx - center_x) >= MAP_CELL_WORLD_SIZE ||
         abs(PlayerActor->position->vz - center_z) >= MAP_CELL_WORLD_SIZE ||
         (ResidentMap == GAME_MAP_GOHDA_CASTLE && MapCachedViewMinY != MapViewMinY))) {
        MapCacheCenterX = x;
        MapCacheCenterZ = z;
        for (x = 0; x < MapCellsX; x++) {
            for (z = 0; z < MapCellsZ; z++) {
                if (ResidentMap != GAME_MAP_GOHDA_CASTLE) {
                    if (z < MapCacheCenterZ - 2 || z >= MapCacheCenterZ + 3 ||
                        x < MapCacheCenterX - 2 || x >= MapCacheCenterX + 3) {
                        for (y = 0; y < MapCellsY; y++) {
                            cell = y + (x * MapPlaneSize + z * MapCellsY);
                            if (!(MapCellSlots[cell] & MAP_CELL_STATUS_MASK))
                                MapCellSlots[cell] = ReleaseMapModel(MapCellSlots[cell] & MAP_CELL_SLOT_MASK);
                        }
                    }
                } else {
                    for (y = 0; y < MapCellsY; y++) {
                        if (z < MapCacheCenterZ - 2 || z >= MapCacheCenterZ + 3 ||
                            y < MapViewMinY - 1 || y > MapViewMaxY ||
                            x < MapCacheCenterX - 2 || x >= MapCacheCenterX + 3) {
                            cell = y + (x * MapPlaneSize + z * MapCellsY);
                            if (!(MapCellSlots[cell] & MAP_CELL_STATUS_MASK))
                                MapCellSlots[cell] = ReleaseMapModel(MapCellSlots[cell] & MAP_CELL_SLOT_MASK);
                        }
                    }
                }
            }
        }
    }
    MapCachedViewMinY = MapViewMinY;
    if (MapPendingCell != MAP_STREAM_NO_CELL) {
        if (PollFileRead()) {
            MapCellSlots[MapPendingCell] = CacheMapModel(DiscFile.size, MapStreamX, MapStreamY, MapStreamZ);
            MapPendingCell = MAP_STREAM_NO_CELL;
        }
    } else if (!MissionStats->outcome) {
        for (MapStreamX = MapViewMinX; MapStreamX <= MapViewMaxX; MapStreamX++) {
            for (MapStreamZ = MapViewMinZ; MapStreamZ <= MapViewMaxZ; MapStreamZ++) {
                /* The pinned compiler retains the retail Gohda Castle cursor underflow. */
                for (MapStreamY = ResidentMap == GAME_MAP_GOHDA_CASTLE && MapViewMinY > 0 ?
                                  MapViewMinY - 1 : MapViewMinY;
                     MapStreamY <= MapViewMaxY; MapStreamY++) {
                    cell = MapStreamY + (MapStreamX * MapPlaneSize + MapStreamZ * MapCellsY);
                    if (!(MapCellSlots[cell] & MAP_CELL_ABSENT_BIT) && (MapCellSlots[cell] & MAP_CELL_NOT_RESIDENT)) {
                        RequestMapCellRead(cell);
                        return;
                    }
                }
            }
        }
        x = MapCacheCenterX >= 2 ? MapCacheCenterX - 2 : 0;
        z = MapCacheCenterZ >= 2 ? MapCacheCenterZ - 2 : 0;
        end_x = MapCacheCenterX;
        end_z = MapCacheCenterZ;
        if (x == 0)
            end_x = 2;
        if (z == 0)
            end_z = 2;
        end_x = end_x + 3 < MapCellsX ? end_x + 3 : MapCellsX;
        end_z = end_z + 3 < MapCellsZ ? end_z + 3 : MapCellsZ;
        for (MapStreamX = x; MapStreamX < end_x; MapStreamX++) {
            for (MapStreamZ = z; MapStreamZ < end_z; MapStreamZ++) {
                for (MapStreamY = ResidentMap == GAME_MAP_GOHDA_CASTLE && MapViewMinY > 0 ?
                                  MapViewMinY - 1 : MapViewMinY;
                     MapStreamY <= MapViewMaxY; MapStreamY++) {
                    cell = MapStreamY + (MapStreamX * MapPlaneSize + MapStreamZ * MapCellsY);
                    if (!(MapCellSlots[cell] & MAP_CELL_ABSENT_BIT) && (MapCellSlots[cell] & MAP_CELL_NOT_RESIDENT)) {
                        RequestMapCellRead(cell);
                        return;
                    }
                }
            }
        }
    }
    if (MapPreviousPendingCell == MapPendingCell && MapPreviousPendingCell == MAP_STREAM_NO_CELL)
        MapStreamingBusy = 0;
    else
        MapStreamingBusy = 1;
    MapPreviousPendingCell = MapPendingCell;
}
