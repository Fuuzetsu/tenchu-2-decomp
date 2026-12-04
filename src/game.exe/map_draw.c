#include "actor_control.h"
#include "camera.h"
#include "map_model.h"
#include "model_draw.h"
#include "scratchpad.h"

int rand(void);

void DrawMap(void)
{
    GsRVIEW2 background_view;
    short i;
    int depth, horizontal, vertical;
    int value, blue, green;

    if (MapSettings[ResidentMap].flags & MAP_SKY) {
        background_view.vpx = background_view.vpy = background_view.vpz = 0;
        background_view.super = 0;
        background_view.vrx = CameraReferenceView.vrx - CameraReferenceView.vpx;
        background_view.vry = CameraReferenceView.vry - CameraReferenceView.vpy;
        background_view.vrz = CameraReferenceView.vrz - CameraReferenceView.vpz;
        background_view.rz = CameraReferenceView.rz;
        GsSetRefView2(&background_view);
        depth = ModelDepthLimit;
        ModelDrawMode = MODEL_DRAW_SKY;
        ModelDepthLimit = 2047;
        DrawModelInstance(MapSecondBackground);
        if ((MapSettings[ResidentMap].flags & MAP_ROTATING_SKY) && !(GameTick & 1)) {
            MapBackground->root.coord.flg = 0;
            MapBackground->parts[0].rotation.vy++;
            UpdateModelPart(&MapBackground->parts[0]);
        }
        DrawModelInstance(MapBackground);
        ModelDepthLimit = depth;
    }
    GsSetRefView2(&CameraReferenceView);
    if (MapSettings[ResidentMap].flags & MAP_BACKDROP) {
        ModelDrawMode = MODEL_DRAW_BACKDROP;
        DrawModelInstance(MapBackdrop);
    }
    if (MapAlternateLayout &&
        (ResidentMap == 5 || ResidentMap == 6 || CurrentSequence == 126))
        ModelDrawMode = MODEL_DRAW_TERRAIN_OPAQUE | MODEL_DRAW_SKIP_OBJECT_CHECKS;
    else if (MapSettings[ResidentMap].flags & MAP_SKY)
        ModelDrawMode = MODEL_DRAW_TERRAIN_BLEND | MODEL_DRAW_SKIP_OBJECT_CHECKS;
    else
        ModelDrawMode = MODEL_DRAW_TERRAIN_OPAQUE | MODEL_DRAW_SKIP_OBJECT_CHECKS;
    SetScratchpadStack((void *)0x1f8003fc);
    UpdateMapVisibility();
    ResetScratchpadStack();
    if (MapAlternateLayout == 0)
        UpdateMapStreaming(0);
    vertical = 0;
    for (i = 0; i < MAP_MODEL_SLOTS; i++) {
        if (MapModelSlots[i].first_page != -1) {
            vertical++;
            if (MapModelSlots[i].model.header->signature &&
                DrawModelInstance(&MapModelSlots[i].model) == -1)
                MapModelSlots[i].model.header->signature = 0;
        }
    }
    if ((short)vertical == MapPresentCells && (MapSettings[ResidentMap].flags & MAP_KEEP_CELLS))
        MapAllCellsLoaded = 1;
    if (ResidentMap != 0 && ResidentMap != 2 && ResidentMap != 9 &&
        ResidentMap != 14 && ResidentMap != 16 && ResidentMap != 18) {
        depth = (unsigned char)SavedModelColorTables[MODEL_COLOR_OBJECTS][200];
        horizontal = (unsigned char)SavedModelColorTables[MODEL_COLOR_OBJECTS][255] - depth;
        horizontal = (horizontal * ((rand() & 31) + 32)) >> 6;
        for (i = 248; i < 256; i++) {
            vertical = rsin(i * 128 - 28544) + 4096;
            vertical = (horizontal * vertical) >> 12;
            value = depth + vertical;
            blue = value * 0xc000;
            blue = blue > 0xff0000 ? 0xff0000 : blue & 0xff0000;
            green = value * 224 > 0xff00 ? 0xff00 : (value * 224) & 0xff00;
            CurrentModelColors[i] = blue | green | (value > 255 ? 255 : value);
        }
    }
    DrawMapObjects(MapSettings[ResidentMap].draw_distance);
    if (MapAlternateLayout == 0) {
        UpdateMapObjectContacts();
        UpdateMapObjectActions();
        UpdateMapStreamingAudio();
    }
    vertical = GetMapVectorLength(0, CameraReferenceView.vry - CameraReferenceView.vpy, 0);
    horizontal = GetMapVectorLength(CameraReferenceView.vrx - CameraReferenceView.vpx,
                                   0, CameraReferenceView.vrz - CameraReferenceView.vpz);
    if (CameraReferenceView.vry > CameraReferenceView.vpy)
        vertical = -vertical;
    depth = ratan2(vertical, horizontal);
    if (CurrentSequence == 16 || CurrentSequence == 17 ||
        CurrentSequence == 186 || CurrentSequence == 117) {
        BackgroundRed = BackgroundGreen = BackgroundBlue = 0;
    } else if (ModelColorEffect == 0) {
        if (depth < 224) {
            BackgroundRed = MapSettings[ResidentMap].background_colors[1][0];
            BackgroundGreen = MapSettings[ResidentMap].background_colors[1][1];
            BackgroundBlue = MapSettings[ResidentMap].background_colors[1][2];
        } else {
            BackgroundRed = MapSettings[ResidentMap].background_colors[0][0];
            BackgroundGreen = MapSettings[ResidentMap].background_colors[0][1];
            BackgroundBlue = MapSettings[ResidentMap].background_colors[0][2];
        }
    } else if (depth < 224) {
        int red_channel, channel;
        signed char background_blue;

        red_channel = (unsigned char)MapSettings[ResidentMap].background_colors[1][0];
        BackgroundRed = red_channel;
        channel = (unsigned char)MapSettings[ResidentMap].background_colors[1][1];
        BackgroundGreen = channel;
        channel = MapSettings[ResidentMap].background_colors[1][2];
        channel += 32;
        /* The effect tests blue + 32, but retains blue below the limit. */
        if (channel < 247)
            background_blue = MapSettings[ResidentMap].background_colors[1][2];
        else
            background_blue = 247;
        BackgroundBlue = background_blue;
    } else {
        int red_channel, channel;
        signed char background_blue;

        red_channel = (unsigned char)MapSettings[ResidentMap].background_colors[0][0];
        BackgroundRed = red_channel;
        channel = (unsigned char)MapSettings[ResidentMap].background_colors[0][1];
        BackgroundGreen = channel;
        channel = MapSettings[ResidentMap].background_colors[0][2];
        channel += 32;
        if (channel < 247)
            background_blue = MapSettings[ResidentMap].background_colors[0][2];
        else
            background_blue = 247;
        BackgroundBlue = background_blue;
    }
}
