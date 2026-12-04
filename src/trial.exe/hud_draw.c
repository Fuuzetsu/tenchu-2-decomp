#include "trial_hud.h"
#include "gpu_packets.h"

void DrawTrialMissionHud(void)
{
    int count;
    GsSPRITE *sprite;
    unsigned char color;

    DrawItemHud();
    DrawHudNumber(PlayerActor->health, -64, 96, 1);
    HudPlayerFill.w = PlayerActor->health * 57 / PlayerActor->max_health;
    if (HudPlayerFill.w < 14 && (HudPulse & 1)) {
        HudPlayerFill.r = 224;
        HudPlayerFill.g = 224;
        HudPlayerFill.b = 224;
    } else {
        HudPlayerFill.r = 128;
        HudPlayerFill.g = 128;
        HudPlayerFill.b = 128;
    }
    if (PlayerActor->flags & ACTOR_POISONED) {
        HudPlayerFill.r = 0;
        HudPlayerFill.b = 0;
        HudPlayerFill.g += 31;
    }
    DrawSprite(&HudPlayerFill, 1);
    if (PlayerActor->breath != 100) {
        count = PlayerActor->breath * 51 / 100;
        setXYWH(&HudBreathQuad, -113, 83, count, 2);
        DrawFlatQuad(&HudBreathQuad, 1, 0);
    }
    if (HudPulse >= 16)
        color = 31 - (unsigned char)HudPulse * 8;
    else
        color = (unsigned char)HudPulse * 8 + 32;
    switch (ActorRadarValue) {
    case ACTOR_RADAR_SUSPICIOUS:
        HudAwarenessIcons[1].r = color;
        HudAwarenessIcons[1].g = color;
        HudAwarenessIcons[1].b = color;
        DrawSprite(&HudAwarenessIcons[1], 1);
        HudPulse += 2;
        break;
    case ACTOR_RADAR_COMBAT:
        HudAwarenessIcons[2].r = color;
        HudAwarenessIcons[2].g = color;
        HudAwarenessIcons[2].b = color;
        DrawSprite(&HudAwarenessIcons[2], 1);
        HudPulse += 4;
        break;
    case ACTOR_RADAR_ALERTED:
        HudAwarenessIcons[3].r = color;
        HudAwarenessIcons[3].g = color;
        HudAwarenessIcons[3].b = color;
        DrawSprite(&HudAwarenessIcons[3], 1);
        HudPulse += 4;
        break;
    case ACTOR_RADAR_HIDDEN:
        break;
    default:
        HudAwarenessIcons[0].r = color;
        HudAwarenessIcons[0].g = color;
        HudAwarenessIcons[0].b = color;
        DrawHudNumber(ActorRadarValue, -110, 97, 1);
        HudAwarenessIcons[0].scalex = HudAwarenessIcons[0].scaley =
            ActorRadarValue * 3072 / 100 + 1024;
        DrawSprite(&HudAwarenessIcons[0], 1);
        HudPulse++;
        break;
    }
    DrawSprite(&HudPlayerFrame, 1);
    if (HudPulse > 30)
        HudPulse = 0;

    DrawTrialMissionTimer();
    if ((TrialMissionFlags & TRIAL_MISSION_OBJECTIVE_MASK) == TRIAL_OBJECTIVE_ELIMINATE_ALL) {
        sprite = &TrialEnemyCountSprites[(GameTick & 2) >> 1];
        sprite->r = 255;
        sprite->x = -40;
        sprite->y = 88;
        sprite->scalex = sprite->scaley = 4096;
        count = TrialRemainingEnemies - (short)(TrialRemainingEnemies % 5);
        if (count >= 5) {
            DrawHudNumber(count, sprite->x + 10, sprite->y + 8, 1);
            DrawSprite(sprite, 1);
            sprite->x += 18;
        }
        sprite->r = 127;
        sprite->scalex = sprite->scaley = 4096;
        for (count = 0; count < (short)(TrialRemainingEnemies % 5); count++) {
            DrawSprite(sprite, 1);
            sprite->x += 12;
        }
    }

    for (count = 0; count < 5; count++) {
        if (HudTrackedActors[count]) {
            DrawHudNumber(HudTrackedActors[count]->health, count * 60 - 96, -81, 1);
            HudEnemyFill.x = count * 60 - 120;
            HudEnemyFill.w = HudTrackedActors[count]->health * 50 / HudTrackedActors[count]->max_health + 3;
            if (HudEnemyFill.w < 15 && (HudPulse & 1)) {
                HudEnemyFill.r = 32;
                HudEnemyFill.g = 32;
                HudEnemyFill.b = 32;
            } else {
                HudEnemyFill.r = 128;
                HudEnemyFill.g = 128;
                HudEnemyFill.b = 128;
            }
            if (HudTrackedActors[count]->flags & ACTOR_POISONED) {
                HudEnemyFill.r = 32;
                HudEnemyFill.b = 32;
                HudEnemyFill.g += 63;
            }
            DrawSprite(&HudEnemyFill, 1);
            HudEnemyFrame.x = count * 60 - 120;
            DrawSprite(&HudEnemyFrame, 1);
            if (HudHealthTimers[count] > 0 && --HudHealthTimers[count] < 1)
                HudTrackedActors[count] = 0;
        }
    }
}
