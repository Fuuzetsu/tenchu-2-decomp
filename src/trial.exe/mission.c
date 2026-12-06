#include "trial_mission.h"
#include "mission.h"
#include "audio.h"
#include "executable.h"
#include "item.h"
#include "memory.h"
#include "menu.h"
#include "model_draw.h"
#include "save_state.h"
#include "screen_effect.h"
#include "texture_effect.h"
#include "trial_item.h"

void *memset(void *destination, int value, unsigned int size);
int sprintf(char *destination, const char *format, ...);
int abs(int value);
int rand(void);

/* Remember consumed event totals in their original four-halfword order. */
typedef struct TrialTimeEvents {
    short detections, innocents, combat_kills, stealth_kills;
} TrialTimeEvents;

enum {
    TRIAL_RESET_HOLD_COUNT = 60,
    TRIAL_OBJECTIVE_RADIUS = 1800,
    TRIAL_OBJECTIVE_LEVEL_SCALE = 1000,
    TRIAL_FALL_FAILURE_Y = 9000,
    TRIAL_FAILURE_DELAY = 100,
    TRIAL_DETECTED_DELAY = 180,
    TRIAL_TIMEOUT_DELAY = 130,
    TRIAL_PROTECTION_INTRO_TICKS = 200,
    TRIAL_COMPLETION_NARRATION_TICKS = 170,
    TRIAL_FAILURE_SHADE = 48,
    TRIAL_SCREEN_FADE_STEP = 8,
    TRIAL_SCREEN_BLACK = 255
};

/* Menu play retries unless the run succeeds or the player leaves its failure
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
    TrialTimeEvents previous_events;
    PadButtonMap *saved_mapping;
    int buttons, previous_buttons, pressed;
    short paused, result = TRIAL_MISSION_RETRY, show_hud, quit = 0;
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
    countdown = TRIAL_PROTECTION_INTRO_TICKS;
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
    if (CurrentMap == TRIAL_MAP_MOUNTAIN) {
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
        scroll->delay = 0;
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
    memset(&previous_events, 0, sizeof(previous_events));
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
        if (phase != TRIAL_MISSION_ACTIVE && !TerrainEffectsDisabled && !quit)
            TerrainEffectsDisabled = 1;
        UpdateCamera();
        UpdateAndDrawActors();
        DrawTrialTerrain();
        UpdateItems();
        DrawEffects();
        if (show_hud)
            DrawTrialMissionHud();
        else {
            /* DrawTrialMissionTimer draws the notice again. Keep both calls
             * here; the failure prompt can draw it a third time below. */
            DrawTrialTimeNotice();
            DrawTrialMissionTimer();
        }
        if (phase == TRIAL_MISSION_ACTIVE) {
            if ((pressed & PAD_START) &&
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
                    if (buttons == (PAD_SELECT | PAD_START)) {
                        if (++reset_ticks >= TRIAL_RESET_HOLD_COUNT) {
                            StopXaTrack();
                            LaunchExecutable(MenuExecutablePath, 0);
                        }
                    } else
                        reset_ticks = 0;
                    if ((pressed & PAD_START) || pressed == MENU_BUTTON_CANCEL) {
                        if (pressed == MENU_BUTTON_CANCEL) {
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
        if (buttons == (PAD_SELECT | PAD_START)) {
            if (++reset_ticks >= TRIAL_RESET_HOLD_COUNT) {
                StopXaTrack();
                LaunchExecutable(MenuExecutablePath, 0);
            }
        } else
            reset_ticks = 0;
        UpdateActorActivation();
        ComputeActorCollisions();
        if (phase == TRIAL_MISSION_ACTIVE) {
            CountTrialRemainingEnemies(0);
            /* Consume only the first changed category, in this priority order.
             * Multiple new events in one category still apply one adjustment. */
            if (previous_events.innocents < SaveState->mission_statistics.innocents) {
                GameTick += TRIAL_TIME_INNOCENT_PENALTY;
                previous_events.innocents = SaveState->mission_statistics.innocents;
                ShowTrialTimeNotice(TRIAL_NOTICE_INNOCENT_KILLED);
            } else if (previous_events.combat_kills < SaveState->mission_statistics.combat_kills) {
                GameTick -= TRIAL_TIME_COMBAT_BONUS;
                previous_events.combat_kills = SaveState->mission_statistics.combat_kills;
                ShowTrialTimeNotice(TRIAL_NOTICE_COMBAT_KILL);
            } else if (previous_events.stealth_kills < SaveState->mission_statistics.stealth_kills) {
                GameTick -= TRIAL_TIME_STEALTH_BONUS;
                previous_events.stealth_kills = SaveState->mission_statistics.stealth_kills;
                ShowTrialTimeNotice(TRIAL_NOTICE_STEALTH_KILL);
            } else if (previous_events.detections < SaveState->mission_statistics.detections) {
                if (TrialMissionFlags & TRIAL_MISSION_REQUIRE_STEALTH) {
                    actor = PlayerSpotter;
                    PlayerActor->thinking.functions[0] = IgnoreActorInput;
                    for (i = 1; i < ActorCount; i++)
                        Actors[i]->flags &= ~ACTOR_AI_ENABLED;
                    phase = TRIAL_MISSION_FAILURE;
                    countdown = TRIAL_DETECTED_DELAY;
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
                GameTick += TRIAL_TIME_DETECTION_PENALTY;
                previous_events.detections = SaveState->mission_statistics.detections;
                ShowTrialTimeNotice(TRIAL_NOTICE_DETECTED);
            }
            if (GameTick < 0) {
                GameTick = 0;
                TrialElapsedTicks = 0;
            } else if (!dying)
                TrialElapsedTicks = GameTick;
            player = PlayerActor;
            if (player->health != 0) {
                /* The global ceiling is strict; a configured limit is inclusive. */
                if (GameTick > TRIAL_MISSION_MAX_TICKS ||
                    (TrialMissionHeaderData.time_limit_seconds != 0 &&
                     GameTick >= TrialMissionHeaderData.time_limit_seconds * TRIAL_TICKS_PER_SECOND))
                    goto time_expired;
            } else {
                if (dying)
                    StopTrialActorThinking();
                if (PlayerActor->motion.loop == MOTION_LOOP_CORPSE) {
                    phase = TRIAL_MISSION_FAILURE;
                    StopXaTrack();
                    fade = 0;
                    countdown = TRIAL_FAILURE_DELAY;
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
                countdown = TRIAL_TIMEOUT_DELAY;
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
                countdown = TRIAL_FAILURE_DELAY;
            }
            if (phase == TRIAL_MISSION_ACTIVE && (!(PlayerActor->flags & ACTOR_AIRBORNE) ||
                           PlayerActor->state == ACTOR_STATE_LEDGE))
                goto objectives;
            if (phase != TRIAL_MISSION_ACTIVE)
                CountTrialRemainingEnemies(1);
            continue;
objectives:
            switch (TrialMissionFlags & TRIAL_MISSION_OBJECTIVE_MASK) {
            case TRIAL_OBJECTIVE_REACH:
                if (PlayerActor->terrain.height == -(short)PlayerActor->height ||
                    PlayerActor->state == ACTOR_STATE_HURT)
                    break;
                actor = Actors[1];
                if (abs(actor->position->vx - PlayerActor->position->vx) < TRIAL_OBJECTIVE_RADIUS &&
                    abs(actor->position->vz - PlayerActor->position->vz) < TRIAL_OBJECTIVE_RADIUS &&
                    actor->position->vy / TRIAL_OBJECTIVE_LEVEL_SCALE ==
                        PlayerActor->position->vy / TRIAL_OBJECTIVE_LEVEL_SCALE) {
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
                if (actor->position->vy > TRIAL_FALL_FAILURE_Y || actor->health == 0) {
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
                        countdown = TRIAL_FAILURE_DELAY;
                    }
                    dying = 1;
                } else if (abs(actor->position->vx - Actors[2]->position->vx) < TRIAL_OBJECTIVE_RADIUS &&
                           abs(actor->position->vz - Actors[2]->position->vz) < TRIAL_OBJECTIVE_RADIUS &&
                           actor->position->vy / TRIAL_OBJECTIVE_LEVEL_SCALE ==
                               Actors[2]->position->vy / TRIAL_OBJECTIVE_LEVEL_SCALE &&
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
                    (actor->position->vy > TRIAL_FALL_FAILURE_Y || actor->health == 0)) {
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
                    if (countdown == TRIAL_PROTECTION_INTRO_TICKS) {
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
                    if (abs(actor->position->vx - PlayerActor->position->vx) < TRIAL_OBJECTIVE_RADIUS &&
                        abs(actor->position->vz - PlayerActor->position->vz) < TRIAL_OBJECTIVE_RADIUS &&
                        actor->position->vy / TRIAL_OBJECTIVE_LEVEL_SCALE ==
                            PlayerActor->position->vy / TRIAL_OBJECTIVE_LEVEL_SCALE &&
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
                } else if (abs(actor->position->vx - Actors[2]->position->vx) < TRIAL_OBJECTIVE_RADIUS &&
                           abs(actor->position->vz - Actors[2]->position->vz) < TRIAL_OBJECTIVE_RADIUS &&
                           actor->position->vy / TRIAL_OBJECTIVE_LEVEL_SCALE ==
                               Actors[2]->position->vy / TRIAL_OBJECTIVE_LEVEL_SCALE &&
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
                if (abs(actor->position->vx - PlayerActor->position->vx) < TRIAL_OBJECTIVE_RADIUS &&
                    abs(actor->position->vz - PlayerActor->position->vz) < TRIAL_OBJECTIVE_RADIUS &&
                    actor->position->vy / TRIAL_OBJECTIVE_LEVEL_SCALE ==
                        PlayerActor->position->vy / TRIAL_OBJECTIVE_LEVEL_SCALE &&
                    !dying && TrialItemCarriers[TRIAL_CARRIER_DOCUMENT] == PlayerActor) {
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
                if (TrialItemCarriers[TRIAL_CARRIER_SCROLL_1] == PlayerActor &&
                    TrialItemCarriers[TRIAL_CARRIER_SCROLL_2] ==
                        TrialItemCarriers[TRIAL_CARRIER_SCROLL_1] &&
                    TrialItemCarriers[TRIAL_CARRIER_SCROLL_3] ==
                        TrialItemCarriers[TRIAL_CARRIER_SCROLL_2] && !dying) {
                    phase = TRIAL_MISSION_SUCCESS_DELAY;
                    countdown = 230;
                    CameraMode = CAMERA_FREEZE;
                    PlayerActor->thinking.functions[0] = IgnoreActorInput;
                    for (i = 1; i < ActorCount; i++)
                        Actors[i]->flags &= ~ACTOR_AI_ENABLED;
                }
                break;
            }
            if (phase == TRIAL_MISSION_ACTIVE && !dying &&
                (GameTick & 3) == 0 && XaPlaybackState == XA_STOPPED)
                PlayXaTrack(TrialThemeMusic[CurrentMap]);
        } else if (phase == TRIAL_MISSION_SUCCESS_DELAY) {
            if (PlayerActor->state == ACTOR_STATE_ATTACK)
                continue;
            switch (TrialMissionFlags & TRIAL_MISSION_OBJECTIVE_MASK) {
            case TRIAL_OBJECTIVE_ASSASSINATE:
                if (countdown == TRIAL_COMPLETION_NARRATION_TICKS) {
                    StopXaTrack();
                    if ((unsigned int)((unsigned short)TrialMissionHeaderData.map - TRIAL_MAP_WESTERN_CASTLE)
                            >= TRIAL_MAP_COUNT - TRIAL_MAP_WESTERN_CASTLE) {
                        LoadXaArchive(TrialNarrationPath, TrialNarrationTracks);
                        PlayXaTrack(TRIAL_NARRATION_ASSASSINATE_COMPLETE);
                    }
                }
                break;
            case TRIAL_OBJECTIVE_ELIMINATE_ALL:
                if (countdown == TRIAL_COMPLETION_NARRATION_TICKS) {
                    StopXaTrack();
                    if ((unsigned int)((unsigned short)TrialMissionHeaderData.map - TRIAL_MAP_WESTERN_CASTLE)
                            >= TRIAL_MAP_COUNT - TRIAL_MAP_WESTERN_CASTLE) {
                        LoadXaArchive(TrialNarrationPath, TrialNarrationTracks);
                        PlayXaTrack(TRIAL_NARRATION_ELIMINATE_ALL_COMPLETE);
                    }
                }
                break;
            case TRIAL_OBJECTIVE_RECOVER:
                if (countdown == TRIAL_COMPLETION_NARRATION_TICKS) {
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
            result = TRIAL_MISSION_SHOW_RESULTS;
        } else if (phase == TRIAL_MISSION_FAILURE) {
            if (PlayerActor->state == ACTOR_STATE_ATTACK)
                continue;
            if ((GameTick % 50 == 0 || (GameTick % 30 == 0 && rand() % 3 == 0)) &&
                countdown > 4 && alarm) {
                SoundEffectNote -= rand() % 4;
                PlaySoundEffect(106, 127);
                SoundEffectNote = SOUND_DEFAULT_NOTE;
            } else if (countdown == TRIAL_TIMEOUT_DELAY &&
                       TrialMissionHeaderData.time_limit_seconds != 0 &&
                       TrialElapsedTicks >=
                           TrialMissionHeaderData.time_limit_seconds * TRIAL_TICKS_PER_SECOND)
                PlayXaTrack(7);
            PadButtonMapping = GamePadButtonMapping;
            show_hud = 0;
            if (TrialMissionMode == TRIAL_MISSION_FROM_MENU) {
                if (--countdown <= 0) {
                    fade += 2;
                    countdown = 0;
                    if (fade >= TRIAL_FAILURE_SHADE)
                        fade = TRIAL_FAILURE_SHADE;
                    DrawPatternedScreenBlend(fade, SCREEN_BLEND_UNIFORM, 2, 1);
                    if (fade == TRIAL_FAILURE_SHADE)
                        DrawTrialFailurePrompt();
                    if (pressed == MENU_BUTTON_CONFIRM) {
                        phase = TRIAL_MISSION_FADE_OUT;
                        fade = TRIAL_FAILURE_SHADE;
                        PlaySoundEffect(2, 127);
                    } else if (pressed == PAD_START) {
                        phase = TRIAL_MISSION_FADE_OUT;
                        fade = TRIAL_FAILURE_SHADE;
                        result = TRIAL_MISSION_SHOW_RESULTS;
                        SaveState->mission_statistics.outcome = TRIAL_MISSION_RECORD_DISABLED;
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
            fade += TRIAL_SCREEN_FADE_STEP;
            if (fade >= TRIAL_SCREEN_BLACK) {
                fade = TRIAL_SCREEN_BLACK;
                phase = TRIAL_MISSION_FINISHED;
            }
            DrawPatternedScreenBlend(fade, SCREEN_BLEND_UNIFORM, 2, 1);
            if (phase == TRIAL_MISSION_FINISHED)
                break;
        }
    }
    PresentFrame(0);
    PresentFrame(0);
    SaveState->mission_statistics.elapsed_time = TrialElapsedTicks;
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
