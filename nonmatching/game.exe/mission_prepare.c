#include "actor.h"
#include "audio.h"
#include "file.h"
#include "graphics.h"
#include "memory.h"
#include "model_draw.h"
#include "save_state.h"
#include "sequence.h"

void *memset(void *destination, int value, unsigned int size);
int sprintf(char *destination, const char *format, ...);

void PrepareMissionArea(void)
{
    char path[80];
    GsIMAGE image;
    unsigned long *data;
    GsBG *background;
    short sequence, i;

    SetMasterVolume(0);
    if ((SequenceRecords[CurrentSequence].kind & 15) != 3 &&
        (SequenceRecords[CurrentSequence].kind & 15) != 4) {
        RunResults(-1);
        if (PreviousMissionArea.map != CurrentMap ||
            PreviousMissionArea.character != CurrentCharacter) {
            sequence = CurrentSequence;
            do {
                for (i = 0; i < 11; i++) {
                    if (sequence == MissionSequenceStarts[CurrentCharacter][i])
                        break;
                }
                sequence--;
            } while (i == 11);
            while ((SequenceRecords[sequence].kind & 0xf0) != 0x30)
                sequence++;
            if (sequence == CurrentSequence || CurrentMap == 1) {
                memset(MissionStats, 0, sizeof(*MissionStats));
                SaveState->equipment_flags = 0x80;
                SaveState->carried_inventory[0] = 0;
                SaveState->carried_selected_item = 0;
                SaveState->carried_health = 0;
            }
            for (i = 0; i < 12; i++) {
                if (MissionTitles[CurrentCharacter][i].map == CurrentMap)
                    break;
            }
            if (i < 12) {
                sprintf(path, MissionTitleFormat, GameImageDirectory,
                        MissionTitles[CurrentCharacter][i].image);
                if (BeginFileRead(path) > 0) {
                    do {
                        data = PollFileRead();
                    } while (data == 0);
                    GsGetTimInfo(data + 1, &image);
                    ((unsigned short *)image.clut)[15] |= 0x8000;
                    background = CreateBackground(LoadTimImage(data));
                    background->scrolly = 16;
                    background->attribute |= 0x50000000;
                    DrawBackground(background, 0);
                    GsDrawOt(CurrentOrderingTable);
                    FreeBackground(background);
                    vfree(data);
                }
            }
        }
        DrawSync(0);
        GsSwapDispBuff();
        DrawingPage = 1 - DrawingPage;
        CurrentDrawPackets = DrawPackets[DrawingPage];
        GsSetWorkBase(CurrentDrawPackets);
        CurrentOrderingTable = &OrderingTables[DrawingPage];
        GsClearOt(0, 0, CurrentOrderingTable);
    }
    PreviousMissionArea.map = CurrentMap;
    PreviousMissionArea.character = CurrentCharacter;
}
