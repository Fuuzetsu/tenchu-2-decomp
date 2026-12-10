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
    ModelInstance *models[MENU_CHARACTER_COUNT];
    ModelHeader *model_data[MENU_CHARACTER_COUNT];
    MotionManager motions[MENU_CHARACTER_COUNT];
    GsSPRITE backdrop_right;
    POLY_FT4 portrait;
    GsSPRITE *sprite, *stage_sprite;
    MotionKey *position;
    char *resource;
    int input, previous_input;
    int character, displayed_character, selected;
    int fade, cancelled, first, turn_angle;
    int i, stage, mission;

    SetMenuImageArchive(LoadFile(MissionMenuImagePath));
    DrawMenuButtonPrompts(MENU_PROMPT_RELEASE, 0, 0);
    DrawMenuButtonPrompts(MENU_PROMPT_PRELOAD, 0, 0);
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
    fade = 240;
    cancelled = 0;
    selected = 0;
    first = 0;
    turn_angle = 0;

    sprite = GetMenuSprite(5);
    sprite->y = 65;
    memcpy(&backdrop_right, sprite, sizeof(GsSPRITE));
    backdrop_right.mx = (backdrop_right.w = sprite->w - 256) >> 1;
    backdrop_right.tpage++;
    backdrop_right.u = 0;
    backdrop_right.x = sprite->w / 2 - backdrop_right.w / 2;
    sprite->w = 256;
    resource = LoadFile(MissionMenuFontPath);
    stage_sprite = CreateSprite(LoadTimImage((void *)resource));
    stage_sprite->mx = (stage_sprite->w >>= 1) >> 1;
    stage_sprite->my = (stage_sprite->h /= 20) >> 1;
    stage_sprite->attribute |= 0x50000000;
    vfree(resource);

    LoadMenuMotion(0, 0);
    SetupMotionRegist(MissionMenuMotions);
    for (i = 0; i < MENU_CHARACTER_COUNT; i++) {
        switch (i) {
        case MENU_CHARACTER_RIKIMARU: resource = MissionMenuRikimaruName; break;
        case MENU_CHARACTER_AYAME: resource = MissionMenuAyameName; break;
        case MENU_CHARACTER_TATSUMARU: resource = MissionMenuTatsumaruName; break;
        }
        sprintf(path, MissionMenuTextureFormat, MissionMenuModelDirectory, resource);
        LoadTimBundle(LoadFile(path));
        sprintf(path, MissionMenuModelFormat, MissionMenuModelDirectory, resource);
        model_data[i] = LoadFile(path);
        models[i] = CreateModelInstance(model_data[i]);
        SetupMotionManager(&motions[i], MissionMenuMotions, models[i]);
        models[i]->root.coord.coord.t[0] = 1200;
        models[i]->root.coord.coord.t[1] = 500;
        models[i]->root.rotation.vx = 50;
    }
    /* The original leaves view Y unchanged and writes view Z twice. */
    {
        VECTOR *target = (VECTOR *)&CameraReferenceView.vrx;
        CameraReferenceView.vpx = CameraReferenceView.vpz =
            target->vx = target->vy = target->vz = 0;
    }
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
    character = MENU_CHARACTER_RIKIMARU;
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
                PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
                SaveState->game_flags |= GAME_FLAG_TATSUMARU_UNLOCKED;
            }
            for (i = 0; i < 18; i++)
                if (MissionMenuUnlockMissionsInput[i] != input_history[i])
                    break;
            if (i == 18) {
                PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
                for (stage = 0, i = 0; i < MENU_CHARACTER_COUNT;) {
                    if (SaveState->records[i][stage].time_tenths == 0)
                        SaveState->records[i][stage].time_tenths = MISSION_RECORD_UNCLEARED;
                    if (++stage == MENU_RECORD_MISSION_SLOTS) {
                        stage = 0;
                        i++;
                    }
                }
            }
        }
        if (previous_input == 0 && fade == 0) {
            i = character;
            stage = selected;

            if (input == PAD_LEFT && character == displayed_character) {
                selected = first = 0;
                character = (character + (MENU_CHARACTER_COUNT - 1)) % MENU_CHARACTER_COUNT;
                if (!(SaveState->game_flags & GAME_FLAG_TATSUMARU_UNLOCKED) &&
                    character == MENU_CHARACTER_TATSUMARU)
                    character = MENU_CHARACTER_AYAME;
            } else if (input == PAD_RIGHT && character == displayed_character) {
                selected = first = 0;
                character = (character + 1) % MENU_CHARACTER_COUNT;
                if (!(SaveState->game_flags & GAME_FLAG_TATSUMARU_UNLOCKED) &&
                    character == MENU_CHARACTER_TATSUMARU)
                    character = MENU_CHARACTER_RIKIMARU;
            } else if (input == PAD_UP && selected > 0) {
                selected--;
                if (selected < first)
                    first = selected;
            } else if (input == PAD_DOWN && selected < MENU_RECORD_MISSION_SLOTS - 1 &&
                       SaveState->records[character][selected + 1].time_tenths &&
                       RecordStageOrder[character][selected + 1] != MENU_RECORD_STAGE_END) {
                selected++;
                if (selected > first + (MENU_RECORD_VISIBLE_ROWS - 1))
                    first = selected - (MENU_RECORD_VISIBLE_ROWS - 1);
            } else if (input == MENU_BUTTON_CANCEL) {
                fade = -8;
                cancelled = -1;
            } else if (input == MENU_BUTTON_CONFIRM &&
                       SaveState->records[character][selected].time_tenths)
                fade = -8;

            if (i != character) {
                PlaySoundEffect(MENU_SOUND_CURSOR, 127);
                UpdateMotion(&motions[character], character + 3);
                models[character]->root.rotation.vy = 2048;
                UpdateMotion(&motions[displayed_character], displayed_character + 3);
                models[displayed_character]->root.rotation.vy = 0;
            } else if (stage != selected)
                PlaySoundEffect(MENU_SOUND_CURSOR, 127);
            else if (fade)
                PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
        }
        if (fade > 0)
            fade -= 8;
        else if (fade < 0) {
            fade -= 8;
            if (fade < -240)
                break;
        }

        MissionMenuImageLayout[4].flags.signed_byte =
            first > 0 ? MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP : 0;
        MissionMenuImageLayout[5].flags.signed_byte =
            RecordStageOrder[character][first + MENU_RECORD_VISIBLE_ROWS] != MENU_RECORD_STAGE_END &&
            SaveState->records[character][first + MENU_RECORD_VISIBLE_ROWS].time_tenths
            ? MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP : 0;
        GetMenuSprite(6)->rotate += 0x10000;
        MenuFontSprite->r = MenuFontSprite->g = MenuFontSprite->b = 255;
        for (i = 0; i < MENU_RECORD_VISIBLE_ROWS; i++) {
            MissionMenuImageLayout[i + 9].flags.bits =
                MissionMenuImageLayout[i + 13].flags.bits = MissionMenuImageLayout[i].flags.bits = 0;
            mission = first + i;
            if (mission >= MENU_RECORD_MISSION_SLOTS ||
                RecordStageOrder[character][mission] == MENU_RECORD_STAGE_END ||
                SaveState->records[character][mission].time_tenths == 0)
                continue;
            MissionMenuImageLayout[i].flags.bits = MENU_IMAGE_SPRITE;
            if (SaveState->records[character][mission].rank == 6) {
                MissionMenuImageLayout[i + 9].flags.bits =
                    MissionMenuImageLayout[i + 13].flags.bits = MENU_IMAGE_SPRITE;
            }
            stage = RecordStageOrder[character][mission];
            if (mission == selected)
                stage_sprite->r = stage_sprite->g = stage_sprite->b = 128;
            else
                stage_sprite->r = stage_sprite->g = stage_sprite->b = 32;
            stage_sprite->u = stage < 20 ? 0 : 104;
            stage_sprite->x = -73;
            stage_sprite->y = i * 25 - 65;
            stage_sprite->v = stage % 20 * 12;
            DrawSprite(stage_sprite, 1);
        }
        i = character * MENU_RECORD_MISSION_SLOTS + selected;
        DrawMenuText(MissionMenuBriefings[i].lines[0], -128, 52);
        DrawMenuText(MissionMenuBriefings[i].lines[1], -128, 68);
        DrawMenuText(MissionMenuBriefings[i].lines[2], -128, 84);
        MissionMenuImageLayout[8].frame = character;
        DrawMenuImageLayout(MissionMenuImageLayout);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_SELECT, MENU_PROMPT_CROSS_CANCEL,
                              MENU_PROMPT_NONE);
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
            portrait.x0 = left;
            portrait.y0 = -83 - skew;
            portrait.x1 = right;
            portrait.y1 = skew - 83;
            portrait.x2 = left;
            portrait.y2 = skew + 31;
            portrait.x3 = right;
            portrait.y3 = 31 - skew;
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
    for (i = 0; i < MENU_CHARACTER_COUNT; i++) {
        FreeModelInstance(models[i]);
        vfree(model_data[i]);
        SetupMotionManager(&motions[i], 0, 0);
    }
    LoadMenuMotion(-1, -1);
    ClearMenuScreen(0);
    StopXaTrack();
    if (!cancelled) {
        if (character != MENU_CHARACTER_TATSUMARU &&
            SaveState->records[character][0].time_tenths == MISSION_RECORD_UNCLEARED)
            RunPrologueScreen();
        SaveState->selected_character = character;
        SaveState->selected_mission = selected;
        SaveState->game_flags &= 0xff & ~(GAME_FLAG_RETURN_TO_MENU | GAME_FLAG_SKIP_TO_GAMEPLAY);
        LaunchExecutable(GameExecutablePath, 0);
    }
}
