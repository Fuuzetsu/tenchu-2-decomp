#ifndef TENCHU2_ACTOR_H
#define TENCHU2_ACTOR_H

#include "motion.h"
#include "pad.h"
#include "effect.h"
#include "terrain.h"
#include "mission_state.h"
#include "item_kind.h"

typedef struct Actor Actor;

/* Identities established by ActorDefinitions, resident model/weapon names and
 * the trial editor's Japanese catalog. These are actor IDs, not menu slots.
 * Loadout names are used only where GAME/TRIAL agree. The separate boss and
 * story variants retain distinct IDs even when their model resource is shared. */
enum ActorKind {
    ACTOR_KIND_RIKIMARU = 0x00,
    ACTOR_KIND_AYAME = 0x01,
    ACTOR_KIND_TATSUMARU = 0x02,
    ACTOR_KIND_MATSUNOSHIN = 0x10,
    ACTOR_KIND_KIKU = 0x11,
    ACTOR_KIND_KEI = 0x12,
    ACTOR_KIND_SEKIYA = 0x13,
    ACTOR_KIND_NINJA_DOG = 0x1a,
    ACTOR_KIND_MOTOHIDE_SAMURAI_SWORD = 0x20,
    ACTOR_KIND_MOTOHIDE_SAMURAI_SPEAR = 0x21,
    ACTOR_KIND_MOTOHIDE_SAMURAI_BOW = 0x22,
    ACTOR_KIND_TODA_SAMURAI_SWORD = 0x23,
    ACTOR_KIND_TODA_SAMURAI_SPEAR = 0x24,
    ACTOR_KIND_TODA_SAMURAI_BOW = 0x25,
    ACTOR_KIND_KNIGHT_SWORD = 0x29,
    ACTOR_KIND_KNIGHT_GUN = 0x2b,
    ACTOR_KIND_GUARD_SPEAR = 0x30,
    ACTOR_KIND_CHINESE_SWORD = 0x31,
    ACTOR_KIND_CHINESE_TRIDENTS = 0x32,
    ACTOR_KIND_CHINESE_GUN = 0x33,
    ACTOR_KIND_THIEF_SWORD = 0x34,
    ACTOR_KIND_THIEF_SICKLES = 0x35,
    ACTOR_KIND_THIEF_BOW = 0x36,
    ACTOR_KIND_BANDIT_SWORD = 0x37,
    ACTOR_KIND_BANDIT_SPEAR = 0x38,
    ACTOR_KIND_BANDIT_BOW = 0x39,
    ACTOR_KIND_VIGILANTE_SPEAR = 0x3a,
    ACTOR_KIND_HANNYA_SWORD = 0x40,
    ACTOR_KIND_HANNYA_SICKLES = 0x41,
    ACTOR_KIND_HANNYA_BOW = 0x42,
    ACTOR_KIND_YASHA_SHORT_SWORDS = 0x43,
    ACTOR_KIND_YASHA_CLAWS = 0x44,
    ACTOR_KIND_KARASU_NINJA_SWORD = 0x45,
    ACTOR_KIND_KARASU_NINJA_SICKLES = 0x46,
    ACTOR_KIND_KARASU_NINJA_BOW = 0x47,
    ACTOR_KIND_KARASU_KUNOICHI_SHORT_SWORDS = 0x48,
    ACTOR_KIND_KARASU_KUNOICHI_CLAWS = 0x49,
    ACTOR_KIND_MIZUHEBI_NINJA_SWORD = 0x4a,
    ACTOR_KIND_MIZUHEBI_NINJA_SICKLES = 0x4b,
    ACTOR_KIND_MIZUHEBI_NINJA_BOW = 0x4c,
    ACTOR_KIND_MIZUHEBI_KUNOICHI_SHORT_SWORDS = 0x4d,
    ACTOR_KIND_MIZUHEBI_KUNOICHI_CLAWS = 0x4e,
    ACTOR_KIND_TSUCHIGUMO_CLAWS = 0x4f,
    ACTOR_KIND_TODA_NINJA_SWORD = 0x50,
    ACTOR_KIND_TODA_NINJA_SICKLES = 0x51,
    ACTOR_KIND_TODA_NINJA_BOW = 0x52,
    ACTOR_KIND_TENGU_SWORD = 0x53,
    ACTOR_KIND_TENGU_SICKLES = 0x54,
    ACTOR_KIND_TENGU_BOW = 0x55,
    ACTOR_KIND_OFFICE_NINJA_BOW = 0x5d,
    ACTOR_KIND_WOMAN = 0x61,
    ACTOR_KIND_PLAGUE_VICTIM = 0x62,
    ACTOR_KIND_TOWNSMAN = 0x64,
    ACTOR_KIND_VILLAGE_GIRL = 0x65,
    ACTOR_KIND_VILLAGER = 0x66,
    ACTOR_KIND_OFFICE_WORKER = 0x67,
    ACTOR_KIND_OLD_MAN = 0x68,
    ACTOR_KIND_NOBLEWOMAN = 0x6b,
    ACTOR_KIND_MONK = 0x6f,
    ACTOR_KIND_MONKEY = 0x70,
    ACTOR_KIND_BEAR = 0x71,
    ACTOR_KIND_CHICKEN = 0x72,
    ACTOR_KIND_HAWK = 0x73,
    ACTOR_KIND_CROW = 0x74,
    ACTOR_KIND_SHARK = 0x75,
    ACTOR_KIND_HORSE = 0x78,
    ACTOR_KIND_WOLF = 0x79,
    ACTOR_KIND_DOG = 0x7a,
    ACTOR_KIND_CAT = 0x7b,
    ACTOR_KIND_GARAN = 0xe0,
    ACTOR_KIND_BORON = 0xe1,
    ACTOR_KIND_TAHAI = 0xe2,
    ACTOR_KIND_BYAKKO = 0xe4,
    ACTOR_KIND_TIGER = 0xe5,
    ACTOR_KIND_GENBU = 0xe6,
    ACTOR_KIND_MOTOSEI = 0xe7,
    ACTOR_KIND_KAMADOMA = 0xe8,
    ACTOR_KIND_YUKI = 0xe9,
    ACTOR_KIND_SHIUNSAI = 0xed,
    ACTOR_KIND_URANO = 0xee,
    ACTOR_KIND_TODA = 0xf0,
    ACTOR_KIND_MOTOHIDE = 0xf1,
    ACTOR_KIND_KAGAMI = 0xf2,
    ACTOR_KIND_SUZAKU = 0xf6
};

/* Categories select all sixteen IDs in a high nibble, including unused IDs.
 * Civilian is a scoring category: it includes the armed ninja variants at
 * 0x6a/0x6c/0x6e. Kind group 0x10 also counts as civilians but has separate AI.
 * The animal group excludes the separately numbered ninja dog and tiger. */
enum {
    ACTOR_KIND_GROUP_MASK = 0xf0,
    ACTOR_KIND_GROUP_CIVILIAN = 0x60,
    ACTOR_KIND_GROUP_ANIMAL = 0x70
};

/* The action's high byte selects this handler in ActorStateHandlers.
 * Keep Actor.state byte-sized; the original dispatch does not bounds-check it. */
enum ActorState {
    ACTOR_STATE_NORMAL = 0,
    ACTOR_STATE_READY,
    ACTOR_STATE_CROUCH,
    ACTOR_STATE_WALL,
    ACTOR_STATE_LEDGE,
    ACTOR_STATE_WATER,
    ACTOR_STATE_JUMP,
    ACTOR_STATE_TRANSITION,
    ACTOR_STATE_ITEM,
    ACTOR_STATE_ATTACK,
    ACTOR_STATE_HURT,
    ACTOR_STATE_DEATH
};

/* MotionRegistry.action codes, distinct from motion IDs and AI callback phases.
 * The high byte selects ActorState; retain the short action fields and the
 * original subtraction/narrowing in the action dispatchers. */
enum ActorAction {
    ACTOR_ACTION_NORMAL_BASE = ACTOR_STATE_NORMAL << 8,
    ACTOR_ACTION_NORMAL_IDLE = 0x000,
    ACTOR_ACTION_NORMAL_TURN_RIGHT = 0x001,
    ACTOR_ACTION_NORMAL_TURN_LEFT = 0x002,
    ACTOR_ACTION_NORMAL_FORWARD = 0x003,
    ACTOR_ACTION_NORMAL_BACKWARD = 0x004,

    ACTOR_ACTION_READY_BASE = ACTOR_STATE_READY << 8,
    ACTOR_ACTION_READY_IDLE = 0x100,
    ACTOR_ACTION_READY_TURN_RIGHT = 0x101,
    ACTOR_ACTION_READY_TURN_LEFT = 0x102,
    ACTOR_ACTION_READY_FORWARD = 0x103,
    ACTOR_ACTION_READY_BACKWARD = 0x104,

    /* Special-button stance; blocking also requires the drawn weapon flag. */
    ACTOR_ACTION_READY_GUARD = 0x110,
    /* Double-tap or guard + direction; motion clips supply movement speed. */
    ACTOR_ACTION_READY_DODGE_FORWARD = 0x111,
    ACTOR_ACTION_READY_DODGE_BACKWARD = 0x112,
    ACTOR_ACTION_READY_DODGE_RIGHT = 0x113,
    ACTOR_ACTION_READY_DODGE_LEFT = 0x114,

    /* Special-button control paired with the victim's DEATH_DRAGGED action. */
    ACTOR_ACTION_READY_DRAG_BODY = 0x120,

    ACTOR_ACTION_CROUCH_BASE = ACTOR_STATE_CROUCH << 8,
    ACTOR_ACTION_CROUCH_IDLE = 0x200,
    ACTOR_ACTION_CROUCH_FORWARD = 0x201,
    ACTOR_ACTION_CROUCH_BACKWARD = 0x202,
    /* Directional clips; these do not use the standing yaw-turn path. */
    ACTOR_ACTION_CROUCH_RIGHT = 0x203,
    ACTOR_ACTION_CROUCH_LEFT = 0x204,

    /* Crouching double-tap or held special + direction, also used from cover. */
    ACTOR_ACTION_CROUCH_DODGE_FORWARD = 0x210,
    ACTOR_ACTION_CROUCH_DODGE_BACKWARD = 0x211,
    ACTOR_ACTION_CROUCH_DODGE_RIGHT = 0x212,
    ACTOR_ACTION_CROUCH_DODGE_LEFT = 0x213,
    /* Jump from crouch/landing; completion commits the root and adds half a turn. */
    ACTOR_ACTION_CROUCH_TURN = 0x220,

    ACTOR_ACTION_WALL_BASE = ACTOR_STATE_WALL << 8,
    /* Aligns shared clip keys during blending, then stays against the wall. */
    ACTOR_ACTION_WALL_IDLE = 0x300,
    /* For lateral input, slide directions follow the model's local facing. */
    ACTOR_ACTION_WALL_SLIDE_LEFT = 0x301,
    ACTOR_ACTION_WALL_SLIDE_RIGHT = 0x302,
    /* Item side follows the wall/peek camera mode. */
    ACTOR_ACTION_WALL_ITEM_LEFT = 0x310,
    ACTOR_ACTION_WALL_ITEM_RIGHT = 0x311,

    ACTOR_ACTION_LEDGE_BASE = ACTOR_STATE_LEDGE << 8,
    ACTOR_ACTION_LEDGE_CATCH = 0x400,
    ACTOR_ACTION_LEDGE_HANG = 0x401,
    ACTOR_ACTION_LEDGE_SHIMMY_RIGHT = 0x402,
    ACTOR_ACTION_LEDGE_SHIMMY_LEFT = 0x403,
    ACTOR_ACTION_LEDGE_CLIMB = 0x410,

    ACTOR_ACTION_WATER_BASE = ACTOR_STATE_WATER << 8,
    ACTOR_ACTION_WATER_WADE_FORWARD = 0x500,
    ACTOR_ACTION_WATER_WADE_BACKWARD = 0x501,
    /* Surfacing and surface-hurt recovery share this transition to water idle. */
    ACTOR_ACTION_WATER_SURFACE = 0x510,
    ACTOR_ACTION_WATER_SWIM_FORWARD = 0x511,
    ACTOR_ACTION_WATER_IDLE = 0x512,
    /* Fast underwater strokes can breach into the long-jump action. */
    ACTOR_ACTION_WATER_JUMP_OUT = 0x513,
    ACTOR_ACTION_WATER_GRAPPLE_AIM = 0x514,
    ACTOR_ACTION_WATER_GRAPPLE_RELEASE = 0x515,
    ACTOR_ACTION_WATER_CLIMB_OUT = 0x520,
    ACTOR_ACTION_WATER_DIVE = 0x521,
    ACTOR_ACTION_WATER_ENTER = 0x522,
    ACTOR_ACTION_UNDERWATER_IDLE = 0x530,
    /* Direction-only steering halves velocity; jump selects a stroke. */
    ACTOR_ACTION_UNDERWATER_STEER = 0x531,
    ACTOR_ACTION_UNDERWATER_TURN = 0x532,
    ACTOR_ACTION_UNDERWATER_STROKE = 0x533,
    /* Repeated jump input selects the clip and the faster breath drain. */
    ACTOR_ACTION_UNDERWATER_FAST_STROKE = 0x534,
    ACTOR_ACTION_UNDERWATER_PICKUP = 0x535,
    /* Held crouch at the surface displays the pipe and restores breath. */
    ACTOR_ACTION_WATER_HIDE = 0x536,
    ACTOR_ACTION_UNDERWATER_USE_BREATH_RESTORE = 0x537,

    ACTOR_ACTION_JUMP_BASE = ACTOR_STATE_JUMP << 8,
    ACTOR_ACTION_JUMP_NEUTRAL = 0x600,
    ACTOR_ACTION_JUMP_FORWARD = 0x601,
    ACTOR_ACTION_JUMP_BACKWARD = 0x602,
    ACTOR_ACTION_JUMP_RIGHT = 0x603,
    ACTOR_ACTION_JUMP_LEFT = 0x604,
    ACTOR_ACTION_JUMP_WALL_REBOUND = 0x605,
    /* Forward dodge and the water-exit transition share this long jump. */
    ACTOR_ACTION_JUMP_LONG = 0x606,
    /* The down/up/jump command; completion can add a half-turn to yaw. */
    ACTOR_ACTION_JUMP_TURN = 0x607,

    ACTOR_ACTION_TRANSITION_BASE = ACTOR_STATE_TRANSITION << 8,
    ACTOR_ACTION_DRAW_WEAPON = 0x700,
    ACTOR_ACTION_SHEATHE_WEAPON = 0x701,
    ACTOR_ACTION_FALL = 0x702,
    ACTOR_ACTION_LAND = 0x703,
    ACTOR_ACTION_IDLE_GESTURE = 0x707,
    /* Notice without full detection; its caller enters suspicious awareness. */
    ACTOR_ACTION_SUSPICIOUS_NOTICE = 0x708,
    ACTOR_ACTION_COMBAT_ALERT = 0x709,
    ACTOR_ACTION_SLEEP = 0x70c,
    /* Also used for victory; one motion spits at frame 20. */
    ACTOR_ACTION_TAUNT = 0x70d,
    /* Rice contact selects this for the horse/wolf/dog/cat kind family. */
    ACTOR_ACTION_QUADRUPED_RICE_PICKUP = 0x70f,

    ACTOR_ACTION_ITEM_BASE = ACTOR_STATE_ITEM << 8,
    ACTOR_ACTION_PICKUP_ITEM = 0x800,
    /* Main-game crouching selects this after collecting a body's inventory. */
    ACTOR_ACTION_SEARCH_BODY = 0x801,
    /* The same aim/release pair serves both the grapple and shuriken. */
    ACTOR_ACTION_AIM_THROW = 0x802,
    ACTOR_ACTION_RELEASE_THROW = 0x803,
    ACTOR_ACTION_GRAPPLE_PULL = 0x804,
    ACTOR_ACTION_THROW_BOMB = 0x805,
    ACTOR_ACTION_DROP_CALTROPS = 0x806,
    ACTOR_ACTION_THROW_RICE = 0x807,
    ACTOR_ACTION_PLACE_ITEM = 0x808, /* Mine or colored rice. */
    ACTOR_ACTION_USE_RESTORATIVE = 0x809, /* Potion, antidote or healing rice. */
    ACTOR_ACTION_USE_INVISIBILITY = 0x80a,
    ACTOR_ACTION_BLOW_ITEM = 0x80b, /* Poison dart or confusion powder. */
    ACTOR_ACTION_FIRE_ARROW = 0x80c,
    ACTOR_ACTION_TELEPORT = 0x80d,
    ACTOR_ACTION_FIRE_BREATH = 0x80e,

    ACTOR_ACTION_ATTACK_BASE = ACTOR_STATE_ATTACK << 8,
    /* Shared openings and combo branches also serve ranged/unarmed actors. */
    ACTOR_ACTION_ATTACK_START = 0x900,
    ACTOR_ACTION_ATTACK_COMBO_2 = 0x901,
    ACTOR_ACTION_ATTACK_COMBO_2_RIGHT = 0x902,
    ACTOR_ACTION_ATTACK_COMBO_2_LEFT = 0x903,
    ACTOR_ACTION_ATTACK_COMBO_3 = 0x904,
    ACTOR_ACTION_ATTACK_COMBO_4 = 0x905,
    ACTOR_ACTION_ATTACK_COMBO_5 = 0x906,
    ACTOR_ACTION_ATTACK_RIGHT = 0x907,
    ACTOR_ACTION_ATTACK_RIGHT_COMBO_RIGHT = 0x908,
    ACTOR_ACTION_ATTACK_RIGHT_COMBO_LEFT = 0x909,
    ACTOR_ACTION_ATTACK_LEFT = 0x90a,
    ACTOR_ACTION_ATTACK_LEFT_COMBO_LEFT = 0x90b,
    ACTOR_ACTION_ATTACK_LEFT_COMBO_RIGHT = 0x90c,

    /* Forward dodge or the ready forward/attack command selects this action. */
    ACTOR_ACTION_ATTACK_FORWARD = 0x910,
    ACTOR_ACTION_ATTACK_AIR = 0x911,
    ACTOR_ACTION_ATTACK_LAND = 0x912,
    ACTOR_ACTION_ATTACK_TURN_BACK = 0x913,
    ACTOR_ACTION_ATTACK_CROUCH = 0x914,
    /* Up + down + attack; the selected clip supplies the character-specific move. */
    ACTOR_ACTION_ATTACK_SPECIAL = 0x915,
    /* Damage blocking enters this action with a negative recoil countdown. */
    ACTOR_ACTION_GUARD_RECOIL = 0x916,

    ACTOR_ACTION_STEALTH_BASE = 0x920,
    ACTOR_ACTION_STEALTH_FRONT = 0x920,
    ACTOR_ACTION_STEALTH_BACK = 0x921,
    ACTOR_ACTION_STEALTH_RIGHT = 0x922,
    ACTOR_ACTION_STEALTH_LEFT = 0x923,
    ACTOR_ACTION_STEALTH_FALLING = 0x924,
    ACTOR_ACTION_STEALTH_CROUCHING = 0x925,
    ACTOR_ACTION_STEALTH_DRAWING = 0x926,

    ACTOR_ACTION_HURT_BASE = ACTOR_STATE_HURT << 8,
    /* Direction is the incoming hit's side, before the reaction adjusts yaw. */
    ACTOR_ACTION_HURT_FRONT = 0xa00,
    ACTOR_ACTION_HURT_BACK = 0xa01,
    ACTOR_ACTION_HURT_RIGHT = 0xa02,
    ACTOR_ACTION_HURT_LEFT = 0xa03,
    ACTOR_ACTION_HURT_UNDERWATER = 0xa04,
    /* Shared by burning status and the smoke/poison-cloud contact reactions. */
    ACTOR_ACTION_HURT_IRRITANT = 0xa10,
    ACTOR_ACTION_HURT_POISON = 0xa11,
    ACTOR_ACTION_HURT_CALTROPS = 0xa12,
    /* Sleeping-bomb hold and recovery; separate from the ordinary sleep clip. */
    ACTOR_ACTION_HURT_SLEEP = 0xa13,
    ACTOR_ACTION_HURT_WAKE = 0xa14,
    ACTOR_ACTION_HURT_CONFUSION = 0xa15,
    ACTOR_ACTION_HURT_WATER_SURFACE = 0xa16,
    /* Launch directions follow the actor's facing, unlike the hit-side names. */
    ACTOR_ACTION_HURT_LAUNCH_BACKWARD = 0xa21,
    ACTOR_ACTION_HURT_LAUNCH_FORWARD = 0xa22,
    ACTOR_ACTION_HURT_LAND_BACKWARD = 0xa23,
    ACTOR_ACTION_HURT_LAND_FORWARD = 0xa24,
    ACTOR_ACTION_HURT_DOWNED = 0xa25,
    ACTOR_ACTION_HURT_GET_UP = 0xa26,

    ACTOR_ACTION_DEATH_BASE = ACTOR_STATE_DEATH << 8,
    /* Damage selection tries this before the five 0xb01..b05 variants. */
    ACTOR_ACTION_DEATH_NORMAL = 0xb00,
    ACTOR_ACTION_DEATH_VARIANT_FIRST = 0xb01,
    /* Earlier death variants use the controller's ordinary-death path. */
    ACTOR_ACTION_DEATH_SPECIAL_BASE = 0xb06,
    /* Fatal zero-damage reaction after a lethal poison-dart hit. */
    ACTOR_ACTION_DEATH_POISON_DART = 0xb06,
    ACTOR_ACTION_DEATH_POISON = 0xb07,
    ACTOR_ACTION_DEATH_DROWN = 0xb08,
    ACTOR_ACTION_DEATH_DRAGGED = 0xb09,
    /* Shares drowning playback, but skips its shoreline terrain probes. */
    ACTOR_ACTION_DEATH_ANIMAL_WATER = 0xb0a,

    /* Victim actions paired with the seven StealthActions attacker entries. */
    ACTOR_ACTION_DEATH_STEALTH_FRONT = 0xb10,
    ACTOR_ACTION_DEATH_STEALTH_BACK = 0xb11,
    ACTOR_ACTION_DEATH_STEALTH_RIGHT = 0xb12,
    ACTOR_ACTION_DEATH_STEALTH_LEFT = 0xb13,
    ACTOR_ACTION_DEATH_STEALTH_FALLING = 0xb14,
    ACTOR_ACTION_DEATH_STEALTH_CROUCHING = 0xb15,
    ACTOR_ACTION_DEATH_STEALTH_DRAWING = 0xb16
};

/* Low two Actor.flags bits select a callback when AI is enabled.
 * ActorThinking.phase is a separate, callback-local state. */
enum ActorAwareness {
    ACTOR_AWARENESS_IDLE = 0,
    ACTOR_AWARENESS_SUSPICIOUS = 1,
    ACTOR_AWARENESS_COMBAT = 2,
    ACTOR_AWARENESS_SEARCH = 3,
    ACTOR_AWARENESS_COUNT = 4,
    ACTOR_AWARENESS_MASK = 3,
    /* Set in both COMBAT and SEARCH, unlike an equality test for COMBAT. */
    ACTOR_AWARENESS_ALERT_BIT = 2
};

/* Placement thinking codes select callbacks, not Actor.flags or animation
 * states. Codes 0..2 select direct input through the first callback slot.
 * AI configurations combine one selector from each four-bit awareness field;
 * zero fields select IgnoreActorInput. Table searches remain unchecked. */
enum ActorThinkingCode {
    ACTOR_THINK_IGNORE = 0x0000,
    ACTOR_THINK_PAD1 = 0x0001,
    ACTOR_THINK_PAD2 = 0x0002,
    ACTOR_THINK_LOOK_AROUND = 0x0003,
    ACTOR_THINK_WANDER = 0x0004,
    ACTOR_THINK_STATIONARY = 0x0005,
    ACTOR_THINK_SLEEP = 0x0006,
    ACTOR_THINK_PATROL = 0x0008,
    ACTOR_THINK_WATCH = 0x0010,
    ACTOR_THINK_INVESTIGATE = 0x0020,
    ACTOR_THINK_COMBAT = 0x0100,
    ACTOR_THINK_APPROACH = 0x0200,
    ACTOR_THINK_GUARD_HOME = 0x0300,
    ACTOR_THINK_FLANK = 0x0400,
    ACTOR_THINK_FLEE = 0x0500,
    ACTOR_THINK_WAIT = 0x1000,
    ACTOR_THINK_PURSUE = 0x2000
};

#define ACTOR_THINK_FIRST_AI ACTOR_THINK_LOOK_AROUND
#define ACTOR_THINK_FIELD_BITS 4
#define ACTOR_THINK_FIELD_MASK 0x000f
#define ACTOR_THINK_IDLE_MASK 0x000f
#define ACTOR_THINK_SUSPICIOUS_MASK 0x00f0
#define ACTOR_THINK_COMBAT_MASK 0x0f00
#define ACTOR_THINK_SEARCH_MASK 0xf000

enum ActorStatusFlag {
    ACTOR_POISONED = 0x100,
    ACTOR_BURNING = 0x200,
    ACTOR_CONFUSED = 0x400,
    ACTOR_SLEEPING = 0x800,
    ACTOR_STATUS_MASK = ACTOR_POISONED | ACTOR_BURNING | ACTOR_CONFUSED | ACTOR_SLEEPING
};

/* Actor.flags: AI, equipment, terrain/contact results and visibility. Input logic
 * caches the same bits in ActorThinkingFlags; collision-record flags have a
 * separate meaning. Physics refreshes the contact bits each tick. */
enum ActorFlags {
    /* Skip the terrain-gap airborne/gravity branch; floor contacts still apply. */
    ACTOR_SKIP_FREE_FALL = 0x4,
    /* Retired by the activation budget; excluded from updates and targeting. */
    ACTOR_SUSPENDED = 0x8,
    ACTOR_AI_ENABLED = 0x10,
    ACTOR_WEAPON_DRAWN = 0x40,
    /* State-dependent: discovered corpse, corpse investigation in suspicious
     * mode, or a combat/search marker. It is not a separate awareness state. */
    ACTOR_ALERT_MARKER = 0x80,
    ACTOR_AIRBORNE = 0x1000,
    ACTOR_IN_WATER = 0x2000,
    /* A TERRAIN_BLOCKER height result; distinct from lateral probe blocking. */
    ACTOR_BLOCKER_CONTACT = 0x4000,
    ACTOR_TERRAIN_BLOCKED = 0x8000,
    ACTOR_FLOOR_CONTACT = 0x10000,
    ACTOR_TERRAIN_STEPS = 0x20000,
    ACTOR_SOLID_CONTACT = 0x40000,
    ACTOR_ATTACK_CONTACT = 0x80000,
    ACTOR_VISIBLE = 0x100000,
    /* Conditional attack/stealth swaps; ordinary draw/sheath swaps ignore it. */
    ACTOR_WEAPON_SWAP_ACTIVE = 0x200000,
    ACTOR_PLAYER_CONTACT = 0x400000
};

/* Physics clears the contact results and bit 23, whose other role is unknown.
 * Visibility and the weapon-swap latch survive this reset. */
enum { ACTOR_PHYSICS_RESET_MASK = 0x00cff000 };

enum {
    /* Bypasses hit damage, but is not a general immunity to status/terrain. */
    ACTOR_HEALTH_IGNORE_HITS = 32767,
    ACTOR_BREATH_MAX = 100,
    PLAYER_TRAVEL_EFFORT_STEP = 2000,
    ACTOR_DEATH_VARIANT_COUNT = 5
};

/* The high nibble selects combat AI; the ranged handler separately inspects
 * the low-byte subtype. Keep each caller's original mask or signed shift. */
enum {
    WEAPON_CATEGORY_SHIFT = 12,
    WEAPON_CATEGORY_MASK = 0xf000,
    WEAPON_CATEGORY_RANGED = 4,
    WEAPON_SUBTYPE_MASK = 0xff
};

/* The middle nibble controls model swaps when drawing or sheathing.
 * These select slot pairs, not the number of collision shapes or weapons. */
enum {
    WEAPON_DRAW_SWAP_MASK = 0x0f00,
    WEAPON_DRAW_SWAP_NONE = 0x0000,
    WEAPON_DRAW_SWAP_PRIMARY = 0x0100,
    WEAPON_DRAW_SWAP_BOTH = 0x0200
};

/* Only the first three slots are drawn. Drawing/sheathing exchanges primary
 * with its alternate; two-pair groups exchange secondary first. Attack clips
 * can also exchange or copy these slots independently. */
enum ActorWeaponModelSlot {
    ACTOR_WEAPON_PRIMARY = 0,
    ACTOR_WEAPON_SECONDARY = 1,
    ACTOR_WEAPON_EXTRA = 2,
    ACTOR_WEAPON_PRIMARY_ALTERNATE = 3,
    ACTOR_WEAPON_SECONDARY_ALTERNATE = 4,
    ACTOR_WEAPON_MODEL_COUNT = 5
};

enum ActorWeaponMode {
    WEAPON_DRAW = 0,
    WEAPON_SHEATHE,
    /* These change collision records without changing draw state or models. */
    WEAPON_ADD_CONTACTS,
    WEAPON_REMOVE_CONTACTS
};

enum ActorWeaponContactMode {
    /* Applied only while drawn. Enable uses the current attack's part mask. */
    WEAPON_CONTACTS_ENABLE = 0,
    /* Both nonzero modes disable every weapon contact; only this ends trails. */
    WEAPON_CONTACTS_STOP_TRAILS,
    WEAPON_CONTACTS_DISABLE
};

enum ActorWeaponSwapMode {
    WEAPON_SWAP_UNCONDITIONAL = 0,
    WEAPON_SWAP_RESTORE,
    WEAPON_SWAP_APPLY
};

/* Low cue indices select an actor-specific voice bank. Shared effects keep
 * their absolute indices when passed through PlayActorVoice. */
enum {
    ACTOR_VOICE_BANK_SHIFT = 4,
    ACTOR_VOICE_BANK_SIZE = 16,
    ACTOR_VOICE_BANK_DEFAULT = 4,
    ACTOR_VOICE_BANK_CAST_BASE = 5
};

enum ActorVoiceCue {
    ACTOR_VOICE_DRAW_WEAPON = 0,
    ACTOR_VOICE_SHEATHE_WEAPON = 1,
    ACTOR_VOICE_IDLE_GESTURE = 6,
    ACTOR_VOICE_SUSPICIOUS = 7,
    ACTOR_VOICE_ALERT = 8,
    ACTOR_VOICE_SEARCH = 9,
    ACTOR_VOICE_EXERTION = 10,
    ACTOR_VOICE_EXERTION_ALT = 11,
    /* The taunt controller uses this while the player is alive. */
    ACTOR_VOICE_TAUNT = 12,
    ACTOR_VOICE_HURT = 13,
    ACTOR_VOICE_HURT_ALT = 14,
    ACTOR_VOICE_DEATH = 15
};

enum ActorSoundCue {
    /* Absolute cue: rejected or cancelled use, without actor-bank remapping. */
    ACTOR_SOUND_ITEM_UNAVAILABLE = 6,
    ACTOR_SOUND_TURN = 16,
    ACTOR_SOUND_FOOTSTEP = 17,
    /* Players use the alternate step in both stances; other actors use it ready. */
    ACTOR_SOUND_FOOTSTEP_ALT = 18,
    /* Backpedaling, crouching movement and dodges share this frame-one cue. */
    ACTOR_SOUND_MOVEMENT_START = 19,
    ACTOR_SOUND_LEDGE = 20,
    ACTOR_SOUND_LONG_JUMP = 21,
    ACTOR_SOUND_GRAPPLE_PULL = 22,
    ACTOR_SOUND_LAND = 23,
    ACTOR_SOUND_BODY_LAND = 24,
    ACTOR_SOUND_WATER_STEP = 25,
    ACTOR_SOUND_WATER_MOVE = 26,
    ACTOR_SOUND_UNDERWATER_BUBBLES = 27,
    ACTOR_SOUND_SPLASH = 28,
    ACTOR_SOUND_BLOOD = 30,
    ACTOR_SOUND_WEAPON_CLASH = 31,
    ACTOR_SOUND_ITEM_AIM = 32,
    ACTOR_SOUND_PROJECTILE_RELEASE = 33,
    ACTOR_SOUND_ITEM_PLACE = 34,
    ACTOR_SOUND_INVISIBILITY = 36,
    ACTOR_SOUND_TELEPORT = 37,
    ACTOR_SOUND_BLOW_ITEM = 38,
    ACTOR_SOUND_PROJECTILE_IMPACT = 48,
    ACTOR_SOUND_GRAPPLE_ATTACH = 49,
    ACTOR_SOUND_PROJECTILE_BODY_HIT = 50,
    /* Explosions and the first fire-breath burst share this cue. */
    ACTOR_SOUND_BLAST = 51,
    ACTOR_SOUND_CALTROP_LAND = 53,
    ACTOR_SOUND_RESTORATIVE = 54,
    ACTOR_SOUND_GUN_IMPACT = 59
};

typedef struct AttackDefinition {
    short clip_id; /* MotionData.id; -1 terminates the attack table. */
    unsigned char power, steering_end, combo_frame, contact_start, contact_end;
    unsigned char trail_start, trail_end;
    unsigned int part_mask;
} AttackDefinition;

typedef struct ActorDefinition {
    short kind, health;
    char *model_name;
    MotionRegistry *motions;
    short weapon, turn, sight_penalty, skill;
    ModelHeader *model;
} ActorDefinition;

typedef struct WeaponDefinition {
    short kind;
    char *model_name;
    short trail_start[3], part;
    short trail_end[3], slot; /* ActorWeaponModelSlot for named model entries. */
    short center[3], radius;
    ModelHeader *model;
} WeaponDefinition;

typedef short (*ActorThinkingFunction)(void);

typedef struct ActorWaypoint {
    int x, z;
    /* Routes narrow their action to a halfword; patrol input reads its low byte.
     * The high byte is retained without an established gameplay meaning. */
    union {
        unsigned short packed;
        unsigned char turn;
    } action;
    short wait;
} ActorWaypoint;

typedef struct ActorPatrol {
    short index, wait;
    ActorWaypoint *points;
} ActorPatrol;

enum ActorProbeDirection { ACTOR_AHEAD, ACTOR_BEHIND, ACTOR_LEFT, ACTOR_RIGHT };

typedef struct ActorThinking {
    short id, target_angle;
    unsigned char input_ticks, pause_ticks, behavior, phase;
    short idle_wait;
    short visibility; /* Last nonzero ActorSightResult. */
    short player_angle;
    /* Retained branch markers have no recovered reader. Their numeric meanings
     * differ between callbacks; they are not a shared behavior enum. */
    short decision_code;
    unsigned short floor_materials[4];
    int target_distance;
    int floor_heights[4];
    /* High halfword: pad buttons; low halfword: remaining ticks.
     * Input dispatch retains the packed-word decrement and short narrowing. */
    unsigned int forced_input;
    VECTOR *bait;
    VECTOR chase_offset;
    ActorPatrol patrol;
    /* Awareness-indexed for AI; without ACTOR_AI_ENABLED, slot zero supplies
     * direct input and slot one gates whether that input is called. */
    ActorThinkingFunction functions[ACTOR_AWARENESS_COUNT];
} ActorThinking;

/* Loot columns map through ActorLootItems. A high-bit amount stores a
 * negated byte count; other nonzero values bound a 0..2*amount random roll. */
enum {
    ACTOR_LOOT_COLUMN_COUNT = 6,
    ACTOR_LOOT_FIXED_AMOUNT = 0x80
};

typedef struct ActorLootDefinition {
    short kind;
    unsigned char amount[ACTOR_LOOT_COLUMN_COUNT];
} ActorLootDefinition;

enum {
    ACTOR_TEXTURE_SLOT_COUNT = 6,
    ACTOR_TEXTURE_PAGE_LOCATION_MASK = 31,
    ACTOR_TEXTURE_ROW_HEIGHT = 128
};

typedef struct ActorTexturePlacement {
    short image_x, image_y, clut_x, clut_y;
} ActorTexturePlacement;

struct Actor {
    unsigned int flags;
    unsigned char kind, state, hit_collision, breath;
    short health, max_health;
    unsigned short width, height;
    short sight_range, skill, turn, last_vertical_velocity;
    unsigned char attack_index, voice_bank, selected, active_item;
    VECTOR previous;
    VECTOR *position;
    SVECTOR *rotation;
    SVECTOR velocity;
    VECTOR home, destination;
    Actor *target;
    ModelInstance *model;
    ModelInstance *weapons[ACTOR_WEAPON_MODEL_COUNT];
    MotionManager motion;
    ActorThinking thinking;
    PadInput pad;
    TerrainProbe terrain;
    WeaponDefinition *weapon;
    VECTOR foot_points[2]; /* pad stores the floor height for each foot */
    WeaponTrail *weapon_trails[4];
    unsigned char inventory[ITEM_INVENTORY_COUNT];
};

enum { ACTOR_COLLISION_CAPACITY = 64, ACTOR_COLLISION_NONE = 0xff };

typedef struct ActorCollision {
    ModelPart *part;
    VECTOR position; /* pad is the computed contact count */
    struct {
        short vx, vy, vz;
        short flags;
    } offset;
    SVECTOR size;
    Actor *owner;
    unsigned char contact_bits[ACTOR_COLLISION_CAPACITY / 8];
} ActorCollision;

/* Low six bits of object collision flags select damage/status behavior.
 * These are separate from inventory, model and item-handler indices. */
enum ObjectHitKind {
    OBJECT_HIT_BLADE = 4,
    OBJECT_HIT_CALTROPS = 5,
    OBJECT_HIT_GRENADE = 6,
    OBJECT_HIT_MINE = 7,
    OBJECT_HIT_POISON_DART = 8,
    OBJECT_HIT_FIRE_ARROW = 9,
    OBJECT_HIT_SMOKE = 10,
    OBJECT_HIT_POISONED_RICE = 11,
    OBJECT_HIT_COLORED_RICE = 12,
    OBJECT_HIT_CONFUSION_POWDER = 14,
    OBJECT_HIT_SLEEP_GAS = 18,
    /* Both spear-trap constructors also use the corresponding arrow kinds. */
    OBJECT_HIT_ARROW = 22,
    OBJECT_HIT_POISON_ARROW = 26,
    OBJECT_HIT_POISON_CLOUD = 28,
    OBJECT_HIT_GUNSHOT = 29,
    OBJECT_HIT_KIND_MASK = 0x3f
};

enum ActorCollisionFlags {
    /* Projectile impact feedback is selected by collision-slot order. */
    COLLISION_PAIRED_IMPACT = 0x40,
    /* Active blast contacts shatter props and trigger explosive chain reactions. */
    COLLISION_BLAST = 0x100,
    /* Skip solid-object and projectile responses; pickup contacts still exist. */
    COLLISION_NON_SOLID = 0x200,
    COLLISION_REMOVED = 0x400,
    COLLISION_OBJECT = 0x1000,
    COLLISION_BODY = 0x2000,
    COLLISION_WEAPON = 0x4000,
    COLLISION_DISABLED = 0x8000
};

extern ActorDefinition ActorDefinitions[];
extern WeaponDefinition WeaponDefinitions[];
extern AttackDefinition *AttackDefinitions;
enum ActorActiveLimit {
    ACTOR_ACTIVE_MIN = 4,
    ACTOR_ACTIVE_DEFAULT = 6,
    ACTOR_ACTIVE_MAX = 8
};

extern short ActorCount, ActiveActorLimit;
/* Trial allocates texture slots downwards. GAME retains the same initial/reset
 * value but its resource loader uses a separate, ascending local slot index. */
extern short ActorTextureSlot;
/* Storage spans 36 pointers in both images; the original logical limit is
 * unknown. Counted users and the unchecked constructor keep their own rules. */
extern Actor *Actors[], *TrackedActor;
extern ActorCollision ActorCollisions[];
extern short ActorCollisionCount;
extern char CollisionOverflowMessage[];
extern ActorLootDefinition ActorLootDefinitions[];
extern unsigned char ActorLootItems[ACTOR_LOOT_COLUMN_COUNT];
extern Actor *CurrentActor;
extern Actor *PlayerActor;
extern VECTOR *CurrentActorPosition;
extern MotionManager *CurrentActorMotion;
extern SVECTOR *CurrentActorRotation, *CurrentActorVelocity;
extern short CurrentAction;
extern MissionStatistics *MissionStats;
extern short CurrentSequence, CurrentCharacter, CurrentResource, CurrentMap;
/* Inferred storage for the per-frame render roster; the main actor registry
 * and active-actor quota are separate. Updates retain unchecked appends. */
enum { ACTOR_VISIBLE_CAPACITY = 40 };
extern Actor *VisibleActors[ACTOR_VISIBLE_CAPACITY];
extern short VisibleActorCount;
extern int PlayerTravel, CurrentWaterBottom;
extern short MapActorKinds[][3][16];
extern char ModelFileFormat[], WeaponDirectory[];
extern ActorTexturePlacement ActorTexturePlacements[ACTOR_TEXTURE_SLOT_COUNT];
extern short ActorTextureKinds[ACTOR_TEXTURE_SLOT_COUNT];
extern char ActorDirectory[], ActorArchiveFormat[], ActorPackFormat[], ActorPackDirectory[];
extern char LaborShortageVillageGirlModel[];
extern unsigned char ActorPackPrefixes[];

Actor *CreateActor(short kind, VECTOR *position);
void SetupActorInventory(Actor *actor);
int SetActorHealthToMaximum(Actor *actor);
short UsesRelocatedActorTextures(short kind);
void LoadActorResources(void);
Actor *FindActor(Actor *actor, int kind_or_range);
Actor *FindAimTarget(Actor *actor, VECTOR *direction);
void UpdateActor(Actor *actor);
void UpdateAndDrawActors(void);
void UpdateActorActivation(void);
void UpdateCurrentActorPhysics(void);
short UpdateCurrentActorInput(void);
int DispatchCurrentActorState(void);
short ChangeCurrentActorAction(short action, short speed_mode);
short OverlayCurrentActorAction(short action);
short SetActorAction(Actor *actor, short action, short speed_mode);
void UpdateActorVelocity(short mode);
void CommitActorRootPosition(void);
void SetActorWeaponContacts(Actor *actor, short mode);
short SetModelPartCollision(ModelPart *part, short enabled);
void SetActorCollision(Actor *actor, short enabled);
short SetupActorThinking(ActorThinking *thinking, short code);
int FindNearbyCollision(short id, VECTOR *origin);
void SetActorWeapon(Actor *actor, short mode);
void EquipCurrentActorWeapon(short mode);
void SwapCurrentActorWeapons(short first, short second, short mode);
void PlayActorVoice(Actor *actor, short voice);
void SpawnActorPaper(Actor *actor, int kind);
void DrawActorShadow(Actor *actor);
void RecordActorDefeat(Actor *victim, Actor *killer);
int NextModelCollision(ModelPart *part, short index);
void ComputeActorCollisions(void);
extern short ModelCollisionCursor;
extern SVECTOR CurrentCollisionDistance;
extern short NearbyCollisionExcluded, NearbyCollisionIndex;
extern VECTOR *NearbyCollisionOrigin;

#endif
