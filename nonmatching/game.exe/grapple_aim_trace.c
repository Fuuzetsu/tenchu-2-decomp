#include "item.h"
#include "terrain.h"

VECTOR *TraceGrappleAim(VECTOR *position, VECTOR *attachment, SVECTOR *direction, short count)
{
    SVECTOR step;
    short previous_material = 0, material;
    int height, previous_height, attachment_y, steep;

    if (count <= 0) {
        if (SquareRoot0(VectorNormalSS(direction, &step)) == 0)
            return 0;
        step.vx >>= 4;
        step.vy >>= 4;
        step.vz >>= 4;
        if (count == 0)
            count = (unsigned long)SquareRoot0(direction->vx * direction->vx +
                    direction->vy * direction->vy + direction->vz * direction->vz) >> 8;
        else
            count = 46;
    } else
        step = *direction;
    GrappleAimTracePosition = *position;
    if (step.vx != 0 || step.vz != 0) {
        previous_height = GrappleAimTracePosition.vy;
        attachment_y = attachment->vy;
        do {
            height = GetTerrainHeight(GrappleAimTracePosition.vx, GrappleAimTracePosition.vy,
                                      GrappleAimTracePosition.vz, TERRAIN_HEIGHT_UNCACHED);
            if (height == TERRAIN_MISSING) {
                if ((TerrainMaterial & 0xf00) == 0x100)
                    return 0;
                height = GetTerrainHeight(GrappleAimTracePosition.vx, GrappleAimTracePosition.vy - 1000,
                                          GrappleAimTracePosition.vz, TERRAIN_HEIGHT_UNCACHED);
                if (height == TERRAIN_MISSING)
                    return 0;
            }
            steep = 0;
            material = TerrainMaterial & 0x3000;
            switch (previous_material) {
            case 0:
                break;
            case 0x1000:
                if (material == 0x3000)
                    return 0;
                break;
            case 0x2000:
                if (material == 0x1000)
                    return 0;
                break;
            case 0x3000:
                switch (material) {
                case 0x1000:
                case 0x2000:
                    return 0;
                }
                break;
            }
            if (TerrainCurrentNode) {
                switch (TerrainCurrentNode->material & 0xc000) {
                case 0x8000:
                    if (TerrainCurrentNode->x2 - TerrainCurrentNode->x1 < TerrainCurrentNode->dy)
                        steep = 1;
                    break;
                case 0xc000:
                    if (TerrainCurrentNode->z2 - TerrainCurrentNode->z1 < TerrainCurrentNode->dy)
                        steep = 1;
                    break;
                }
            }
            if (!steep && height < GrappleAimTracePosition.vy + 1000 &&
                height < attachment_y - 1000 && height < previous_height - 256) {
                if (TerrainMaterial & 0xf00)
                    return 0;
                GrappleAimTracePosition.vy = height + 30;
                GrappleAimTracePosition.vx -= step.vx >> 1;
                GrappleAimTracePosition.vz -= step.vz >> 1;
                return &GrappleAimTracePosition;
            }
            previous_height = height;
            previous_material = TerrainMaterial & 0x3000;
            GrappleAimTracePosition.vx += step.vx;
            GrappleAimTracePosition.vy += step.vy;
            GrappleAimTracePosition.vz += step.vz;
        } while (count-- > 0);
    }
    return 0;
}
