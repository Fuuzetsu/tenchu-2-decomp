#include "trial_menu.h"
#include "trial_mission.h"
#include "file.h"
#include "save_state.h"

/* Menu resources and executable-resident state survive different overlay loads.
 * Success and leaving the failure prompt return through the record/menu path;
 * the latter marks the run ineligible for a best-record update. */
void RunTrialSession(void)
{
    enum {
        SESSION_EXIT, SESSION_MENU, SESSION_EDITOR, SESSION_PLAYTEST, SESSION_PLAY
    };
    short state = SESSION_MENU;
    int entry_mode = TRIAL_MENU_TITLE, result;

    LoadTrialMenu();
    ResetTrialMissionData();
    TrialSessionStartHook();
    do {
        switch (state) {
        case SESSION_MENU:
            result = RunTrialMenu(entry_mode);
            state = SESSION_EXIT;
            if (result == -1)
                break;
            if (!result) {
                state = SESSION_PLAY;
                FreeTrialMenu();
            } else {
                state = SESSION_EDITOR;
                FreeTrialMenuPreviews();
                LoadModule(TrialMapEditorModulePath);
            }
            break;
        case SESSION_EDITOR:
            if (RunTrialMapEditor() == -1) {
                entry_mode = TRIAL_MENU_TITLE;
                state = SESSION_MENU;
                LoadTrialMenu();
            } else {
                state = SESSION_PLAYTEST;
            }
            break;
        case SESSION_PLAYTEST:
            FreeTrialMenuResources();
            if (TrialMissionHeaderData.character_option)
                SaveState->selected_character = TrialMissionHeaderData.character_option - 1;
            state = SESSION_EDITOR;
            RunTrialMission();
            LoadModule(TrialMapEditorModulePath);
            RestoreTrialMenuResources();
            break;
        case SESSION_PLAY:
            LoadTrialMapTheme(TrialMissionHeaderData.map, 0);
            if (RunTrialMission() == TRIAL_MISSION_SHOW_RESULTS) {
                state = SESSION_MENU;
                UpdateTrialMissionRecord();
                LoadTrialMenu();
                entry_mode = TRIAL_MENU_RESULTS;
            }
            break;
        }
    } while (state);
    TrialSessionEndHook();
    FreeTrialMenu();
}
