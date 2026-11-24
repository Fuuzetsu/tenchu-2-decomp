/* Complete trial candidate: 14 frame/save and seven reflection-register
 * instructions differ. The original frame is sixteen bytes larger; reverse
 * mode reads unwritten local words, so the frame mismatch is observable. */
#define TRIAL_CAMERA 1
#include "../../src/shared/camera_update.inc"
