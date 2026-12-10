#ifndef TENCHU2_ACTOR_AI_H
#define TENCHU2_ACTOR_AI_H

#include "actor_control.h"
#include "debug_menu.h"

/* Zero leaves the cached sight result unchanged. The two negative outcomes
 * distinguish losing sight from being outside the notice cone/range. Alert and
 * bait logic can also select these outcomes without a new geometry sample. */
enum ActorSightResult {
    ACTOR_SIGHT_LOST = -2,
    ACTOR_SIGHT_UNSEEN = -1,
    ACTOR_SIGHT_UNCHANGED = 0,
    ACTOR_SIGHT_RECOGNIZED = 1,
    ACTOR_SIGHT_NOTICED = 2
};

enum ActorSightPosture {
    ACTOR_SIGHT_STANDING = 0,
    ACTOR_SIGHT_CROUCHING = 1,
    ACTOR_SIGHT_POSTURE_COUNT = 2
};

enum {
    ACTOR_SIGHT_SCAN_PERIOD = 32,
    ACTOR_SIGHT_AXIS_LIMIT = 32767,
    ACTOR_SIGHT_STANDING_HALF_ANGLE = 700,
    ACTOR_SIGHT_CROUCHING_HALF_ANGLE = 350,
    ACTOR_SIGHT_RAY_MAX_STEP = 100
};

/* Fractions of the difficulty-indexed duration. Negative short arguments to
 * SetActorAlert instead supply an explicit, negated tick count. Other values
 * retain the original full-duration fallback. */
enum ActorAlertDurationMode {
    ACTOR_ALERT_HALF_DURATION = 1,
    ACTOR_ALERT_THREE_QUARTER_DURATION = 2,
    ACTOR_ALERT_FULL_DURATION = 3
};

/* Positive values are proximity percentages. The other HUD/music outcomes
 * come from the signed distance accumulator, not directly from sight results. */
enum ActorRadarResult {
    ACTOR_RADAR_HIDDEN = -32768,
    ACTOR_RADAR_ALERTED = -2,
    ACTOR_RADAR_COMBAT = -1,
    ACTOR_RADAR_SUSPICIOUS = 0
};

/* Ordinary positive distances indicate proximity; negative distances indicate
 * suspicion. Zero selects combat, while the alert sentinel is below -range. */
enum ActorRadarDistance {
    ACTOR_RADAR_DISTANCE_ALERTED = -32768,
    ACTOR_RADAR_DISTANCE_NONE = 0x7fffffff,
    ACTOR_RADAR_RANGE = 24000
};

enum ActorLayoutCapacity {
    ACTOR_PLACEMENT_COUNT = 40,
    ACTOR_ROUTE_COUNT = 20,
    ACTOR_ROUTE_POINT_COUNT = 8
};

/* GAME waypoints encode relative turns. TRIAL uses absolute direction indices
 * instead; both formats use -1 as their end/return marker. */
enum ActorPatrolTurn {
    ACTOR_PATROL_TURN_LEFT = 1,
    ACTOR_PATROL_TURN_RIGHT = 2,
    ACTOR_PATROL_TURN_AROUND = 4
};

enum {
    ACTOR_PATROL_END = -1,
    ACTOR_PATROL_ARRIVAL_RANGE = 500,
    ACTOR_PATROL_FORWARD_CONE = 300,
    ACTOR_PATROL_GESTURE_ODDS = 18000,
    ACTOR_PATROL_OBSTACLE_TURN = 600
};

/* These are shared by the two input dispatchers, not by every AI callback.
 * The confused-hurt marker is cleared on reentry to ordinary combat. */
enum {
    ACTOR_BEHAVIOR_CONFUSED_HURT = 50,
    ACTOR_INPUT_DIRECT_PROBE_REACH = 1000,
    ACTOR_INPUT_AI_PROBE_REACH = 1500,
    ACTOR_INPUT_HURT_TURN_ANGLE = 200,
    ACTOR_INPUT_FORCED_STEP_TICKS = 30,
    ACTOR_INPUT_FORCED_JUMP_TICKS = 15
};

/* Healing rice is considered after these optional attack-item groups, even
 * when neither bit is set. Each original random draw remains independent. */
enum ActorCombatItemChoice {
    ACTOR_COMBAT_ITEM_BOMBS = 1,
    ACTOR_COMBAT_ITEM_PROJECTILES = 2
};

/* The blade, unarmed and heavy callbacks share these phase meanings. Other
 * callbacks reuse ActorThinking.phase for different state machines. */
enum ActorMeleePhase {
    ACTOR_MELEE_CHASE = 0,
    ACTOR_MELEE_ENGAGE = 1
};

/* Shared distances/timing in the wait and pursuit search callbacks. */
enum {
    ACTOR_SEARCH_NEAR_DISTANCE = 2000,
    ACTOR_SEARCH_FAR_DISTANCE = 4000,
    ACTOR_SEARCH_TURN_ANGLE = 200,
    ACTOR_SEARCH_ADVANCE_TICKS = 31,
    ACTOR_SEARCH_FOCUS_TICKS = 250
};

enum ActorCombatRange {
    ACTOR_COMBAT_APPROACH_RANGE = 0,
    ACTOR_COMBAT_CLOSE_RANGE = 1,
    ACTOR_COMBAT_RANGE_COUNT = 2
};

enum {
    ACTOR_COMBAT_PROGRAM_COUNT = 6,
    /* The range table has no sixth column, despite the six-way dispatch. */
    ACTOR_COMBAT_RANGE_CATEGORY_COUNT = 5,
    ACTOR_MELEE_DECISION_FRAMES = 10,
    ACTOR_COMBAT_COUNTER_MAX = 255,
    ACTOR_COMBAT_CONTACT_TICKS = 10,
    ACTOR_COMBAT_WAIT_PER_DIFFICULTY = 10,
    ACTOR_COMBAT_TURN_ANGLE = 200,
    ACTOR_MELEE_DODGE_ALIGN_ANGLE = 200,
    ACTOR_MELEE_JUMP_ATTACK_RANGE = 3000,
    /* Direct item requests elsewhere still work at this difficulty. */
    ACTOR_ITEM_CHOOSER_DISABLED_DIFFICULTY = GAME_DIFFICULTY_EASY,
    ACTOR_COMBAT_PHASE_STEP = 0x6db,
    ACTOR_COMBAT_PHASE_MASK = 4095
};

typedef struct ActorThinkingRegistration {
    short code;
    ActorThinkingFunction function;
} ActorThinkingRegistration;

typedef struct ActorSightRange {
    int notice, recognize, forget;
} ActorSightRange;

typedef struct ActorPlacement {
    short kind, route;
    unsigned short thinking;
    short yaw;
    int x, y, z, actor_index;
} ActorPlacement;

typedef struct ActorRoutePoint {
    int x, action, z, wait;
} ActorRoutePoint;

typedef struct ActorRoute {
    short owner, count;
    ActorRoutePoint points[ACTOR_ROUTE_POINT_COUNT];
} ActorRoute;

typedef struct MissionActorLayout {
    VECTOR start;
    ActorPlacement actors[ACTOR_PLACEMENT_COUNT];
    ActorRoute routes[ACTOR_ROUTE_COUNT];
} MissionActorLayout;

enum {
    ACTOR_LAYOUT_PLACEMENTS_OFFSET = sizeof(VECTOR),
    ACTOR_LAYOUT_ROUTES_OFFSET = sizeof(VECTOR) +
        ACTOR_PLACEMENT_COUNT * sizeof(ActorPlacement)
};

extern ActorThinkingRegistration ActorThinkingRegistrations[];
extern ActorThinking *CurrentActorThinking;
extern short ActorAlertTimer;
extern short ActorVisibility; /* Current ActorSightResult, including overrides. */
extern int ActorFacingAngle;
/* Snapshot of Actor.flags used and eventually published by input dispatch.
 * Its low bits use ActorAwareness. Keep it separate from live actor flags,
 * including the original early exits. */
extern unsigned int ActorThinkingFlags;
extern VECTOR ActorNoticePosition; /* pad marks a supplied alert location. */
extern short ActorAlertDurations[3];
extern PadCommand ActorCommandTables[3][5];
#define ActorStandingCommands ActorCommandTables[0]
#define ActorCrouchingCommands ActorCommandTables[1]
#define ActorJumpingCommands ActorCommandTables[2]
extern ActorSightRange ActorSightRanges[ACTOR_SIGHT_POSTURE_COUNT];
extern short CorpseObserverIndex;
extern ActorPlacement ActorPlacements[];
extern ActorRoute ActorRoutes[];
extern VECTOR ActorPlacementOrigin;
extern char ActorLayoutFormat[], ActorLayoutDirectory[];
/* The owner retains the 256-byte interval before ActorNoticePosition. */
extern char ActorLayoutErrorBuffer[], ActorLayoutSizeErrorFormat[];
extern ActorThinkingFunction ActorCombatPrograms[];
extern short ActorCombatPhase, ActorItemOdds[3];
extern int ActorCombatProbabilities[];
extern short ActorCombatRanges[ACTOR_COMBAT_RANGE_COUNT][ACTOR_COMBAT_RANGE_CATEGORY_COUNT];
extern short ActorPlayerInput;
/* Reset when the player is processed, then accumulated in actor update order.
 * Early input exits and the final corpse restoration retain their old behavior. */
extern int ActorNearestDistance;
extern int ActorRadarValue, ActorPreviousRadarValue;
extern Actor *PlayerSpotter;
/* Player input resets this pair; no nonzero pointer assignment is known. */
extern Actor *ActorUnknownE848;
extern int ActorUnknownE84C;

short IgnoreActorInput(void);
short ReadCurrentActorPad1(void);
short ReadCurrentActorPad2(void);
short ThinkActorStationary(void);
short ThinkActorLookAround(void);
short ThinkActorWander(void);
short ThinkActorPatrol(void);
short ThinkActorSleep(void);
short ThinkActorWatch(void);
short GetActorMovementInput(int x, int z);
short GetActorItemInput(unsigned char item);
short GetActorPatrolInput(Actor *actor);
void AlertActorDamage(void);
void SetActorAlert(short duration_mode);
int GetActorRadarValue(int range, int distance);
short ThinkActorVictory(void);
void SetActorAlertPosition(short duration_mode, VECTOR *position);
void GetFlatMoveSpeed(SVECTOR *vector, short rotation, short forward, short side);
int IsInsideOpenRange(int value, int lower, int upper);
short GetActorChaseInput(int reach);
short GetActorCommandInput(short command);
int CheckActorSight(Actor *actor);
int NoticeCurrentActorCorpse(void);
short ThinkActorBait(void);
int SetActorBait(Actor *actor, VECTOR *position);
int RestoreActorIdleThinking(Actor *actor);
short ThinkActorInvestigate(void);
short ThinkActorCorpse(void);
short ThinkActorFlee(void);
short ThinkActorConfusion(void);
short GetActorComboInput(int reach, short cone);
short ThinkActorCombat(void);
short ChooseActorCombatItem(short choices);
short ThinkActorGuardHome(void);
short ThinkActorFlank(void);
short ThinkActorApproach(void);
short ThinkActorRanged(void);
short ThinkActorDog(void);
short ThinkActorHeavy(void);
short ThinkActorBlade(void);
short ThinkActorUnarmed(void);
short ThinkActorWait(void);
short ThinkActorPursue(void);
int GetActorPlayerDistance(Actor *actor);
void SampleActorSurroundings(short distance);
void ClearActorPlacements(void);
Actor *CreatePlacedActor(int index, short thinking);
ActorWaypoint *CreateActorPatrol(Actor *actor, ActorPlacement *placement);
void FreeActorPatrol(Actor *actor);
void ClearActorPlacementRoute(int index);
void RemovePlacedActor(int index);
void RemoveAllPlacedActors(void);
Actor *ResetPlacedActor(int index, short free_patrol);
void ResetAllPlacedActors(void);
int FindFreeActorPlacement(void);
int AddActorPlacement(short kind, unsigned short thinking, VECTOR *position, short yaw);
void RestartAllPlacedActors(void);
ActorPlacement *FindNearestActorPlacement(int distance, int *index);
int FindFreeActorRoute(void);
void AppendActorRoutePoint(int index, VECTOR *position, int action, int wait);
int FormatActorRoute(int index, char lines[][64]);
void SetActorPlacementMenuText(int index, DebugMenuEntry *entries);
void SetActorPlacementThinking(int index, unsigned short thinking);
/* Byte-buffer copies preserve the original alignment paths. The layout type
 * establishes field offsets/sizes without imposing a typed buffer pointer. */
void ImportActorLayout(char *layout_bytes);
void ExportActorLayout(char *layout_bytes, int size);

extern char ActorRouteFullMessage[], ActorRouteSlotFullText[];
extern DebugMenuEntry ActorRouteErrorMenu[];
extern char ActorRouteStayText[], ActorRouteLeftText[], ActorRouteRightText[];
extern char ActorRouteEmptyText[], ActorRouteBackText[];
extern char ActorRouteHeaderFormat[], ActorRoutePointFormat[], ActorPlacementSeparator[];
extern char *ActorIdleMenuLabels[], *ActorNoticeMenuLabels[];
extern char *ActorCombatMenuLabels[], *ActorLostTargetMenuLabels[];

#endif
