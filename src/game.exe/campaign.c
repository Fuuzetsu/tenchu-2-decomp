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
        result = SEQUENCE_RESULT_FINISHED;
        sequence = &SequenceRecords[next];
        CurrentSequence = next;
        next = sequence->next;
        CurrentResource = CurrentMap = sequence->resource;
        LoadFilePack(FILE_PACK_DETACH);
        PadButtonMapping = GamePadButtonMapping;
        for (mission = 0; mission < CAMPAIGN_MISSION_SLOTS; mission++) {
            if (MissionSequenceStarts[CurrentCharacter][mission] == CurrentSequence)
                break;
        }
        if (mission < CAMPAIGN_MISSION_SLOTS)
            SaveState->selected_mission = mission;

        switch (SequenceRecords[CurrentSequence].kind & SEQUENCE_KIND_MASK) {
        case SEQUENCE_INTRODUCTION:
            result = RunIntroduction();
            break;
        case SEQUENCE_RESULTS:
            result = RunResults(0);
            break;
        case SEQUENCE_MOVIE:
            result = RunMovieSequence();
            if (next == 0 &&
                (SequenceRecords[CurrentSequence].kind & SEQUENCE_KIND_MASK) == SEQUENCE_MOVIE)
                result = SEQUENCE_RESULT_RETURN_TO_MENU;
            break;
        case SEQUENCE_EVENT:
            result = RunEventSequence();
            if (result == SEQUENCE_RESULT_CONTINUE && next != 0) {
                for (;;) {
                    short kind = SequenceRecords[next].kind & SEQUENCE_KIND_MASK;
                    if (kind != SEQUENCE_EVENT && kind != SEQUENCE_MOVIE)
                        break;
                    next = SequenceRecords[next].next;
                }
            }
            if (result != SEQUENCE_RESULT_ABORT) {
                if (next == 0)
                    result = RunMissionFailure();
                else
                    result = SEQUENCE_RESULT_CONTINUE;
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
                    result = SEQUENCE_RESULT_CONTINUE;
            }
            break;
        }

        if (result <= SEQUENCE_RESULT_FINISHED) {
            if (result == SEQUENCE_RESULT_ABORT)
                next = 0;
            else if (SaveState->save_enabled && result != SEQUENCE_RESULT_RETRY) {
                if (result == SEQUENCE_RESULT_FINISHED) {
                    for (mission = 0; mission < CAMPAIGN_MISSION_SLOTS; mission++) {
                        if (next == MissionSequenceStarts[CurrentCharacter][mission])
                            break;
                    }
                    if (mission < CAMPAIGN_MISSION_SLOTS)
                        SaveState->selected_mission = mission;
                    else
                        goto next_sequence;
                }
                if (result == SEQUENCE_RESULT_RETURN_TO_MENU)
                    SaveState->game_flags |= GAME_FLAG_RETURN_TO_MENU;
                else {
                    SaveState->game_flags &=
                        0xff & ~(GAME_FLAG_RETURN_TO_MENU | GAME_FLAG_SKIP_TO_GAMEPLAY);
                    /* The enclosing save branch already excludes RETRY. */
                    if (result == SEQUENCE_RESULT_RETRY)
                        SaveState->game_flags |= GAME_FLAG_SKIP_TO_GAMEPLAY;
                }
                LaunchExecutable(SaveExecutablePath, 0);
            } else if (result == SEQUENCE_RESULT_RETURN_TO_MENU)
                next = 0;
            else if (result == SEQUENCE_RESULT_RETRY) {
                ResidentMap = PreviousMissionArea.map = PreviousMissionArea.character = -1;
                next = MissionSequenceStarts[CurrentCharacter][SaveState->selected_mission];
                /* Retry scans consecutive records, not the sequence's next links. */
                while ((SequenceRecords[next].kind & SEQUENCE_KIND_MASK) !=
                       SEQUENCE_MISSION_PHASE)
                    next++;
            }
        }
next_sequence:
        ;
    } while (next != 0);

    return result < SEQUENCE_RESULT_RETRY ? result : SEQUENCE_RESULT_FINISHED;
}
