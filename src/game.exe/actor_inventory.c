#include "actor.h"

void *memset(void *target, int value, unsigned int bytes);
int rand(void);

void SetupActorInventory(Actor *actor)
{
    ActorLootDefinition *loot;
    short index;
    short amount;

    memset(actor->inventory, 0, sizeof(actor->inventory));
    if ((actor->kind & 0xf0) == 0x20 || (actor->kind & 0xf0) == 0x30)
        actor->inventory[ITEM_HEALING_RICE] = rand() % 3;
    for (loot = ActorLootDefinitions; loot->kind != -1; loot++)
        if (loot->kind == actor->kind)
            break;
    if (loot->kind == -1)
        return;
    for (index = 0; index < 6; index++)
    {
        amount = loot->amount[index];
        if (amount)
        {
            if (amount & 0x80)
                actor->inventory[ActorLootItems[index]] = -amount;
            else
                actor->inventory[ActorLootItems[index]] = rand() % (amount * 2 + 1);
        }
    }
}
