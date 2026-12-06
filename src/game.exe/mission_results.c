#include "mission.h"
#include "mission_results.h"
#include "audio.h"
#include "file.h"
#include "map_model.h"
#include "memory.h"
#include "menu.h"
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
        return SEQUENCE_RESULT_FINISHED;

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
    image.ph /= RESULT_NUMBER_GLYPH_COUNT;
    ResultNumberSprite = CreateSprite(&image);
    ResultNumberSprite->attribute |= 0x50000000;
    data = LoadFile(ResultRanksImagePath);
    rank_sprite = CreateSprite(LoadTimImage(data));
    vfree(data);
    rank_sprite->y = 60;
    rank_sprite->x = 46;
    rank_sprite->h /= MISSION_RANK_COUNT;
    rank_sprite->my = rank_sprite->h / 2;

    /* Combat without recorded sightings still incurs a detection penalty. */
    if (MissionStats->combat_kills > MissionStats->bosses &&
        MissionStats->detections == 0 && CurrentSequence != SEQUENCE_TATSUMARU_TODA_CAMP_RESULTS) {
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
    sprintf((char *)data, ResultScoreFormat,
            MissionStats->stealth_kills * MISSION_SCORE_STEALTH_KILL);
    DrawResultNumber((char *)data, 105, -45);
    sprintf((char *)data, ResultScoreFormat,
            MissionStats->combat_kills * MISSION_SCORE_COMBAT_KILL);
    DrawResultNumber((char *)data, 105, -25);
    sprintf((char *)data, ResultScoreFormat,
            -(MissionStats->detections * MISSION_SCORE_DETECTION_PENALTY) +
            MISSION_SCORE_UNSEEN_BONUS);
    DrawResultNumber((char *)data, 105, -5);
    sprintf((char *)data, ResultScoreFormat,
            -(MissionStats->innocents * MISSION_SCORE_INNOCENT_PENALTY));
    DrawResultNumber((char *)data, 105, 15);
    stealth_score = MissionStats->stealth_kills * MISSION_SCORE_STEALTH_KILL;
    combat_base_score = MissionStats->combat_kills * MISSION_SCORE_COMBAT_KILL +
                        MISSION_SCORE_UNSEEN_BONUS;
    /* The total narrows to a signed short before formatting and rank division. */
    value = stealth_score + combat_base_score -
            MissionStats->detections * MISSION_SCORE_DETECTION_PENALTY -
            MissionStats->innocents * MISSION_SCORE_INNOCENT_PENALTY;
    sprintf((char *)data, ResultScoreFormat, value);
    DrawResultNumber((char *)data, 105, 60);
    rank = value / MISSION_SCORE_PER_RANK;
    if (rank < 0)
        rank = 0;
    else if (rank > MISSION_RANK_GRAND_MASTER)
        rank = MISSION_RANK_GRAND_MASTER;
    if (CurrentSequence == SEQUENCE_TATSUMARU_TODA_CAMP_RESULTS)
        MissionStats->guards -= 2;
    /* This single halfword tests both detections and innocent kills. */
    if (*(unsigned short *)&MissionStats->detections == 0 &&
        MissionStats->stealth_kills >= MissionStats->guards)
        rank = MISSION_RANK_GRAND_MASTER;
    if (CurrentSequence == SEQUENCE_TATSUMARU_LABOR_SHORTAGE_RESULTS && MissionStats->innocents == 0 &&
        MissionStats->combat_kills == 0)
        rank = MISSION_RANK_GRAND_MASTER;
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
    if (rank < MISSION_REPLENISH_MIN_RANK) {
        j = rank + 3;
        while (j > 0) {
            /* Random rewards use 1..21; the replenishment loops below use 0..20. */
            value = rand() % ITEM_INVENTORY_COUNT + 1;
            if (SaveState->stock[CurrentCharacter][value] == ITEM_STOCK_UNAVAILABLE)
                continue;
            for (i = 0; i < MISSION_RANK_REWARD_COUNT; i++) {
                if (MissionRankRewards[i].item == value)
                    break;
            }
            if (i != MISSION_RANK_REWARD_COUNT && rand() % 3 != 0)
                continue;
            if (SaveState->stock[CurrentCharacter][value] < ITEM_STOCK_LIMIT)
                SaveState->stock[CurrentCharacter][value]++;
            j--;
        }
    } else {
        for (j = 0; j < ITEM_INVENTORY_COUNT; j++) {
            if (SaveState->stock[CurrentCharacter][j] == ITEM_STOCK_UNAVAILABLE)
                continue;
            value = j;
            for (i = 0; i < MISSION_RANK_REWARD_COUNT; i++) {
                if (MissionRankRewards[i].item == value)
                    break;
            }
            value = 1;
            if (i == MISSION_RANK_REWARD_COUNT)
                value = rank - 3;
            if (SaveState->stock[CurrentCharacter][j] <= ITEM_STOCK_LIMIT - value)
                SaveState->stock[CurrentCharacter][j] += value;
        }
    }
    /* Return carried items, preserving unavailable slots and the 99-item cap. */
    for (j = 0; j < ITEM_INVENTORY_COUNT; j++) {
        i = SaveState->stock[CurrentCharacter][j];
        if (i != ITEM_STOCK_UNAVAILABLE) {
            i += SaveState->carried_inventory[j];
            if (i > ITEM_STOCK_LIMIT)
                i = ITEM_STOCK_LIMIT;
            SaveState->stock[CurrentCharacter][j] = i;
        }
    }
    /* Grand-master milestones unlock their item for all three characters. */
    grand_masters = 0;
    for (j = 0; j < CAMPAIGN_CHARACTER_COUNT; j++) {
        for (value = 0; value < CAMPAIGN_MISSION_SLOTS; value++) {
            if (SaveState->records[j][value].rank == MISSION_RANK_GRAND_MASTER)
                grand_masters++;
        }
    }
    for (j = 0; j < MISSION_RANK_REWARD_COUNT; j++) {
        if (MissionRankRewards[j].grand_masters == grand_masters)
            break;
    }
    if (j != MISSION_RANK_REWARD_COUNT) {
        reward_item = MissionRankRewards[j].item;
        for (j = 0; j < CAMPAIGN_CHARACTER_COUNT; j++) {
            if (SaveState->stock[j][reward_item] == ITEM_STOCK_UNAVAILABLE)
                SaveState->stock[j][reward_item] = 1;
        }
    } else if (grand_masters == 29)
        SaveState->game_flags |= GAME_FLAG_ALL_GRAND_MASTERS;
    if (CurrentCharacter != MENU_CHARACTER_TATSUMARU &&
        SaveState->records[MENU_CHARACTER_RIKIMARU][CAMPAIGN_MISSION_SLOTS - 1].time_tenths != 0 &&
        SaveState->records[MENU_CHARACTER_RIKIMARU][CAMPAIGN_MISSION_SLOTS - 1].time_tenths !=
            MISSION_RECORD_UNCLEARED &&
        SaveState->records[MENU_CHARACTER_AYAME][CAMPAIGN_MISSION_SLOTS - 1].time_tenths != 0 &&
        SaveState->records[MENU_CHARACTER_AYAME][CAMPAIGN_MISSION_SLOTS - 1].time_tenths !=
            MISSION_RECORD_UNCLEARED)
        SaveState->game_flags |= GAME_FLAG_TATSUMARU_UNLOCKED;

    /* Retail leaves buttons uninitialized before the first poll. The first
       old-input test uses its full word; later pad values are signed short.
       Start retries; Cross uses save/menu handling; Start+Select leaves the
       campaign immediately; Circle advances. */
    result = SEQUENCE_RESULT_FINISHED;
    do {
        VSync(2);
        old_buttons = buttons;
        buttons = ReadPadPorts();
        if (old_buttons == 0) {
            if (buttons == MENU_BUTTON_START)
                result = SEQUENCE_RESULT_RETRY;
            else if (buttons == MENU_BUTTON_CANCEL)
                result = SEQUENCE_RESULT_RETURN_TO_MENU;
            else if (buttons == (MENU_BUTTON_SELECT | MENU_BUTTON_START))
                result = SEQUENCE_RESULT_ABORT;
            else if (buttons == MENU_BUTTON_CONFIRM)
                break;
        }
    } while (result == SEQUENCE_RESULT_FINISHED);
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
