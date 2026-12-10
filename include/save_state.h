#ifndef TENCHU2_SAVE_STATE_H
#define TENCHU2_SAVE_STATE_H

#include "trial_records.h"
#include "mission_state.h"
#include "item_kind.h"

/* MENU.EXE's original labels, in order: 易 (easy), 平 (normal), 難 (hard).
 * Mission loading converts this saved option to the reversed gameplay value. */
enum SavedDifficulty {
    SAVED_DIFFICULTY_EASY = 0,
    SAVED_DIFFICULTY_NORMAL = 1,
    SAVED_DIFFICULTY_HARD = 2,
    SAVED_DIFFICULTY_COUNT = 3
};

/* Shared progression, executable-handoff and mission state. Other bits remain
 * unnamed until their consumers in the remaining executables are reviewed. */
enum GameSaveFlags {
    GAME_FLAG_MENU_INITIALIZED = 0x01,
    GAME_FLAG_TATSUMARU_UNLOCKED = 0x02,
    GAME_FLAG_ALL_GRAND_MASTERS = 0x04,
    GAME_FLAG_RETURN_TO_MENU = 0x08,
    GAME_FLAG_SKIP_TO_GAMEPLAY = 0x10,
    GAME_FLAG_SHOW_DAMAGE = 0x40,
    GAME_FLAG_POWER_ATTACK = 0x80
};

/* Carried between campaign areas. Armor comes from equipment selection;
 * weapon/poison state comes from the outgoing player. Bit 0x80 is also set
 * and retained by the mission lifecycle, but has no established reader. */
enum SavedEquipmentFlags {
    SAVED_EQUIPMENT_WEAPON_DRAWN = 0x01,
    SAVED_EQUIPMENT_ARMOR = 0x02,
    SAVED_EQUIPMENT_POISONED = 0x04
};

/* The equipment screen clears the 21 carried counts and the nine following
 * bytes together, stopping before carried_selected_item. */
enum { SAVED_CARRIED_INVENTORY_CLEAR_BYTES = 30 };

typedef struct MissionRecord {
    unsigned char rank;
    unsigned char stealth_kills;
    short score;
    int time_tenths;
} MissionRecord;

typedef struct GameSaveState {
    unsigned int signature;
    unsigned int random_seed;
    unsigned char game_flags;
    unsigned char difficulty_option;
    unsigned char mono_sound;
    unsigned char music_volume;
    unsigned char effects_volume;
    unsigned char control_type;
    unsigned char vibration_disabled;
    unsigned char save_enabled;
    /* Retained bytes included in the checksum's first 24-byte sample. */
    unsigned char unknown10[4];
    unsigned short trial_preset_editing_enabled;
    /* Also checksummed; no option reader interprets these two bytes. */
    unsigned char unknown16[2];
    unsigned char stock[CAMPAIGN_CHARACTER_COUNT][ITEM_STOCK_SLOTS];
    MissionRecord records[CAMPAIGN_CHARACTER_COUNT][CAMPAIGN_MISSION_SLOTS];
    TrialEditorMissionRecord trial_records[32][3];
    unsigned char trial_record_code_seeds[32];
    unsigned char trial_preset_unlocked[32];
    unsigned char selected_character, selected_mission;
    unsigned char equipment_flags;
    unsigned char carried_health;
    unsigned char carried_inventory[ITEM_INVENTORY_COUNT];
    /* Cleared with the carried counts, but not used as additional item slots. */
    unsigned char unknown7d5[9];
    unsigned char carried_selected_item;
    /* Both game executables point MissionStats at this retained 16-byte record. */
    MissionStatistics mission_statistics;
    /* Campaign map: fifteen rows of three bytes; the last three bytes are unused
     * by exploration drawing but are still cleared and serialized. */
    unsigned char map_exploration[48];
    int idle_timeout_seconds;
    unsigned int checksum;
} GameSaveState;

#define SaveState ((GameSaveState *)0x80010000)
#define SAVE_STATE_SIGNATURE 0x19991201
#define MISSION_RECORD_UNCLEARED 59999

void InitSaveState(void);
unsigned int CalculateSaveChecksum(const GameSaveState *save);

#endif
