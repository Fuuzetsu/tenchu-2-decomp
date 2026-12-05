#include "trial_mission.h"
#include "mission.h"
#include "audio.h"
#include "executable.h"
#include "item.h"
#include "memory.h"
#include "model_draw.h"
#include "save_state.h"
#include "screen_effect.h"
#include "texture_effect.h"
#include "trial_item.h"

void *memset(void *destination, int value, unsigned int size);
int sprintf(char *destination, const char *format, ...);
int abs(int value);
int rand(void);

static inline GameSaveState *TrialSaveState(void)
{
    return SaveState;
}

/* The result starts at one and becomes zero on success or leaving the retry
 * prompt. Resource acquisition and teardown belong to this same function. */
short RunTrialMission(void)
{
    enum {
        TRIAL_MISSION_ACTIVE,
        TRIAL_MISSION_SUCCESS_DELAY,
        TRIAL_MISSION_FAILURE,
        TRIAL_MISSION_FADE_OUT,
        TRIAL_MISSION_FINISHED
    };
    short previous_events[4];
    PadButtonMap *saved_mapping;
    int buttons, previous_buttons, pressed;
    short paused, result = 1, show_hud, quit = 0;
    short reset_ticks, alarm;
    short countdown, fade;
    short phase;
    short dying;
    int i;
    Actor *actor, *player;
    TextureScrollEffect *scroll;
    void *pause_image, *quit_image;

    fade = 0;
    phase = TRIAL_MISSION_ACTIVE;
    countdown = 200;
    dying = 0;
    reset_ticks = 0;
    alarm = 0;
    ModelDepthLimit = 1125;
    TrialProtectionPhase = TRIAL_PROTECT_INTRO;
    CurrentMap = TrialMissionHeaderData.map;
    CurrentCharacter = SaveState->selected_character;
    LoadModule(TrialMissionDataModulePath);
    InitTerrain(-1);
    LoadMissionSound(SOUND_BANK_UNLOAD, -1);
    LoadXaArchive(TrialMissionMusicPath, MissionMusicTracks);
    ShowMissionLoading(0);
    LoadMissionSound(SaveState->selected_character, TrialMissionHeaderData.map);
    ShowMissionLoading(1);
    BuildTrialTerrainModels();
    ShowMissionLoading(2);
    sprintf(TrialMissionPackPath, TrialMissionPackFormat, TrialMissionPackDirectory,
            TrialMissionPackPrefixes[SaveState->selected_character],
            TrialMissionHeaderData.map);
    LoadFilePack(TrialMissionPackPath);
    ShowMissionLoading(3);
    LoadTimBundle(LoadFile(MissionWeaponArchivePath));
    InitMissionEquipment();
    ShowMissionLoading(4);
    InitEffects(TrialMissionHeaderData.map);
    InitMissionItems();
    InitTrialMissionHud();
    ShowMissionLoading(5);
    InitMapEffects(TrialMissionHeaderData.map);
    LoadMotion(SaveState->selected_character, TrialMissionHeaderData.map);
    ShowMissionLoading(6);
    BuildTrialCollisionMap();
    ShowMissionLoading(7);
    LoadMissionActors(SaveState->selected_character, 0);
    SetupTrialMissionActors();
    if (CurrentMap == 3) {
        scroll = CreateTextureScrollEffect();
        scroll->rectangle.y = scroll->rectangle.x = 0;
        scroll->rectangle.w = 16;
        scroll->rectangle.h = 64;
        scroll->target_x = 560;
        scroll->target_y = 192;
        scroll->buffer_x = 768;
        scroll->buffer_y = 0;
        scroll->step_x = 0;
        scroll->step_y = -6;
        scroll->unknown14 = 0;
        scroll->interval = 0;
        scroll->unknown15 = 0;
    }
    ShowMissionLoading(8);
    PlayerActor->inventory[ITEM_GRAPPLE] = 1;
    PlayerActor->inventory[ITEM_SHURIKEN] = 5;
    PlayerActor->inventory[ITEM_COLORED_RICE] = 5;
    PlayerActor->inventory[ITEM_CALTROPS] = 5;
    pause_image = LoadFile(TrialPauseImagePath);
    quit_image = LoadFile(TrialQuitImagePath);
    ShowMissionLoading(-1);
    show_hud = 1;
    TrialElapsedTicks = GameTick = 0;
    InitCamera(PlayerActor);
    paused = 0;
    RefreshActorItemSelection(PlayerActor);
    UpdateActorActivation();
    memset(previous_events, 0, sizeof(previous_events));
    memset(TrialMissionStats, 0, sizeof(*TrialMissionStats));
    buttons = 0;
    SaveState->equipment_flags |= 0x80;
    TerrainEffectsDisabled = 0;
    switch (SaveState->control_type) {
    case 0: PadButtonMapping = GamePadButtonMapping; break;
    case 1: PadButtonMapping = GamePadButtonMapping1; break;
    case 2: PadButtonMapping = GamePadButtonMapping2; break;
    case 3: PadButtonMapping = GamePadButtonMapping3; break;
    }
    ResetPadActuators();
    for (;;) {
        previous_buttons = buttons;
        buttons = ReadPadPorts();
        pressed = (previous_buttons ^ buttons) & buttons;
        if (phase && !TerrainEffectsDisabled && !quit)
            TerrainEffectsDisabled = 1;
        UpdateCamera();
        UpdateAndDrawActors();
        DrawTrialTerrain();
        UpdateItems();
        DrawEffects();
        if (show_hud)
            DrawTrialMissionHud();
        else {
            DrawTrialTimeNotice();
            DrawTrialMissionTimer();
        }
        if (!phase) {
            if ((pressed & 8) &&
                ((TrialMissionFlags & TRIAL_MISSION_OBJECTIVE_MASK) != TRIAL_OBJECTIVE_PROTECT ||
                 TrialProtectionPhase != TRIAL_PROTECT_INTRO)) {
                paused = 1;
                saved_mapping = PadButtonMapping;
                PadButtonMapping = GamePadButtonMapping;
                PlayActorSound(0, 0);
                StopXaTrack();
            }
            if (paused) {
                DrawTrialPauseImage(pause_image, 160, 102);
                DrawTrialPauseImage(quit_image, 158, 156);
                buttons = -1;
                do {
                    VSync(2);
                    previous_buttons = buttons;
                    buttons = ReadPadPorts();
                    pressed = (previous_buttons ^ buttons) & buttons;
                    if (buttons == 9) {
                        if (++reset_ticks >= 60) {
                            StopXaTrack();
                            LaunchExecutable(MenuExecutablePath, 0);
                        }
                    } else
                        reset_ticks = 0;
                    if ((pressed & 8) || pressed == 0x4000) {
                        if (pressed == 0x4000) {
                            quit = 1;
                            PlaySoundEffect(4, 127);
                        } else {
                            PlayActorSound(0, 1);
                            PlayXaTrack(TrialThemeMusic[CurrentMap]);
                        }
                        paused = 0;
                    }
                } while (paused);
                PadButtonMapping = saved_mapping;
            }
        }
        PresentFrame(2);
        if (buttons == 9) {
            if (++reset_ticks >= 60) {
                StopXaTrack();
                LaunchExecutable(MenuExecutablePath, 0);
            }
        } else
            reset_ticks = 0;
        UpdateActorActivation();
        ComputeActorCollisions();
        if (!phase) {
            CountTrialRemainingEnemies(0);
            /* Only the first changed counter is consumed on each frame. */
            if (previous_events[1] < TrialSaveState()->mission_statistics.innocents) {
                GameTick += 30 * TRIAL_TICKS_PER_SECOND;
                previous_events[1] = TrialSaveState()->mission_statistics.innocents;
                ShowTrialTimeNotice(TRIAL_NOTICE_INNOCENT_KILLED);
            } else if (previous_events[2] < TrialSaveState()->mission_statistics.combat_kills) {
                GameTick -= 5 * TRIAL_TICKS_PER_SECOND;
                previous_events[2] = TrialSaveState()->mission_statistics.combat_kills;
                ShowTrialTimeNotice(TRIAL_NOTICE_COMBAT_KILL);
            } else if (previous_events[3] < TrialSaveState()->mission_statistics.stealth_kills) {
                GameTick -= 15 * TRIAL_TICKS_PER_SECOND;
                previous_events[3] = TrialSaveState()->mission_statistics.stealth_kills;
                ShowTrialTimeNotice(TRIAL_NOTICE_STEALTH_KILL);
            } else if (previous_events[0] < TrialSaveState()->mission_statistics.detections) {
                if (TrialMissionFlags & TRIAL_MISSION_REQUIRE_STEALTH) {
                    actor = PlayerSpotter;
                    PlayerActor->thinking.functions[0] = IgnoreActorInput;
                    for (i = 1; i < ActorCount; i++)
                        Actors[i]->flags &= ~ACTOR_AI_ENABLED;
                    phase = TRIAL_MISSION_FAILURE;
                    countdown = 180;
                    fade = 0;
                    actor->rotation->vy += GetDirection(
                        PlayerActor->position->vx - actor->position->vx,
                        PlayerActor->position->vz - actor->position->vz,
                        actor->rotation->vy);
                    alarm = 1;
                    InitCamera(actor);
                    ResetTrialFailurePrompt(128);
                    PlaySoundEffect(106, 127);
                    continue;
                }
                GameTick += 10 * TRIAL_TICKS_PER_SECOND;
                previous_events[0] = TrialSaveState()->mission_statistics.detections;
                ShowTrialTimeNotice(TRIAL_NOTICE_DETECTED);
            }
            if (GameTick < 0) {
                GameTick = 0;
                TrialElapsedTicks = 0;
            } else if (!dying)
                TrialElapsedTicks = GameTick;
            player = PlayerActor;
            if (player->health != 0) {
                if (GameTick > 108000 ||
                    (TrialMissionHeaderData.time_limit_seconds != 0 &&
                     GameTick >= TrialMissionHeaderData.time_limit_seconds * 30))
                    goto time_expired;
            } else {
                if (dying)
                    StopTrialActorThinking();
                if (PlayerActor->motion.loop == MOTION_LOOP_CORPSE) {
                    phase = TRIAL_MISSION_FAILURE;
                    StopXaTrack();
                    fade = 0;
                    countdown = 100;
                }
                dying = 1;
            }
            goto check_quit;
time_expired:
            if (player->motion.loop != 0 ||
                TrialMissionHeaderData.time_limit_seconds != 0) {
                phase = TRIAL_MISSION_FAILURE;
                StopTrialActorThinking();
                fade = 0;
                countdown = 130;
            }
check_quit:
            if (quit &&
                ((TrialMissionFlags & TRIAL_MISSION_OBJECTIVE_MASK) != TRIAL_OBJECTIVE_PROTECT ||
                 TrialProtectionPhase != TRIAL_PROTECT_INTRO)) {
                PlayerActor->thinking.functions[0] = IgnoreActorInput;
                for (i = 0; i < ActorCount; i++)
                    Actors[i]->flags &= ~ACTOR_AI_ENABLED;
                if (TrialElapsedTicks > 1)
                    TrialElapsedTicks--;
                phase = TRIAL_MISSION_FAILURE;
                fade = 0;
                countdown = 100;
            }
            if (!phase && (!(PlayerActor->flags & ACTOR_AIRBORNE) ||
                           PlayerActor->state == ACTOR_STATE_LEDGE))
                goto objectives;
            if (phase)
                CountTrialRemainingEnemies(1);
            continue;
objectives:
            switch (TrialMissionFlags & TRIAL_MISSION_OBJECTIVE_MASK) {
            case TRIAL_OBJECTIVE_REACH:
                if (PlayerActor->terrain.height == -(short)PlayerActor->height ||
                    PlayerActor->state == ACTOR_STATE_HURT)
                    break;
                actor = Actors[1];
                if (abs(actor->position->vx - PlayerActor->position->vx) < 1800 &&
                    abs(actor->position->vz - PlayerActor->position->vz) < 1800 &&
                    actor->position->vy / 1000 == PlayerActor->position->vy / 1000) {
                    phase = TRIAL_MISSION_SUCCESS_DELAY;
                    countdown = 200;
                    PlayerActor->thinking.functions[0] = IgnoreActorInput;
                    for (i = 1; i < ActorCount; i++)
                        Actors[i]->flags &= ~ACTOR_AI_ENABLED;
                    PlayerActor->rotation->vy += GetDirection(
                        actor->position->vx - PlayerActor->position->vx,
                        actor->position->vz - PlayerActor->position->vz,
                        PlayerActor->rotation->vy);
                    actor->rotation->vy += GetDirection(
                        PlayerActor->position->vx - actor->position->vx,
                        PlayerActor->position->vz - actor->position->vz,
                        actor->rotation->vy);
                    InitCamera(actor);
                    CameraMode = CAMERA_FREEZE;
                    StopXaTrack();
                    LoadXaArchive(TrialNarrationPath, TrialNarrationTracks);
                    PlayXaTrack(SaveState->selected_character + TRIAL_NARRATION_REACH_COMPLETE);
                }
                break;
            case TRIAL_OBJECTIVE_ASSASSINATE:
                actor = Actors[1];
                if (!dying && (actor->state == ACTOR_STATE_DEATH || actor->health == 0)) {
                    phase = TRIAL_MISSION_SUCCESS_DELAY;
                    PlayerActor->thinking.functions[0] = IgnoreActorInput;
                    countdown = 290;
                    for (i = 1; i < ActorCount; i++)
                        Actors[i]->flags &= ~ACTOR_AI_ENABLED;
                }
                break;
            case TRIAL_OBJECTIVE_ELIMINATE_ALL:
                if (TrialRemainingEnemies == 0 && !dying) {
                    phase = TRIAL_MISSION_SUCCESS_DELAY;
                    countdown = 260;
                    PlayerActor->thinking.functions[0] = IgnoreActorInput;
                }
                break;
            case TRIAL_OBJECTIVE_ESCORT:
                actor = Actors[1];
                if (actor->position->vy > 9000 || actor->health == 0) {
                    if (!dying) {
                        PlayerActor->thinking.functions[0] = IgnoreActorInput;
                        for (i = 1; i < ActorCount; i++)
                            Actors[i]->flags &= ~ACTOR_AI_ENABLED;
                        InitCamera(actor);
                    }
                    if (actor->motion.loop == MOTION_LOOP_CORPSE) {
                        phase = TRIAL_MISSION_FAILURE;
                        StopXaTrack();
                        fade = 0;
                        countdown = 100;
                    }
                    dying = 1;
                } else if (abs(actor->position->vx - Actors[2]->position->vx) < 1800 &&
                           abs(actor->position->vz - Actors[2]->position->vz) < 1800 &&
                           actor->position->vy / 1000 == Actors[2]->position->vy / 1000 &&
                           actor->position->vy <= 0 && !dying) {
                    phase = TRIAL_MISSION_SUCCESS_DELAY;
                    countdown = 200;
                    PlayerActor->thinking.functions[0] = IgnoreActorInput;
                    actor->thinking.functions[0] = IgnoreActorInput;
                    for (i = 1; i < ActorCount; i++)
                        Actors[i]->flags &= ~ACTOR_AI_ENABLED;
                    Actors[2]->rotation->vy += GetDirection(
                        actor->position->vx - Actors[2]->position->vx,
                        actor->position->vz - Actors[2]->position->vz,
                        Actors[2]->rotation->vy);
                    actor->rotation->vy += GetDirection(
                        Actors[2]->position->vx - actor->position->vx,
                        Actors[2]->position->vz - actor->position->vz,
                        actor->rotation->vy);
                    CameraMode = CAMERA_FREEZE;
                    CameraActor = Actors[2];
                    StopXaTrack();
                    LoadXaArchive(TrialNarrationPath, TrialNarrationTracks);
                    PlayXaTrack(TRIAL_NARRATION_ESCORT_COMPLETE);
                }
                break;
            case TRIAL_OBJECTIVE_PROTECT:
                actor = Actors[1];
                if (TrialProtectionPhase > TRIAL_PROTECT_INTRO &&
                    (actor->position->vy > 9000 || actor->health == 0)) {
                    if (!dying) {
                        PlayerActor->thinking.functions[0] = IgnoreActorInput;
                        for (i = 1; i < ActorCount; i++)
                            Actors[i]->flags &= ~ACTOR_AI_ENABLED;
                        InitCamera(actor);
                    }
                    if (actor->motion.loop == MOTION_LOOP_CORPSE) {
                        phase = TRIAL_MISSION_FAILURE;
                        StopXaTrack();
                        fade = 0;
                        countdown = 75;
                    }
                    dying = 1;
                }
                if (TrialProtectionPhase == TRIAL_PROTECT_INTRO) {
                    if (countdown == 200) {
                        PlayerActor->thinking.functions[0] = IgnoreActorInput;
                        for (i = 3; i < ActorCount; i++)
                            Actors[i]->flags &= ~ACTOR_AI_ENABLED;
                        InitCamera(Actors[2]);
                        CameraMode = CAMERA_FREEZE;
                        StopXaTrack();
                        LoadXaArchive(TrialNarrationPath, TrialNarrationTracks);
                        PlayXaTrack(TRIAL_NARRATION_PROTECT_INTRO);
                    }
                    if (--countdown == 0) {
                        InitCamera(PlayerActor);
                        PlayerActor->thinking.functions[0] = ReadCurrentActorPad1;
                        for (i = 3; i < ActorCount; i++)
                            Actors[i]->flags |= ACTOR_AI_ENABLED;
                        LoadXaArchive(TrialMissionMusicPath, MissionMusicTracks);
                        TrialProtectionPhase = TRIAL_PROTECT_WAIT_PLAYER;
                    }
                    TrialElapsedTicks = GameTick = 0;
                    Actors[2]->flags &= ~ACTOR_SUSPENDED;
                } else if (TrialProtectionPhase == TRIAL_PROTECT_WAIT_PLAYER) {
                    if (abs(actor->position->vx - PlayerActor->position->vx) < 1800 &&
                        abs(actor->position->vz - PlayerActor->position->vz) < 1800 &&
                        actor->position->vy / 1000 == PlayerActor->position->vy / 1000 &&
                        !dying) {
                        TrialProtectionPhase = TRIAL_PROTECT_FACE_PLAYER;
                        if (actor->thinking.patrol.wait == 0)
                            actor->thinking.functions[0] = IgnoreActorInput;
                        else
                            actor->thinking.functions[0] = ThinkActorPatrol;
                    }
                } else if (TrialProtectionPhase == TRIAL_PROTECT_FACE_PLAYER) {
                    if (abs(actor->thinking.target_angle) < 301 && GameTick % 60 == 0)
                        TrialProtectionPhase = TRIAL_PROTECT_WAIT_DESTINATION;
                } else if (abs(actor->position->vx - Actors[2]->position->vx) < 1800 &&
                           abs(actor->position->vz - Actors[2]->position->vz) < 1800 &&
                           actor->position->vy / 1000 == Actors[2]->position->vy / 1000 &&
                           actor->position->vy <= 0 && !dying) {
                    phase = TRIAL_MISSION_SUCCESS_DELAY;
                    countdown = 230;
                    PlayerActor->thinking.functions[0] = IgnoreActorInput;
                    actor->thinking.functions[0] = IgnoreActorInput;
                    for (i = 1; i < ActorCount; i++)
                        Actors[i]->flags &= ~ACTOR_AI_ENABLED;
                    Actors[2]->rotation->vy += GetDirection(
                        actor->position->vx - Actors[2]->position->vx,
                        actor->position->vz - Actors[2]->position->vz,
                        Actors[2]->rotation->vy);
                    actor->rotation->vy += GetDirection(
                        Actors[2]->position->vx - actor->position->vx,
                        Actors[2]->position->vz - actor->position->vz,
                        actor->rotation->vy);
                    InitCamera(Actors[2]);
                    CameraMode = CAMERA_FREEZE;
                    StopXaTrack();
                    LoadXaArchive(TrialNarrationPath, TrialNarrationTracks);
                    PlayXaTrack(TRIAL_NARRATION_PROTECT_COMPLETE);
                }
                break;
            case TRIAL_OBJECTIVE_ESPIONAGE:
                actor = Actors[1];
                if (abs(actor->position->vx - PlayerActor->position->vx) < 1800 &&
                    abs(actor->position->vz - PlayerActor->position->vz) < 1800 &&
                    actor->position->vy / 1000 == PlayerActor->position->vy / 1000 &&
                    !dying && TrialItemCarriers[0] == PlayerActor) {
                    phase = TRIAL_MISSION_SUCCESS_DELAY;
                    PlayerActor->thinking.functions[0] = IgnoreActorInput;
                    countdown = 335;
                    for (i = 1; i < ActorCount; i++)
                        Actors[i]->flags &= ~ACTOR_AI_ENABLED;
                    PlayerActor->rotation->vy += GetDirection(
                        actor->position->vx - PlayerActor->position->vx,
                        actor->position->vz - PlayerActor->position->vz,
                        PlayerActor->rotation->vy);
                    actor->rotation->vy += GetDirection(
                        PlayerActor->position->vx - actor->position->vx,
                        PlayerActor->position->vz - actor->position->vz,
                        actor->rotation->vy);
                    InitCamera(actor);
                    CameraMode = CAMERA_FREEZE;
                    StopXaTrack();
                    LoadXaArchive(TrialNarrationPath, TrialNarrationTracks);
                    PlayXaTrack(SaveState->selected_character + TRIAL_NARRATION_ESPIONAGE_COMPLETE);
                }
                break;
            case TRIAL_OBJECTIVE_RECOVER:
                if (TrialItemCarriers[1] == PlayerActor &&
                    TrialItemCarriers[2] == TrialItemCarriers[1] &&
                    TrialItemCarriers[3] == TrialItemCarriers[2] && !dying) {
                    phase = TRIAL_MISSION_SUCCESS_DELAY;
                    countdown = 230;
                    CameraMode = CAMERA_FREEZE;
                    PlayerActor->thinking.functions[0] = IgnoreActorInput;
                    for (i = 1; i < ActorCount; i++)
                        Actors[i]->flags &= ~ACTOR_AI_ENABLED;
                }
                break;
            }
            if (!phase && !dying && (GameTick & 3) == 0 && XaPlaybackState == XA_STOPPED)
                PlayXaTrack(TrialThemeMusic[CurrentMap]);
        } else if (phase == TRIAL_MISSION_SUCCESS_DELAY) {
            if (PlayerActor->state == ACTOR_STATE_ATTACK)
                continue;
            switch (TrialMissionFlags & TRIAL_MISSION_OBJECTIVE_MASK) {
            case TRIAL_OBJECTIVE_ASSASSINATE:
                if (countdown == 170) {
                    StopXaTrack();
                    if ((unsigned int)((unsigned short)TrialMissionHeaderData.map - 10) >= 2) {
                        LoadXaArchive(TrialNarrationPath, TrialNarrationTracks);
                        PlayXaTrack(TRIAL_NARRATION_ASSASSINATE_COMPLETE);
                    }
                }
                break;
            case TRIAL_OBJECTIVE_ELIMINATE_ALL:
                if (countdown == 170) {
                    StopXaTrack();
                    if ((unsigned int)((unsigned short)TrialMissionHeaderData.map - 10) >= 2) {
                        LoadXaArchive(TrialNarrationPath, TrialNarrationTracks);
                        PlayXaTrack(TRIAL_NARRATION_ELIMINATE_ALL_COMPLETE);
                    }
                }
                break;
            case TRIAL_OBJECTIVE_RECOVER:
                if (countdown == 170) {
                    StopXaTrack();
                    LoadXaArchive(TrialNarrationPath, TrialNarrationTracks);
                    PlayXaTrack(SaveState->selected_character + TRIAL_NARRATION_RECOVER_COMPLETE);
                }
                break;
            }
            if (--countdown <= 0) {
                PadButtonMapping = GamePadButtonMapping;
                phase = TRIAL_MISSION_FADE_OUT;
                fade = 0;
            }
            result = 0;
        } else if (phase == TRIAL_MISSION_FAILURE) {
            if (PlayerActor->state == ACTOR_STATE_ATTACK)
                continue;
            if ((GameTick % 50 == 0 || (GameTick % 30 == 0 && rand() % 3 == 0)) &&
                countdown > 4 && alarm) {
                SoundEffectNote -= rand() % 4;
                PlaySoundEffect(106, 127);
                SoundEffectNote = SOUND_DEFAULT_NOTE;
            } else if (countdown == 130 && TrialMissionHeaderData.time_limit_seconds != 0 &&
                       TrialElapsedTicks >= TrialMissionHeaderData.time_limit_seconds * 30)
                PlayXaTrack(7);
            PadButtonMapping = GamePadButtonMapping;
            show_hud = 0;
            if (TrialMissionMode == TRIAL_MISSION_FROM_MENU) {
                if (--countdown <= 0) {
                    fade += 2;
                    countdown = 0;
                    if (fade >= 48)
                        fade = 48;
                    DrawPatternedScreenBlend(fade, 0, 2, 1);
                    if (fade == 48)
                        DrawTrialFailurePrompt();
                    if (pressed == 0x2000) {
                        phase = TRIAL_MISSION_FADE_OUT;
                        fade = 48;
                        PlaySoundEffect(2, 127);
                    } else if (pressed == 8) {
                        phase = TRIAL_MISSION_FADE_OUT;
                        fade = 48;
                        result = 0;
                        TrialSaveState()->mission_statistics.outcome = TRIAL_MISSION_RECORD_DISABLED;
                        PlaySoundEffect(3, 127);
                    }
                }
                if (countdown == 1) {
                    StopXaTrack();
                    PlayXaTrack(4);
                }
            } else if (--countdown <= 0) {
                phase = TRIAL_MISSION_FADE_OUT;
                fade = 0;
            }
        } else if (phase == TRIAL_MISSION_FADE_OUT) {
            fade += 8;
            if (fade >= 255) {
                fade = 255;
                phase = TRIAL_MISSION_FINISHED;
            }
            DrawPatternedScreenBlend(fade, 0, 2, 1);
            if (phase == TRIAL_MISSION_FINISHED)
                break;
        }
    }
    PresentFrame(0);
    PresentFrame(0);
    TrialSaveState()->mission_statistics.elapsed_time = TrialElapsedTicks;
    StopXaTrack();
    SetPadVibration(0, 0, 0, 0);
    InitTerrain(-1);
    ClearMapEffects(TrialMissionHeaderData.map);
    LoadMissionSound(SOUND_BANK_UNLOAD, -1);
    FreeTrialActorPatrols();
    CreateActor(-1, 0);
    FreeTrialMap();
    ResetEffectSystem(TrialMissionHeaderData.map);
    FreeMissionItems();
    LoadFilePack(0);
    LastAllocation = 0;
    if (TrialMissionMode == TRIAL_MISSION_FROM_EDITOR ||
        (TrialMissionMode == TRIAL_MISSION_FROM_MENU && !result))
        LoadMissionSound(0, 0);
    PadButtonMapping = GamePadButtonMapping;
    return result;
}
