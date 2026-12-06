#include "trial_editor.h"

/* Only terrain_group and unknown9 have recovered writes. Keep the complete
 * twelve-byte cell view; the following four bytes are separate storage. */
TrialMapCell TrialEditorTerrainPreview = {0};
