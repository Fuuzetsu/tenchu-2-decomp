#include "trial_editor.h"

/* Retained mapping from six command slots to seven label sprites. The first
 * label switches with the editor tool; the other values agree with the drawing
 * loop's direct indices but have no identified reader. Keep the unused tail. */
short TrialEditorCommandLabelIndices[6] = {0, 2, 3, 4, 5, 6};
