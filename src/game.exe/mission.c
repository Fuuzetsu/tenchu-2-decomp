#include "mission.h"
#include "actor_ai.h"
#include "actor_damage.h"
#include "audio.h"
#include "file.h"
#include "hud.h"
#include "item.h"
#include "map_model.h"
#include "memory.h"
#include "model_draw.h"
#include "save_state.h"

void *memset(void *destination, int value, unsigned int size);
void *memcpy(void *destination, const void *source, unsigned int size);
int sprintf(char *destination, const char *format, ...);
int abs(int value);
int rand(void);

short RunMission(void)
{
    char path[128];
    SVECTOR point;
    short pause_history[32];
    RECT pixel_rect;
    GsIMAGE pause_image;
    short pixel;
    unsigned long *pause_data;
    int finish_tick, reset_ticks;
    int i, j, outcome, ending, pause_mode;
    unsigned int buttons, previous_buttons;
    short *parameters;
    Actor *actor;
    VECTOR *direction;
    short *pixels, *palette;
    int carried_flags;

    SaveState->game_flags &= ~GAME_FLAG_POWER_ATTACK;
    MissionStats->outcome = MISSION_RESULT_PENDING;
    PrepareMissionArea();
    ShowMissionLoading(0);
    LoadModule(MissionDataModulePath);
    ShowMissionLoading(1);
    pause_mode = 0;
    LoadMapTextures(CurrentMap);
    ShowMissionLoading(2);
    LoadTimBundle(LoadFile(MissionWeaponArchivePath));
    ShowMissionLoading(3);
    LoadMissionSound(CurrentCharacter, CurrentMap);
    SetMasterVolume(0);
    ShowMissionLoading(4);
    sprintf(path, MissionPackFormat, MissionPackDirectory,
            MissionPackPrefixes[CurrentCharacter], CurrentMap);
    LoadFilePack(path);
    ShowMissionLoading(5);
    InitMissionEquipment();
    ShowMissionLoading(6);
    InitEffects(CurrentMap);
    ShowMissionLoading(7);
    InitMissionItems();
    InitHud();
    InitMapEffects(CurrentMap);
    ShowMissionLoading(8);
    LoadMotion(CurrentCharacter, CurrentMap);
    ShowMissionLoading(-1);
    SetMasterVolume(-1);
    reset_ticks = 0;
    if (SaveState->carried_inventory[ITEM_GRAPPLE] == 0) {
        if (SelectMissionEquipment() != 0) {
            outcome = MISSION_RESULT_ABANDONED;
            goto cleanup;
        }
        if (CurrentMap > 1) {
            for (i = 0; i < 9;)
                ShowMissionLoading(i++);
        }
        ShowMissionLoading(-1);
    }
    if (CurrentCharacter == 0 && CurrentSequence > 93)
        ActorDefinitions[0].weapon = 0x1000;
    if (CurrentCharacter == 2) {
        if (CurrentMap >= 14)
            ActorDefinitions[2].model_name = TatsumaruLateModel;
        else if (CurrentMap > 11)
            ActorDefinitions[2].model_name = TatsumaruMapTwelveModel;
    }
    if (SaveState->equipment_flags & 2) {
        ActorDefinitions[CurrentCharacter].skill = 5;
        switch (CurrentCharacter) {
        case 0:
            ActorDefinitions[0].model_name = RikimaruArmoredModel;
            break;
        case 1:
            ActorDefinitions[1].model_name = AyameArmoredModel;
            break;
        case 2:
            ActorDefinitions[2].model_name =
                (unsigned int)((unsigned short)CurrentMap - 12) < 2 ?
                TatsumaruArmoredMapTwelveModel : TatsumaruArmoredModel;
            break;
        }
    }
    pause_data = LoadFile(PauseImagePath);
    InitTerrain(CurrentMap);
    LoadActorResources();
    LoadMissionActors(CurrentCharacter, CurrentMap);
    LoadMissionMap(CurrentMap);
    LoadXaArchive(MissionMusicPath, MissionMusicTracks);
    UpdateMissionScenario(0);
    if (CurrentMap == 12) {
        StealthEvent *events = TatsumaruMapTwelveStealthEvents;
        for (i = 6; i >= 0; i--)
            StealthEventTables[2][i] = events;
    }
    if (SaveState->carried_health != 0) {
        PlayerActor->health = SaveState->carried_health;
        if (SaveState->equipment_flags & 4)
            PlayerActor->flags |= ACTOR_POISONED;
        if ((SaveState->equipment_flags & 1) || SaveState->difficulty_option == 0) {
            PlayerActor->state = ACTOR_STATE_READY;
            UpdateMotion(&PlayerActor->motion, 0x100);
            SetActorWeapon(PlayerActor, WEAPON_DRAW);
        }
    }
    memcpy(PlayerActor->inventory, SaveState->carried_inventory, 21);
    PlayerActor->selected = SaveState->carried_selected_item;
    GameTick = 0;
    InitCamera(PlayerActor);
    RefreshActorItemSelection(PlayerActor);
    for (i = 0; i < ActorCount; i++) {
        actor = Actors[i];
        if (actor != PlayerActor && (actor->kind & 0x5e) != 0x5e &&
            !(actor->kind & 0x80) &&
            GetHorizontalDistance(actor->position, PlayerActor->position) > (ModelDepthLimit << 4)) {
            SetActorCollision(actor, 0);
            actor->flags |= ACTOR_SUSPENDED;
        }
    }
    memset(MissionTargets, 0, sizeof(MissionTargets));
    MissionTargets[0] = PlayerActor;
    MissionStats->objective = SequenceRecords[CurrentSequence].kind & 15;
    parameters = SequenceRecords[CurrentSequence].parameters;
    for (i = 0; i < ActorCount; i++) {
        Actor *population_actor = Actors[i];
        if (population_actor->health < 0)
            continue;
        if ((unsigned int)(MissionStats->objective - MISSION_OBJECTIVE_WEAKEN) < 2) {
            if (SequenceRecords[CurrentSequence].parameters[0] != 0 &&
                population_actor->kind == SequenceRecords[CurrentSequence].parameters[0])
                MissionTargets[0] = population_actor;
            if (SequenceRecords[CurrentSequence].parameters[1] != 0 &&
                Actors[i]->kind == SequenceRecords[CurrentSequence].parameters[1])
                MissionTargets[1] = Actors[i];
            if (SequenceRecords[CurrentSequence].parameters[2] != 0 &&
                Actors[i]->kind == SequenceRecords[CurrentSequence].parameters[2])
                MissionTargets[2] = Actors[i];
            population_actor = Actors[i];
        }
        switch (population_actor->kind & 0xf0) {
        case 0:
            if (population_actor->kind == CurrentCharacter)
                break;
        case 0xe0:
        case 0xf0:
            if (MissionStats->objective != MISSION_OBJECTIVE_WEAKEN)
                MissionStats->bosses++;
            break;
        case 0x10:
        case 0x60:
            MissionStats->civilians++;
            break;
        case ACTOR_KIND_GROUP_ANIMAL:
        case 0x80:
        case 0x90:
            break;
        default:
            MissionStats->guards++;
            break;
        }
    }
    ResetPadActuators();
    if ((SaveState->game_flags & GAME_FLAG_ALL_GRAND_MASTERS) && ReadPadPorts() == 0x4f40)
        SaveState->game_flags |= GAME_FLAG_SHOW_DAMAGE;
    VSync(0);
    switch (SaveState->control_type) {
    case 0:
        PadButtonMapping = GamePadButtonMapping;
        break;
    case 1:
        PadButtonMapping = GamePadButtonMapping1;
        break;
    case 2:
        PadButtonMapping = GamePadButtonMapping2;
        break;
    case 3:
        PadButtonMapping = GamePadButtonMapping3;
        break;
    }
    ending = 0;
    outcome = MISSION_RESULT_PENDING;
    StoryDamage = 0;
    StoryState = 0;
    GameTick = 0;
    for (;;) {
        /* Retail leaves the first previous-buttons value and history uninitialised. */
        previous_buttons = buttons;
        buttons = ReadPadPorts();
        if (outcome != 0)
            buttons = 0;
        UpdateAmbientSound();
        UpdateCamera();
        UpdateAndDrawActors();
        DrawMap();
        if (ending == 0 || ending > 20) {
            UpdateItems();
            DrawHud();
            UpdateMissionScenario(1);
        }
        DrawEffects();
        if (buttons == (unsigned int)-1)
            buttons = 8;
        if (buttons != 9)
            reset_ticks = 0;
        else {
            buttons = 0;
            if (++reset_ticks > 59) {
                ending = 100;
                outcome = MISSION_RESULT_ABANDONED;
                pause_mode = 0;
            }
        }
        if (!pause_mode && (buttons & 1) && !(buttons & 0x400))
            DrawMissionMap(PlayerActor);
        if (!(previous_buttons & 8) && (buttons & 8)) {
            pause_mode = 1;
            PlaySoundEffect(-1, -1);
            VSync(0);
            PlayActorSound(0, 0);
            SetPadVibration(0, 0, 0, 0);
        }
        if (pause_mode) {
            GsGetTimInfo(pause_data + 1, &pause_image);
            pixels = (short *)pause_image.pixel;
            palette = (short *)pause_image.clut;
            i = 0;
            j = 0;
            while (j < pause_image.ph) {
                pixel = palette[(pixels[j * pause_image.pw + (i >> 2)] >> ((i & 3) * 4)) & 15];
                if (pixel) {
                    pixel_rect.x = (short)(i + 160) - pause_image.pw * 2;
                    pixel_rect.y = ((short)j - ((pause_image.ph >> 1) - 120)) + (1 - DrawingPage) * 240;
                    pixel_rect.w = 1;
                    pixel_rect.h = 1;
                    LoadImage(&pixel_rect, (unsigned long *)&pixel);
                }
                if (++i >= pause_image.pw * 4) {
                    i = 0;
                    j++;
                }
            }
            DrawSync(0);
            if (pause_mode == 1) {
                VSync(30);
                SetMasterVolume(0);
                pause_mode = 2;
            }
            buttons = -1;
            while (pause_mode) {
                VSync(2);
                previous_buttons = buttons;
                buttons = ReadPadPorts();
                if (buttons == (unsigned int)-1)
                    buttons = 0;
                if (previous_buttons != buttons && PlayerActor->health != 0) {
                    for (i = 29; i > 0; i--)
                        pause_history[i] = pause_history[i - 1];
                    pause_history[0] = buttons;
                    if (!(SaveState->game_flags & GAME_FLAG_POWER_ATTACK)) {
                        for (i = 0; i < 11; i++) {
                            if (PauseHealingCommand[i] != pause_history[i])
                                break;
                        }
                        if (i == 11) {
                            previous_buttons = 0;
                            PlayerActor->health = PlayerActor->max_health;
                            buttons = 8;
                            MissionStats->detections++;
                        }
                    }
                    for (i = 0; i < 26; i++) {
                        if (PausePowerCommand[i] != pause_history[i])
                            break;
                    }
                    if (i == 26) {
                        previous_buttons = 0;
                        buttons = 8;
                        SaveState->game_flags |= GAME_FLAG_POWER_ATTACK;
                    }
                }
                if (!(previous_buttons & 9) && buttons && (buttons & 8)) {
                    pause_mode = 0;
                    SetMasterVolume(-1);
                    PlayActorSound(0, 1);
                }
            }
        }
        if (SaveState->game_flags & GAME_FLAG_SHOW_DAMAGE)
            DrawHudNumber(StoryDamage, 150, -100, 2);
        PresentFrame(2);
        UpdateActorActivation();
        ComputeActorCollisions();
        if (ending > 0) {
            if (outcome == MISSION_RESULT_DETECTED &&
                GameTick % 30 == 0 && rand() % 3 == 0) {
                SoundEffectNote -= rand() % 4;
                PlaySoundEffect(47, 127);
                SoundEffectNote = SOUND_DEFAULT_NOTE;
            }
            i = 0;
            if (outcome >= 0)
                i = ((SequenceRecords[(short)SequenceRecords[CurrentSequence].next].kind &
                      0xf0) == 0x40) << 4;
            if (--ending <= i)
                break;
            if (ending < 64) {
                DrawPatternedScreenBlend((64 - ending) * 4, 0, 2, 0);
                SetMasterVolume(ending * 2);
            }
            continue;
        }
        if (PlayerActor->health == 0 || GameTick > 178200) {
            if (PlayerActor->motion.loop != 0)
                outcome = MISSION_RESULT_FAILED;
        } else {
            switch (MissionStats->objective) {
            case MISSION_OBJECTIVE_ELIMINATE_UNSEEN:
                if (parameters[0] <= (short)MissionStats->killed)
                    outcome = MISSION_RESULT_KILL_COUNT;
            case MISSION_OBJECTIVE_REACH_UNSEEN:
                if (MissionStats->detections != 0) {
                    Actor *spotter = PlayerSpotter;
                    outcome = MISSION_RESULT_DETECTED;
                    direction = GetVectorDifference(spotter->position, PlayerActor->position);
                    spotter->rotation->vy += GetDirection(direction->vx, direction->vz,
                                                         spotter->rotation->vy);
                    InitCamera(spotter);
                }
                if (MissionStats->objective == MISSION_OBJECTIVE_ELIMINATE_UNSEEN)
                    break;
                /* Reaching the destination below can replace the detected result. */
            case MISSION_OBJECTIVE_REACH:
                if (PlayerActor->state != ACTOR_STATE_WATER) {
                    point.vx = PlayerActor->position->vx / 1000;
                    point.vy = PlayerActor->position->vy / 1000;
                    point.vz = PlayerActor->position->vz / 1000;
                    if (abs(point.vy - parameters[1]) < 3 &&
                        abs(point.vx - parameters[0]) <= parameters[3] &&
                        abs(point.vz - parameters[2]) <= parameters[3])
                        outcome = MISSION_RESULT_REACHED;
                }
                break;
            case MISSION_OBJECTIVE_WEAKEN:
                if (MissionTargets[0]->health < MissionTargets[0]->max_health / 2)
                    outcome = MISSION_RESULT_WEAKENED;
                break;
            case MISSION_OBJECTIVE_DEFEAT:
                j = 0;
                for (i = 0; i < 3; i++) {
                    if (MissionTargets[i] && MissionTargets[i]->health != 0)
                        j++;
                }
                if (j == 0)
                    outcome = MISSION_RESULT_DEFEATED;
                break;
            case MISSION_OBJECTIVE_ELIMINATE_ALL:
                if (MissionStats->bosses + MissionStats->guards <= MissionStats->killed)
                    outcome = MISSION_RESULT_ELIMINATED;
                break;
            }
        }
        if (MapStreamingBusy == 0 && XaPlaybackState == XA_STOPPED && PlayerActor->health != 0) {
            if ((unsigned int)(MissionStats->objective - MISSION_OBJECTIVE_WEAKEN) < 2) {
                switch (MissionTargets[0]->kind) {
                case 0xef:
                case 0xf2:
                case 0xf9:
                    PlayXaTrack(10);
                    break;
                default:
                    PlayXaTrack(9);
                    break;
                }
            } else if (GameTick % 150 == 0 && CurrentMap != 0 &&
                       MissionMusicRadar != ActorRadarValue) {
                MissionMusicRadar = ActorRadarValue;
                if (ActorRadarValue == ACTOR_RADAR_COMBAT)
                    PlayXaTrack(8);
                else if (ActorRadarValue == ACTOR_RADAR_ALERTED)
                    PlayXaTrack(6);
            }
        }
        if (GameTick % 30 == 0 && ActorRadarValue == ACTOR_RADAR_SUSPICIOUS) {
            PlayActorSound(0, 8);
            RumbleActor(PlayerActor, 3, 1);
        }
        if (outcome != 0 && PlayerActor->state != ACTOR_STATE_ATTACK) {
            if (outcome < 1) {
                if (outcome == MISSION_RESULT_DETECTED)
                    ending = 200;
                else
                    ending = SequenceRecords[CurrentSequence].failure != 0 ? 100 : 300;
            } else
                ending = 100;
            MissionStats->outcome = outcome;
            finish_tick = GameTick;
            PlayerActor->thinking.functions[0] = IgnoreActorInput;
            for (i = 0; i < ActorCount; i++)
                Actors[i]->flags &= ~0x10;
        }
    }
    if (FileReadState != -1) {
        while (PollFileRead() == 0)
            VSync(0);
    }
    if (PlayerActor->health == 0)
        outcome = MISSION_RESULT_FAILED;
    /* The sixty-tick reset path reaches here without assigning finish_tick. */
    SaveState->random_seed += finish_tick / 30;
    SaveState->carried_health = PlayerActor->health;
    carried_flags = ((PlayerActor->flags >> 6) & 1) |
                    (SaveState->equipment_flags & 0x82);
    if (PlayerActor->flags & ACTOR_POISONED)
        carried_flags |= 4;
    SaveState->equipment_flags = carried_flags;
    memcpy(SaveState->carried_inventory, PlayerActor->inventory, 21);
    SaveState->carried_selected_item = PlayerActor->selected;
    MissionStats->elapsed_time += finish_tick / 30 * 10 + finish_tick % 30 / 3;
cleanup:
    ResetPadPorts();
    ClearMapEffects(CurrentMap);
    LoadMissionSound(-1, -1);
    CreateActor(-1, 0);
    FreeMap();
    ResetEffectSystem(CurrentMap);
    FreeMissionItems();
    LastAllocation = 0;
    PadButtonMapping = GamePadButtonMapping;
    StopXaTrack();
    SaveState->game_flags &= ~GAME_FLAG_SHOW_DAMAGE;
    return outcome;
}
