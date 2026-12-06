#include "trial_menu.h"
#include "menu.h"
#include "trial_mission.h"
#include "effect.h"
#include "executable.h"
#include "model_draw.h"
#include "pad.h"
#include "save_state.h"
#include "screen_effect.h"

/* Return one for a playtest, or -1 when leaving the editor for the menus. */
short RunTrialMapEditor(void)
{
    enum { EDITOR_FADE_IN, EDITOR_EDIT, EDITOR_COMMANDS, EDITOR_FADE_OUT };
    short running = 1, phase = EDITOR_FADE_IN, fade = 255;
    short result;
    int i, row, menu_result;
    TrialMapCell *cell;

    InitTrialEditor(TrialMissionHeaderData.map);
    TrialEditorRawPressedInput = 0;
    TrialEditorRawInput = 0;
    ModelDepthLimit = 1750;
    DrawSync(0);
    VSync(0);
    do {
        switch (phase) {
        case EDITOR_FADE_IN:
            fade -= 16;
            if (fade <= 0) {
                fade = 0;
                phase = EDITOR_EDIT;
                TrialEditorRawInput = ReadPadPorts();
            }
            DrawPatternedScreenBlend(fade, SCREEN_BLEND_UNIFORM, 2, 0);
            UpdateTrialEditorTools();
            break;
        case EDITOR_EDIT:
            TrialEditorRawPressedInput = TrialEditorRawInput;
            TrialEditorRawInput = ReadPadPorts();
            TrialEditorRawPressedInput = TrialEditorRawInput &
                (TrialEditorRawPressedInput ^ TrialEditorRawInput);
            TrialEditorPressedInput = TrialEditorInput;
            TrialEditorInput = RemapTrialEditorInput(TrialEditorRawInput);
            TrialEditorHeldInput = TrialEditorPressedInput & TrialEditorInput;
            TrialEditorPressedInput = TrialEditorInput &
                (TrialEditorPressedInput ^ TrialEditorInput);
            result = UpdateTrialEditorTools();
            if (result) {
                result = 0;
                phase = EDITOR_COMMANDS;
            }
            break;
        case EDITOR_COMMANDS:
            TrialEditorRawPressedInput = TrialEditorRawInput;
            TrialEditorRawInput = ReadPadPorts();
            TrialEditorRawPressedInput = TrialEditorRawInput &
                (TrialEditorRawPressedInput ^ TrialEditorRawInput);
            TrialEditorPressedInput = TrialEditorInput;
            TrialEditorInput = RemapTrialEditorInput(TrialEditorRawInput);
            TrialEditorHeldInput = TrialEditorPressedInput & TrialEditorInput;
            TrialEditorPressedInput = TrialEditorInput &
                (TrialEditorPressedInput ^ TrialEditorInput);
            result = UpdateTrialEditorCommands();
            if (result == TRIAL_EDITOR_COMMAND_CANCEL) {
                result = 0;
                phase = EDITOR_EDIT;
            } else if (result == TRIAL_EDITOR_COMMAND_SWITCH_TOOL) {
                if (TrialEditorMode != TRIAL_EDITOR_PATROLS) {
                    TrialEditorMode ^= 1;
                    if (TrialEditorMode == TRIAL_EDITOR_ACTORS)
                        ValidateTrialPatrols();
                }
                result = 0;
                phase = EDITOR_EDIT;
            } else if (result == TRIAL_EDITOR_COMMAND_SETTINGS) {
                cell = TrialMapLayout[0];
                PackTrialMap();
                menu_result = RunTrialMenu(TRIAL_MENU_MISSION_SETTINGS);
                if (menu_result == -1) {
                    goto request_menu_reset;
                } else if (menu_result == 1) {
                    BuildTrialEditorActorChoices();
                    TrialEditorActorChoiceColumn = 0;
                    TrialEditorActorChoiceIndex = 0;
                    TrialPlacementCount = 0;
                    for (i = TRIAL_MAP_ROWS * TRIAL_MAP_COLUMNS - 1; i >= 0; i--, cell++)
                        cell->placement = TRIAL_MAP_NO_PLACEMENT;
                    for (i = 0; i < TRIAL_MAP_PLACEMENT_COUNT; i++) {
                        if (TrialEditorMissionData.placements[i].kind != TRIAL_PLACEMENT_UNUSED) {
                            cell = &TrialMapLayout[TrialEditorMissionData.placements[i].row]
                                                  [TrialEditorMissionData.placements[i].column];
                            cell->placement = i;
                            TrialPlacementCount++;
                            if (cell->object != TRIAL_MAP_NO_OBJECT) {
                                cell->object = TRIAL_MAP_NO_OBJECT;
                                TrialLayoutObjectCount--;
                            }
                            if ((cell->heights >> 8) == 6 || !(cell->action & TRIAL_TERRAIN_PLACEMENT_SURFACES)) {
                                cell->terrain_group = 0;
                                cell->terrain_variant = 0;
                                cell->terrain = TrialTerrainGroups[0].tiles[0];
                                cell->heights = TrialTerrainDefinitions[cell->terrain].heights;
                                cell->action = TrialTerrainDefinitions[cell->terrain].action;
                            }
                        }
                    }
                    for (row = 0; row < TRIAL_MAP_ROWS; row++)
                        for (i = 0; i < TRIAL_MAP_COLUMNS; i++)
                            UpdateTrialTerrainLighting(i, row, 0);
                }
                result = 0;
                phase = EDITOR_EDIT;
            } else if (result == TRIAL_EDITOR_COMMAND_PLAYTEST) {
                ValidateTrialPatrols();
                result = 1;
                phase = EDITOR_FADE_OUT;
                PackTrialMap();
                SaveState->selected_character = 0;
                TrialMissionMode = TRIAL_MISSION_FROM_EDITOR;
            } else if (result == TRIAL_EDITOR_COMMAND_HELP) {
                ShowTrialEditorHelp();
                result = 0;
                phase = EDITOR_EDIT;
                TrialEditorRawInput = ReadPadPorts();
            } else if (result == TRIAL_EDITOR_COMMAND_SAVE) {
                ValidateTrialPatrols();
                PackTrialMap();
                if (RunTrialMenu(TRIAL_MENU_SAVE_LIST) == -1) {
request_menu_reset:
                    TrialEditorRawInput = MENU_BUTTON_SELECT | MENU_BUTTON_START;
                    TrialEditorResetTicks = 60;
                }
                result = 0;
                phase = EDITOR_EDIT;
            } else if (result == TRIAL_EDITOR_COMMAND_EXIT) {
                PackTrialMap();
                if (ConfirmTrialEditorSave() == 0) {
                    if (RunTrialMenu(TRIAL_MENU_SAVE_LIST) == -1) {
                        TrialEditorRawInput = MENU_BUTTON_SELECT | MENU_BUTTON_START;
                        TrialEditorResetTicks = 60;
                    }
                }
                result = -1;
                running = 0;
            }
            break;
        case EDITOR_FADE_OUT:
            fade += 16;
            TrialEditorRawInput = 0;
            TrialEditorRawPressedInput = 0;
            if (fade >= 255) {
                fade = 255;
                running = 0;
            }
            DrawPatternedScreenBlend(fade, SCREEN_BLEND_UNIFORM, 2, 0);
            UpdateTrialEditorTools();
            break;
        }
        VSync(2);
        PresentFrame(-1);
        if (TrialEditorRawInput == (MENU_BUTTON_SELECT | MENU_BUTTON_START)) {
            if (++TrialEditorResetTicks >= 60)
                LaunchExecutable(TrialEditorMenuExecutable, 0);
        } else
            TrialEditorResetTicks = 0;
        GameTick++;
    } while (running);
    if (result == 1)
        TrialEditorResume = 1;
    else
        TrialEditorResume = 0;
    FreeTrialEditor(result);
    return result;
}
