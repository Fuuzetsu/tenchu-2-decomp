#include "hud.h"
#include "item.h"
#ifdef TRIAL_ITEM_HUD
#include "trial_item.h"
#endif

void DrawItemHud(void)
{
    int displayed = 0;
    short x = 128, y = 86;
    int first, selected, item, i;
    int start;

    if (!(PlayerActor->selected & ITEM_SELECTION_INVALID)) {
        start = FindActorItem(PlayerActor, PlayerActor->selected, ItemSelectionRow, 1);
        if (!(start & ITEM_SELECTION_INVALID)) {
            selected = PlayerActor->selected;
            for (i = 0, first = start; i < ITEM_INVENTORY_COUNT; i++) {
                item = (first + i) % ITEM_INVENTORY_COUNT;
                if (PlayerActor->inventory[item]) {
                    if (item != ITEM_GRAPPLE)
                        DrawHudNumber(PlayerActor->inventory[item], x + 8, y + 8, 1);
                    ItemIcons[item].x = x;
                    ItemIcons[item].y = y;
                    DrawSprite(&ItemIcons[item], 1);
                    if (item == selected && PlayerActor->inventory[selected]) {
                        ItemIcons[ITEM_SELECTION_ICON].x = x;
                        ItemIcons[ITEM_SELECTION_ICON].y = y;
                        ItemIcons[ITEM_SELECTION_ICON].rotate -= 0x4000;
                        DrawSprite(&ItemIcons[ITEM_SELECTION_ICON], 1);
                        ItemSelectionRow = displayed;
                    }
                    displayed++;
                    x -= 24;
                    if (displayed > ITEM_HUD_VISIBLE_COUNT - 1)
                        break;
                }
            }
            DrawPickupNotifications();
#ifdef TRIAL_ITEM_HUD
            x = -40;
            y = 88;
            /* Slot zero leaves x unchanged; later owned slots advance it. */
            if (TrialItemCarriers[0] == PlayerActor) {
                ItemIcons[TrialCarrierItemKinds[0]].x = x;
                ItemIcons[TrialCarrierItemKinds[0]].y = y;
                DrawSprite(&ItemIcons[TrialCarrierItemKinds[0]], 1);
            }
            for (i = 1; i < TRIAL_OBJECTIVE_ITEM_COUNT; i++) {
                if (TrialItemCarriers[i] == PlayerActor) {
                    ItemIcons[TrialCarrierItemKinds[i]].x = x;
                    ItemIcons[TrialCarrierItemKinds[i]].y = y;
                    DrawSprite(&ItemIcons[TrialCarrierItemKinds[i]], 1);
                    x += 24;
                }
            }
#endif
        }
    }
}
