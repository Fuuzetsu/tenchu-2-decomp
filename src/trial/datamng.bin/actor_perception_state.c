#include "actor_ai.h"

VECTOR ActorNoticePosition = {0, 0, 0, 0};

/* Standing and crouching notice/recognize/forget ranges. Mission setup and
 * perception update these values; their initial module bytes are all zero. */
ActorSightRange ActorSightRanges[2] = {
    {0, 0, 0},
    {0, 0, 0}
};
