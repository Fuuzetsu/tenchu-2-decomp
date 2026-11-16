/* GAME.EXE 80058ae0, 2084 bytes. Same text/frame size; coordinate scheduling
 * and register allocation remain nonmatching. See PLAN.md. */
#include "item.h"
#include "mission.h"
#include "gpu_packets.h"

int DrawMissionMap(Actor *actor)
{
    SVECTOR direction;
    SPRT_8 tile;
    DR_MODE mode;
    LINE_F2 line;
    POLY_F3 arrow;
    unsigned char *packet;
    VECTOR **positions = ItemMarkerPositions;
    CVECTOR *colors = ItemMarkerColors;
    int previous_tick;
    int x, y, row, column, layer, marker;

    if (CurrentMap == 0)
        return 0;
    previous_tick = MissionMapLastDrawTick;
    MissionMapLastDrawTick = GameTick;
    if (GameTick - previous_tick < 4) {
        int pressed = ~actor->pad.previous & actor->pad.buttons;

        if (pressed & MissionMapRevealCommand[MissionMapRevealProgress])
            MissionMapRevealProgress++;
        else if (MissionMapRevealProgress < 7 && (pressed & ~1))
            MissionMapRevealProgress = 0;
    } else
        MissionMapRevealProgress = 0;

    setSprt8(&tile);
    setRGB0(&tile, 128, 128, 128);
    tile.clut = getClut(960, 240);
    tile.u0 = 0;
    tile.v0 = 0;
    SetDrawMode(&mode, 0, 0, 15, 0);
    setLineF2(&line);
    setPolyF3(&arrow);
    positions[5] = PlayerActor->position;
    x = -80;
    y = -60;
    packet = GsGetWorkBase();
    *(DR_MODE *)packet = mode;
    addPrim(CurrentOrderingTable->org + 4, packet);
    packet += sizeof(DR_MODE);
    for (row = 0; row < 15; row++) {
        unsigned char *explored = MapExplorationBits + row * 3;

        for (column = 0; column < 20; column++) {
            tile.u0 = column * 8;
            if ((explored[column >> 3] >> (column & 7) & 1) ||
                MissionMapRevealed || MissionMapRevealProgress >= 7)
                tile.v0 = row * 8;
            else
                tile.v0 = row * 8 + 120;
            tile.x0 = x;
            tile.y0 = y;
            *(SPRT_8 *)packet = tile;
            addPrim(CurrentOrderingTable->org + 4, packet);
            packet += sizeof(SPRT_8);
            x += 8;
        }
        x = -80;
        y += 8;
    }

    layer = 0;
    while (positions[5]->vy / 10 <= MapExplorationLayers[CurrentMap][layer].y)
        layer++;
    x = (MapExplorationLayers[CurrentMap][layer].origin & 255) +
        (((positions[5]->vx / 10 - MapExplorationLayers[CurrentMap][layer].x) *
          MapExplorationScales[CurrentMap]) >> 16) - 80;
    y = (MapExplorationLayers[CurrentMap][layer].origin >> 8) -
        ((((positions[5]->vz / 10 - MapExplorationLayers[CurrentMap][layer].z) *
           MapExplorationScales[CurrentMap]) >> 16) + 60);
    setRGB0(&arrow, colors[5].r, colors[5].g, colors[5].b);
    GetMoveSpeed(&direction, 4, 0, PlayerActor->rotation->vy);
    arrow.x0 = x + direction.vx;
    arrow.y0 = y - direction.vz;
    GetMoveSpeed(&direction, -4, -2, PlayerActor->rotation->vy);
    arrow.x1 = x + direction.vx;
    arrow.y1 = y - direction.vz;
    GetMoveSpeed(&direction, -4, 2, PlayerActor->rotation->vy);
    arrow.x2 = x + direction.vx;
    arrow.y2 = y - direction.vz;
    *(POLY_F3 *)packet = arrow;
    addPrim(CurrentOrderingTable->org + 3, packet);
    packet += sizeof(POLY_F3);

    if (GameTick & 8) {
        for (marker = 0; marker < 5; marker++) {
            if (positions[marker]) {
                layer = 0;
                while (positions[marker]->vy / 10 <= MapExplorationLayers[CurrentMap][layer].y)
                    layer++;
                x = (MapExplorationLayers[CurrentMap][layer].origin & 255) +
                    (((positions[marker]->vx / 10 - MapExplorationLayers[CurrentMap][layer].x) *
                      MapExplorationScales[CurrentMap]) >> 16) - 80;
                y = (MapExplorationLayers[CurrentMap][layer].origin >> 8) -
                    ((((positions[marker]->vz / 10 - MapExplorationLayers[CurrentMap][layer].z) *
                       MapExplorationScales[CurrentMap]) >> 16) + 60);
                setRGB0(&line, colors[marker].r, colors[marker].g, colors[marker].b);
                line.x0 = x - 2;
                line.y0 = y - 2;
                line.x1 = x + 2;
                line.y1 = y + 2;
                *(LINE_F2 *)packet = line;
                addPrim(CurrentOrderingTable->org + 3, packet);
                packet += sizeof(LINE_F2);
                line.x0 = x + 2;
                line.y0 = y - 2;
                line.x1 = x - 2;
                line.y1 = y + 2;
                *(LINE_F2 *)packet = line;
                addPrim(CurrentOrderingTable->org + 3, packet);
                packet += sizeof(LINE_F2);
            }
        }
    }
    *(DR_MODE *)packet = mode;
    addPrim(CurrentOrderingTable->org + 4, packet);
    packet += sizeof(DR_MODE);
    GsSetWorkBase(packet);
    return 0;
}
