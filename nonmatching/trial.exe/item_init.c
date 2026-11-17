#include "item.h"
#include "actor_control.h"
#include "effect.h"
#include "file.h"
#include "hud.h"
#include "memory.h"

extern Actor *TrialItemCarriers[4];
extern char ItemMiisyoModelPath[], ItemMaki1ModelPath[], ItemMaki2ModelPath[], ItemMaki3ModelPath[];

void InitMissionItems(void)
{
    void *data;
    PointerBundle *archive;
    int i;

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
    InitEffectSprite(&ItemIcons[1], PrepareItemImage((unsigned long *)archive->entries[77]), 0);
    InitEffectSprite(&ItemIcons[7], PrepareItemImage((unsigned long *)archive->entries[75]), 0);
    InitEffectSprite(&ItemIcons[8], PrepareItemImage((unsigned long *)archive->entries[74]), 0);
    InitEffectSprite(&ItemIcons[9], PrepareItemImage((unsigned long *)archive->entries[76]), 0);
    vfree(data);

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
    ItemModels[1] = CreateModelInstance(LoadFile(ItemMiisyoModelPath));
    ItemModels[7] = CreateModelInstance(LoadFile(ItemMaki1ModelPath));
    ItemModels[8] = CreateModelInstance(LoadFile(ItemMaki2ModelPath));
    ItemModels[9] = CreateModelInstance(LoadFile(ItemMaki3ModelPath));
    ConcealmentMode = 0;
    for (i = 3; i >= 0; i--)
        TrialItemCarriers[i] = 0;
    {
        short empty_item = -1;

        for (i = 3; i >= 0; i--)
            ItemNotifications[i].item = empty_item;
    }
    ResetItems();
}
