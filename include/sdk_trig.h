#ifndef TENCHU2_SDK_TRIG_H
#define TENCHU2_SDK_TRIG_H

#include "geometry.h"

/* PsyQ's shared quarter wave includes both endpoints, in 12-bit fixed point. */
extern short SdkSineTable[1025];
extern short SdkAtanTable[1025];

/* Rotation helpers read sine in the low halfword and cosine in the high one. */
extern unsigned int SdkRotationTrig[4096];

/* GEO_00's helper expects the already reduced 0..4095 angle from rsin. */
int sin_1(int angle);

#endif
