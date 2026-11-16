#ifndef TENCHU2_SAVE_STATE_H
#define TENCHU2_SAVE_STATE_H

typedef struct MissionRecord {
    unsigned char rank;
    unsigned char stealth_kills;
    short score;
    int time_tenths;
} MissionRecord;

typedef struct SavedRecordSlot {
    int unknown00;
    unsigned char unknown04[12];
} SavedRecordSlot;

typedef struct GameSaveState {
    unsigned int signature;
    unsigned int random_seed;
    unsigned char unknown08;
    unsigned char difficulty_option;
    unsigned char mono_sound;
    unsigned char music_volume;
    unsigned char effects_volume;
    unsigned char control_type;
    unsigned char vibration_disabled;
    unsigned char save_enabled;
    unsigned char unknown10[8];
    unsigned char stock[3][30];
    unsigned short unknown72;
    MissionRecord records[3][11];
    SavedRecordSlot slots[32][3];
    unsigned char unknown77c[32];
    unsigned char flags79c[32];
    unsigned char selected_character, selected_mission;
    unsigned char equipment_flags;
    unsigned char carried_health;
    unsigned char carried_inventory[21];
    unsigned char unknown7d5[9];
    unsigned char carried_selected_item;
    unsigned char unknown7df[9];
    unsigned char detections;
    unsigned char unknown7e9[55];
    int idle_timeout_seconds;
    unsigned int unknown824;
} GameSaveState;

#define SaveState ((GameSaveState *)0x80010000)
#define SAVE_STATE_SIGNATURE 0x19991201
#define MISSION_RECORD_UNCLEARED 59999

void InitSaveState(void);

#endif
