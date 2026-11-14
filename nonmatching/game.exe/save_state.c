#include "save_state.h"

void *memset(void *destination, int value, unsigned int size);

void InitSaveState(void)
{
    GameSaveState *state = SaveState;
    int index;

    memset(state, 0, sizeof(*state));
    state->signature = SAVE_STATE_SIGNATURE;
    state->music_volume = state->effects_volume = 127;
    state->idle_timeout_seconds = 180;
    state->difficulty_option = 1;
    state->save_enabled = 1;
    for (index = 2; index >= 0; index--)
        state->records[index][0].time_tenths = MISSION_RECORD_UNCLEARED;
    for (index = 0; index < 32; index++)
    {
        state->slots[index][0].unknown00 = -1;
        state->slots[index][1].unknown00 = -1;
        state->slots[index][2].unknown00 = -1;
    }
    for (index = 31; index >= 0; index--)
        state->flags79c[index] = 0;
    for (index = 0; index < 3; index++)
    {
        memset(state->stock[index], 255, sizeof(state->stock[index]));
        state->stock[index][1] = 3;
        state->stock[index][12] = 5;
        state->stock[index][4] = 10;
        state->stock[index][5] = 10;
        state->stock[index][15] = 0;
    }
}
