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
    if (SaveState->unknown08 & 0x10) {
        while ((SequenceRecords[CurrentSequence].kind & 0xf0) != 0x30)
            CurrentSequence++;
    }
    RunCampaign();
    ClearGameVram();
    LaunchExecutable(MenuExecutablePath, 0);
    return 0;
}
