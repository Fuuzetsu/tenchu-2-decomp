#include "executable.h"
#include "file.h"
#include "map_model.h"
#include "pad.h"
#include "save_state.h"
#include "sequence.h"

int RunCampaign(void)
{
    short next = CurrentSequence;
    short result, mission;
    SequenceRecord *sequence;

    PreviousMissionArea.map = PreviousMissionArea.character = -1;
    do {
        result = 0;
        sequence = &SequenceRecords[next];
        CurrentSequence = next;
        next = sequence->next;
        CurrentResource = CurrentMap = sequence->resource;
        LoadFilePack((char *)-1);
        PadButtonMapping = GamePadButtonMapping;
        for (mission = 0; mission < 11; mission++) {
            if (MissionSequenceStarts[CurrentCharacter][mission] == CurrentSequence)
                break;
        }
        if (mission < 11)
            SaveState->selected_mission = mission;

        switch (SequenceRecords[CurrentSequence].kind & 0xf0) {
        case SEQUENCE_INTRODUCTION:
            result = RunIntroduction();
            break;
        case SEQUENCE_RESULTS:
            result = RunResults(0);
            break;
        case SEQUENCE_MOVIE:
            result = RunMovieSequence();
            if (next == 0 && (SequenceRecords[CurrentSequence].kind & 0xf0) == SEQUENCE_MOVIE)
                result = -2;
            break;
        case SEQUENCE_EVENT:
            result = RunEventSequence();
            if (result == 1 && next != 0) {
                for (;;) {
                    short kind = SequenceRecords[next].kind & 0xf0;
                    if (kind != SEQUENCE_EVENT && kind != SEQUENCE_MOVIE)
                        break;
                    next = SequenceRecords[next].next;
                }
            }
            if (result != -3) {
                if (next == 0)
                    result = RunMissionFailure();
                else
                    result = 1;
            }
            break;
        case SEQUENCE_MISSION_PHASE:
            result = RunMission();
            if (result < 0) {
                if (result == MISSION_RESULT_ABANDONED)
                    break;
                next = SequenceRecords[CurrentSequence].failure;
                if (next == 0)
                    result = RunMissionFailure();
                else
                    result = 1;
            }
            break;
        }

        if (result <= 0) {
            if (result == -3)
                next = 0;
            else if (SaveState->save_enabled && result != -1) {
                if (result == 0) {
                    for (mission = 0; mission < 11; mission++) {
                        if (next == MissionSequenceStarts[CurrentCharacter][mission])
                            break;
                    }
                    if (mission < 11)
                        SaveState->selected_mission = mission;
                    else
                        goto next_sequence;
                }
                if (result == -2)
                    SaveState->game_flags |= GAME_FLAG_RETURN_TO_MENU;
                else {
                    SaveState->game_flags &=
                        0xff & ~(GAME_FLAG_RETURN_TO_MENU | GAME_FLAG_SKIP_TO_GAMEPLAY);
                    if (result == -1)
                        SaveState->game_flags |= GAME_FLAG_SKIP_TO_GAMEPLAY;
                }
                LaunchExecutable(SaveExecutablePath, 0);
            } else if (result == -2)
                next = 0;
            else if (result == -1) {
                ResidentMap = PreviousMissionArea.map = PreviousMissionArea.character = -1;
                next = MissionSequenceStarts[CurrentCharacter][SaveState->selected_mission];
                while ((SequenceRecords[next].kind & 0xf0) != SEQUENCE_MISSION_PHASE)
                    next++;
            }
        }
next_sequence:
        ;
    } while (next != 0);

    return result < -1 ? result : 0;
}
