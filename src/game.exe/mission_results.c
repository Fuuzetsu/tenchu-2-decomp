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

short RunResults(short dim_only)
{
    GsIMAGE image;
    RECT rectangle;
    short buffer[320];
    /* These counters and the scalar scratch value are reused between phases. */
    short i, j, value, rank, grand_masters, reward_item;
    short green, blue;
    short result;
    int stealth_score, combat_base_score;
    int old_buttons, buttons;
    GsBG *background;
    GsSPRITE *rank_sprite;
    MissionRecord *record;
    void *data;

    /* Dim the displayed page into the hidden page using its brightest channel. */
    i = 0;
    rectangle.x = 0;
    rectangle.w = 320;
    rectangle.h = 1;
    for (; i < 240; i++) {
        rectangle.y = i + (DrawingPage == 0 ? 240 : 0);
        StoreImage2(&rectangle, (unsigned long *)buffer);
        for (j = 0; j < 320; j++) {
            value = buffer[j] & 31;
            green = (buffer[j] >> 5) & 31;
            blue = (buffer[j] >> 10) & 31;
            if (value < green)
                value = green;
            if (value < blue)
                value = blue;
            buffer[j] = (value >> 1) * 0x421;
        }
        rectangle.y = i + (DrawingPage != 0 ? 240 : 0);
        LoadImage2(&rectangle, (unsigned long *)buffer);
    }
    if (dim_only)
        return 0;

    SaveState->equipment_flags = 0x80;
    LoadMapTextures(-1);
    /* Follow each mission chain to identify its results record. */
    i = 0;
    if (CurrentSequence != 0) {
        do {
            j = MissionSequenceStarts[CurrentCharacter][i];
            for (; (short)SequenceRecords[j].kind != SEQUENCE_RESULTS;
                 j = (short)SequenceRecords[j].next)
                ;
            i++;
        } while (j != CurrentSequence);
    }
    record = SaveState->records[CurrentCharacter] + (i - 1);
    /* CLUT entry 15 supplies the translucent results overlay. */
    LoadMissionSound(SOUND_BANK_MENU_CHARACTER, -1);
    data = LoadFile(ResultsImagePath);
    GsGetTimInfo((unsigned long *)data + 1, &image);
    ((short *)image.clut)[15] |= 0x8000;
    background = CreateBackground(LoadTimImage(data));
    background->attribute |= 0x50000000;
    DrawBackground(background, 1);
    background->r = background->g = background->b = 64;
    DrawBackground(background, 0);
    vfree(data);
    data = LoadFile(ResultNumbersImagePath);
    GsGetTimInfo((unsigned long *)data + 1, &image);
    ((short *)image.clut)[15] |= 0x8000;
    LoadTimImage(data);
    vfree(data);
    image.pmode &= 3;
    image.ph /= 12;
    ResultNumberSprite = CreateSprite(&image);
    ResultNumberSprite->attribute |= 0x50000000;
    data = LoadFile(ResultRanksImagePath);
    rank_sprite = CreateSprite(LoadTimImage(data));
    vfree(data);
    rank_sprite->y = 60;
    rank_sprite->x = 46;
    rank_sprite->h /= 7;
    rank_sprite->my = rank_sprite->h / 2;

    /* Combat without recorded sightings still incurs a detection penalty. */
    if (MissionStats->combat_kills > MissionStats->bosses &&
        MissionStats->detections == 0 && CurrentSequence != 207) {
        MissionStats->detections = 1 + MissionStats->combat_kills / 2;
    }
    data = buffer;
    sprintf((char *)data, ResultMinutesFormat, MissionStats->elapsed_time / 600);
    DrawResultNumber((char *)data, -11, -76);
    sprintf((char *)data, ResultSecondsFormat, (MissionStats->elapsed_time % 600) / 10);
    DrawResultNumber((char *)data, 11, -76);
    sprintf((char *)data, ResultTenthsFormat, MissionStats->elapsed_time % 10);
    DrawResultNumber((char *)data, 31, -76);
    sprintf((char *)data, ResultCountFormat, MissionStats->stealth_kills);
    DrawResultNumber((char *)data, 65, -45);
    sprintf((char *)data, ResultCountFormat, MissionStats->combat_kills);
    DrawResultNumber((char *)data, 65, -25);
    sprintf((char *)data, ResultCountFormat, MissionStats->detections);
    DrawResultNumber((char *)data, 65, -5);
    sprintf((char *)data, ResultCountFormat, MissionStats->innocents);
    DrawResultNumber((char *)data, 65, 15);
    sprintf((char *)data, ResultEffortFormat, (short)MissionStats->effort);
    DrawResultNumber((char *)data, 49, 35);
    sprintf((char *)data, ResultScoreFormat, MissionStats->stealth_kills * 20);
    DrawResultNumber((char *)data, 105, -45);
    sprintf((char *)data, ResultScoreFormat, MissionStats->combat_kills * 5);
    DrawResultNumber((char *)data, 105, -25);
    sprintf((char *)data, ResultScoreFormat, -(MissionStats->detections * 30) + 400);
    DrawResultNumber((char *)data, 105, -5);
    sprintf((char *)data, ResultScoreFormat, -(MissionStats->innocents * 150));
    DrawResultNumber((char *)data, 105, 15);
    stealth_score = MissionStats->stealth_kills * 20;
    combat_base_score = MissionStats->combat_kills * 5 + 400;
    value = stealth_score + combat_base_score - MissionStats->detections * 30 -
            MissionStats->innocents * 150;
    sprintf((char *)data, ResultScoreFormat, value);
    DrawResultNumber((char *)data, 105, 60);
    rank = value / 100;
    if (rank < 0)
        rank = 0;
    else if (rank > 6)
        rank = 6;
    if (CurrentSequence == 207)
        MissionStats->guards -= 2;
    /* This single halfword tests both detections and innocent kills. */
    if (*(unsigned short *)&MissionStats->detections == 0 &&
        MissionStats->stealth_kills >= MissionStats->guards)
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

    /* Rank takes precedence over time when replacing the best record. */
    if (record->time_tenths == 0 || record->rank < rank ||
        (record->rank == rank && MissionStats->elapsed_time < record->time_tenths)) {
        record->rank = rank;
        record->stealth_kills = MissionStats->stealth_kills;
        record->score = value;
        record->time_tenths = MissionStats->elapsed_time;
    }
    /* No end-of-row guard: the last mission reaches the next record table. */
    if (record[1].time_tenths == 0)
        record[1].time_tenths = MISSION_RECORD_UNCLEARED;
    /* Low ranks grant random items; higher ranks replenish eligible stock. */
    if (rank < 4) {
        j = rank + 3;
        while (j > 0) {
            /* Random rewards use 1..21; the replenishment loops below use 0..20. */
            value = rand() % ITEM_INVENTORY_COUNT + 1;
            if (SaveState->stock[CurrentCharacter][value] == 255)
                continue;
            for (i = 0; i < 7; i++) {
                if (MissionRankRewards[i].item == value)
                    break;
            }
            if (i != 7 && rand() % 3 != 0)
                continue;
            if (SaveState->stock[CurrentCharacter][value] < 99)
                SaveState->stock[CurrentCharacter][value]++;
            j--;
        }
    } else {
        for (j = 0; j < ITEM_INVENTORY_COUNT; j++) {
            if (SaveState->stock[CurrentCharacter][j] == 255)
                continue;
            value = j;
            for (i = 0; i < 7; i++) {
                if (MissionRankRewards[i].item == value)
                    break;
            }
            value = 1;
            if (i == 7)
                value = rank - 3;
            if (SaveState->stock[CurrentCharacter][j] <= 99 - value)
                SaveState->stock[CurrentCharacter][j] += value;
        }
    }
    /* Return carried items, preserving unavailable slots and the 99-item cap. */
    for (j = 0; j < ITEM_INVENTORY_COUNT; j++) {
        i = SaveState->stock[CurrentCharacter][j];
        if (i != 255) {
            i += SaveState->carried_inventory[j];
            if (i > 99)
                i = 99;
            SaveState->stock[CurrentCharacter][j] = i;
        }
    }
    /* Grand-master milestones unlock their item for all three characters. */
    grand_masters = 0;
    for (j = 0; j < 3; j++) {
        for (value = 0; value < 11; value++) {
            if (SaveState->records[j][value].rank == 6)
                grand_masters++;
        }
    }
    for (j = 0; j < 7; j++) {
        if (MissionRankRewards[j].grand_masters == grand_masters)
            break;
    }
    if (j != 7) {
        reward_item = MissionRankRewards[j].item;
        for (j = 0; j < 3; j++) {
            if (SaveState->stock[j][reward_item] == 255)
                SaveState->stock[j][reward_item] = 1;
        }
    } else if (grand_masters == 29)
        SaveState->game_flags |= GAME_FLAG_ALL_GRAND_MASTERS;
    if (CurrentCharacter != 2 && SaveState->records[0][10].time_tenths != 0 &&
        SaveState->records[0][10].time_tenths != MISSION_RECORD_UNCLEARED &&
        SaveState->records[1][10].time_tenths != 0 &&
        SaveState->records[1][10].time_tenths != MISSION_RECORD_UNCLEARED)
        SaveState->game_flags |= GAME_FLAG_TATSUMARU_UNLOCKED;

    /* Retail leaves buttons uninitialized before the first poll. The first
       old-input test uses its full word; later pad values are signed short.
       Start retries; Cross uses save/menu handling; Start+Select leaves the
       campaign immediately; Circle advances. */
    result = 0;
    do {
        VSync(2);
        old_buttons = buttons;
        buttons = ReadPadPorts();
        if (old_buttons == 0) {
            if (buttons == 8)
                result = -1;
            else if (buttons == 0x4000)
                result = -2;
            else if (buttons == 9)
                result = -3;
            else if (buttons == 0x2000)
                break;
        }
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
    LoadMissionSound(SOUND_BANK_UNLOAD, -1);
    return result;
}
