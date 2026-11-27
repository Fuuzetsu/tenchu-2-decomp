/* Complete draft: only the highlight-color load differs (240 versus -16).
 * The 256-byte frame and 52-byte switch table already match. */
#include "mission_scenario.h"
#include "audio.h"
#include "effect.h"
#include "file.h"
#include "hud.h"
#include "item.h"
#include "pad.h"
#include "save_state.h"

void *memset(void *destination, int value, unsigned int size);
int abs(int value);

short SelectMissionEquipment(void)
{
    GsSPRITE *rings[3];
    int name_uv[2];
    EquipmentSlot slots[6];
    short history[32];
    PadInput input;
    RECT rect;
    GsBG *background;
    GsSPRITE *names, *capacity, *icon;
    PointerBundle *images;
    EquipmentCell *cell;
    int i, u;
    int selected = 0, fade = 240;
    short description = 3;
    short shown, remaining, cancelled = 0, last_description = -1;
    unsigned int buttons, previous;

    if ((unsigned short)CurrentMap < 2) {
        memset(SaveState->carried_inventory, 0, 30);
        SaveState->carried_inventory[ITEM_GRAPPLE] = 1;
        if (CurrentMap == 1) {
            SaveState->carried_inventory[ITEM_HEALING_POTION] = 1;
            SaveState->carried_inventory[ITEM_SHURIKEN] = 5;
        }
        return 0;
    }

    remaining = 12;
    if (SaveState->game_flags & GAME_FLAG_ALL_GRAND_MASTERS)
        remaining = 24;
    images = RelocatePointerBundle(LoadFile(EquipmentImageArchivePath));
    background = CreateBackground(LoadTimImage((unsigned long *)images->entries[0]));
    names = CreateSprite(LoadTimImage((unsigned long *)images->entries[1]));
    names->x = -70;
    names->y = 45;
    names->mx = (names->w /= 2) / 2;
    names->my = (names->h /= 10) / 2;
    name_uv[0] = names->u;
    name_uv[1] = names->v;
    capacity = CreateSprite(LoadTimImage((unsigned long *)images->entries[2]));
    capacity->y = -73;
    capacity->my = (capacity->h /= 10) / 2;
    for (i = 0; i < 3; i++) {
        rings[i] = CreateSprite(LoadTimImage((unsigned long *)images->entries[i + 4]));
        rings[i]->attribute |= 0x50000000;
    }
    FreePointerBundle(images);
    memset(slots, 0, sizeof(slots));
    slots[0].item = ITEM_GRAPPLE;
    slots[0].count = 1;

    /* Retail leaves the first button value and command history uninitialized. */
    for (;;) {
        previous = buttons;
        ReadPadPorts();
        buttons = GetPadInput(&input, 0);
        if (previous != buttons) {
            for (i = 25; i > 0; i--)
                history[i] = history[i - 1];
            history[0] = buttons;
            for (i = 0; i < 17; i++) {
                if (EquipmentUnlockCommand[i] != history[i])
                    break;
            }
            if (i == 17) {
                PlaySoundEffect(2, 127);
                for (i = 0; i < 30; i++) {
                    if (SaveState->stock[CurrentCharacter][i] == 255)
                        SaveState->stock[CurrentCharacter][i] = 0;
                }
            }
            for (i = 0; i < 7; i++) {
                if (EquipmentRefillCommand[i] != history[i])
                    break;
            }
            if (i == 7) {
                PlaySoundEffect(2, 127);
                for (i = 0; i < 30; i++) {
                    if (SaveState->stock[CurrentCharacter][i] < 99)
                        SaveState->stock[CurrentCharacter][i]++;
                }
            }
        }

        if (fade == 0) {
            if (buttons == 9) {
                fade = -8;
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
                        description = selected + 3;
                    }
                    if (buttons == 8) {
                        PlaySoundEffect(2, 127);
                        fade = -8;
                        buttons = 0;
                    }
                }
                if (!(previous & 0x2000) && (buttons & 0x2000)) {
                    if (SaveState->stock[CurrentCharacter][EquipmentCells[selected].item] == 0 ||
                        SaveState->stock[CurrentCharacter][EquipmentCells[selected].item] == 255) {
                        description = -2;
                    } else if (remaining == 0) {
                        description = 2;
                    } else {
                        for (i = 0; i < 6; i++) {
                            if (!slots[i].count)
                                break;
                            if (slots[i].item == EquipmentCells[selected].item) {
                                switch (EquipmentCells[selected].item) {
                                case ITEM_COLORED_RICE:
                                    if (slots[i].count == 5)
                                        i = 6;
                                    break;
                                case ITEM_POISON_DART:
                                    if (slots[i].count == 5)
                                        i = 6;
                                    break;
                                case ITEM_SLEEPING_BOMB:
                                    if (slots[i].count == 3)
                                        i = 6;
                                    break;
                                case ITEM_INVISIBILITY:
                                    if (slots[i].count == 3)
                                        i = 6;
                                    break;
                                case ITEM_FIRE_ARROW:
                                    if (slots[i].count == 3)
                                        i = 6;
                                    break;
                                case ITEM_TELEPORT:
                                    if (slots[i].count == 2)
                                        i = 6;
                                    break;
                                case ITEM_FIRE_BREATH:
                                    if (slots[i].count == 1)
                                        i = 6;
                                    break;
                                case ITEM_ARMOR:
                                    if (slots[i].count == 1)
                                        i = 6;
                                    break;
                                case ITEM_RESURRECTION:
                                    if (slots[i].count == 1)
                                        i = 6;
                                    break;
                                }
                                if (i != 6)
                                    break;
                                description = 0;
                            }
                        }
                        if (i == 6) {
                            description = 1;
                        } else if (i < 6) {
                            PlaySoundEffect(7, 127);
                            SaveState->stock[CurrentCharacter][EquipmentCells[selected].item]--;
                            remaining--;
                            slots[i].item = EquipmentCells[selected].item;
                            slots[i].count++;
                        }
                    }
                    if (description < 3) {
                        PlaySoundEffect(6, 127);
                        if (description < 0)
                            description = selected + 3;
                    }
                } else if (!(previous & 0x4000) && (buttons & 0x4000)) {
                    for (i = 0; i < 6; i++) {
                        if (slots[i].count && slots[i].item == EquipmentCells[selected].item)
                            break;
                    }
                    if (i != 6) {
                        SaveState->stock[CurrentCharacter][EquipmentCells[selected].item]++;
                        remaining++;
                        if (--slots[i].count == 0) {
                            for (; i < 5; i++) {
                                slots[i].item = slots[i + 1].item;
                                slots[i].count = slots[i + 1].count;
                            }
                            slots[5].count = 0;
                            slots[5].item = 0;
                        }
                    }
                    PlaySoundEffect(6, 127);
                    description = selected + 3;
                }
            }
        }

        if (SaveState->stock[CurrentCharacter][EquipmentCells[selected].item] != 255) {
            if (description > 2) {
                u = name_uv[0];
                if (EquipmentCells[selected].name > 9)
                    u += names->w;
                names->u = u;
                names->v = name_uv[1] + (short)(EquipmentCells[selected].name % 10) * names->h;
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
        for (i = 0, shown = 0; i < 6; i++) {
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
        for (i = 0; i < 19; i++) {
            cell = &EquipmentCells[i];
            if (SaveState->stock[CurrentCharacter][cell->item] != 255) {
                icon = &ItemIcons[cell->item];
                icon->x = cell->x;
                icon->y = cell->y;
                icon->b = i == selected ? 240 : 96;
                icon->r = icon->g = icon->b;
                DrawSprite(icon, 2);
                DrawHudNumber(SaveState->stock[CurrentCharacter][cell->item],
                    icon->x + 10, icon->y + 10, 1);
            }
        }
        for (i = 2; i >= 0; i--) {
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
                fade -= 8;
                DrawPatternedScreenBlend(fade, 0, 2, 0);
            } else {
                fade -= 8;
                DrawPatternedScreenBlend(abs(fade), 0, 2, 0);
                if (fade <= -240)
                    break;
            }
        }
        PresentFrame(0);
    }
    FreeBackground(background);
    FreeSprite(names);
    FreeSprite(capacity);
    for (i = 0; i < 3;)
        FreeSprite(rings[i++]);
    for (i = 0; i < 19; i++) {
        icon = &ItemIcons[EquipmentCells[i].item];
        icon->b = 128;
        icon->g = 128;
        icon->r = 128;
    }
    rect.w = 320;
    rect.x = 0;
    rect.y = 0;
    rect.h = 480;
    ClearImage(&rect, 0, 0, 0);
    DrawSync(0);
    memset(SaveState->carried_inventory, 0, 30);
    for (i = 0; i < 6; i++) {
        if (slots[i].count) {
            if (cancelled) {
                SaveState->stock[CurrentCharacter][slots[i].item] += slots[i].count;
            } else if (slots[i].item == ITEM_ARMOR) {
                SaveState->equipment_flags |= 2;
            } else {
                SaveState->carried_inventory[slots[i].item] = slots[i].count;
            }
        }
    }
    return cancelled;
}
