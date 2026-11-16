#ifndef TENCHU2_HUD_H
#define TENCHU2_HUD_H

#include "actor.h"

extern GsSPRITE HudAwarenessIcons[4], HudDigit;
extern GsSPRITE HudPlayerFrame, HudPlayerFill, HudEnemyFrame, HudEnemyFill;
extern POLY_F4 HudQuad, HudBreathQuad;
extern Actor *HudTrackedActors[5];
extern int HudHealthTimers[5], HudPulse;

void InitHud(void);
void DrawHud(void);
int DrawHudNumber(int value, short x, short y, int priority);
void ShowActorHealth(Actor *actor);
void DrawItemHud(void);
int DrawPickupNotifications(void);

#endif
