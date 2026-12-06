#include "mission_scenario.h"
#include "screen_effect.h"
#include "audio.h"
#include "effect.h"
#include "file.h"
#include "hud.h"
#include "item.h"
#include "menu.h"
#include "pad.h"
#include "save_state.h"

void *memset(void *destination, int value, unsigned int size);
int abs(int value);

short SelectMissionEquipment(void)
{
    GsSPRITE *rings[EQUIPMENT_RING_COUNT];
    int name_uv[2];
    EquipmentSlot slots[EQUIPMENT_SLOT_COUNT];
    short history[EQUIPMENT_HISTORY_CAPACITY];
    PadInput input;
    RECT rect;
    GsBG *background;
    GsSPRITE *names, *capacity, *icon;
    PointerBundle *images;
    EquipmentCell *cell;
    int i, u;
    int selected = 0, fade = EQUIPMENT_FADE_LIMIT;
    short description = EQUIPMENT_DESCRIPTION_ITEM_BASE;
    short shown, remaining, cancelled = 0, last_description = EQUIPMENT_DESCRIPTION_NONE;
    unsigned int buttons, previous;

    if ((unsigned short)CurrentMap < GAME_MAP_THIEVES_VILLAGE) {
        /* This also clears the nine retained bytes after the carried counts. */
        memset(SaveState->carried_inventory, 0, SAVED_CARRIED_INVENTORY_CLEAR_BYTES);
        SaveState->carried_inventory[ITEM_GRAPPLE] = 1;
        if (CurrentMap == GAME_MAP_TRAINING_TEST) {
            SaveState->carried_inventory[ITEM_HEALING_POTION] = 1;
            SaveState->carried_inventory[ITEM_SHURIKEN] = 5;
        }
        return 0;
    }

    remaining = EQUIPMENT_CARRY_LIMIT;
    if (SaveState->game_flags & GAME_FLAG_ALL_GRAND_MASTERS)
        remaining = EQUIPMENT_GRAND_MASTER_CARRY_LIMIT;
    images = RelocatePointerBundle(LoadFile(EquipmentImageArchivePath));
    background = CreateBackground(LoadTimImage((unsigned long *)images->entries[0]));
    names = CreateSprite(LoadTimImage((unsigned long *)images->entries[1]));
    names->x = -70;
    names->y = 45;
    names->mx = (names->w /= 2) / 2;
    names->my = (names->h /= EQUIPMENT_NAME_ROWS) / 2;
    name_uv[0] = names->u;
    name_uv[1] = names->v;
    capacity = CreateSprite(LoadTimImage((unsigned long *)images->entries[2]));
    capacity->y = -73;
    capacity->my = (capacity->h /= 10) / 2;
    for (i = 0; i < EQUIPMENT_RING_COUNT; i++) {
        rings[i] = CreateSprite(LoadTimImage((unsigned long *)images->entries[i + 4]));
        rings[i]->attribute |= 0x50000000;
    }
    FreePointerBundle(images);
    memset(slots, 0, sizeof(slots));
    slots[0].item = ITEM_GRAPPLE;
    slots[0].count = 1;

    /* The free grapple occupies a slot but does not reduce remaining capacity.
     * Retail leaves the first button value and command history uninitialized. */
    for (;;) {
        previous = buttons;
        ReadPadPorts();
        buttons = GetPadInput(&input, 0);
        if (previous != buttons) {
            for (i = EQUIPMENT_HISTORY_COUNT - 1; i > 0; i--)
                history[i] = history[i - 1];
            history[0] = buttons;
            for (i = 0; i < EQUIPMENT_UNLOCK_COMMAND_COUNT; i++) {
                if (EquipmentUnlockCommand[i] != history[i])
                    break;
            }
            if (i == EQUIPMENT_UNLOCK_COMMAND_COUNT) {
                PlaySoundEffect(2, 127);
                for (i = 0; i < ITEM_STOCK_SLOTS; i++) {
                    if (SaveState->stock[CurrentCharacter][i] == ITEM_STOCK_UNAVAILABLE)
                        SaveState->stock[CurrentCharacter][i] = 0;
                }
            }
            for (i = 0; i < EQUIPMENT_REFILL_COMMAND_COUNT; i++) {
                if (EquipmentRefillCommand[i] != history[i])
                    break;
            }
            if (i == EQUIPMENT_REFILL_COMMAND_COUNT) {
                PlaySoundEffect(2, 127);
                for (i = 0; i < ITEM_STOCK_SLOTS; i++) {
                    if (SaveState->stock[CurrentCharacter][i] < ITEM_STOCK_LIMIT)
                        SaveState->stock[CurrentCharacter][i]++;
                }
            }
        }

        if (fade == 0) {
            if (buttons == (PAD_SELECT | PAD_START)) {
                fade = -EQUIPMENT_FADE_STEP;
                cancelled = 1;
            }
            if (fade == 0) {
                if (previous == 0) {
                    i = selected;
                    if (buttons == PAD_UP && EquipmentCells[selected].up != -1)
                        selected = EquipmentCells[selected].up;
                    if (buttons == PAD_DOWN && EquipmentCells[selected].down != -1)
                        selected = EquipmentCells[selected].down;
                    if (buttons == PAD_LEFT && EquipmentCells[selected].left != -1)
                        selected = EquipmentCells[selected].left;
                    if (buttons == PAD_RIGHT && EquipmentCells[selected].right != -1)
                        selected = EquipmentCells[selected].right;
                    if (i != selected) {
                        PlaySoundEffect(5, 127);
                        description = selected + EQUIPMENT_DESCRIPTION_ITEM_BASE;
                    }
                    if (buttons == PAD_START) {
                        PlaySoundEffect(2, 127);
                        fade = -EQUIPMENT_FADE_STEP;
                        buttons = 0;
                    }
                }
                if (!(previous & MENU_BUTTON_CONFIRM) && (buttons & MENU_BUTTON_CONFIRM)) {
                    if (SaveState->stock[CurrentCharacter][EquipmentCells[selected].item] == 0 ||
                        SaveState->stock[CurrentCharacter][EquipmentCells[selected].item] ==
                            ITEM_STOCK_UNAVAILABLE) {
                        description = EQUIPMENT_DESCRIPTION_OUT_OF_STOCK;
                    } else if (remaining == 0) {
                        description = EQUIPMENT_DESCRIPTION_CAPACITY_LIMIT;
                    } else {
                        for (i = 0; i < EQUIPMENT_SLOT_COUNT; i++) {
                            if (!slots[i].count)
                                break;
                            if (slots[i].item == EquipmentCells[selected].item) {
                                switch (EquipmentCells[selected].item) {
                                case ITEM_COLORED_RICE:
                                    if (slots[i].count == 5)
                                        i = EQUIPMENT_SLOT_COUNT;
                                    break;
                                case ITEM_POISON_DART:
                                    if (slots[i].count == 5)
                                        i = EQUIPMENT_SLOT_COUNT;
                                    break;
                                case ITEM_SLEEPING_BOMB:
                                    if (slots[i].count == 3)
                                        i = EQUIPMENT_SLOT_COUNT;
                                    break;
                                case ITEM_INVISIBILITY:
                                    if (slots[i].count == 3)
                                        i = EQUIPMENT_SLOT_COUNT;
                                    break;
                                case ITEM_FIRE_ARROW:
                                    if (slots[i].count == 3)
                                        i = EQUIPMENT_SLOT_COUNT;
                                    break;
                                case ITEM_TELEPORT:
                                    if (slots[i].count == 2)
                                        i = EQUIPMENT_SLOT_COUNT;
                                    break;
                                case ITEM_FIRE_BREATH:
                                    if (slots[i].count == 1)
                                        i = EQUIPMENT_SLOT_COUNT;
                                    break;
                                case ITEM_ARMOR:
                                    if (slots[i].count == 1)
                                        i = EQUIPMENT_SLOT_COUNT;
                                    break;
                                case ITEM_RESURRECTION:
                                    if (slots[i].count == 1)
                                        i = EQUIPMENT_SLOT_COUNT;
                                    break;
                                }
                                if (i != EQUIPMENT_SLOT_COUNT)
                                    break;
                                /* The loop increments the slot-count sentinel
                                 * once more, retaining this error instead of
                                 * the ordinary all-slots-full message below. */
                                description = EQUIPMENT_DESCRIPTION_ITEM_LIMIT;
                            }
                        }
                        if (i == EQUIPMENT_SLOT_COUNT) {
                            description = EQUIPMENT_DESCRIPTION_SLOT_LIMIT;
                        } else if (i < EQUIPMENT_SLOT_COUNT) {
                            PlaySoundEffect(7, 127);
                            SaveState->stock[CurrentCharacter][EquipmentCells[selected].item]--;
                            remaining--;
                            slots[i].item = EquipmentCells[selected].item;
                            slots[i].count++;
                        }
                    }
                    if (description < EQUIPMENT_DESCRIPTION_ITEM_BASE) {
                        PlaySoundEffect(6, 127);
                        if (description < 0)
                            description = selected + EQUIPMENT_DESCRIPTION_ITEM_BASE;
                    }
                } else if (!(previous & MENU_BUTTON_CANCEL) && (buttons & MENU_BUTTON_CANCEL)) {
                    for (i = 0; i < EQUIPMENT_SLOT_COUNT; i++) {
                        if (slots[i].count && slots[i].item == EquipmentCells[selected].item)
                            break;
                    }
                    if (i != EQUIPMENT_SLOT_COUNT) {
                        SaveState->stock[CurrentCharacter][EquipmentCells[selected].item]++;
                        remaining++;
                        if (--slots[i].count == 0) {
                            for (; i < EQUIPMENT_SLOT_COUNT - 1; i++) {
                                slots[i].item = slots[i + 1].item;
                                slots[i].count = slots[i + 1].count;
                            }
                            slots[EQUIPMENT_SLOT_COUNT - 1].count = 0;
                            slots[EQUIPMENT_SLOT_COUNT - 1].item = 0;
                        }
                    }
                    PlaySoundEffect(6, 127);
                    description = selected + EQUIPMENT_DESCRIPTION_ITEM_BASE;
                }
            }
        }

        if (SaveState->stock[CurrentCharacter][EquipmentCells[selected].item] != ITEM_STOCK_UNAVAILABLE) {
            if (description > EQUIPMENT_DESCRIPTION_CAPACITY_LIMIT) {
                u = name_uv[0];
                if (EquipmentCells[selected].name > EQUIPMENT_NAME_ROWS - 1)
                    u += names->w;
                names->u = u;
                names->v = name_uv[1] +
                    (short)(EquipmentCells[selected].name % EQUIPMENT_NAME_ROWS) * names->h;
                DrawSprite(names, 1);
            }
            if (last_description != description) {
                last_description = description;
                PrepareEquipmentDescription(EquipmentDescriptions[description], 0);
            }
            DrawEquipmentDescription(-128, 54);
        }
        capacity->x = 44;
        capacity->v = (short)(remaining / 10) * capacity->h;
        DrawSprite(capacity, 1);
        capacity->x = 54;
        capacity->v = (short)(remaining % 10) * capacity->h;
        DrawSprite(capacity, 1);
        for (i = 0, shown = 0; i < EQUIPMENT_SLOT_COUNT; i++) {
            if (slots[i].count) {
                icon = &ItemIcons[slots[i].item];
                icon->x = 130 - shown;
                shown += 24;
                icon->y = 90;
                DrawSprite(icon, 2);
                if (i != 0)
                    DrawHudNumber(slots[i].count, icon->x + 10, icon->y + 10, 1);
            }
        }
        for (i = 0; i < EQUIPMENT_CELL_COUNT; i++) {
            cell = &EquipmentCells[i];
            if (SaveState->stock[CurrentCharacter][cell->item] != ITEM_STOCK_UNAVAILABLE) {
                icon = &ItemIcons[cell->item];
                icon->x = cell->x;
                icon->y = cell->y;
                /* The selected 0xf0 tint is stored through a signed byte. */
                *(signed char *)&icon->b = i == selected ?
                    (signed char)EQUIPMENT_ICON_SELECTED : EQUIPMENT_ICON_UNSELECTED;
                icon->r = icon->g = icon->b;
                DrawSprite(icon, 2);
                DrawHudNumber(SaveState->stock[CurrentCharacter][cell->item],
                    icon->x + 10, icon->y + 10, 1);
            }
        }
        for (i = EQUIPMENT_RING_COUNT - 1; i >= 0; i--) {
            if (i == 0) {
                rings[0]->x = EquipmentCells[selected].x;
                rings[0]->y = EquipmentCells[selected].y;
            } else {
                rings[i]->x = rings[i - 1]->x;
                rings[i]->y = rings[i - 1]->y;
            }
            rings[i]->rotate += 0x4000 << (i + 1);
            DrawSprite(rings[i], 2);
        }
        DrawBackground(background, 3);
        if (fade) {
            if (fade > 0) {
                fade -= EQUIPMENT_FADE_STEP;
                DrawPatternedScreenBlend(fade, SCREEN_BLEND_UNIFORM, 2, 0);
            } else {
                fade -= EQUIPMENT_FADE_STEP;
                DrawPatternedScreenBlend(abs(fade), SCREEN_BLEND_UNIFORM, 2, 0);
                if (fade <= -EQUIPMENT_FADE_LIMIT)
                    break;
            }
        }
        PresentFrame(0);
    }
    FreeBackground(background);
    FreeSprite(names);
    FreeSprite(capacity);
    for (i = 0; i < EQUIPMENT_RING_COUNT;)
        FreeSprite(rings[i++]);
    for (i = 0; i < EQUIPMENT_CELL_COUNT; i++) {
        icon = &ItemIcons[EquipmentCells[i].item];
        icon->b = TEXTURE_NEUTRAL_COLOR;
        icon->g = TEXTURE_NEUTRAL_COLOR;
        icon->r = TEXTURE_NEUTRAL_COLOR;
    }
    rect.w = 320;
    rect.x = 0;
    rect.y = 0;
    rect.h = 480;
    ClearImage(&rect, 0, 0, 0);
    DrawSync(0);
    memset(SaveState->carried_inventory, 0, SAVED_CARRIED_INVENTORY_CLEAR_BYTES);
    for (i = 0; i < EQUIPMENT_SLOT_COUNT; i++) {
        if (slots[i].count) {
            if (cancelled) {
                /* Includes the grapple, despite its free initial allocation. */
                SaveState->stock[CurrentCharacter][slots[i].item] += slots[i].count;
            } else if (slots[i].item == ITEM_ARMOR) {
                SaveState->equipment_flags |= SAVED_EQUIPMENT_ARMOR;
            } else {
                SaveState->carried_inventory[slots[i].item] = slots[i].count;
            }
        }
    }
    return cancelled;
}
