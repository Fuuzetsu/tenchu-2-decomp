#ifndef TENCHU2_TRIAL_ITEM_H
#define TENCHU2_TRIAL_ITEM_H

#include "item.h"

/* Objective pickups reuse campaign stock/model indices. Scroll numbering
 * follows the maki1/maki2/maki3 resources; editor placement order is 2, 1, 3. */
enum TrialItemKind {
    TRIAL_ITEM_DOCUMENT = 1,
    TRIAL_ITEM_SCROLL_1 = 7,
    TRIAL_ITEM_SCROLL_2 = 8,
    TRIAL_ITEM_SCROLL_3 = 9
};

enum { TRIAL_OBJECTIVE_ITEM_COUNT = 4 };

extern Actor *TrialItemCarriers[TRIAL_OBJECTIVE_ITEM_COUNT];
extern short TrialCarrierItemKinds[];
extern VECTOR TrialItemSpawnPositions[TRIAL_OBJECTIVE_ITEM_COUNT];
extern char ItemMiisyoModelPath[], ItemMaki1ModelPath[], ItemMaki2ModelPath[], ItemMaki3ModelPath[];

void DropActorTrialItems(Actor *actor);

#endif
