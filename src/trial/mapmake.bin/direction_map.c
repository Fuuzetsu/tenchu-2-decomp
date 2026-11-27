#include "trial_editor.h"
#include "pad.h"

/* Four camera-relative views. In-row masks with multiple directions select
 * zero. Each row deliberately has fifteen words,
 * leaving index 15 to read the adjacent data in RemapTrialEditorInput. */
unsigned short TrialEditorDirectionMap[4][15] = {
    {0, PAD_UP >> 4, PAD_RIGHT >> 4, 0, PAD_DOWN >> 4, 0, 0, 0,
     PAD_LEFT >> 4, 0, 0, 0, 0, 0, 0},
    {0, PAD_LEFT >> 4, PAD_UP >> 4, 0, PAD_RIGHT >> 4, 0, 0, 0,
     PAD_DOWN >> 4, 0, 0, 0, 0, 0, 0},
    {0, PAD_DOWN >> 4, PAD_LEFT >> 4, 0, PAD_UP >> 4, 0, 0, 0,
     PAD_RIGHT >> 4, 0, 0, 0, 0, 0, 0},
    {0, PAD_RIGHT >> 4, PAD_DOWN >> 4, 0, PAD_LEFT >> 4, 0, 0, 0,
     PAD_UP >> 4, 0, 0, 0, 0, 0, 0}
};
