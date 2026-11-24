#include "actor_control.h"

/* The death controller consumes at most one event on an exact frame match.
 * Blood parameters pack a body part in bits 0..5 and quarter-turns in 6..7.
 * Keep the -1 markers and shared sequences; no frame catch-up is performed. */

StealthEvent RikimaruFrontStealthEvents[9] = {
    {11, STEALTH_EFFECT_VICTIM_VOICE, 14},
    {12, STEALTH_EFFECT_ATTACKER_CUE, 12},
    {13, STEALTH_EFFECT_BLOOD, 1},
    {30, STEALTH_EFFECT_BLOOD, 1},
    {45, STEALTH_EFFECT_BLOOD, 1},
    {74, STEALTH_EFFECT_ATTACKER_CUE, 15},
    {75, STEALTH_EFFECT_BLOOD, 1},
    {116, STEALTH_EFFECT_VICTIM_VOICE, 24},
    {-1, 0, 0},
};

StealthEvent RikimaruBackStealthEvents[7] = {
    {20, STEALTH_EFFECT_VICTIM_VOICE, 13},
    {34, STEALTH_EFFECT_ATTACKER_CUE, 15},
    {35, STEALTH_EFFECT_BLOOD, 2},
    {36, STEALTH_EFFECT_CONTROL, STEALTH_FOCUS_VICTIM},
    {70, STEALTH_EFFECT_VICTIM_VOICE, 19},
    {110, STEALTH_EFFECT_VICTIM_VOICE, 24},
    {-1, 0, 0},
};

StealthEvent RikimaruRightStealthEvents[9] = {
    {30, STEALTH_EFFECT_VICTIM_VOICE, 13},
    {61, STEALTH_EFFECT_ATTACKER_CUE, 12},
    {62, STEALTH_EFFECT_BLOOD, 1 | (2 << 6)},
    {115, STEALTH_EFFECT_ATTACKER_CUE, 11},
    {116, STEALTH_EFFECT_ATTACKER_CUE, 15},
    {117, STEALTH_EFFECT_BLOOD, 1},
    {135, STEALTH_EFFECT_VICTIM_VOICE, 24},
    {150, STEALTH_EFFECT_CONTROL, STEALTH_FINISH},
    {-1, 0, 0},
};

StealthEvent RikimaruLeftStealthEvents[9] = {
    {19, STEALTH_EFFECT_ATTACKER_CUE, 5},
    {20, STEALTH_EFFECT_BLOOD, 2},
    {44, STEALTH_EFFECT_ATTACKER_CUE, 12},
    {45, STEALTH_EFFECT_VICTIM_VOICE, 14},
    {46, STEALTH_EFFECT_BLOOD, 1 | (2 << 6)},
    {95, STEALTH_EFFECT_ATTACKER_CUE, 15},
    {96, STEALTH_EFFECT_BLOOD, 1},
    {110, STEALTH_EFFECT_VICTIM_VOICE, 24},
    {-1, 0, 0},
};

StealthEvent RikimaruFallingStealthEvents[8] = {
    {11, STEALTH_EFFECT_ATTACKER_CUE, 12},
    {20, STEALTH_EFFECT_BLOOD, 2},
    {43, STEALTH_EFFECT_ATTACKER_CUE, 14},
    {44, STEALTH_EFFECT_VICTIM_VOICE, 14},
    {59, STEALTH_EFFECT_ATTACKER_CUE, 15},
    {60, STEALTH_EFFECT_BLOOD, 1 | (2 << 6)},
    {72, STEALTH_EFFECT_VICTIM_VOICE, 24},
    {-1, 0, 0},
};

StealthEvent RikimaruCrouchingStealthEvents[10] = {
    {17, STEALTH_EFFECT_ATTACKER_CUE, 13},
    {18, STEALTH_EFFECT_VICTIM_VOICE, 13},
    {26, STEALTH_EFFECT_ATTACKER_CUE, 13},
    {35, STEALTH_EFFECT_VICTIM_VOICE, 24},
    {51, STEALTH_EFFECT_ATTACKER_CUE, 12},
    {52, STEALTH_EFFECT_BLOOD, 2 | (2 << 6)},
    {53, STEALTH_EFFECT_VICTIM_VOICE, 14},
    {120, STEALTH_EFFECT_ATTACKER_CUE, 15},
    {121, STEALTH_EFFECT_BLOOD, 2 | (2 << 6)},
    {-1, 0, 0},
};

StealthEvent RikimaruDrawingStealthEvents[10] = {
    {16, STEALTH_EFFECT_ATTACKER_CUE, 14},
    {17, STEALTH_EFFECT_VICTIM_VOICE, 13},
    {41, STEALTH_EFFECT_ATTACKER_CUE, 14},
    {42, STEALTH_EFFECT_VICTIM_VOICE, 14},
    {66, STEALTH_EFFECT_ATTACKER_CUE, 14},
    {109, STEALTH_EFFECT_VICTIM_VOICE, 24},
    {129, STEALTH_EFFECT_ATTACKER_CUE, 14},
    {130, STEALTH_EFFECT_BLOOD, 2 | (2 << 6)},
    {161, STEALTH_EFFECT_CONTROL, STEALTH_FINISH},
    {-1, 0, 0},
};

StealthEvent AyameFrontStealthEvents[12] = {
    {6, STEALTH_EFFECT_ATTACKER_CUE, 15},
    {7, STEALTH_EFFECT_BLOOD, 2},
    {8, STEALTH_EFFECT_VICTIM_VOICE, 13},
    {15, STEALTH_EFFECT_ATTACKER_CUE, 15},
    {16, STEALTH_EFFECT_BLOOD, 2},
    {35, STEALTH_EFFECT_ATTACKER_CUE, 11},
    {40, STEALTH_EFFECT_ATTACKER_CUE, 12},
    {41, STEALTH_EFFECT_BLOOD, 1 | (1 << 6)},
    {42, STEALTH_EFFECT_ATTACKER_CUE, 15},
    {43, STEALTH_EFFECT_BLOOD, 1 | (3 << 6)},
    {56, STEALTH_EFFECT_VICTIM_VOICE, 24},
    {-1, 0, 0},
};

StealthEvent AyameBackStealthEvents[6] = {
    {15, STEALTH_EFFECT_VICTIM_VOICE, 13},
    {37, STEALTH_EFFECT_ATTACKER_CUE, 15},
    {38, STEALTH_EFFECT_BLOOD, 2},
    {44, STEALTH_EFFECT_CONTROL, STEALTH_FOCUS_VICTIM},
    {58, STEALTH_EFFECT_VICTIM_VOICE, 24},
    {-1, 0, 0},
};

StealthEvent AyameRightStealthEvents[8] = {
    {20, STEALTH_EFFECT_ATTACKER_CUE, 11},
    {21, STEALTH_EFFECT_ATTACKER_CUE, 12},
    {22, STEALTH_EFFECT_VICTIM_VOICE, 13},
    {23, STEALTH_EFFECT_BLOOD, 1 | (2 << 6)},
    {52, STEALTH_EFFECT_ATTACKER_CUE, 15},
    {61, STEALTH_EFFECT_VICTIM_VOICE, 24},
    {120, STEALTH_EFFECT_VICTIM_VOICE, 24},
    {-1, 0, 0},
};

StealthEvent AyameLeftStealthEvents[8] = {
    {11, STEALTH_EFFECT_ATTACKER_CUE, 12},
    {12, STEALTH_EFFECT_VICTIM_VOICE, 13},
    {13, STEALTH_EFFECT_BLOOD, 2},
    {30, STEALTH_EFFECT_ATTACKER_CUE, 11},
    {40, STEALTH_EFFECT_VICTIM_VOICE, 24},
    {83, STEALTH_EFFECT_ATTACKER_CUE, 15},
    {84, STEALTH_EFFECT_BLOOD, 2 | (2 << 6)},
    {-1, 0, 0},
};

StealthEvent AyameFallingStealthEvents[10] = {
    {10, STEALTH_EFFECT_ATTACKER_CUE, 15},
    {11, STEALTH_EFFECT_BLOOD, 2 | (2 << 6)},
    {13, STEALTH_EFFECT_VICTIM_VOICE, 13},
    {56, STEALTH_EFFECT_ATTACKER_CUE, 11},
    {61, STEALTH_EFFECT_ATTACKER_CUE, 12},
    {62, STEALTH_EFFECT_BLOOD, 1 | (2 << 6)},
    {86, STEALTH_EFFECT_ATTACKER_CUE, 15},
    {87, STEALTH_EFFECT_BLOOD, 1},
    {106, STEALTH_EFFECT_VICTIM_VOICE, 24},
    {-1, 0, 0},
};

StealthEvent AyameCrouchingStealthEvents[10] = {
    {10, STEALTH_EFFECT_ATTACKER_CUE, 15},
    {11, STEALTH_EFFECT_VICTIM_VOICE, 13},
    {12, STEALTH_EFFECT_BLOOD, 13},
    {31, STEALTH_EFFECT_VICTIM_VOICE, 24},
    {42, STEALTH_EFFECT_ATTACKER_CUE, 12},
    {43, STEALTH_EFFECT_VICTIM_VOICE, 14},
    {83, STEALTH_EFFECT_ATTACKER_CUE, 15},
    {84, STEALTH_EFFECT_BLOOD, 1},
    {111, STEALTH_EFFECT_ATTACKER_CUE, 14},
    {-1, 0, 0},
};

StealthEvent AyameDrawingStealthEvents[5] = {
    {22, STEALTH_EFFECT_VICTIM_VOICE, 14},
    {50, STEALTH_EFFECT_ATTACKER_CUE, 11},
    {70, STEALTH_EFFECT_ATTACKER_CUE, 14},
    {115, STEALTH_EFFECT_VICTIM_VOICE, 24},
    {-1, 0, 0},
};

StealthEvent TatsumaruFrontStealthEvents[5] = {
    {12, STEALTH_EFFECT_VICTIM_VOICE, 13},
    {105, STEALTH_EFFECT_ATTACKER_CUE, 14},
    {148, STEALTH_EFFECT_VICTIM_VOICE, 23},
    {169, STEALTH_EFFECT_VICTIM_VOICE, 24},
    {-1, 0, 0},
};

StealthEvent TatsumaruBackStealthEvents[10] = {
    {20, STEALTH_EFFECT_VICTIM_VOICE, 14},
    {41, STEALTH_EFFECT_CONTROL, STEALTH_HOLD_WEAPON},
    {92, STEALTH_EFFECT_ATTACKER_CUE, 12},
    {93, STEALTH_EFFECT_BLOOD, 1 | (2 << 6)},
    {149, STEALTH_EFFECT_ATTACKER_CUE, 15},
    {150, STEALTH_EFFECT_BLOOD, 1},
    {176, STEALTH_EFFECT_VICTIM_VOICE, 23},
    {201, STEALTH_EFFECT_VICTIM_VOICE, 24},
    {218, STEALTH_EFFECT_CONTROL, STEALTH_RELEASE_WEAPON},
    {-1, 0, 0},
};

StealthEvent TatsumaruRightStealthEvents[10] = {
    {10, STEALTH_EFFECT_CONTROL, STEALTH_HOLD_WEAPON},
    {13, STEALTH_EFFECT_ATTACKER_CUE, 15},
    {19, STEALTH_EFFECT_ATTACKER_CUE, 23},
    {128, STEALTH_EFFECT_BLOOD, 2},
    {129, STEALTH_EFFECT_BLOOD, 2 | (2 << 6)},
    {130, STEALTH_EFFECT_CONTROL, STEALTH_FOCUS_VICTIM},
    {151, STEALTH_EFFECT_VICTIM_VOICE, 24},
    {174, STEALTH_EFFECT_CONTROL, STEALTH_FREEZE_ROOT},
    {216, STEALTH_EFFECT_CONTROL, STEALTH_RELEASE_WEAPON},
    {-1, 0, 0},
};

StealthEvent TatsumaruLeftStealthEvents[11] = {
    {5, STEALTH_EFFECT_VICTIM_VOICE, 13},
    {17, STEALTH_EFFECT_ATTACKER_CUE, 13},
    {19, STEALTH_EFFECT_CONTROL, STEALTH_HOLD_WEAPON},
    {32, STEALTH_EFFECT_ATTACKER_CUE, 15},
    {33, STEALTH_EFFECT_BLOOD, 2},
    {46, STEALTH_EFFECT_ATTACKER_CUE, 13},
    {47, STEALTH_EFFECT_VICTIM_VOICE, 14},
    {59, STEALTH_EFFECT_VICTIM_VOICE, 24},
    {99, STEALTH_EFFECT_CONTROL, STEALTH_RELEASE_WEAPON},
    {107, STEALTH_EFFECT_CONTROL, STEALTH_FINISH},
    {-1, 0, 0},
};

StealthEvent TatsumaruFallingStealthEvents[7] = {
    {10, STEALTH_EFFECT_ATTACKER_CUE, 13},
    {11, STEALTH_EFFECT_VICTIM_VOICE, 13},
    {27, STEALTH_EFFECT_VICTIM_VOICE, 24},
    {39, STEALTH_EFFECT_ATTACKER_CUE, 11},
    {42, STEALTH_EFFECT_ATTACKER_CUE, 14},
    {43, STEALTH_EFFECT_BLOOD, 2},
    {-1, 0, 0},
};

StealthEvent TatsumaruCrouchingStealthEvents[15] = {
    {20, STEALTH_EFFECT_VICTIM_VOICE, 13},
    {30, STEALTH_EFFECT_ATTACKER_CUE, 10},
    {42, STEALTH_EFFECT_VICTIM_VOICE, 24},
    {48, STEALTH_EFFECT_CONTROL, STEALTH_FREEZE_ROOT},
    {60, STEALTH_EFFECT_CONTROL, STEALTH_HOLD_WEAPON},
    {104, STEALTH_EFFECT_ATTACKER_CUE, 15},
    {105, STEALTH_EFFECT_BLOOD, 1},
    {106, STEALTH_EFFECT_VICTIM_VOICE, 13},
    {124, STEALTH_EFFECT_ATTACKER_CUE, 12},
    {125, STEALTH_EFFECT_BLOOD, 1 | (2 << 6)},
    {165, STEALTH_EFFECT_ATTACKER_CUE, 15},
    {166, STEALTH_EFFECT_BLOOD, 1 | (1 << 6)},
    {167, STEALTH_EFFECT_BLOOD, 1 | (3 << 6)},
    {201, STEALTH_EFFECT_CONTROL, STEALTH_RELEASE_WEAPON},
    {-1, 0, 0},
};

StealthEvent TatsumaruMapTwelveStealthEvents[5] = {
    {18, STEALTH_EFFECT_ATTACKER_CUE, 13},
    {20, STEALTH_EFFECT_VICTIM_VOICE, 13},
    {50, STEALTH_EFFECT_VICTIM_VOICE, 23},
    {88, STEALTH_EFFECT_VICTIM_VOICE, 24},
    {-1, 0, 0},
};

/* Style order: drawing, falling, crouching, front, back, right, left.
 * Tatsumaru drawing and back attacks share one sequence. */
StealthEvent *StealthEventTables[3][7] = {
    {
        RikimaruDrawingStealthEvents,
        RikimaruFallingStealthEvents,
        RikimaruCrouchingStealthEvents,
        RikimaruFrontStealthEvents,
        RikimaruBackStealthEvents,
        RikimaruRightStealthEvents,
        RikimaruLeftStealthEvents,
    },
    {
        AyameDrawingStealthEvents,
        AyameFallingStealthEvents,
        AyameCrouchingStealthEvents,
        AyameFrontStealthEvents,
        AyameBackStealthEvents,
        AyameRightStealthEvents,
        AyameLeftStealthEvents,
    },
    {
        TatsumaruBackStealthEvents,
        TatsumaruFallingStealthEvents,
        TatsumaruCrouchingStealthEvents,
        TatsumaruFrontStealthEvents,
        TatsumaruBackStealthEvents,
        TatsumaruRightStealthEvents,
        TatsumaruLeftStealthEvents,
    },
};
