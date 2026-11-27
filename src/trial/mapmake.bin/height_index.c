#include "trial_editor.h"

int GetTrialEditorHeightIndex(short heights)
{
    short above = (heights >> 8) & 255;
    int below = heights & 255;

    if (above == 0 && below != 0)
        return 5 + TrialEditorHeightLevels[below];
    return 5 - TrialEditorHeightLevels[above];
}
