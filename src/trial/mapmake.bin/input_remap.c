#include "trial_editor.h"

unsigned short RemapTrialEditorInput(unsigned short input)
{
    /* The rows really contain fifteen entries. All four directions pressed
     * together select the following row's first word, or the command terrain
     * mode immediately after the last row; do not clamp the index. */
    return (input & 0xff0f) |
        (TrialEditorDirectionMap[TrialEditorViewDirection][(input >> 4) & 15] << 4);
}
