#include "effect.h"
#include "model_draw.h"
#include "terrain.h"
#include "actor_control.h"

void *memcpy(void *target, const void *source, unsigned int bytes);
void *memset(void *target, int value, unsigned int bytes);

void DrawAirborneBlood(SurfaceEffect *blood, int index)
{
    ModelPart part;
    GsSPRITE sprite;
    VECTOR *position = &blood->position[index];
    TerrainNode *node;
    int depth, height;

    memcpy(&sprite, &BloodDropSprite, sizeof(sprite));
    memset(&part, 0, sizeof(part));
    part.coord.super = blood->parent;
    part.coord.coord.t[0] = position->vx += blood->velocity[index].vx;
    part.coord.coord.t[1] = position->vy += blood->velocity[index].vy;
    part.coord.coord.t[2] = position->vz += blood->velocity[index].vz;
    UpdateModelPart(&part);
    depth = ProjectModelPoint(&part.coord, (long *)&sprite.x);
    if (depth > 0)
    {
        sprite.scalex = blood->radial.radius[index] * 9600 / (depth * 4);
        sprite.scaley = blood->radial.radius[index] * 9600 / (depth * 4);
        DrawSprite(&sprite, depth);
    }
    blood->velocity[index].vy += blood->gravity;
    height = GetTerrainHeight(position->vx, position->vy, position->vz,
                              TERRAIN_HEIGHT_UNCACHED);
    if (height != TERRAIN_MISSING)
        position->pad = height;
    if (height == TERRAIN_MISSING)
    {
        GetTerrainHeight(position->vx - blood->velocity[index].vx,
                         position->vy, position->vz - blood->velocity[index].vz,
                         TERRAIN_HEIGHT_UNCACHED);
        blood->contact[index] = BLOOD_WALL;
        if (TerrainCurrentNode->x2 * 10 < position->vx ||
            position->vx < TerrainCurrentNode->x1 * 10)
        {
            blood->width[index] = 0;
            blood->depth[index] = 1;
        }
        else
        {
            blood->width[index] = 1;
            blood->depth[index] = 0;
        }
        if (index == 0)
            PlayActorSound((VECTOR *)part.coord.coord.t, 29);
    }
    else
    {
        if (position->vy + blood->velocity[index].vy >= height)
        {
            position->vy = height;
            switch (TerrainCurrentNode->material & TERRAIN_CLASS_MASK)
            {
            case TERRAIN_WATER:
            case TERRAIN_SUBMERGED:
                blood->contact[index] = BLOOD_WATER;
                blood->age[index] = blood->lifetime - 63;
                break;
            default:
                blood->contact[index] = BLOOD_GROUND;
                if (index == 0)
                    PlayActorSound((VECTOR *)part.coord.coord.t, 29);
                break;
            }
        }
        else if ((TerrainCurrentNode->material & TERRAIN_CLASS_MASK) == TERRAIN_SUBMERGED &&
                 GetTerrainHeight(position->vx, position->vy - 500, position->vz,
                                  TERRAIN_HEIGHT_UNCACHED) != TERRAIN_MISSING)
        {
            if ((TerrainCurrentNode->material & TERRAIN_CLASS_MASK) == TERRAIN_SUBMERGED)
                blood->contact[index] = BLOOD_SUBMERGED;
            else
                blood->contact[index] = BLOOD_WATER;
            blood->age[index] = blood->lifetime - 63;
        }
    }
    if (blood->contact[index] == BLOOD_GROUND || blood->contact[index] == BLOOD_WATER)
    {
        node = TerrainCurrentNode;
        blood->width[index] = node->x2 - node->x1;
        blood->depth[index] = node->z2 - node->z1;
        switch (node->material & TERRAIN_SHAPE_MASK)
        {
        case TERRAIN_SLOPE_X:
            blood->rise_x[index] = node->dy;
            blood->rise_z[index] = 0;
            break;
        case TERRAIN_SLOPE_Z:
            blood->rise_x[index] = 0;
            blood->rise_z[index] = node->dy;
            break;
        }
    }
}
