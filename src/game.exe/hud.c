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
    for (i = 0; i < 4; i++) {
        HudAwarenessIcons[i].x = -130;
        HudAwarenessIcons[i].y = 85;
    }
    for (i = 0; i < 5; i++) {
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
    if (PlayerActor->breath != 100) {
        breath_width = PlayerActor->breath * 51 / 100;
        setXYWH(&HudBreathQuad, -113, 83, breath_width, 2);
        DrawFlatQuad(&HudBreathQuad, 1, 0);
    }
    if (HudPulse >= 16)
        color = 31 - (unsigned char)HudPulse * 8;
    else
        color = (unsigned char)HudPulse * 8 + 32;
    switch (ActorRadarValue) {
    case 0:
        HudAwarenessIcons[1].r = color;
        HudAwarenessIcons[1].g = color;
        HudAwarenessIcons[1].b = color;
        DrawSprite(&HudAwarenessIcons[1], 1);
        HudPulse += 2;
        break;
    case -1:
        HudAwarenessIcons[2].r = color;
        HudAwarenessIcons[2].g = color;
        HudAwarenessIcons[2].b = color;
        DrawSprite(&HudAwarenessIcons[2], 1);
        HudPulse += 4;
        break;
    case -2:
        HudAwarenessIcons[3].r = color;
        HudAwarenessIcons[3].g = color;
        HudAwarenessIcons[3].b = color;
        DrawSprite(&HudAwarenessIcons[3], 1);
        HudPulse += 4;
        break;
    case -32768:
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

    for (i = 0; i < 5; i++) {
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

int DrawHudNumber(int value, short x, short y, int priority)
{
    int count = 0;
    int base;

    base = HudDigit.u;
    HudDigit.x = x;
    HudDigit.y = y;
    if (value == 0) {
        GsSPRITE *digit = &HudDigit;

        digit->u = base;
        *(unsigned long *)&digit->r = 0x80808080;
        DrawSprite(digit, priority);
        *(unsigned long *)&digit->r = 0;
        digit->x++;
        digit->y++;
        DrawSprite(digit, priority);
        count = 1;
    } else if (value < 0)
        value = -value;
    while (value) {
        GsSPRITE *digit = &HudDigit;

        *(unsigned long *)&digit->r = 0x80808080;
        digit->u = base + value % 10 * 4;
        DrawSprite(digit, priority);
        *(unsigned long *)&digit->r = 0;
        digit->x++;
        digit->y++;
        DrawSprite(digit, priority);
        digit->x -= 6;
        digit->y--;
        count++;
        value /= 10;
    }
    HudDigit.u = base;
    return count;
}

void ShowActorHealth(Actor *actor)
{
    int i;

    for (i = 0; i < 5; i++) {
        if (HudTrackedActors[i] == actor)
            return;
    }
    for (i = 0; i < 5; i++) {
        if (!HudTrackedActors[i])
            break;
    }
    if (i != 5) {
        HudTrackedActors[i] = actor;
        if ((actor->kind & 0xe0) == 0xe0)
            HudHealthTimers[i] = -1;
        else
            HudHealthTimers[i] = 300;
    }
}
