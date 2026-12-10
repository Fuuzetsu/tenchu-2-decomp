#include "trial_editor.h"

/* Complete zero-filled interval before TrialEditorDrawModel. Forty-four faces
 * is the inferred storage extent; scene copies still use each model's count.
 * Shipped terrain models reach 39 faces, not the complete allocation bound. */
ModelFace TrialEditorTerrainFaces[44] = {{0}};
