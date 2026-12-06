#include "audio.h"
#include "executable.h"
#include "file.h"
#include "graphics.h"
#include "map_model.h"
#include "pad.h"
#include "save_state.h"
#include "sequence.h"

int main(void)
{
    int i;
    /* Original frame reserves SP+0x10..0x17 without accessing it.
     * The former local's type and purpose are unknown. */
    unsigned char unused_stack[8];

    ResetCallback();
    InitFileSystem(1);
    InitGraphicsSystem();
    InitPadControl();
    InitAudioSystem();
    InitMapModelStorage();
    LoadXaArchive(0, 0);
    ClearGameVram();
    SaveState->equipment_flags = 0x80;
    PresentFrame(0);
    i = 0;
    do {
        i++;
        ReadPadPorts();
        VSync(0);
    } while (i < 10);
    CurrentSequence = MissionSequenceStarts[
        CurrentCharacter = SaveState->selected_character][SaveState->selected_mission];
    if (SaveState->game_flags & GAME_FLAG_SKIP_TO_GAMEPLAY) {
        while ((SequenceRecords[CurrentSequence].kind & SEQUENCE_KIND_MASK) != SEQUENCE_MISSION_PHASE)
            CurrentSequence++;
    }
    RunCampaign();
    ClearGameVram();
    LaunchExecutable(MenuExecutablePath, 0);
    return 0;
}
