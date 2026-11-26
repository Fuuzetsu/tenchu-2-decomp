#include "trial_hud.h"

void ResetTrialFailurePrompt(short unused)
{
    TrialFailureIntroSprite.r = TrialFailureIntroSprite.g = TrialFailureIntroSprite.b = 128;
    TrialFailurePromptTicks = 180;
    TrialTimeNoticeTicks = 0;
}

void DrawTrialFailurePrompt(void)
{
    int label_v = TrialPromptLabelSprite.v;
    int action_v = TrialPromptActionSprite.v;
    int x;

    DrawTrialMissionTimer();
    /* Count down through the introduction, its 32-tick fade-out, then the
     * choice's 32-tick fade-in. Decrement before selecting the phase. */
    if (TrialFailurePromptTicks > 0) {
        TrialFailurePromptTicks--;
        if (TrialFailurePromptTicks < 32) {
            TrialFailureChoiceSprite.r = TrialFailureChoiceSprite.g = TrialFailureChoiceSprite.b =
                (32 - (unsigned char)TrialFailurePromptTicks) * 4;
            DrawSprite(&TrialFailureChoiceSprite, 1);
        } else if (TrialFailurePromptTicks < 64) {
            TrialFailureIntroSprite.r = TrialFailureIntroSprite.g = TrialFailureIntroSprite.b =
                ((unsigned char)TrialFailurePromptTicks - 32) * 4;
            DrawSprite(&TrialFailureIntroSprite, 1);
        } else
            DrawSprite(&TrialFailureIntroSprite, 1);
    } else
        DrawSprite(&TrialFailureChoiceSprite, 1);

    x = -(TrialPromptLabelSprite.w + TrialPromptActionSprite.w + 8);
    TrialPromptLabelSprite.x = x + (TrialPromptLabelSprite.w >> 1);
    TrialPromptLabelSprite.y = 100;
    TrialPromptLabelSprite.v = label_v;
    DrawSprite(&TrialPromptLabelSprite, 1);
    x += TrialPromptLabelSprite.w;
    TrialPromptActionSprite.x = x + (TrialPromptActionSprite.w >> 1);
    TrialPromptActionSprite.y = 100;
    TrialPromptActionSprite.v = action_v - 128;
    DrawSprite(&TrialPromptActionSprite, 1);
    x += TrialPromptActionSprite.w + 4;
    TrialPromptLabelSprite.x = x + (TrialPromptLabelSprite.w >> 1);
    TrialPromptLabelSprite.v = label_v + 16;
    DrawSprite(&TrialPromptLabelSprite, 1);
    x += TrialPromptLabelSprite.w;
    TrialPromptActionSprite.x = x + (TrialPromptActionSprite.w >> 1);
    TrialPromptActionSprite.v = action_v + 112;
    DrawSprite(&TrialPromptActionSprite, 1);
    TrialPromptLabelSprite.v = label_v;
    TrialPromptActionSprite.v = action_v;
}
