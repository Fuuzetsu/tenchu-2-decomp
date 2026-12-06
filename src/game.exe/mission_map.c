/* Draw the explored mission map, player arrow and blinking item markers. */
#include "item.h"
#include "mission.h"
#include "gpu_packets.h"

int DrawMissionMap(Actor *actor)
{
    int half_width = MISSION_MAP_WIDTH / 2;
    int half_height = MISSION_MAP_HEIGHT / 2;
    SVECTOR direction;
    SPRT_8 tile;
    DR_MODE mode;
    LINE_F2 line;
    POLY_F3 arrow;
    unsigned char *packet;
    VECTOR **positions = ItemMarkerPositions;
    CVECTOR *colors = ItemMarkerColors;
    int x, y, i, j, marker;

    if (CurrentMap == GAME_MAP_TRAINING_VILLAGE)
        return 0;
    i = MissionMapLastDrawTick;
    MissionMapLastDrawTick = GameTick;
    if (GameTick - i < MISSION_MAP_REVEAL_GAP_TICKS) {
        int pressed = ~actor->pad.previous & actor->pad.buttons;

        if (pressed & MissionMapRevealCommand[MissionMapRevealProgress])
            MissionMapRevealProgress++;
        else if (MissionMapRevealProgress < MISSION_MAP_REVEAL_BUTTON_COUNT && (pressed & ~PAD_SELECT))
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
    positions[ITEM_PLAYER_MARKER] = PlayerActor->position;
    x = -MISSION_MAP_WIDTH / 2;
    y = -MISSION_MAP_HEIGHT / 2;
    packet = GsGetWorkBase();
    *(DR_MODE *)packet = mode;
    addPrim(CurrentOrderingTable->org + 4, packet);
    packet += sizeof(DR_MODE);
    for (j = 0; j < MISSION_MAP_ROWS; j++) {
        unsigned char *explored = MapExplorationBits + j * MISSION_MAP_ROW_BYTES;

        for (i = 0; i < MISSION_MAP_COLUMNS; i++) {
            tile.u0 = i * MISSION_MAP_TILE_SIZE;
            if ((explored[i >> 3] >> (i & 7) & 1) ||
                MissionMapRevealed || MissionMapRevealProgress >= MISSION_MAP_REVEAL_BUTTON_COUNT)
                tile.v0 = j * MISSION_MAP_TILE_SIZE;
            else
                tile.v0 = j * MISSION_MAP_TILE_SIZE + MISSION_MAP_HEIGHT;
            tile.x0 = x;
            tile.y0 = y;
            *(SPRT_8 *)packet = tile;
            addPrim(CurrentOrderingTable->org + 4, packet);
            packet += sizeof(SPRT_8);
            x += MISSION_MAP_TILE_SIZE;
        }
        x = -MISSION_MAP_WIDTH / 2;
        y += MISSION_MAP_TILE_SIZE;
    }

    j = 0;
    while (positions[ITEM_PLAYER_MARKER]->vy / 10 <= MapExplorationLayers[CurrentMap][j].y)
        j++;
    x = (MapExplorationLayers[CurrentMap][j].origin & 255) +
        ((((positions[ITEM_PLAYER_MARKER]->vx / 10 - MapExplorationLayers[CurrentMap][j].x) *
           MapExplorationScales[CurrentMap]) >> 16) - half_width);
    y = (MapExplorationLayers[CurrentMap][j].origin >> 8) -
        ((((positions[ITEM_PLAYER_MARKER]->vz / 10 - MapExplorationLayers[CurrentMap][j].z) *
           MapExplorationScales[CurrentMap]) >> 16) + half_height);
    setRGB0(&arrow, colors[ITEM_PLAYER_MARKER].r, colors[ITEM_PLAYER_MARKER].g, colors[ITEM_PLAYER_MARKER].b);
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

    if (GameTick & MISSION_MAP_MARKER_BLINK_BIT) {
        for (marker = 0; marker < ITEM_RICE_MARKER_COUNT; marker++) {
            if (positions[marker]) {
                int marker_half_width, marker_half_height;

                j = 0;
                while (positions[marker]->vy / 10 <= MapExplorationLayers[CurrentMap][j].y)
                    j++;
                marker_half_width = MISSION_MAP_WIDTH / 2;
                marker_half_height = MISSION_MAP_HEIGHT / 2;
                x = (MapExplorationLayers[CurrentMap][j].origin & 255) +
                    ((((positions[marker]->vx / 10 - MapExplorationLayers[CurrentMap][j].x) *
                       MapExplorationScales[CurrentMap]) >> 16) - marker_half_width);
                y = (MapExplorationLayers[CurrentMap][j].origin >> 8) -
                    ((((positions[marker]->vz / 10 - MapExplorationLayers[CurrentMap][j].z) *
                       MapExplorationScales[CurrentMap]) >> 16) + marker_half_height);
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
