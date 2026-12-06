#include "memory.h"
#include "trial_map.h"

void *memset(void *target, int value, unsigned int bytes);

#define SetObjectPart(object) \
    ((VECTOR *)(object)->part.coord.coord.t)->vx = (object)->position.vx; \
    ((VECTOR *)(object)->part.coord.coord.t)->vz = (object)->position.vz; \
    ((VECTOR *)(object)->part.coord.coord.t)->vy = (object)->position.vy; \
    (object)->part.rotation.pad = -1; \
    (object)->part.rotation.vy = (object)->yaw

static inline void StoreTrialTrapTarget(TrialTrapTarget *entry, int flags,
                                        int row, int column)
{
    entry->flags = flags;
    entry->cell = (row << 8) | (column & 255);
}

static inline int PlaceTrialTrapCoordinate(int coordinate, int offset, int center)
{
    return coordinate + (offset + center);
}

void InitTrialMapObjects(TerrainNode *nodes, int count)
{
    int row, column, model, group;
    TrialTrapTarget *targets;
    int targets_count, target_index, switches;
    int dynamic_index, static_index, action_index;
    int model_count, height, rotation;
    short (*offsets)[2];

    MapFlameContact.rotation.pad = -1;
    PreviousMapFlameCollision = -1;
    model_count = MapObjectModelCount;
    for (row = 0; row < (short)model_count; row++)
        TrialMapObjectModels[row]->header->signature =
            (TrialObjectDefinitions[row].heights.bytes.height >> 1) * 100;

    targets_count = 0;
    switches = 0;
    MapDynamicObjectCount = 0;
    MapStaticObjectCount = 0;
    MapObjectActionCount = 1;
    for (row = 0; row < TRIAL_MAP_ROWS; row++) {
        for (column = 0; column < TRIAL_MAP_COLUMNS; column++) {
            model = TrialMapLayout[row][column].object;
            if (model != TRIAL_MAP_NO_OBJECT) {
                group = TrialObjectDefinitions[model].flags & TRIAL_OBJECT_ACTION_MASK;
                if (group == TRIAL_OBJECT_SINKING_FLOOR && MapObjectActionCount < TRIAL_MAP_ACTION_LIMIT) {
                    MapObjectActionCount++;
                    MapDynamicObjectCount++;
                } else if (group == TRIAL_OBJECT_BREAKING_FLOOR &&
                           MapObjectActionCount < TRIAL_MAP_ACTION_LIMIT) {
                    MapObjectActionCount++;
                    MapDynamicObjectCount++;
                } else if (group == TRIAL_OBJECT_ALARM && MapObjectActionCount < TRIAL_MAP_ACTION_LIMIT) {
                    MapObjectActionCount++;
                    MapDynamicObjectCount++;
                } else {
                    if (group == TRIAL_OBJECT_EXPLOSIVE)
                        MapDynamicObjectCount++;
                    else {
                        group = TrialObjectDefinitions[model].flags & TRIAL_OBJECT_VARIANT_MASK;
                        if (group == TRIAL_OBJECT_HIGH_FLAME || group == TRIAL_OBJECT_LARGE_FLAME ||
                            group == TRIAL_OBJECT_DIRECTIONAL_FLAME || group == TRIAL_OBJECT_FLAME ||
                            group == TRIAL_OBJECT_CUTTABLE || group == TRIAL_OBJECT_CONTAINER)
                            MapDynamicObjectCount++;
                        else
                            MapStaticObjectCount++;
                    }
                }
            }
            group = TrialMapLayout[row][column].action & TRIAL_TERRAIN_TRAP_MASK;
            if (group == TRIAL_TERRAIN_ARROW_TRAP || group == TRIAL_TERRAIN_SPEAR_TRAP ||
                group == TRIAL_TERRAIN_SMOKE_TRAP) {
                if (!IsTrialTrapCovered(nodes, count, row, column))
                    targets_count++;
            } else if (group == TRIAL_TERRAIN_TRAP_SWITCH && MapObjectActionCount < TRIAL_MAP_ACTION_LIMIT) {
                MapObjectActionCount++;
                switches++;
            }
        }
    }

    dynamic_index = 0;
    static_index = 0;
    action_index = 1;
    target_index = 0;
    MapStaticObjects = valloc(MapStaticObjectCount * sizeof(*MapStaticObjects));
    memset(MapStaticObjects, 0, MapStaticObjectCount * sizeof(*MapStaticObjects));
    MapDynamicObjects = valloc(MapDynamicObjectCount * sizeof(*MapDynamicObjects));
    memset(MapDynamicObjects, 0, MapDynamicObjectCount * sizeof(*MapDynamicObjects));
    MapObjectActions = valloc(MapObjectActionCount * sizeof(*MapObjectActions));
    memset(MapObjectActions, 0, MapObjectActionCount * sizeof(*MapObjectActions));
    targets = valloc(targets_count * sizeof(*targets));
    memset(targets, 0, targets_count * sizeof(*targets));
    MapObjectActions[0].kind = MAP_ACTION_FATAL_FALL;

    /* Counting includes switches in grid order; filling gives object actions
     * priority. Keep both passes, including their different cap behavior. */
    for (row = 0; row < TRIAL_MAP_ROWS; row++) {
        for (column = 0; column < TRIAL_MAP_COLUMNS; column++) {
            model = TrialMapLayout[row][column].object;
            if (model != TRIAL_MAP_NO_OBJECT) {
                group = TrialObjectDefinitions[model].flags & TRIAL_OBJECT_ACTION_MASK;
                if (group == TRIAL_OBJECT_SINKING_FLOOR && action_index < MapObjectActionCount) {
                    group = MAP_ACTION_SINKING_FLOOR;

                    MapObjectActions[action_index].kind = group;
                    MapObjectActions[action_index].target = dynamic_index;
                    MapObjectActions[action_index].part.rotation.pad = -1;
                    TagTrialActionSurface(nodes, count, row, column, 0, action_index);
                    MapDynamicObjects[dynamic_index].position.vx = -((16 - column) * 2000) + 1000;
                    MapDynamicObjects[dynamic_index].kind = group;
                    MapDynamicObjects[dynamic_index].model = model;
                    MapDynamicObjects[dynamic_index].position.vy = 0;
                    MapDynamicObjects[dynamic_index].position.vz = (16 - row) * 2000 - 1000;
                    MapDynamicObjects[dynamic_index].yaw =
                        (TrialMapLayout[row][column].object_rotation << 10) & 0xff0;
                    SetObjectPart(&MapDynamicObjects[dynamic_index]);
                    dynamic_index++;
                    action_index++;
                } else if (group == TRIAL_OBJECT_BREAKING_FLOOR && action_index < MapObjectActionCount) {
                    group = MAP_ACTION_BREAKING_FLOOR;

                    MapObjectActions[action_index].kind = group;
                    MapObjectActions[action_index].target = dynamic_index;
                    MapObjectActions[action_index].part.rotation.pad = -1;
                    TagTrialActionSurface(nodes, count, row, column, 0, action_index);
                    MapDynamicObjects[dynamic_index].position.vx = -((16 - column) * 2000) + 1000;
                    MapDynamicObjects[dynamic_index].kind = group;
                    MapDynamicObjects[dynamic_index].model = model;
                    MapDynamicObjects[dynamic_index].position.vy = 0;
                    MapDynamicObjects[dynamic_index].position.vz = (16 - row) * 2000 - 1000;
                    MapDynamicObjects[dynamic_index].yaw =
                        (TrialMapLayout[row][column].object_rotation << 10) & 0xff0;
                    SetObjectPart(&MapDynamicObjects[dynamic_index]);
                    dynamic_index++;
                    action_index++;
                } else if (group == TRIAL_OBJECT_ALARM && action_index < MapObjectActionCount) {
                    MapObjectActions[action_index].kind = MAP_ACTION_ALARM;
                    MapDynamicObjects[dynamic_index].kind = MAP_OBJECT_ALARM;
                    MapDynamicObjects[dynamic_index].model = model;
                    MapDynamicObjects[dynamic_index].action = action_index;
                    MapDynamicObjects[dynamic_index].position.vy =
                        -((TrialMapLayout[row][column].heights >> 8) * 1000);
                    MapDynamicObjects[dynamic_index].position.vx = -((16 - column) * 2000) + 1000;
                    MapDynamicObjects[dynamic_index].position.vz = (16 - row) * 2000 - 1000;
                    MapDynamicObjects[dynamic_index].yaw =
                        (TrialMapLayout[row][column].object_rotation << 10) & 0x7f0;
                    SetObjectPart(&MapDynamicObjects[dynamic_index]);
                    dynamic_index++;
                    action_index++;
                } else if (group == TRIAL_OBJECT_EXPLOSIVE) {
                    MapDynamicObjects[dynamic_index].kind = MAP_OBJECT_EXPLOSIVE;
                    MapDynamicObjects[dynamic_index].model = model;
                    MapDynamicObjects[dynamic_index].position.vy =
                        -((TrialMapLayout[row][column].heights >> 8) * 1000);
                    MapDynamicObjects[dynamic_index].position.vx = -((16 - column) * 2000) + 1000;
                    MapDynamicObjects[dynamic_index].position.vz = (16 - row) * 2000 - 1000;
                    MapDynamicObjects[dynamic_index].yaw =
                        (TrialMapLayout[row][column].object_rotation << 10) & 0xff0;
                    SetObjectPart(&MapDynamicObjects[dynamic_index]);
                    dynamic_index++;
                } else {
                    group = TrialObjectDefinitions[model].flags & TRIAL_OBJECT_VARIANT_MASK;
                    if (group == TRIAL_OBJECT_HIGH_FLAME || group == TRIAL_OBJECT_LARGE_FLAME ||
                        group == TRIAL_OBJECT_DIRECTIONAL_FLAME || group == TRIAL_OBJECT_FLAME) {
                        MapDynamicObjects[dynamic_index].kind = MAP_OBJECT_FLAME;
                        MapDynamicObjects[dynamic_index].cell = group;
                        MapDynamicObjects[dynamic_index].model = model;
                        MapDynamicObjects[dynamic_index].position.vy =
                            -((TrialMapLayout[row][column].heights >> 8) * 1000);
                        MapDynamicObjects[dynamic_index].position.vx =
                            -((16 - column) * 2000) + 1000;
                        MapDynamicObjects[dynamic_index].position.vz = (16 - row) * 2000 - 1000;
                        MapDynamicObjects[dynamic_index].yaw =
                            (TrialMapLayout[row][column].object_rotation << 10) & 0xff0;
                        SetObjectPart(&MapDynamicObjects[dynamic_index]);
                        ApplyTrialObjectFootprint(nodes, count, row, column, model);
                        group = MapDynamicObjects[dynamic_index].position.vy -
                                 TrialObjectDefinitions[model].heights.bytes.height * 100;
                        if (MapDynamicObjects[dynamic_index].cell == TRIAL_OBJECT_DIRECTIONAL_FLAME)
                            ShadeTrialObjectTerrain(row, column, group,
                                MapDynamicObjects[dynamic_index].yaw | TRIAL_OBJECT_LIGHT_DIRECTIONAL);
                        else
                            ShadeTrialObjectTerrain(row, column, group, 0);
                        dynamic_index++;
                    } else if (group == TRIAL_OBJECT_CUTTABLE) {
                        MapDynamicObjects[dynamic_index].kind = MAP_OBJECT_CUTTABLE;
                        MapDynamicObjects[dynamic_index].model = model;
                        MapDynamicObjects[dynamic_index].position.vy =
                            -((TrialMapLayout[row][column].heights >> 8) * 1000);
                        MapDynamicObjects[dynamic_index].position.vx =
                            -((16 - column) * 2000) + 1000;
                        MapDynamicObjects[dynamic_index].position.vz = (16 - row) * 2000 - 1000;
                        MapDynamicObjects[dynamic_index].yaw =
                            (TrialMapLayout[row][column].object_rotation << 10) & 0xff0;
                        SetObjectPart(&MapDynamicObjects[dynamic_index]);
                        dynamic_index++;
                    } else if (group == TRIAL_OBJECT_CONTAINER) {
                        group = TrialObjectDefinitions[model].flags & TRIAL_OBJECT_DETAIL_MASK;
                        if (group == TRIAL_CONTAINER_RANDOM_ITEM)
                            MapDynamicObjects[dynamic_index].kind = MAP_OBJECT_RANDOM_ITEM_CONTAINER;
                        else if (group == TRIAL_CONTAINER_ITEM)
                            MapDynamicObjects[dynamic_index].kind = MAP_OBJECT_ITEM_CONTAINER;
                        else
                            MapDynamicObjects[dynamic_index].kind = MAP_OBJECT_BREAKABLE_CONTAINER;
                        MapDynamicObjects[dynamic_index].cell =
                            TrialObjectDefinitions[model].heights.bytes.height * 100;
                        MapDynamicObjects[dynamic_index].model = model;
                        MapDynamicObjects[dynamic_index].position.vy =
                            -((TrialMapLayout[row][column].heights >> 8) * 1000);
                        MapDynamicObjects[dynamic_index].position.vx =
                            -((16 - column) * 2000) + 1000;
                        MapDynamicObjects[dynamic_index].position.vz = (16 - row) * 2000 - 1000;
                        MapDynamicObjects[dynamic_index].yaw =
                            (TrialMapLayout[row][column].object_rotation << 10) & 0xff0;
                        SetObjectPart(&MapDynamicObjects[dynamic_index]);
                        dynamic_index++;
                    } else {
                        MapStaticObjects[static_index].kind = model;
                        MapStaticObjects[static_index].position.vy =
                            -((TrialMapLayout[row][column].heights >> 8) * 1000);
                        MapStaticObjects[static_index].position.vx = -((16 - column) * 2000) + 1000;
                        MapStaticObjects[static_index].position.vz = (16 - row) * 2000 - 1000;
                        MapStaticObjects[static_index].yaw =
                            (TrialMapLayout[row][column].object_rotation << 10) & 0xff0;
                        ApplyTrialObjectFootprint(nodes, count, row, column, model);
                        if (group == TRIAL_OBJECT_LIGHT)
                            ShadeTrialObjectTerrain(row, column,
                                MapStaticObjects[static_index].position.vy -
                                TrialObjectDefinitions[model].heights.bytes.height * 100, 0);
                        static_index++;
                    }
                }
            }
            group = TrialMapLayout[row][column].action & TRIAL_TERRAIN_TRAP_MASK;
            if ((group == TRIAL_TERRAIN_ARROW_TRAP || group == TRIAL_TERRAIN_SPEAR_TRAP ||
                 group == TRIAL_TERRAIN_SMOKE_TRAP) &&
                !IsTrialTrapCovered(nodes, count, row, column)) {
                StoreTrialTrapTarget(&targets[target_index], group, row, column);
                target_index++;
            }
        }
    }

    offsets = TrialTrapActionOffsets;
    for (row = 0; row < TRIAL_MAP_ROWS; row++) {
        for (column = 0; column < TRIAL_MAP_COLUMNS; column++) {
            group = TrialMapLayout[row][column].action & TRIAL_TERRAIN_TRAP_MASK;
            if (group == TRIAL_TERRAIN_TRAP_SWITCH &&
                targets_count > 0 && action_index < MapObjectActionCount) {
                height = -((TrialMapLayout[row][column].heights >> 8) * 100);
                model = FindTrialTrapTarget(row, column, targets, targets_count, switches);
                group = (short)(targets[model].flags & TRIAL_TERRAIN_TRAP_MASK);

                if (group == TRIAL_TERRAIN_ARROW_TRAP)
                    MapObjectActions[action_index].kind = MAP_ACTION_ARROW_TRAP;
                else if (group == TRIAL_TERRAIN_SPEAR_TRAP)
                    MapObjectActions[action_index].kind = MAP_ACTION_SPEAR_TRAP;
                else if (group == (short)TRIAL_TERRAIN_SMOKE_TRAP)
                    MapObjectActions[action_index].kind = MAP_ACTION_SMOKE_TRAP;
                group = targets[model].cell >> 8;
                model = targets[model].cell & 255;
                rotation = TrialMapLayout[group][model].terrain_rotation;
                MapObjectActions[action_index].position.vy =
                    (short)(-((TrialMapLayout[group][model].heights >> 8) * 1000) + 500);
                MapObjectActions[action_index].position.vx =
                    PlaceTrialTrapCoordinate(-((16 - model) * 2000), offsets[rotation][0], 1000);
                MapObjectActions[action_index].position.vz =
                    PlaceTrialTrapCoordinate((16 - group) * 2000, offsets[rotation][1], -1000);
                if (MapObjectActions[action_index].kind == MAP_ACTION_SPEAR_TRAP)
                    MapObjectActions[action_index].position.pad = ((rotation + 2) & 3) << 6;
                else
                    MapObjectActions[action_index].position.pad = (rotation << 6) & 0xc0;
                TagTrialActionSurface(nodes, count, row, column, height, action_index);
                action_index++;
            }
        }
    }
    FinalizeTrialObjectSurfaces(nodes, count);
    vfree(targets);
}

#undef SetObjectPart
