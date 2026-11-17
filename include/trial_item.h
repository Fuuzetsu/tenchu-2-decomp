#ifndef TENCHU2_TRIAL_ITEM_H
#define TENCHU2_TRIAL_ITEM_H

#include "item.h"

extern Actor *TrialItemCarriers[4];
extern short TrialCarrierItemKinds[];
extern VECTOR TrialItemSpawnPositions[4];
extern char ItemMiisyoModelPath[], ItemMaki1ModelPath[], ItemMaki2ModelPath[], ItemMaki3ModelPath[];

void DropActorTrialItems(Actor *actor);

#endif
