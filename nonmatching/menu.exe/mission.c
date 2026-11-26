#include "audio.h"
#include "camera.h"
#include "executable.h"
#include "file.h"
#include "memory.h"
#include "mission_menu.h"
#include "model_draw.h"
#include "pad.h"
#include "save_state.h"

int sprintf(char *destination, const char *format, ...);
void *memcpy(void *destination, const void *source, unsigned int size);

void RunMissionMenu(void)
{
    char path[80];
    short input_history[30];
    ModelInstance *models[3];
    ModelHeader *model_data[3];
    MotionManager motions[3];
    GsSPRITE backdrop_right;
    POLY_FT4 portrait;
    GsSPRITE *sprite, *stage_sprite;
    MotionKey *position;
    char *model_name;
    void *file;
    int input, previous_input;
    int character, displayed_character, selected;
    int fade, cancelled, first, turn_angle;
    int i, stage, mission;
    short y;

    SetMenuImageArchive(LoadFile(MissionMenuImagePath));
    DrawMenuButtonPrompts(-1, 0, 0);
    DrawMenuButtonPrompts(-2, 0, 0);
    SelectMenuFont(1);
    SetPolyFT4(&portrait);
    sprite = GetMenuSprite(1);
    portrait.r0 = 128;
    portrait.g0 = 128;
    portrait.b0 = 128;
    portrait.tpage = sprite->tpage;
    portrait.clut = GetClut(sprite->cx, sprite->cy);
    portrait.u0 = sprite->u;
    portrait.v0 = sprite->v;
    portrait.u1 = sprite->u + sprite->w;
    portrait.v1 = sprite->v;
    portrait.u2 = sprite->u;
    portrait.v2 = sprite->v + sprite->h;
    portrait.u3 = sprite->u + sprite->w;
    portrait.v3 = sprite->v + sprite->h;
    portrait.x0 = 22;
    portrait.y0 = -82;
    portrait.x1 = 142;
    portrait.y1 = -82;
    portrait.x2 = 22;
    portrait.y2 = 31;
    portrait.x3 = 142;
    portrait.y3 = 31;
    selected = 0;
    fade = 240;
    cancelled = 0;
    first = 0;
    turn_angle = 0;

    sprite = GetMenuSprite(5);
    sprite->y = 65;
    memcpy(&backdrop_right, sprite, sizeof(GsSPRITE));
    backdrop_right.mx = (backdrop_right.w = sprite->w - 256) >> 1;
    backdrop_right.tpage++;
    backdrop_right.u = 0;
    backdrop_right.x = (sprite->w >> 1) - (backdrop_right.w >> 1);
    sprite->w = 256;
    file = LoadFile(MissionMenuFontPath);
    stage_sprite = CreateSprite(LoadTimImage(file));
    stage_sprite->mx = (stage_sprite->w >>= 1) >> 1;
    stage_sprite->my = (stage_sprite->h /= 20) >> 1;
    stage_sprite->attribute |= 0x50000000;
    vfree(file);

    LoadMenuMotion(0, 0);
    SetupMotionRegist(MissionMenuMotions);
    for (i = 0; i < 3; i++) {
        switch (i) {
        case 0: model_name = MissionMenuRikimaruName; break;
        case 1: model_name = MissionMenuAyameName; break;
        case 2: model_name = MissionMenuTatsumaruName; break;
        }
        sprintf(path, MissionMenuTextureFormat, MissionMenuModelDirectory, model_name);
        LoadTimBundle(LoadFile(path));
        sprintf(path, MissionMenuModelFormat, MissionMenuModelDirectory, model_name);
        model_data[i] = LoadFile(path);
        models[i] = CreateModelInstance(model_data[i]);
        SetupMotionManager(&motions[i], MissionMenuMotions, models[i]);
        models[i]->root.coord.coord.t[0] = 1200;
        models[i]->root.coord.coord.t[1] = 500;
        models[i]->root.rotation.vx = 50;
    }
    /* The original leaves view Y unchanged and writes view Z twice. */
    CameraReferenceView.vpx = CameraReferenceView.vpz =
        CameraReferenceView.vrx = CameraReferenceView.vry = CameraReferenceView.vrz = 0;
    CameraReferenceView.vpz = -5000;
    GsSetRefView2(&CameraReferenceView);

    for (i = 0; i < 6; i++) {
        UpdateMotion(&motions[0], i);
        motions[0].motion->blend = 5;
        position = motions[0].motion->position;
        for (;;) {
            position->x = 0;
            position->z = -500;
            if (position->time == motions[0].motion->time)
                break;
            position++;
        }
    }
    character = 0;
    displayed_character = character;
    UpdateMotion(&motions[0], 0);
    LoadXaArchive(MissionMenuMusicPath, MissionMusicTracks);
    PlayXaTrack(1);
    while (XaPlaybackState != XA_PLAYING)
        VSync(0);

    /* Neither input nor its history is initialized by the original routine. */
    for (;;) {
        previous_input = input;
        input = ReadPadPorts();
        if (previous_input != input) {
            for (i = 29; i > 0; i--)
                input_history[i] = input_history[i - 1];
            input_history[0] = input;
            for (i = 0; i < 26; i++)
                if (MissionMenuUnlockCharacterInput[i] != input_history[i])
                    break;
            if (i == 26) {
                PlaySoundEffect(2, 127);
                SaveState->game_flags |= GAME_FLAG_TATSUMARU_UNLOCKED;
            }
            for (i = 0; i < 18; i++)
                if (MissionMenuUnlockMissionsInput[i] != input_history[i])
                    break;
            if (i == 18) {
                PlaySoundEffect(2, 127);
                for (mission = 0, i = 0; i < 3;) {
                    if (SaveState->records[i][mission].time_tenths == 0)
                        SaveState->records[i][mission].time_tenths = MISSION_RECORD_UNCLEARED;
                    if (++mission == 11) {
                        mission = 0;
                        i++;
                    }
                }
            }
        }
        if (previous_input == 0 && fade == 0) {
            int previous_selection = selected;
            i = character;

            if (input == PAD_LEFT && character == displayed_character) {
                selected = first = 0;
                character = (character + 2) % 3;
                if (!(SaveState->game_flags & GAME_FLAG_TATSUMARU_UNLOCKED) && character == 2)
                    character = 1;
            } else if (input == PAD_RIGHT && character == displayed_character) {
                selected = first = 0;
                character = (character + 1) % 3;
                if (!(SaveState->game_flags & GAME_FLAG_TATSUMARU_UNLOCKED) && character == 2)
                    character = 0;
            } else if (input == PAD_UP && selected > 0) {
                selected--;
                if (selected < first)
                    first = selected;
            } else if (input == PAD_DOWN && selected < 10 &&
                       SaveState->records[character][selected + 1].time_tenths &&
                       RecordStageOrder[character][selected + 1] != 255) {
                selected++;
                if (selected > first + 3)
                    first = selected - 3;
            } else if (input == MENU_BUTTON_CANCEL) {
                fade = -8;
                cancelled = -1;
            } else if (input == MENU_BUTTON_CONFIRM &&
                       SaveState->records[character][selected].time_tenths)
                fade = -8;

            if (i != character) {
                PlaySoundEffect(4, 127);
                UpdateMotion(&motions[character], character + 3);
                models[character]->root.rotation.vy = 2048;
                UpdateMotion(&motions[displayed_character], displayed_character + 3);
                models[displayed_character]->root.rotation.vy = 0;
            } else if (previous_selection != selected)
                PlaySoundEffect(4, 127);
            else if (fade)
                PlaySoundEffect(2, 127);
        }
        if (fade > 0)
            fade -= 8;
        else if (fade < 0) {
            fade -= 8;
            if (fade < -240)
                break;
        }

        MissionMenuImageLayout[4].flags =
            first > 0 ? MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP : 0;
        MissionMenuImageLayout[5].flags =
            RecordStageOrder[character][first + 4] != 255 &&
            SaveState->records[character][first + 4].time_tenths
            ? MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP : 0;
        GetMenuSprite(6)->rotate += 0x10000;
        MenuFontSprite->r = MenuFontSprite->g = MenuFontSprite->b = 255;
        for (i = 0, y = -65; i < 4; i++, y += 25) {
            MissionMenuImageLayout[i].flags = 0;
            MissionMenuImageLayout[i + 13].flags = 0;
            MissionMenuImageLayout[i + 9].flags = 0;
            mission = first + i;
            if (mission >= 11 || RecordStageOrder[character][mission] == 255 ||
                SaveState->records[character][mission].time_tenths == 0)
                continue;
            MissionMenuImageLayout[i].flags = MENU_IMAGE_SPRITE;
            if (SaveState->records[character][mission].rank == 6) {
                MissionMenuImageLayout[i + 13].flags = MENU_IMAGE_SPRITE;
                MissionMenuImageLayout[i + 9].flags = MENU_IMAGE_SPRITE;
            }
            stage = RecordStageOrder[character][mission];
            if (mission == selected)
                stage_sprite->r = stage_sprite->g = stage_sprite->b = 128;
            else
                stage_sprite->r = stage_sprite->g = stage_sprite->b = 32;
            stage_sprite->u = stage < 20 ? 0 : 104;
            stage_sprite->x = -73;
            stage_sprite->y = y;
            stage_sprite->v = stage % 20 * 12;
            DrawSprite(stage_sprite, 1);
        }
        i = character * 11 + selected;
        DrawMenuText(MissionMenuBriefings[i].lines[0], -128, 52);
        DrawMenuText(MissionMenuBriefings[i].lines[1], -128, 68);
        DrawMenuText(MissionMenuBriefings[i].lines[2], -128, 84);
        MissionMenuImageLayout[8].frame = character;
        DrawMenuImageLayout(MissionMenuImageLayout);
        DrawMenuButtonPrompts(1, 0x22, -1);
        if (fade)
            ClearMenuScreen(fade);

        if (character != displayed_character) {
            int half_width, skew;
            short left, right;

            turn_angle += 128;
            half_width = rcos(turn_angle) * 60 >> 12;
            skew = rsin(turn_angle) * 5 >> 12;
            left = 82 - half_width;
            right = 82 + half_width;
            portrait.y0 = -83 - skew;
            portrait.y1 = skew - 83;
            portrait.y2 = skew + 31;
            portrait.y3 = 31 - skew;
            portrait.x0 = left;
            portrait.x2 = left;
            portrait.x1 = right;
            portrait.x3 = right;
            models[displayed_character]->root.rotation.vy -= 128;
            models[character]->root.rotation.vy -= 128;
            if (!(turn_angle & 2047)) {
                displayed_character = character;
                UpdateMotion(&motions[character], character);
            } else {
                PlayMotion(&motions[character], 0);
                UpdateModelPart(&models[character]->root);
                DrawModelInstance(models[character]);
            }
        }
        GsSortPoly(&portrait, CurrentOrderingTable, 315);
        PlayMotion(&motions[displayed_character], 0);
        UpdateModelPart(&models[displayed_character]->root);
        DrawModelInstance(models[displayed_character]);
        DrawSprite(GetMenuSprite(5), 2);
        DrawSprite(&backdrop_right, 2);
        PresentFrame(0);
    }
    SetMenuImageArchive(0);
    vfree(stage_sprite);
    for (i = 0; i < 3; i++) {
        FreeModelInstance(models[i]);
        vfree(model_data[i]);
        SetupMotionManager(&motions[i], 0, 0);
    }
    LoadMenuMotion(-1, -1);
    ClearMenuScreen(0);
    StopXaTrack();
    if (!cancelled) {
        if (character != 2 &&
            SaveState->records[character][0].time_tenths == MISSION_RECORD_UNCLEARED)
            RunPrologueScreen();
        SaveState->selected_character = character;
        SaveState->selected_mission = selected;
        SaveState->game_flags &= 0xff & ~(GAME_FLAG_RETURN_TO_MENU | GAME_FLAG_SKIP_TO_GAMEPLAY);
        LaunchExecutable(GameExecutablePath, 0);
    }
}
