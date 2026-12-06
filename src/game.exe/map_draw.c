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
    int intensity, blue, green;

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
        (ResidentMap == GAME_MAP_KEI_RESCUE || ResidentMap == GAME_MAP_SHADOW_PURSUIT ||
         CurrentSequence == 126))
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
    /* Count resident slots even when their visibility flag prevents drawing. */
    vertical = 0;
    for (i = 0; i < MAP_MODEL_SLOTS; i++) {
        if (MapModelSlots[i].first_page != MAP_MODEL_NO_PAGE) {
            vertical++;
            if (MapModelSlots[i].model.header->signature &&
                DrawModelInstance(&MapModelSlots[i].model) == -1)
                MapModelSlots[i].model.header->signature = 0;
        }
    }
    if ((short)vertical == MapPresentCells && (MapSettings[ResidentMap].flags & MAP_KEEP_CELLS))
        MapAllCellsLoaded = 1;
    if (ResidentMap != GAME_MAP_TRAINING_VILLAGE && ResidentMap != GAME_MAP_THIEVES_VILLAGE &&
        ResidentMap != GAME_MAP_DEMON_MOUNTAIN && ResidentMap != GAME_MAP_QUARANTINE_VILLAGE &&
        ResidentMap != GAME_MAP_CHERRY_TREE_HILL && ResidentMap != GAME_MAP_BAMBOO_FOREST) {
        /* Refresh the animated shades after terrain drawing, before props. */
        depth = (unsigned char)SavedModelColorTables[MODEL_COLOR_OBJECTS][MAP_FLICKER_BASE_COLOR];
        horizontal = (unsigned char)SavedModelColorTables[MODEL_COLOR_OBJECTS][MAP_FLICKER_FULL_COLOR] - depth;
        horizontal = (horizontal * ((rand() & 31) + 32)) >> 6;
        for (i = MAP_FLICKER_FIRST_COLOR; i < MODEL_COLOR_COUNT; i++) {
            vertical = rsin(i * 128 - 28544) + 4096;
            vertical = (horizontal * vertical) >> 12;
            intensity = depth + vertical;
            blue = intensity * 0xc000;
            blue = blue > 0xff0000 ? 0xff0000 : blue & 0xff0000;
            green = intensity * 224 > 0xff00 ? 0xff00 : (intensity * 224) & 0xff00;
            CurrentModelColors[i] = blue | green | (intensity > 255 ? 255 : intensity);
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
        if (depth < MAP_BACKGROUND_PITCH_SPLIT) {
            BackgroundRed = MapSettings[ResidentMap].background_colors[MAP_BACKGROUND_LOW_PITCH][0];
            BackgroundGreen = MapSettings[ResidentMap].background_colors[MAP_BACKGROUND_LOW_PITCH][1];
            BackgroundBlue = MapSettings[ResidentMap].background_colors[MAP_BACKGROUND_LOW_PITCH][2];
        } else {
            BackgroundRed = MapSettings[ResidentMap].background_colors[MAP_BACKGROUND_HIGH_PITCH][0];
            BackgroundGreen = MapSettings[ResidentMap].background_colors[MAP_BACKGROUND_HIGH_PITCH][1];
            BackgroundBlue = MapSettings[ResidentMap].background_colors[MAP_BACKGROUND_HIGH_PITCH][2];
        }
    } else if (depth < MAP_BACKGROUND_PITCH_SPLIT) {
        int red_channel, channel;
        signed char background_blue;

        red_channel = (unsigned char)MapSettings[ResidentMap].background_colors[MAP_BACKGROUND_LOW_PITCH][0];
        BackgroundRed = red_channel;
        channel = (unsigned char)MapSettings[ResidentMap].background_colors[MAP_BACKGROUND_LOW_PITCH][1];
        BackgroundGreen = channel;
        channel = MapSettings[ResidentMap].background_colors[MAP_BACKGROUND_LOW_PITCH][2];
        channel += 32;
        /* The effect tests blue + 32, but retains blue below the limit. */
        if (channel < 247)
            background_blue = MapSettings[ResidentMap].background_colors[MAP_BACKGROUND_LOW_PITCH][2];
        else
            background_blue = 247;
        BackgroundBlue = background_blue;
    } else {
        int red_channel, channel;
        signed char background_blue;

        red_channel = (unsigned char)MapSettings[ResidentMap].background_colors[MAP_BACKGROUND_HIGH_PITCH][0];
        BackgroundRed = red_channel;
        channel = (unsigned char)MapSettings[ResidentMap].background_colors[MAP_BACKGROUND_HIGH_PITCH][1];
        BackgroundGreen = channel;
        channel = MapSettings[ResidentMap].background_colors[MAP_BACKGROUND_HIGH_PITCH][2];
        channel += 32;
        if (channel < 247)
            background_blue = MapSettings[ResidentMap].background_colors[MAP_BACKGROUND_HIGH_PITCH][2];
        else
            background_blue = 247;
        BackgroundBlue = background_blue;
    }
}
