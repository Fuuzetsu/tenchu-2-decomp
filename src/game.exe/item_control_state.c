#include "actor_control.h"
#include "item.h"

ItemObject *ActiveGrapple = 0;
int ConcealmentMode = CONCEALMENT_NONE;
int GrapplePointCount = 0;
int GrappleTicks = 0;
ModelInstance *HeldItemModel = 0;
