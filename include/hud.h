#ifndef TENCHU2_HUD_H
#define TENCHU2_HUD_H

#include "actor.h"

enum HudAwarenessIcon {
    HUD_AWARENESS_PROXIMITY,
    HUD_AWARENESS_SUSPICIOUS,
    HUD_AWARENESS_COMBAT,
    HUD_AWARENESS_ALERTED,
    HUD_AWARENESS_ICON_COUNT
};

enum {
    HUD_TRACKED_ACTOR_COUNT = 5,
    HUD_HEALTH_LIFETIME = 300,
    HUD_HEALTH_PERMANENT = -1
};

extern GsSPRITE HudAwarenessIcons[HUD_AWARENESS_ICON_COUNT], HudDigit;
extern GsSPRITE HudPlayerFrame, HudPlayerFill, HudEnemyFrame, HudEnemyFill;
extern POLY_F4 HudQuad, HudBreathQuad;
extern Actor *HudTrackedActors[HUD_TRACKED_ACTOR_COUNT];
extern int HudHealthTimers[HUD_TRACKED_ACTOR_COUNT], HudPulse;

void InitHud(void);
void DrawHud(void);
int DrawHudNumber(int value, short x, short y, int priority);
void ShowActorHealth(Actor *actor);
void DrawItemHud(void);
int DrawPickupNotifications(void);

#endif
