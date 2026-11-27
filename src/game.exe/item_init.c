#include "item.h"
#include "actor_control.h"
#include "effect.h"
#include "file.h"
#include "hud.h"
#include "memory.h"
#include "save_state.h"
#include "sequence.h"

void *memset(void *destination, int value, unsigned int size);
int sprintf(char *destination, const char *format, ...);

void InitMissionItems(void)
{
    void *data;
    PointerBundle *archive;
    char path[256];
    int i, record;

    data = LoadFile(ItemTextureArchivePath);
    archive = RelocatePointerBundle(data);
    LoadTimBundle(data);
    /* The bundle upload frees the archive; retail still reads its retained bytes. */
    for (i = 0; i < 21; i++)
        InitEffectSprite(&ItemIcons[i],
            PrepareItemImage((unsigned long *)archive->entries[i + 42]), 0);
    InitEffectSprite(&ItemIcons[21], PrepareItemImage((unsigned long *)archive->entries[63]), 5);
    InitEffectSprite(&HudPlayerFrame, PrepareItemImage((unsigned long *)archive->entries[34]), 0);
    InitEffectSprite(&HudAwarenessIcons[0], PrepareItemImage((unsigned long *)archive->entries[36]), 5);
    InitEffectSprite(&HudAwarenessIcons[1], PrepareItemImage((unsigned long *)archive->entries[37]), 5);
    InitEffectSprite(&HudAwarenessIcons[2], PrepareItemImage((unsigned long *)archive->entries[38]), 5);
    InitEffectSprite(&HudAwarenessIcons[3], PrepareItemImage((unsigned long *)archive->entries[39]), 5);
    InitEffectSprite(&HudPlayerFill, PrepareItemImage((unsigned long *)archive->entries[40]), 0);
    InitEffectSprite(&HudEnemyFrame, PrepareItemImage((unsigned long *)archive->entries[35]), 0);
    InitEffectSprite(&HudEnemyFill, PrepareItemImage((unsigned long *)archive->entries[41]), 0);
    InitEffectFlatQuad(&PaperQuad, PrepareItemImage((unsigned long *)archive->entries[64]), 5);
    PaperQuad.r0 = 64;
    PaperQuad.g0 = 96;
    PaperQuad.b0 = 64;
    vfree(data);

    if (CurrentMap != 0) {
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

    ItemStorage = valloc(32 * sizeof(ItemSlot));
    ItemModels[4] = CreateModelInstance(LoadFile(ItemShurikenModelPath));
    for (i = 0; i < 32; i++)
        ItemModels[i] = ItemModels[4];
    ItemModels[0] = CreateModelInstance(LoadFile(ItemGrappleModelPath));
    ItemModels[22] = CreateModelInstance(LoadFile(ItemArrowModelPath));
    ItemModels[5] = CreateModelInstance(LoadFile(ItemCaltropsModelPath));
    ItemModels[24] = CreateModelInstance(LoadFile(ItemSpearModelPath));
    ItemModels[30] = CreateModelInstance(LoadFile(ItemKunaiModelPath));
    ItemModels[23] = CreateModelInstance(LoadFile(ItemGunModelPath));
    ColoredRiceModels[0] = CreateModelInstance(LoadFile(ItemRiceModel1Path));
    ColoredRiceModels[1] = CreateModelInstance(LoadFile(ItemRiceModel2Path));
    ColoredRiceModels[2] = CreateModelInstance(LoadFile(ItemRiceModel3Path));
    ColoredRiceModels[3] = CreateModelInstance(LoadFile(ItemRiceModel4Path));
    ColoredRiceModels[4] = CreateModelInstance(LoadFile(ItemRiceModel5Path));
    ItemModels[7] = CreateModelInstance(LoadFile(ItemMineModelPath));
    ItemModels[10] = CreateModelInstance(LoadFile(ItemSmokeBombModelPath));
    ItemModels[6] = CreateModelInstance(LoadFile(ItemGrenadeModelPath));
    ItemModels[1] = CreateModelInstance(LoadFile(ItemHealingPotionModelPath));
    ItemModels[2] = CreateModelInstance(LoadFile(ItemAntidoteModelPath));
    ItemModels[18] = CreateModelInstance(LoadFile(ItemSleepingBombModelPath));
    ItemModels[20] = CreateModelInstance(LoadFile(ItemTeleportModelPath));
    ItemModels[11] = CreateModelInstance(LoadFile(ItemPoisonedRiceModelPath));
    ItemModels[31] = CreateModelInstance(LoadFile(ItemBoxModelPath));
    ItemModels[15] = CreateModelInstance(LoadFile(ItemHealingRiceModelPath));
    ConcealmentMode = 0;
    ItemModels[9] = ItemModels[22];
    ItemModels[12] = ItemModels[7];
    {
        short empty_item = -1;

        for (i = 3; i >= 0; i--)
            ItemNotifications[i].item = empty_item;
    }
    ResetItems();
}

#include "../shared/item_free.inc"
