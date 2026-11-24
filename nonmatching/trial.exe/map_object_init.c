#include "memory.h"
#include "trial_map.h"

void *memset(void *target, int value, unsigned int bytes);

#define SetObjectPart(object) \
    ((VECTOR *)(object)->part.coord.coord.t)->vx = (object)->position.vx; \
    ((VECTOR *)(object)->part.coord.coord.t)->vz = (object)->position.vz; \
    ((VECTOR *)(object)->part.coord.coord.t)->vy = (object)->position.vy; \
    (object)->part.rotation.pad = -1; \
    (object)->part.rotation.vy = (object)->yaw

void InitTrialMapObjects(TerrainNode *nodes, int count)
{
    int row, column, model, group, variant;
    int targets_count = 0, switches = 0;
    int dynamic_index = 0, static_index = 0, action_index = 1, target_index = 0;
    int model_count, height, target_row, target_column;
    short target;
    TrialTrapTarget *targets;
    TrialMapCell *cell;
    MapDynamicObject *object;
    MapStaticObject *decoration;
    MapObjectAction *action;

    MapFlameContact.rotation.pad = -1;
    model_count = MapObjectModelCount;
    PreviousMapFlameCollision = -1;
    for (row = 0; row < model_count; row++)
        TrialMapObjectModels[row]->header->signature =
            (TrialObjectDefinitions[row].heights.bytes.height >> 1) * 100;

    MapDynamicObjectCount = 0;
    MapStaticObjectCount = 0;
    MapObjectActionCount = 1;
    for (row = 0; row < 32; row++) {
        for (column = 0; column < 32; column++) {
            cell = &TrialMapLayout[row][column];
            model = cell->object;
            if (model != 63) {
                group = TrialObjectDefinitions[model].flags & 0xf000;
                if ((group == 0x1000 && MapObjectActionCount < 125) ||
                    (group == 0x2000 && MapObjectActionCount < 125) ||
                    (group == 0x3000 && MapObjectActionCount < 125)) {
                    MapObjectActionCount++;
                    MapDynamicObjectCount++;
                } else {
                    variant = TrialObjectDefinitions[model].flags & 0xf0;
                    if (group == 0x9000 || variant == 0x10 || variant == 0x20 ||
                        variant == 0x30 || variant == 0x70 || variant == 0x60 ||
                        variant == 0x50)
                        MapDynamicObjectCount++;
                    else
                        MapStaticObjectCount++;
                }
            }
            group = cell->action & 0xf000;
            if (group == 0x4000 || group == 0x6000 || group == 0x8000) {
                if (!IsTrialTrapCovered(nodes, count, row, column))
                    targets_count++;
            } else if (group == 0x5000 && MapObjectActionCount < 125) {
                MapObjectActionCount++;
                switches++;
            }
        }
    }

    MapStaticObjects = valloc(MapStaticObjectCount * sizeof(*MapStaticObjects));
    memset(MapStaticObjects, 0, MapStaticObjectCount * sizeof(*MapStaticObjects));
    MapDynamicObjects = valloc(MapDynamicObjectCount * sizeof(*MapDynamicObjects));
    memset(MapDynamicObjects, 0, MapDynamicObjectCount * sizeof(*MapDynamicObjects));
    MapObjectActions = valloc(MapObjectActionCount * sizeof(*MapObjectActions));
    memset(MapObjectActions, 0, MapObjectActionCount * sizeof(*MapObjectActions));
    targets = valloc(targets_count * sizeof(*targets));
    memset(targets, 0, targets_count * sizeof(*targets));
    MapObjectActions[0].kind = 19;

    /* Counting includes switches in grid order; filling gives object actions
     * priority. Keep both passes, including their different cap behavior. */
    for (row = 0; row < 32; row++) {
        for (column = 0; column < 32; column++) {
            cell = &TrialMapLayout[row][column];
            model = cell->object;
            if (model != 63) {
                group = TrialObjectDefinitions[model].flags & 0xf000;
                if ((group == 0x1000 || group == 0x2000) &&
                    action_index < MapObjectActionCount) {
                    variant = group == 0x1000 ? 7 : 6;
                    action = &MapObjectActions[action_index];
                    action->kind = variant;
                    action->target = dynamic_index;
                    action->part.rotation.pad = -1;
                    TagTrialActionSurface(nodes, count, row, column, 0, action_index);
                    object = &MapDynamicObjects[dynamic_index++];
                    object->position.vx = -(16 - column) * 2000 + 1000;
                    object->kind = variant;
                    object->model = model;
                    object->position.vy = 0;
                    object->position.vz = (16 - row) * 2000 - 1000;
                    object->yaw = (cell->object_rotation << 10) & 0xff0;
                    SetObjectPart(object);
                    action_index++;
                } else if (group == 0x3000 && action_index < MapObjectActionCount) {
                    MapObjectActions[action_index].kind = 5;
                    object = &MapDynamicObjects[dynamic_index++];
                    object->kind = 5;
                    object->model = model;
                    object->action = action_index++;
                    object->position.vx = -(16 - column) * 2000 + 1000;
                    object->position.vz = (16 - row) * 2000 - 1000;
                    object->position.vy = -(cell->heights >> 8) * 1000;
                    object->yaw = (cell->object_rotation << 10) & 0x7f0;
                    SetObjectPart(object);
                } else if (group == 0x9000) {
                    object = &MapDynamicObjects[dynamic_index++];
                    object->kind = 4;
                    object->model = model;
                    object->position.vx = -(16 - column) * 2000 + 1000;
                    object->position.vz = (16 - row) * 2000 - 1000;
                    object->position.vy = -(cell->heights >> 8) * 1000;
                    object->yaw = (cell->object_rotation << 10) & 0xff0;
                    SetObjectPart(object);
                } else {
                    variant = TrialObjectDefinitions[model].flags & 0xf0;
                    if (variant == 0x10 || variant == 0x20 ||
                        variant == 0x30 || variant == 0x70) {
                        object = &MapDynamicObjects[dynamic_index];
                        object->kind = 18;
                        object->cell = variant;
                        object->model = model;
                        object->position.vx = -(16 - column) * 2000 + 1000;
                        object->position.vz = (16 - row) * 2000 - 1000;
                        object->position.vy = -(cell->heights >> 8) * 1000;
                        object->yaw = (cell->object_rotation << 10) & 0xff0;
                        SetObjectPart(object);
                        ApplyTrialObjectFootprint(nodes, count, row, column, model);
                        height = MapDynamicObjects[dynamic_index].position.vy -
                                 TrialObjectDefinitions[model].heights.bytes.height * 100;
                        if (MapDynamicObjects[dynamic_index].cell == 0x30)
                            ShadeTrialObjectTerrain(row, column, height,
                                MapDynamicObjects[dynamic_index].yaw | 0x8000);
                        else
                            ShadeTrialObjectTerrain(row, column, height, 0);
                        dynamic_index++;
                    } else if (variant == 0x60 || variant == 0x50) {
                        object = &MapDynamicObjects[dynamic_index++];
                        if (variant == 0x60)
                            object->kind = 14;
                        else {
                            group = TrialObjectDefinitions[model].flags & 15;
                            object->kind = group == 1 ? 15 : group == 2 ? 11 : 13;
                            object->cell = TrialObjectDefinitions[model].heights.bytes.height * 100;
                        }
                        object->model = model;
                        object->position.vx = -(16 - column) * 2000 + 1000;
                        object->position.vz = (16 - row) * 2000 - 1000;
                        object->position.vy = -(cell->heights >> 8) * 1000;
                        object->yaw = (cell->object_rotation << 10) & 0xff0;
                        SetObjectPart(object);
                    } else {
                        decoration = &MapStaticObjects[static_index];
                        decoration->kind = model;
                        decoration->position.vx = -(16 - column) * 2000 + 1000;
                        decoration->position.vz = (16 - row) * 2000 - 1000;
                        decoration->position.vy = -(cell->heights >> 8) * 1000;
                        decoration->yaw = (cell->object_rotation << 10) & 0xff0;
                        ApplyTrialObjectFootprint(nodes, count, row, column, model);
                        if (variant == 0x40)
                            ShadeTrialObjectTerrain(row, column,
                                MapStaticObjects[static_index].position.vy -
                                TrialObjectDefinitions[model].heights.bytes.height * 100, 0);
                        static_index++;
                    }
                }
            }
            group = cell->action & 0xf000;
            if ((group == 0x4000 || group == 0x6000 || group == 0x8000) &&
                !IsTrialTrapCovered(nodes, count, row, column)) {
                targets[target_index].flags = group;
                targets[target_index++].cell = (row << 8) | (column & 255);
            }
        }
    }

    for (row = 0; row < 32; row++) {
        for (column = 0; column < 32; column++) {
            cell = &TrialMapLayout[row][column];
            if ((cell->action & 0xf000) == 0x5000 && targets_count > 0 &&
                action_index < MapObjectActionCount) {
                height = -(cell->heights >> 8) * 100;
                target = FindTrialTrapTarget(row, column, targets, targets_count, switches);
                group = (short)(targets[target].flags & 0xf000);
                action = &MapObjectActions[action_index];
                if (group == 0x4000)
                    action->kind = 12;
                else if (group == 0x6000)
                    action->kind = 10;
                else if (group == (short)0x8000)
                    action->kind = 14;
                target_row = targets[target].cell >> 8;
                target_column = targets[target].cell & 255;
                cell = &TrialMapLayout[target_row][target_column];
                action->position.vy = (short)(-(cell->heights >> 8) * 1000 + 500);
                action->position.vx = TrialTrapActionOffsets[cell->terrain_rotation][0] +
                                      1000 - (16 - target_column) * 2000;
                action->position.vz = (16 - target_row) * 2000 +
                                      TrialTrapActionOffsets[cell->terrain_rotation][1] - 1000;
                if (action->kind == 10)
                    action->position.pad = ((cell->terrain_rotation + 2) & 3) << 6;
                else
                    action->position.pad = (cell->terrain_rotation << 6) & 0xc0;
                TagTrialActionSurface(nodes, count, row, column, height, action_index);
                action_index++;
            }
        }
    }
    FinalizeTrialObjectSurfaces(nodes, count);
    vfree(targets);
}

#undef SetObjectPart
