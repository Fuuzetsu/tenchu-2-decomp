#ifndef TENCHU2_TRIAL_ACTOR_H
#define TENCHU2_TRIAL_ACTOR_H

#include "actor.h"

extern short TrialActorTextureSlot;
extern char TrialMenuMotionPath[];

ModelHeader *LoadTrialActorModel(short kind, char *name);
/* The overlay passes the usual motion stage argument; this loader ignores it. */
void LoadTrialMenuMotion(short mode, short stage);

#endif
