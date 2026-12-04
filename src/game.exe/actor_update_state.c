#include "actor_control.h"

/* UpdateActor publishes the actor and pose pointers before physics; water
 * queries fill the cached depths. A suspended actor changes CurrentActor only. */
Actor *CurrentActor = 0;
int CurrentWaterBottom = 0;
int CurrentWaterSurface = 0;
VECTOR *CurrentActorPosition = 0;
MotionManager *CurrentActorMotion = 0;
SVECTOR *CurrentActorRotation = 0;
SVECTOR *CurrentActorVelocity = 0;
int CurrentWaterDepth = 0;
