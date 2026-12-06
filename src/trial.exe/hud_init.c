#include "trial_hud.h"
#include "gpu_packets.h"
#include "memory.h"

/* Centre the stored 16-bit sprite height after atlas-row division. */
static inline short SpriteVerticalCenter(unsigned int height)
{
    return (unsigned short)height >> 1;
}

void InitTrialMissionHud(void)
{
    int i;
    void *data;
    PointerBundle *archive;

    HudPlayerFrame.x = -100;
    HudPlayerFrame.y = 82;
    HudPlayerFill.x = -87;
    HudPlayerFill.y = 88;
    HudEnemyFrame.x = -120;
    HudEnemyFrame.y = -86;
    HudEnemyFill.x = -120;
    HudEnemyFill.y = -86;
    for (i = 0; i < HUD_AWARENESS_ICON_COUNT; i++) {
        HudAwarenessIcons[i].x = -130;
        HudAwarenessIcons[i].y = 85;
    }
    for (i = 0; i < HUD_TRACKED_ACTOR_COUNT; i++) {
        HudTrackedActors[i] = 0;
        HudHealthTimers[i] = 0;
    }
    setPolyF4(&HudQuad);
    setRGB0(&HudQuad, 0, 0, 1);
    setPolyF4(&HudBreathQuad);
    setRGB0(&HudBreathQuad, 32, 64, 128);

    data = LoadFile(TrialHudArchivePath);
    archive = RelocatePointerBundle(data);
    InitEffectSprite(&TrialClockSprite,
                     LoadTimImage((unsigned long *)archive->entries[0]), 0);
    TrialClockSprite.h /= TRIAL_CLOCK_GLYPH_COUNT;
    TrialClockSprite.my = SpriteVerticalCenter(TrialClockSprite.h);
    InitEffectSprite(&TrialEnemyCountSprites[0],
                     LoadTimImage((unsigned long *)archive->entries[1]), 0);
    InitEffectSprite(&TrialEnemyCountSprites[1],
                     LoadTimImage((unsigned long *)archive->entries[2]), 0);
    InitEffectSprite(&TrialObjectiveSprite,
                     LoadTimImage((unsigned long *)archive->entries[3]), 0);
    TrialObjectiveSprite.x = 100;
    TrialObjectiveSprite.y = -98;
    InitEffectSprite(&TrialTimeNoticeTemplate,
                     LoadTimImage((unsigned long *)archive->entries[4]), 5);
    TrialTimeNoticeTemplate.x = 0;
    TrialTimeNoticeTemplate.y = -72;
    TrialTimeNoticeTemplate.h /= TRIAL_NOTICE_ROW_COUNT;
    TrialTimeNoticeTemplate.my = SpriteVerticalCenter(TrialTimeNoticeTemplate.h);
    TrialTimeNoticeSprite = TrialTimeNoticeTemplate;
    InitEffectSprite(&TrialTimeLimitSprite,
                     LoadTimImage((unsigned long *)archive->entries[5]), 0);
    TrialTimeLimitSprite.x = -90;
    TrialTimeLimitSprite.y = -98;
    InitEffectSprite(&TrialPromptLabelSprite,
                     LoadTimImage((unsigned long *)archive->entries[6]), 0);
    TrialPromptLabelSprite.h /= TRIAL_PROMPT_LABEL_ROWS;
    TrialPromptLabelSprite.my = SpriteVerticalCenter(TrialPromptLabelSprite.h);
    InitEffectSprite(&TrialPromptActionSprite,
                     LoadTimImage((unsigned long *)archive->entries[7]), 0);
    TrialPromptActionSprite.h = TRIAL_PROMPT_ROW_HEIGHT;
    TrialPromptActionSprite.my = TRIAL_PROMPT_ROW_HEIGHT / 2;
    InitEffectSprite(&TrialPromptSprite,
                     LoadTimImage((unsigned long *)archive->entries[8]), 0);
    InitEffectSprite(&TrialFailureChoiceSprite,
                     LoadTimImage((unsigned long *)archive->entries[9]), 0);
    TrialFailureChoiceSprite.x = 0;
    TrialFailureChoiceSprite.y = -40;
    InitEffectSprite(&TrialFailureIntroSprite,
                     LoadTimImage((unsigned long *)archive->entries[10]), 0);
    TrialFailureIntroSprite.x = 0;
    TrialFailureIntroSprite.y = -40;
    vfree(data);
    TrialTimeNoticeTicks = 0;
    TrialFailurePromptTicks = 0;
    TrialDisplayedTicks = 0;
}
