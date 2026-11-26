#include "mission.h"
#include "mission_results.h"
#include "audio.h"
#include "file.h"
#include "map_model.h"
#include "memory.h"
#include "model_draw.h"
#include "pad.h"
#include "save_state.h"

int sprintf(char *destination, const char *format, ...);
int rand(void);

short RunResults(short mode)
{
    GsIMAGE image;
    RECT rectangle;
    unsigned long buffer[160];
    short i, j, score, rank, count, item, amount, sequence;
    short intensity, green, blue;
    int buttons, previous_buttons;
    short result;
    unsigned long *file;
    GsBG *background;
    GsSPRITE *rank_sprite;
    MissionRecord *record;
    short *pixels = (short *)buffer;

    rectangle.x = 0;
    rectangle.w = 320;
    rectangle.h = 1;
    for (i = 0; i < 240; i++) {
        rectangle.y = DrawingPage == 0 ? i + 240 : i;
        StoreImage2(&rectangle, buffer);
        for (j = 0; j < 320; j++) {
            intensity = pixels[j] & 31;
            green = (pixels[j] >> 5) & 31;
            blue = (pixels[j] >> 10) & 31;
            if (intensity < green)
                intensity = green;
            if (intensity < blue)
                intensity = blue;
            pixels[j] = (intensity >> 1) * 0x421;
        }
        rectangle.y = DrawingPage != 0 ? i + 240 : i;
        LoadImage2(&rectangle, buffer);
    }
    if (mode)
        return 0;

    SaveState->equipment_flags = 0x80;
    LoadMapTextures(-1);
    i = 0;
    if (CurrentSequence != 0) {
        do {
            sequence = MissionSequenceStarts[CurrentCharacter][i];
            while (SequenceRecords[sequence].kind != 0x40)
                sequence = SequenceRecords[sequence].next;
            i++;
        } while (sequence != CurrentSequence);
    }
    record = SaveState->records[CurrentCharacter] + i - 1;
    LoadMissionSound(255, -1);
    file = LoadFile(ResultsImagePath);
    GsGetTimInfo(file + 1, &image);
    ((unsigned short *)image.clut)[15] |= 0x8000;
    background = CreateBackground(LoadTimImage(file));
    background->attribute |= 0x50000000;
    DrawBackground(background, 1);
    background->r = background->g = background->b = 64;
    DrawBackground(background, 0);
    vfree(file);
    file = LoadFile(ResultNumbersImagePath);
    GsGetTimInfo(file + 1, &image);
    ((unsigned short *)image.clut)[15] |= 0x8000;
    LoadTimImage(file);
    vfree(file);
    image.pmode &= 3;
    image.ph /= 12;
    ResultNumberSprite = CreateSprite(&image);
    ResultNumberSprite->attribute |= 0x50000000;
    file = LoadFile(ResultRanksImagePath);
    rank_sprite = CreateSprite(LoadTimImage(file));
    vfree(file);
    rank_sprite->y = 60;
    rank_sprite->x = 46;
    rank_sprite->h /= 7;
    rank_sprite->my = rank_sprite->h / 2;

    if (MissionStats->bosses < MissionStats->combat_kills &&
        MissionStats->detections == 0 && CurrentSequence != 207)
        MissionStats->detections = (MissionStats->combat_kills >> 1) + 1;
    sprintf((char *)buffer, ResultMinutesFormat, MissionStats->elapsed_time / 600);
    DrawResultNumber((char *)buffer, -11, -76);
    sprintf((char *)buffer, ResultSecondsFormat, (MissionStats->elapsed_time % 600) / 10);
    DrawResultNumber((char *)buffer, 11, -76);
    sprintf((char *)buffer, ResultTenthsFormat, MissionStats->elapsed_time % 10);
    DrawResultNumber((char *)buffer, 31, -76);
    sprintf((char *)buffer, ResultCountFormat, MissionStats->stealth_kills);
    DrawResultNumber((char *)buffer, 65, -45);
    sprintf((char *)buffer, ResultCountFormat, MissionStats->combat_kills);
    DrawResultNumber((char *)buffer, 65, -25);
    sprintf((char *)buffer, ResultCountFormat, MissionStats->detections);
    DrawResultNumber((char *)buffer, 65, -5);
    sprintf((char *)buffer, ResultCountFormat, MissionStats->innocents);
    DrawResultNumber((char *)buffer, 65, 15);
    sprintf((char *)buffer, ResultEffortFormat, (short)MissionStats->effort);
    DrawResultNumber((char *)buffer, 49, 35);
    sprintf((char *)buffer, ResultScoreFormat, MissionStats->stealth_kills * 20);
    DrawResultNumber((char *)buffer, 105, -45);
    sprintf((char *)buffer, ResultScoreFormat, MissionStats->combat_kills * 5);
    DrawResultNumber((char *)buffer, 105, -25);
    sprintf((char *)buffer, ResultScoreFormat, 400 - MissionStats->detections * 30);
    DrawResultNumber((char *)buffer, 105, -5);
    sprintf((char *)buffer, ResultScoreFormat, -MissionStats->innocents * 150);
    DrawResultNumber((char *)buffer, 105, 15);
    score = MissionStats->stealth_kills * 20 + MissionStats->combat_kills * 5 +
            400 - MissionStats->detections * 30 - MissionStats->innocents * 150;
    sprintf((char *)buffer, ResultScoreFormat, score);
    DrawResultNumber((char *)buffer, 105, 60);
    rank = score / 100;
    if (rank < 0)
        rank = 0;
    else if (rank > 6)
        rank = 6;
    if (CurrentSequence == 207)
        MissionStats->guards -= 2;
    if (*(short *)&MissionStats->detections == 0 &&
        MissionStats->guards <= MissionStats->stealth_kills)
        rank = 6;
    if (CurrentSequence == 211 && MissionStats->innocents == 0 &&
        MissionStats->combat_kills == 0)
        rank = 6;
    rank_sprite->v += rank_sprite->h * rank;
    DrawSprite(rank_sprite, 0);
    GsDrawOt(CurrentOrderingTable);
    DrawSync(0);
    GsSwapDispBuff();
    DrawingPage = 1 - DrawingPage;
    CurrentDrawPackets = DrawPackets[DrawingPage];
    GsSetWorkBase(CurrentDrawPackets);
    CurrentOrderingTable = &OrderingTables[DrawingPage];
    GsClearOt(0, 0, CurrentOrderingTable);
    FreeBackground(background);
    FreeSprite(ResultNumberSprite);
    FreeSprite(rank_sprite);

    if (record->time_tenths == 0 || record->rank < rank ||
        (record->rank == rank && MissionStats->elapsed_time < record->time_tenths)) {
        record->rank = rank;
        record->stealth_kills = MissionStats->stealth_kills;
        record->score = score;
        record->time_tenths = MissionStats->elapsed_time;
    }
    if (record[1].time_tenths == 0)
        record[1].time_tenths = MISSION_RECORD_UNCLEARED;
    if (rank < 4) {
        count = rank + 3;
        while (count > 0) {
            item = rand() % 21 + 1;
            if (SaveState->stock[CurrentCharacter][item] == 255)
                continue;
            for (i = 0; i < 7; i++) {
                if (MissionRankRewards[i].item == item)
                    break;
            }
            if (i != 7 && rand() % 3 != 0)
                continue;
            if (SaveState->stock[CurrentCharacter][item] < 99)
                SaveState->stock[CurrentCharacter][item]++;
            count--;
        }
    } else {
        for (j = 0; j < 21; j++) {
            if (SaveState->stock[CurrentCharacter][j] == 255)
                continue;
            for (i = 0; i < 7; i++) {
                if (MissionRankRewards[i].item == j)
                    break;
            }
            amount = 1;
            if (i == 7)
                amount = rank - 3;
            if (SaveState->stock[CurrentCharacter][j] <= 99 - amount)
                SaveState->stock[CurrentCharacter][j] += amount;
        }
    }
    for (j = 0; j < 21; j++) {
        if (SaveState->stock[CurrentCharacter][j] != 255) {
            item = SaveState->stock[CurrentCharacter][j] + SaveState->carried_inventory[j];
            SaveState->stock[CurrentCharacter][j] = item > 99 ? 99 : item;
        }
    }
    count = 0;
    for (i = 0; i < 3; i++) {
        for (j = 0; j < 11; j++) {
            if (SaveState->records[i][j].rank == 6)
                count++;
        }
    }
    for (i = 0; i < 7; i++) {
        if (MissionRankRewards[i].grand_masters == count)
            break;
    }
    if (i != 7) {
        item = MissionRankRewards[i].item;
        for (j = 0; j < 3; j++) {
            if (SaveState->stock[j][item] == 255)
                SaveState->stock[j][item] = 1;
        }
    } else if (count == 29)
        SaveState->game_flags |= GAME_FLAG_ALL_GRAND_MASTERS;
    if (CurrentCharacter != 2 && SaveState->records[0][10].time_tenths != 0 &&
        SaveState->records[0][10].time_tenths != MISSION_RECORD_UNCLEARED &&
        SaveState->records[1][10].time_tenths != 0 &&
        SaveState->records[1][10].time_tenths != MISSION_RECORD_UNCLEARED)
        SaveState->game_flags |= GAME_FLAG_TATSUMARU_UNLOCKED;

    /* Retail leaves the prior input uninitialized before the first poll.
       That first test uses the full word; each new pad value is signed short. */
    result = 0;
    do {
        VSync(2);
        buttons = ReadPadPorts();
        if (previous_buttons == 0) {
            if (buttons == 8)
                result = -1;
            else if (buttons == 0x4000)
                result = -2;
            else if (buttons == 9)
                result = -3;
            else if (buttons == 0x2000)
                break;
        }
        previous_buttons = buttons;
    } while (result == 0);
    PlaySoundEffect(2, 127);
    VSync(60);
    rectangle.x = 0;
    rectangle.y = 0;
    rectangle.w = 320;
    rectangle.h = 480;
    BackgroundRed = 0;
    BackgroundGreen = 0;
    BackgroundBlue = 0;
    ClearImage(&rectangle, 0, 0, 0);
    PresentFrame(0);
    LoadMissionSound(-1, -1);
    return result;
}
