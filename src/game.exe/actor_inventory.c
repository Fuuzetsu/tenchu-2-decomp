#include "actor.h"

void *memset(void *target, int value, unsigned int bytes);
int rand(void);

void SetupActorInventory(Actor *actor)
{
    ActorLootDefinition *loot;
    short index;
    short amount;

    memset(actor->inventory, 0, sizeof(actor->inventory));
    /* These guard groups roll rice before looking up their other items. */
    if ((actor->kind & ACTOR_KIND_GROUP_MASK) == 0x20 ||
        (actor->kind & ACTOR_KIND_GROUP_MASK) == 0x30)
        actor->inventory[ITEM_HEALING_RICE] = rand() % 3;
    for (loot = ActorLootDefinitions; loot->kind != -1; loot++)
        if (loot->kind == actor->kind)
            break;
    if (loot->kind == -1)
        return;
    for (index = 0; index < ACTOR_LOOT_COLUMN_COUNT; index++)
    {
        amount = loot->amount[index];
        if (amount)
        {
            /* Keep negation before narrowing back into the inventory byte. */
            if (amount & ACTOR_LOOT_FIXED_AMOUNT)
                actor->inventory[ActorLootItems[index]] = -amount;
            else
                actor->inventory[ActorLootItems[index]] = rand() % (amount * 2 + 1);
        }
    }
}
