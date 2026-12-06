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
    if ((SequenceRecords[CurrentSequence].kind & SEQUENCE_OBJECTIVE_MASK) ==
            MISSION_OBJECTIVE_WEAKEN ||
        (SequenceRecords[CurrentSequence].kind & SEQUENCE_OBJECTIVE_MASK) ==
            MISSION_OBJECTIVE_DEFEAT) {
        PreviousMissionArea.map = CurrentMap;
        PreviousMissionArea.character = CurrentCharacter;
        return;
    }
    RunResults(-1);
    if (PreviousMissionArea.map != CurrentMap ||
        PreviousMissionArea.character != CurrentCharacter) {
        sequence = CurrentSequence;
        /* Step back even at a matching start, then seek the next mission phase. */
        do {
            for (i = 0; i < CAMPAIGN_MISSION_SLOTS; i++) {
                if (sequence == MissionSequenceStarts[CurrentCharacter][i])
                    break;
            }
            sequence--;
        } while (i == CAMPAIGN_MISSION_SLOTS);
        while ((SequenceRecords[sequence].kind & SEQUENCE_KIND_MASK) != SEQUENCE_MISSION_PHASE)
            sequence++;
        if (sequence == CurrentSequence || CurrentMap == GAME_MAP_TRAINING_TEST) {
            memset(MissionStats, 0, sizeof(*MissionStats));
            SaveState->equipment_flags = 0x80;
            SaveState->carried_inventory[ITEM_GRAPPLE] = 0;
            SaveState->carried_selected_item = 0;
            SaveState->carried_health = 0;
        }
        for (i = 0; i < MISSION_TITLE_COUNT; i++) {
            if (MissionTitles[CurrentCharacter][i].map == CurrentMap)
                break;
        }
        if (i < MISSION_TITLE_COUNT) {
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
    PreviousMissionArea.map = CurrentMap;
    PreviousMissionArea.character = CurrentCharacter;
}
