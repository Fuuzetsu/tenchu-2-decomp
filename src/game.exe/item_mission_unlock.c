#include "item.h"
#include "save_state.h"

enum {
    TATSUMARU_STOCK_ROW = 2,
    HARBOR_EXTRA_PLACEMENT = 5
};

static inline int DecodeMissionItemCoordinate(int coordinate)
{
    return (coordinate - MISSION_ITEM_COORDINATE_BIAS) * MISSION_ITEM_CELL_SIZE +
        MISSION_ITEM_CELL_CENTER;
}

void PlaceMissionItemUnlocks(void)
{
    /* Only XYZ is filled; the factory still copies the whole VECTOR. */
    VECTOR position;
    int character = SaveState->selected_character;
    int index = MissionItemIndices[CurrentMap][character];
    int item;

    if (index < MISSION_ITEM_NO_PLACEMENT) {
        item = MissionItemPlacements[index].item;
        if (SaveState->stock[character][item] == ITEM_STOCK_UNAVAILABLE) {
            position.vx = DecodeMissionItemCoordinate(MissionItemPlacements[index].x);
            position.vy = DecodeMissionItemCoordinate(MissionItemPlacements[index].y);
            position.vz = DecodeMissionItemCoordinate(MissionItemPlacements[index].z);
            PlaceItemUnlock(&position, item);
        }
    }
    /* Check the bonus independently, after the primary placement's callbacks. */
    if (CurrentMap == GAME_MAP_SECRET_HARBOR && character == TATSUMARU_STOCK_ROW) {
        item = MissionItemPlacements[HARBOR_EXTRA_PLACEMENT].item;
        if (SaveState->stock[TATSUMARU_STOCK_ROW][item] == ITEM_STOCK_UNAVAILABLE) {
            position.vx = DecodeMissionItemCoordinate(
                MissionItemPlacements[HARBOR_EXTRA_PLACEMENT].x);
            position.vy = DecodeMissionItemCoordinate(
                MissionItemPlacements[HARBOR_EXTRA_PLACEMENT].y);
            position.vz = DecodeMissionItemCoordinate(
                MissionItemPlacements[HARBOR_EXTRA_PLACEMENT].z);
            PlaceItemUnlock(&position, item);
        }
    }
}
