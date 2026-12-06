#ifndef TENCHU2_ACTOR_CLIP_H
#define TENCHU2_ACTOR_CLIP_H

/* MotionData.id values with clip-specific controller behavior. These are
 * distinct from ActorAction keys: catalog registrations can be shared by
 * several actors, and the controllers test the clip rather than actor kind.
 * Hannya's bow clip is shared by related ninja catalogs; busi's by samurai,
 * thieves and bandits; kisi's gun clip by knight and Chinese gunner catalogs.
 * Kagami F5 names the catalog variant without assuming a story-phase identity. */
enum ActorMotionClip {
    ACTOR_CLIP_TATSUMARU_ATTACK_LEFT = 188,
    ACTOR_CLIP_TATSUMARU_ATTACK_FORWARD = 189,
    ACTOR_CLIP_SHIUNSAI_ATTACK_START = 268,
    ACTOR_CLIP_SHIUNSAI_ATTACK_RIGHT = 269,
    ACTOR_CLIP_SHIUNSAI_ATTACK_LEFT = 270,
    ACTOR_CLIP_SHIUNSAI_ATTACK_FORWARD = 271,
    ACTOR_CLIP_SHIUNSAI_ATTACK_SPECIAL = 272,
    ACTOR_CLIP_GARAN_TAUNT = 289,
    ACTOR_CLIP_YUKI_ATTACK_LEFT = 374,
    ACTOR_CLIP_YUKI_ATTACK_SPECIAL = 375,
    ACTOR_CLIP_HANNYA_BOW_ATTACK = 517,
    ACTOR_CLIP_BUSI_BOW_ATTACK = 700,
    ACTOR_CLIP_KISI_GUN_ATTACK = 1048,
    ACTOR_CLIP_MOTOHIDE_ATTACK_SPECIAL = 1167,
    ACTOR_CLIP_TATSUMARU_ATTACK_AIR = 1218,
    ACTOR_CLIP_TATSUMARU_ATTACK_LAND = 1219,
    ACTOR_CLIP_KAGAMI_F5_ATTACK_COMBO_2 = 1249,
    ACTOR_CLIP_KAGAMI_F5_ATTACK_RIGHT = 1250,
    ACTOR_CLIP_KAGAMI_F5_ATTACK_LEFT = 1251,
    ACTOR_CLIP_KAGAMI_F5_ATTACK_FORWARD = 1252,
    ACTOR_CLIP_YUKI_ATTACK_RIGHT = 1296,
};

#endif
