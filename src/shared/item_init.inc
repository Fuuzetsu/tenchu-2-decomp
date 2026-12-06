#if TRIAL_ITEM_RESOURCES
#include "trial_item.h"
#else
#include "item.h"
#endif
#include "actor_control.h"
#include "effect.h"
#include "file.h"
#include "hud.h"
#include "memory.h"
#if !TRIAL_ITEM_RESOURCES
#include "save_state.h"
#include "sequence.h"
#endif

void *memset(void *destination, int value, unsigned int size);
int sprintf(char *destination, const char *format, ...);

void InitMissionItems(void)
{
    void *data;
    PointerBundle *archive;
    /* Campaign map-image loading uses this buffer. The shared declaration
     * remains in trial, whose original frame retains the same reservation. */
    char path[256];
    int i, record;

    data = LoadFile(ItemTextureArchivePath);
    archive = RelocatePointerBundle(data);
    LoadTimBundle(data);
    /* The bundle upload frees the archive; retail still reads its retained bytes. */
    for (i = 0; i < ITEM_INVENTORY_COUNT; i++)
        InitEffectSprite(&ItemIcons[i],
            PrepareItemImage((unsigned long *)archive->entries[i + ITEM_IMAGE_ICON_BASE]), 0);
    InitEffectSprite(&ItemIcons[ITEM_SELECTION_ICON], PrepareItemImage((unsigned long *)archive->entries[ITEM_IMAGE_SELECTION]), 5);
    InitEffectSprite(&HudPlayerFrame, PrepareItemImage((unsigned long *)archive->entries[ITEM_IMAGE_PLAYER_FRAME]), 0);
    InitEffectSprite(&HudAwarenessIcons[HUD_AWARENESS_PROXIMITY], PrepareItemImage((unsigned long *)archive->entries[ITEM_IMAGE_PROXIMITY]), 5);
    InitEffectSprite(&HudAwarenessIcons[HUD_AWARENESS_SUSPICIOUS], PrepareItemImage((unsigned long *)archive->entries[ITEM_IMAGE_SUSPICIOUS]), 5);
    InitEffectSprite(&HudAwarenessIcons[HUD_AWARENESS_COMBAT], PrepareItemImage((unsigned long *)archive->entries[ITEM_IMAGE_COMBAT]), 5);
    InitEffectSprite(&HudAwarenessIcons[HUD_AWARENESS_ALERTED], PrepareItemImage((unsigned long *)archive->entries[ITEM_IMAGE_ALERTED]), 5);
    InitEffectSprite(&HudPlayerFill, PrepareItemImage((unsigned long *)archive->entries[ITEM_IMAGE_PLAYER_FILL]), 0);
    InitEffectSprite(&HudEnemyFrame, PrepareItemImage((unsigned long *)archive->entries[ITEM_IMAGE_ENEMY_FRAME]), 0);
    InitEffectSprite(&HudEnemyFill, PrepareItemImage((unsigned long *)archive->entries[ITEM_IMAGE_ENEMY_FILL]), 0);
    InitEffectFlatQuad(&PaperQuad, PrepareItemImage((unsigned long *)archive->entries[ITEM_IMAGE_PAPER]), 5);
    PaperQuad.r0 = 64;
    PaperQuad.g0 = 96;
    PaperQuad.b0 = 64;
#if TRIAL_ITEM_RESOURCES
    InitEffectSprite(&ItemIcons[TRIAL_ITEM_DOCUMENT], PrepareItemImage((unsigned long *)archive->entries[ITEM_IMAGE_TRIAL_DOCUMENT]), 0);
    InitEffectSprite(&ItemIcons[TRIAL_ITEM_SCROLL_1], PrepareItemImage((unsigned long *)archive->entries[ITEM_IMAGE_TRIAL_SCROLL_1]), 0);
    InitEffectSprite(&ItemIcons[TRIAL_ITEM_SCROLL_2], PrepareItemImage((unsigned long *)archive->entries[ITEM_IMAGE_TRIAL_SCROLL_2]), 0);
    InitEffectSprite(&ItemIcons[TRIAL_ITEM_SCROLL_3], PrepareItemImage((unsigned long *)archive->entries[ITEM_IMAGE_TRIAL_SCROLL_3]), 0);
#endif
    vfree(data);

#if !TRIAL_ITEM_RESOURCES
    if (CurrentMap != GAME_MAP_TRAINING_VILLAGE) {
        sprintf(path, MissionMapImageFormat, MissionMapImageDirectory, CurrentMap);
        data = LoadFile(path);
        LoadTimImage(data);
        vfree(data);
    }
    memset(MapExplorationBits, 0, sizeof(SaveState->map_exploration));
    for (record = 0; record < 11; record++) {
        i = MissionSequenceStarts[CurrentCharacter][record];
        if (CurrentSequence < i || i < 0)
            break;
    }
    record = SaveState->records[CurrentCharacter][record - 1].time_tenths;
    if ((unsigned int)record - 1u < MISSION_RECORD_UNCLEARED - 1)
        MissionMapRevealed = 1;
    else
        MissionMapRevealed = 0;
#endif

    ItemStorage = valloc(ITEM_SLOT_COUNT * sizeof(ItemSlot));
    ItemModels[ITEM_SHURIKEN] = CreateModelInstance(LoadFile(ItemShurikenModelPath));
    for (i = 0; i < ITEM_MODEL_COUNT; i++)
        ItemModels[i] = ItemModels[ITEM_SHURIKEN];
    ItemModels[ITEM_GRAPPLE] = CreateModelInstance(LoadFile(ItemGrappleModelPath));
    ItemModels[ITEM_ARROW] = CreateModelInstance(LoadFile(ItemArrowModelPath));
    ItemModels[ITEM_CALTROPS] = CreateModelInstance(LoadFile(ItemCaltropsModelPath));
    ItemModels[ITEM_SPEAR_TRAP] = CreateModelInstance(LoadFile(ItemSpearModelPath));
    ItemModels[ITEM_KUNAI] = CreateModelInstance(LoadFile(ItemKunaiModelPath));
    ItemModels[ITEM_PIPE_MODEL] = CreateModelInstance(LoadFile(ItemGunModelPath));
    ColoredRiceModels[0] = CreateModelInstance(LoadFile(ItemRiceModel1Path));
    ColoredRiceModels[1] = CreateModelInstance(LoadFile(ItemRiceModel2Path));
    ColoredRiceModels[2] = CreateModelInstance(LoadFile(ItemRiceModel3Path));
    ColoredRiceModels[3] = CreateModelInstance(LoadFile(ItemRiceModel4Path));
    ColoredRiceModels[4] = CreateModelInstance(LoadFile(ItemRiceModel5Path));
#if TRIAL_ITEM_RESOURCES
    ItemModels[TRIAL_ITEM_DOCUMENT] = CreateModelInstance(LoadFile(ItemMiisyoModelPath));
    ItemModels[TRIAL_ITEM_SCROLL_1] = CreateModelInstance(LoadFile(ItemMaki1ModelPath));
    ItemModels[TRIAL_ITEM_SCROLL_2] = CreateModelInstance(LoadFile(ItemMaki2ModelPath));
    ItemModels[TRIAL_ITEM_SCROLL_3] = CreateModelInstance(LoadFile(ItemMaki3ModelPath));
#else
    ItemModels[ITEM_MINE] = CreateModelInstance(LoadFile(ItemMineModelPath));
    ItemModels[ITEM_SMOKE_BOMB] = CreateModelInstance(LoadFile(ItemSmokeBombModelPath));
    ItemModels[ITEM_GRENADE] = CreateModelInstance(LoadFile(ItemGrenadeModelPath));
    ItemModels[ITEM_HEALING_POTION] = CreateModelInstance(LoadFile(ItemHealingPotionModelPath));
    ItemModels[ITEM_ANTIDOTE] = CreateModelInstance(LoadFile(ItemAntidoteModelPath));
    ItemModels[ITEM_SLEEPING_BOMB] = CreateModelInstance(LoadFile(ItemSleepingBombModelPath));
    ItemModels[ITEM_RESURRECTION] = CreateModelInstance(LoadFile(ItemTeleportModelPath));
    ItemModels[ITEM_POISONED_RICE] = CreateModelInstance(LoadFile(ItemPoisonedRiceModelPath));
    ItemModels[ITEM_UNLOCK_BOX] = CreateModelInstance(LoadFile(ItemBoxModelPath));
    ItemModels[ITEM_HEALING_RICE] = CreateModelInstance(LoadFile(ItemHealingRiceModelPath));
#endif
    ConcealmentMode = CONCEALMENT_NONE;
#if TRIAL_ITEM_RESOURCES
    for (i = TRIAL_OBJECTIVE_ITEM_COUNT - 1; i >= 0; i--)
        TrialItemCarriers[i] = 0;
#else
    ItemModels[ITEM_FIRE_ARROW] = ItemModels[ITEM_ARROW];
    ItemModels[ITEM_COLORED_RICE] = ItemModels[ITEM_MINE];
#endif
    {
        short empty_item = -1;

        for (i = ITEM_NOTIFICATION_COUNT - 1; i >= 0; i--)
            ItemNotifications[i].item = empty_item;
    }
    ResetItems();
}
