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
        HudPlayerFill.r = TEXTURE_NEUTRAL_COLOR;
        HudPlayerFill.g = TEXTURE_NEUTRAL_COLOR;
        HudPlayerFill.b = TEXTURE_NEUTRAL_COLOR;
    }
    if (PlayerActor->flags & ACTOR_POISONED) {
        HudPlayerFill.r = 0;
        HudPlayerFill.b = 0;
        HudPlayerFill.g += 31;
    }
    DrawSprite(&HudPlayerFill, 1);
    if (PlayerActor->breath != ACTOR_BREATH_MAX) {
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
        HudAwarenessIcons[HUD_AWARENESS_SUSPICIOUS].r = color;
        HudAwarenessIcons[HUD_AWARENESS_SUSPICIOUS].g = color;
        HudAwarenessIcons[HUD_AWARENESS_SUSPICIOUS].b = color;
        DrawSprite(&HudAwarenessIcons[HUD_AWARENESS_SUSPICIOUS], 1);
        HudPulse += 2;
        break;
    case ACTOR_RADAR_COMBAT:
        HudAwarenessIcons[HUD_AWARENESS_COMBAT].r = color;
        HudAwarenessIcons[HUD_AWARENESS_COMBAT].g = color;
        HudAwarenessIcons[HUD_AWARENESS_COMBAT].b = color;
        DrawSprite(&HudAwarenessIcons[HUD_AWARENESS_COMBAT], 1);
        HudPulse += 4;
        break;
    case ACTOR_RADAR_ALERTED:
        HudAwarenessIcons[HUD_AWARENESS_ALERTED].r = color;
        HudAwarenessIcons[HUD_AWARENESS_ALERTED].g = color;
        HudAwarenessIcons[HUD_AWARENESS_ALERTED].b = color;
        DrawSprite(&HudAwarenessIcons[HUD_AWARENESS_ALERTED], 1);
        HudPulse += 4;
        break;
    case ACTOR_RADAR_HIDDEN:
        break;
    default:
        HudAwarenessIcons[HUD_AWARENESS_PROXIMITY].r = color;
        HudAwarenessIcons[HUD_AWARENESS_PROXIMITY].g = color;
        HudAwarenessIcons[HUD_AWARENESS_PROXIMITY].b = color;
        DrawHudNumber(ActorRadarValue, -110, 97, 1);
        HudAwarenessIcons[HUD_AWARENESS_PROXIMITY].scalex =
            HudAwarenessIcons[HUD_AWARENESS_PROXIMITY].scaley =
            ActorRadarValue * 3072 / 100 + 1024;
        DrawSprite(&HudAwarenessIcons[HUD_AWARENESS_PROXIMITY], 1);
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
        sprite->scalex = sprite->scaley = SPRITE_UNIT_SCALE;
        count = TrialRemainingEnemies - (short)(TrialRemainingEnemies % TRIAL_ENEMY_ICON_GROUP);
        if (count >= TRIAL_ENEMY_ICON_GROUP) {
            DrawHudNumber(count, sprite->x + 10, sprite->y + 8, 1);
            DrawSprite(sprite, 1);
            sprite->x += 18;
        }
        sprite->r = 127;
        sprite->scalex = sprite->scaley = SPRITE_UNIT_SCALE;
        for (count = 0; count < (short)(TrialRemainingEnemies % TRIAL_ENEMY_ICON_GROUP); count++) {
            DrawSprite(sprite, 1);
            sprite->x += 12;
        }
    }

    for (count = 0; count < HUD_TRACKED_ACTOR_COUNT; count++) {
        if (HudTrackedActors[count]) {
            DrawHudNumber(HudTrackedActors[count]->health, count * 60 - 96, -81, 1);
            HudEnemyFill.x = count * 60 - 120;
            HudEnemyFill.w = HudTrackedActors[count]->health * 50 / HudTrackedActors[count]->max_health + 3;
            if (HudEnemyFill.w < 15 && (HudPulse & 1)) {
                HudEnemyFill.r = 32;
                HudEnemyFill.g = 32;
                HudEnemyFill.b = 32;
            } else {
                HudEnemyFill.r = TEXTURE_NEUTRAL_COLOR;
                HudEnemyFill.g = TEXTURE_NEUTRAL_COLOR;
                HudEnemyFill.b = TEXTURE_NEUTRAL_COLOR;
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
