#include "item.h"
#include "save_state.h"

void PlaceMissionItemUnlocks(void)
{
    VECTOR position;
    int character = SaveState->selected_character;
    int index = MissionItemIndices[CurrentMap][character];
    int item;

    if (index < 127) {
        item = MissionItemPlacements[index].item;
        if (SaveState->stock[character][item] == 255) {
            position.vx = (MissionItemPlacements[index].x - 127) * 1000 + 500;
            position.vy = (MissionItemPlacements[index].y - 127) * 1000 + 500;
            position.vz = (MissionItemPlacements[index].z - 127) * 1000 + 500;
            PlaceItemUnlock(&position, item);
        }
    }
    if (CurrentMap == GAME_MAP_SECRET_HARBOR && character == 2) {
        item = MissionItemPlacements[5].item;
        if (SaveState->stock[2][item] == 255) {
            position.vx = (MissionItemPlacements[5].x - 127) * 1000 + 500;
            position.vy = (MissionItemPlacements[5].y - 127) * 1000 + 500;
            position.vz = (MissionItemPlacements[5].z - 127) * 1000 + 500;
            PlaceItemUnlock(&position, item);
        }
    }
}
