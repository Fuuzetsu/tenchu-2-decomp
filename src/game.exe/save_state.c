#include "save_state.h"

#define SAVE_STATE_BYTE_OFFSET(member) ((unsigned int)&((GameSaveState *)0)->member)

void *memset(void *destination, int value, unsigned int size);

void InitSaveState(void)
{
    GameSaveState *state = SaveState;
    int index;
    int uncleared_time;
    unsigned char *flag_cursor;

    memset(state, 0, sizeof(*state));
    state->signature = SAVE_STATE_SIGNATURE;
    state->music_volume = state->effects_volume = 127;
    state->idle_timeout_seconds = 180;
    state->difficulty_option = SAVED_DIFFICULTY_NORMAL;
    state->save_enabled = 1;
    uncleared_time = MISSION_RECORD_UNCLEARED;
    for (index = 2; index >= 0; index--)
        state->records[index][0].time_tenths = uncleared_time;
    for (index = 0; index < 32; index++)
    {
        state->trial_records[index][0].time_ticks = -1;
        state->trial_records[index][1].time_ticks = -1;
        state->trial_records[index][2].time_ticks = -1;
    }
    /* Walk backwards relative to the state base, with a fixed field offset. */
    index = 31;
    flag_cursor = (unsigned char *)state + index;
    while (index >= 0)
    {
        flag_cursor[SAVE_STATE_BYTE_OFFSET(trial_preset_unlocked)] = 0;
        index--;
        flag_cursor--;
    }
    for (index = 0; index < 3; index++)
    {
        memset(state->stock[index], 255, sizeof(state->stock[index]));
        state->stock[index][ITEM_HEALING_POTION] = 3;
        state->stock[index][ITEM_COLORED_RICE] = 5;
        state->stock[index][ITEM_SHURIKEN] = 10;
        state->stock[index][ITEM_CALTROPS] = 10;
        state->stock[index][ITEM_HEALING_RICE] = 0;
    }
}
