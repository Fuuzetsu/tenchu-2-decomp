#include "hud.h"
#include "actor_ai.h"
#include "gpu_packets.h"

void InitHud(void)
{
    int i;

    HudPlayerFrame.x = -100;
    HudPlayerFrame.y = 82;
    HudPlayerFill.x = -87;
    HudPlayerFill.y = 88;
    HudEnemyFrame.x = -120;
    HudEnemyFrame.y = -92;
    HudEnemyFill.x = -120;
    HudEnemyFill.y = -92;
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
}

void DrawHud(void)
{
    int i, breath_width;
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
    if (PlayerActor->breath != ACTOR_BREATH_MAX) {
        breath_width = PlayerActor->breath * 51 / 100;
        setXYWH(&HudBreathQuad, -113, 83, breath_width, 2);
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

    for (i = 0; i < HUD_TRACKED_ACTOR_COUNT; i++) {
        if (HudTrackedActors[i]) {
            DrawHudNumber(HudTrackedActors[i]->health, i * 60 - 96, -87, 1);
            HudEnemyFill.x = i * 60 - 120;
            HudEnemyFill.w = HudTrackedActors[i]->health * 50 / HudTrackedActors[i]->max_health + 3;
            if (HudEnemyFill.w < 15 && (HudPulse & 1)) {
                HudEnemyFill.r = 32;
                HudEnemyFill.g = 32;
                HudEnemyFill.b = 32;
            } else {
                HudEnemyFill.r = 128;
                HudEnemyFill.g = 128;
                HudEnemyFill.b = 128;
            }
            if (HudTrackedActors[i]->flags & ACTOR_POISONED) {
                HudEnemyFill.r = 32;
                HudEnemyFill.b = 32;
                HudEnemyFill.g += 63;
            }
            DrawSprite(&HudEnemyFill, 1);
            HudEnemyFrame.x = i * 60 - 120;
            DrawSprite(&HudEnemyFrame, 1);
            if (HudHealthTimers[i] > 0 && --HudHealthTimers[i] < 1)
                HudTrackedActors[i] = 0;
        }
    }
}

#include "../shared/hud_number.inc"

void ShowActorHealth(Actor *actor)
{
    int i;

    /* An existing entry keeps its original lifetime. */
    for (i = 0; i < HUD_TRACKED_ACTOR_COUNT; i++) {
        if (HudTrackedActors[i] == actor)
            return;
    }
    for (i = 0; i < HUD_TRACKED_ACTOR_COUNT; i++) {
        if (!HudTrackedActors[i])
            break;
    }
    if (i != HUD_TRACKED_ACTOR_COUNT) {
        HudTrackedActors[i] = actor;
        if ((actor->kind & 0xe0) == 0xe0)
            HudHealthTimers[i] = HUD_HEALTH_PERMANENT;
        else
            HudHealthTimers[i] = HUD_HEALTH_LIFETIME;
    }
}
