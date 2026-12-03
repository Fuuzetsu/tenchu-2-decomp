#include "trial_menu_overlay.h"
#include "save_state.h"

int rand(void);
unsigned int strlen(const char *text);
void *memcpy(void *destination, const void *source, unsigned int bytes);

/* Each output symbol takes one bit from each of six encoded bytes. */
#define RECORD_BIT(value, bit, place) \
    ((((unsigned char)(value) >> (bit)) & 1) << (place))

/* Complete 1264-byte draft with the original 128-byte frame.
 * Eighteen words still differ in name-pointer setup and packing scheduling. */
int BuildTrialRecordCode(TrialEditorMissionRecord *record, unsigned char mission, unsigned char seed)
{
    int time;
    unsigned short effort;
    unsigned char time_bytes[4], effort_bytes[2];
    char name[16];
    unsigned char symbols[32];
    unsigned char stage, character, stealth_kills, low, high, length;
    char *name_start;
    int i, count;
    unsigned char encoded_seed;

    if (!record) {
        stage = TrialMenuSelectedMission;
        time = MissionStats->elapsed_time;
        effort = MissionStats->effort;
        stealth_kills = MissionStats->stealth_kills;
        character = SaveState->selected_character;
        memcpy(name, TrialMissionSettingsData.records[TrialMenuRecordIndex].name, 8);
        name_start = name;
        low = rand() & 15;
        high = rand() & 15;
    } else {
        stage = mission;
        time = record->time_ticks;
        effort = record->effort;
        character = record->character;
        stealth_kills = record->stealth_kills;
        memcpy(name, record->name, 8);
        name_start = name;
        low = seed & 15;
        high = seed >> 4;
    }
    name[8] = 0;
    length = strlen(name_start);
    i = length;
    if (i < 8) {
        char *fill = name_start;
        do {
            fill[i] = i * low + high;
            i++;
        } while (i < 8);
    }
    /* The code uses three little-endian time bytes and both effort bytes. */
    *(int *)time_bytes = time;
    *(unsigned short *)effort_bytes = effort;
    count = 0;
    character = stealth_kills | character << 6;
    encoded_seed = low | high << 4;

    /* Keep the three checksum nibbles and their byte groupings intact. */
    low |= ((stage + name[0] + name[2] + name[6] + effort_bytes[0] + low) & 15) << 4;
    high |= ((name[1] + character + name[4] + time_bytes[1] + name[3] + high) & 15) << 4;
    length |= ((time_bytes[2] + effort_bytes[1] + time_bytes[0] + name[5] + name[7] + low + high) & 15) << 4;

    for (i = 0; i < 8; i++) {
        unsigned char symbol = RECORD_BIT(stage ^ low, i, 0) |
            RECORD_BIT(name[0] ^ high, i, 1) | RECORD_BIT(low, i, 2) |
            RECORD_BIT(name[2] ^ low, i, 3) | RECORD_BIT(name[6] ^ high, i, 4) |
            RECORD_BIT(effort_bytes[0] ^ low, i, 5);
        symbols[count++] = symbol;
    }
    for (i = 0; i < 8; i++) {
        unsigned char symbol = RECORD_BIT(name[1] ^ high, i, 0) |
            RECORD_BIT(character ^ low, i, 1) | RECORD_BIT(high, i, 2) |
            RECORD_BIT(name[4] ^ low, i, 3) | RECORD_BIT(time_bytes[1] ^ low, i, 4) |
            RECORD_BIT(name[3] ^ high, i, 5);
        symbols[count++] = symbol;
    }
    for (i = 0; i < 8; i++) {
        unsigned char symbol = RECORD_BIT(time_bytes[2] ^ low, i, 0) |
            RECORD_BIT(effort_bytes[1] ^ high, i, 1) | RECORD_BIT(length ^ high, i, 2) |
            RECORD_BIT(time_bytes[0] ^ high, i, 3) | RECORD_BIT(name[5] ^ low, i, 4) |
            RECORD_BIT(name[7] ^ high, i, 5);
        symbols[count++] = symbol;
    }
    count = 0;
    for (i = 0; i < 24; i++)
        count += symbols[i];
    TrialMenuRecordCode[0] = TrialMenuRecordAlphabet[(low ^ count) & 63];
    TrialMenuRecordCode[25] = TrialMenuRecordAlphabet[(high ^ count) & 63];
    for (i = 0; i < 24; i++)
        TrialMenuRecordCode[i + 1] = TrialMenuRecordAlphabet[(symbols[i] + i * 7) & 63];
    TrialMenuRecordCode[26] = 0;
    return (unsigned char)encoded_seed;
}
