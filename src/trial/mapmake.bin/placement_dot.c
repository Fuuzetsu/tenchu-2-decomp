#include "trial_editor.h"
#include "gpu_packets.h"

void DrawTrialPlacementDot(TrialMapPlacement *placement, short x, short y)
{
    TILE *tile = (TILE *)0x1f800000;
    TILE *packet;
    short category;
    short color[3];
    int i;

    if (placement) {
        if (placement->kind == TRIAL_PLACEMENT_UNUSED)
            return;
        /* The catalog must contain every selectable placement kind. */
        for (i = 0; TrialEditorActorDescriptions[i].kind != placement->kind; i++)
            ;
        category = TrialEditorActorDescriptions[i].category;
    } else
        category = -1;

    if (category == 0) {
        color[0] = 16;
        color[1] = 128;
        color[2] = 240;
    } else if ((unsigned short)(category - 1) < 4) {
        color[0] = 240;
        color[1] = 64;
        color[2] = 240;
    } else if (category == 5) {
        color[0] = 240;
        color[1] = 240;
        color[2] = 16;
    } else if (category == 9) {
        color[0] = 16;
        color[1] = 240;
        color[2] = 16;
    } else if (category == -1) {
        color[0] = 240;
        color[1] = 128;
        color[2] = 128;
    } else {
        color[0] = 240;
        color[1] = 16;
        color[2] = 16;
    }

    packet = (TILE *)GsGetWorkBase();
    setTile(tile);
    tile->x0 = x;
    tile->y0 = y;
    setRGB0(tile, color[0], color[1], color[2]);
    tile->w = 2;
    tile->h = 2;
    *packet = *tile;
    addPrim(CurrentOrderingTable->org + 3, packet);
    GsSetWorkBase((unsigned char *)(packet + 1));
}
