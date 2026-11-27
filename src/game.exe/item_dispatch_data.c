#include "item.h"

/* Entries follow enum ItemHandler. The dispatchers retain unchecked indexing. */
void (*ItemHandlers[ITEM_HANDLER_COUNT])(ItemSlot *) = {
    ControlShuriken,
    ControlKunai,
    ControlCaltrops,
    ControlGrenade,
    ControlMine,
    ControlPoisonedRice,
    ControlGrapple,
    ControlFireArrow,
    ControlColoredRice,
    ControlSmokeBomb,
    ControlPoisonDart,
    ControlConfusionPowder,
    ControlFireBreath,
    ControlInvisibility,
    ControlSleepingBomb,
    ControlTeleport,
    ControlArrow,
    ControlEmbeddedArrow,
    ControlSpearTrap,
    ActivateItemPickup,
    ControlStatusCloud,
    ControlResurrection,
    ControlGun,
    ControlFireBlast,
    ControlItemPickup,
    ControlFallingPickup,
    ControlThrownPickup,
    ControlItemUnlock,
    ControlNoopItem
};
