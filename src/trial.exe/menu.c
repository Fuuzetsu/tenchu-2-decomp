#include "trial_menu.h"
#include "menu_card.h"
#include "trial_mission.h"
#include "pad.h"
#include "memory.h"

int abs(int value);
int sprintf(char *destination, const char *format, ...);
char *strcpy(char *destination, const char *source);
char *strncpy(char *destination, const char *source, unsigned int count);
extern char DeathMusicTracks[];

/* The menu edits the 128-byte settings slice inside the complete mission. */
static inline TrialMenuMissionSettings *MissionSettings(TrialEditorMission *mission)
{
    return (TrialMenuMissionSettings *)&mission->header.file_id;
}

/* This complete menu dispatcher also commits settings and launches missions.
 * Page bodies, presentation and card/device work have their own boundaries. */
int RunTrialMenu(int entry_mode)
{
    char path[64];
    unsigned long *image;
    int result, fade, objective_changed;

    TrialMenuPressedInput = 0;
    TrialMenuPreviousInput = 0;
    TrialMenuInput = 0;
    TrialMenuEntryMode = entry_mode;
    objective_changed = 0;
    if (entry_mode == 3) {
        if (MissionStats->outcome == TRIAL_MISSION_RECORD_DISABLED)
            TrialMenuEntryMode = 8;
        else if (TrialMenuRecordIndex >= 0) {
            LoadXaArchive(TrialMenuMusicPath, DeathMusicTracks);
            PlayXaTrack(3);
            TrialMenuEntryMode = 9;
            FillTrialMenuSpaces(TrialMenuName, 64);
            strncpy(TrialMenuName, TrialMenuInitialName, 8);
            TrialMenuNameSprite = *GetTrialMenuSprite(23);
            TrialMenuNameSprite.y = -88;
            TrialMenuNameSprite.x = 0;
            TrialMenuNameLength = 8;
            TrialMenuNameSprite.attribute |= 0x40000000;
        }
    } else if (entry_mode == 0) {
        LoadXaArchive(TrialMenuMusicPath, DeathMusicTracks);
        PlayXaTrack(2);
    }
    TrialMenuEntryHook(1);
    TrialMenuInitializePage = 1;
    fade = -248;
    if (TrialMenuEntryMode != 16) {
        TrialMenuPage = TrialMenuEntryMode;
        TrialMenuPageResult = 0;
        TrialMenuNextPage = 0;
        TrialMenuPreviousPage = 0;
    }
    InitTrialMenuPage(TrialMenuPage);
    for (;;) {
        TrialMenuPreviousInput = TrialMenuInput;
        TrialMenuInput = ReadPadPorts();
        if ((short)TrialMenuInput == -1) {
            TrialMenuPressedInput = 0;
            TrialMenuInput = 0;
            TrialMenuPreviousInput = 0;
        } else if (TrialMenuInput & 1) {
            if ((TrialMenuInput & 8) &&
                !(MenuCardFlags[0] & (MENU_CARD_ACCEPT_PENDING | MENU_CARD_READ_PENDING | MENU_CARD_WRITE_PENDING)) &&
                !(MenuCardFlags[1] & (MENU_CARD_ACCEPT_PENDING | MENU_CARD_READ_PENDING | MENU_CARD_WRITE_PENDING)) &&
                TrialMenuExitHeldTicks++ >= 61) {
                result = -1;
                StopXaTrack();
                break;
            }
            TrialMenuInput &= ~8;
        } else if ((short)TrialMenuPreviousInput == (short)TrialMenuInput) {
            TrialMenuExitHeldTicks = 0;
            TrialMenuRepeatTicks++;
        } else {
            TrialMenuRepeatTicks = 0;
            TrialMenuExitHeldTicks = 0;
        }
        if (fade)
            TrialMenuInput = 0;
        if (TrialMenuRepeatTicks >= 9) {
            TrialMenuRepeatTicks = 0;
            TrialMenuPressedInput = TrialMenuInput & (~TrialMenuPreviousInput | 0xcf0);
        } else {
            TrialMenuPressedInput = TrialMenuInput & ~TrialMenuPreviousInput;
        }
        switch (TrialMenuPage) {
        case TRIAL_MENU_TITLE: TrialMenuPageResult = UpdateTrialTitleMenu(); break;
        case TRIAL_MENU_PLAY_LIST: TrialMenuPageResult = UpdateTrialMissionPlayList(); break;
        case TRIAL_MENU_EDIT_LIST: TrialMenuPageResult = UpdateTrialMissionEditList(); break;
        case TRIAL_MENU_BRIEFING:
            if (TrialMenuNextPage != TRIAL_MENU_START_MISSION)
                TrialMenuPageResult = UpdateTrialBriefingPage(0);
            else
                TrialMenuPageResult = UpdateTrialBriefingPage(1);
            break;
        case TRIAL_MENU_RESULTS: TrialMenuPageResult = UpdateTrialResults(); break;
        case TRIAL_MENU_MISSION_SETTINGS: TrialMenuPageResult = UpdateTrialMissionSettings(); break;
        case TRIAL_MENU_NAME_ENTRY: TrialMenuPageResult = UpdateTrialNameEntry(); break;
        case TRIAL_MENU_SAVE_LIST: TrialMenuPageResult = UpdateTrialMissionSaveList(0); break;
        case TRIAL_MENU_RESULTS_SAVE: TrialMenuPageResult = UpdateTrialResultsSave(); break;
        case TRIAL_MENU_RECORD_NAME: TrialMenuPageResult = UpdateTrialRecordName(); break;
        }
        if (!fade) {
            if (TrialMenuPageResult == TRIAL_MENU_RETURN_PREVIOUS)
                TrialMenuPageResult = TrialMenuPreviousPage;
            TrialMenuNextPage = TrialMenuPageResult;
            if (TrialMenuPage != TrialMenuPageResult) {
                TrialMenuSwitchPending = 1;
                /* Do not consume an idle card result during the page transition. */
                MenuCardSkipNextScan = 1;
                fade = 7;
            }
        } else {
            if (TrialMenuNextPage != TRIAL_MENU_START_MISSION || TrialMenuPage != 2)
                DrawTrialMenuFade(abs(fade));
            fade += 8;
            if (fade >= 256 || (TrialMenuNextPage == 13 && TrialMenuPage == 2 && fade >= 32)) {
                if (MenuCardFlags[0] & MENU_CARD_IGNORE_UNFORMATTED)
                    MenuCardFlags[0] = (MenuCardFlags[0] & ~MENU_CARD_IGNORE_UNFORMATTED) | MENU_CARD_CHECK_AGAIN;
                if (MenuCardFlags[1] & MENU_CARD_IGNORE_UNFORMATTED)
                    MenuCardFlags[1] = (MenuCardFlags[1] & ~MENU_CARD_IGNORE_UNFORMATTED) | MENU_CARD_CHECK_AGAIN;
                if (fade >= 256)
                    DrawTrialMenuFade(0);
                TrialMenuSwitchPending = 0;
                TrialMenuPreviousPage = TrialMenuPage;
                TrialMenuPage = TrialMenuNextPage;
                fade = -248;
                if (TrialMenuPage == 10) {
                    result = -1;
                    StopXaTrack();
                    break;
                }
                if (TrialMenuPage == TRIAL_MENU_EDIT_SELECTED_MISSION) {
                    if ((TrialEditorMissionData.header.flags & TRIAL_MISSION_OBJECTIVE_MASK) != (TrialMenuWorkingSettings.flags & TRIAL_MISSION_OBJECTIVE_MASK))
                        objective_changed = 1;
                    *MissionSettings(&TrialEditorMissionData) = TrialMenuWorkingSettings;
                    TrialEditorMissionData.records[0].time_ticks = -1;
                    TrialEditorMissionData.records[1].time_ticks = -1;
                    TrialEditorMissionData.records[2].time_ticks = -1;
                    if (objective_changed || TrialEditorMissionData.unknown0274 < 3)
                        ResetTrialMissionPlacements(1);
                    TrialMenuSettingsChanged = 1;
                    if (TrialMenuSelectedPath)
                        strcpy(TrialMenuMissionPath, TrialMenuSelectedPath);
                    StopXaTrack();
                    result = 1;
                    break;
                }
                if (TrialMenuPage == 12) {
                    TrialMenuWorkingSettings = *MissionSettings(&TrialEditorMissionData);
                    if (objective_changed || TrialEditorMissionData.unknown0274 < 3)
                        ResetTrialMissionPlacements(1);
                    TrialMenuSettingsChanged = 1;
                    if (TrialMenuSelectedPath)
                        strcpy(TrialMenuMissionPath, TrialMenuSelectedPath);
                    result = 0;
                    StopXaTrack();
                    break;
                }
                if (TrialMenuPage == 13) {
                    if (TrialMenuSelectedSettings)
                        *MissionSettings(&TrialEditorMissionData) = *TrialMenuSelectedSettings;
                    if (TrialEditorMissionData.unknown0274 < 3)
                        ResetTrialMissionPlacements(1);
                    if (TrialMenuSelectedPath)
                        strcpy(TrialMenuMissionPath, TrialMenuSelectedPath);
                    TrialMissionMode = TRIAL_MISSION_FROM_MENU;
                    result = 0;
                    StopXaTrack();
                    break;
                }
                if (TrialMenuPage == 14) {
                    TrialMissionMode = TRIAL_MISSION_FROM_MENU;
                    result = 0;
                    StopXaTrack();
                    break;
                }
                if (TrialMenuPage == 15) {
                    result = 0;
                    break;
                }
                if (TrialMenuPage == 2) {
                    StopXaTrack();
                    sprintf(path, TrialMenuBackgroundFormat, TrialMenuImageDirectory,
                            TrialMenuSelectedSettings->map + 1);
                    image = LoadFile(path);
                    LoadTimImage(image);
                    vfree(image);
                    PlayTrialMissionBriefing(TrialMenuSelectedSettings);
                }
                switch (TrialMenuPreviousPage) {
                case 2:
                    StopXaTrack();
                    image = LoadFile(TrialMenuDefaultBackgroundPath);
                    LoadTimImage(image);
                    vfree(image);
                    LoadXaArchive(TrialMenuMusicPath, DeathMusicTracks);
                    PlayXaTrack(2);
                    break;
                case 8:
                    StopXaTrack();
                    if (TrialMenuPage != 13) {
                        if (TrialMenuRestoreStatus)
                            MenuCardFlags[0] = MENU_CARD_CHECK_AGAIN;
                        LoadXaArchive(TrialMenuMusicPath, DeathMusicTracks);
                        PlayXaTrack(2);
                    }
                }
                InitTrialMenuPage(TrialMenuPage);
            }
        }
        PresentFrame(0);
    }
    if (TrialMenuPage != 13 || TrialMenuPreviousPage != 2) {
        PresentFrame(0);
        PresentFrame(0);
    }
    TrialMenuEntryHook(0);
    return result;
}
