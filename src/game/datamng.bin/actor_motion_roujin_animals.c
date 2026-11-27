#include "actor_registry.h"

/* Action, clip identifier, resolved clip cache. The final negative action
 * ends each registration; model/motion loading fills only the cache field. */

/* Main-game actor kinds: 0x68. */
MotionRegistry ActorMotions_roujin_68[14] = {
    {0x0000, 726, 0},
    {0x0003, 727, 0},
    {0x0001, 728, 0},
    {0x0002, 728, 0},
    {0x0100, 726, 0},
    {0x0103, 727, 0},
    {0x0101, 728, 0},
    {0x0102, 728, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 729, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 726, 0},
    {ACTOR_ACTION_IDLE_GESTURE, 730, 0},
    {0x0708, 731, 0},
    {ACTOR_ACTION_COMBAT_ALERT, 732, 0},
    {-1, -1, 0},
};

/* Main-game actor kinds: 0x69. */
MotionRegistry ActorMotions_rouba_69[14] = {
    {0x0000, 726, 0},
    {0x0003, 727, 0},
    {0x0001, 728, 0},
    {0x0002, 728, 0},
    {0x0100, 726, 0},
    {0x0103, 727, 0},
    {0x0101, 728, 0},
    {0x0102, 728, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 729, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 726, 0},
    {ACTOR_ACTION_IDLE_GESTURE, 730, 0},
    {0x0708, 731, 0},
    {ACTOR_ACTION_COMBAT_ALERT, 732, 0},
    {-1, -1, 0},
};

/* Main-game actor kinds: 0x70. */
MotionRegistry ActorMotions_saru_70[26] = {
    {0x0000, 753, 0},
    {0x0003, 754, 0},
    {0x0001, 755, 0},
    {0x0002, 755, 0},
    {0x0100, 757, 0},
    {0x0103, 758, 0},
    {0x0104, 759, 0},
    {0x0101, 829, 0},
    {0x0102, 829, 0},
    {0x0111, 831, 0},
    {0x0112, 832, 0},
    {0x0113, 833, 0},
    {0x0114, 834, 0},
    {0x0600, 762, 0},
    {ACTOR_ACTION_LAND, 763, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 760, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 761, 0},
    {ACTOR_ACTION_IDLE_GESTURE, 835, 0},
    {0x0708, 836, 0},
    {ACTOR_ACTION_COMBAT_ALERT, 837, 0},
    {ACTOR_ACTION_TAUNT, 838, 0},
    {0x0900, 764, 0},
    {0x0910, 839, 0},
    {0x0a00, 40, 0},
    {0x0b00, 1072, 0},
    {-1, -1, 0},
};

/* Main-game actor kinds: 0x79. */
MotionRegistry ActorMotions_wolf_79[23] = {
    {0x0000, 1005, 0},
    {0x0003, 1006, 0},
    {0x0001, 1007, 0},
    {0x0002, 1008, 0},
    {0x0100, 1009, 0},
    {0x0103, 1010, 0},
    {0x0104, 1011, 0},
    {0x0101, 1012, 0},
    {0x0102, 1013, 0},
    {0x0111, 1010, 0},
    {0x0600, 1016, 0},
    {ACTOR_ACTION_LAND, 1017, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 1014, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 1015, 0},
    {ACTOR_ACTION_IDLE_GESTURE, 1018, 0},
    {0x0708, 1019, 0},
    {ACTOR_ACTION_COMBAT_ALERT, 1020, 0},
    {ACTOR_ACTION_TAUNT, 1021, 0},
    {0x0900, 1022, 0},
    {0x0910, 1023, 0},
    {0x0a00, 1025, 0},
    {0x0b00, 1026, 0},
    {-1, -1, 0},
};

/* Main-game actor kinds: 0x7a. */
MotionRegistry ActorMotions_inu_7a[20] = {
    {0x0000, 438, 0},
    {0x0003, 439, 0},
    {0x0001, 440, 0},
    {0x0002, 1277, 0},
    {0x0100, 441, 0},
    {0x0103, 442, 0},
    {0x0104, 443, 0},
    {0x0101, 444, 0},
    {0x0102, 1278, 0},
    {0x0600, 1016, 0},
    {ACTOR_ACTION_LAND, 1017, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 445, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 446, 0},
    {ACTOR_ACTION_IDLE_GESTURE, 447, 0},
    {0x0708, 448, 0},
    {ACTOR_ACTION_TAUNT, 449, 0},
    {0x0900, 450, 0},
    {0x0a00, 452, 0},
    {0x0b00, 453, 0},
    {-1, -1, 0},
};

/* Main-game actor kinds: 0x71. */
MotionRegistry ActorMotions_kuma_71[20] = {
    {0x0000, 910, 0},
    {0x0003, 911, 0},
    {0x0001, 912, 0},
    {0x0002, 913, 0},
    {0x0100, 1145, 0},
    {0x0103, 914, 0},
    {0x0104, 915, 0},
    {0x0101, 916, 0},
    {0x0102, 917, 0},
    {0x0111, 914, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 918, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 919, 0},
    {0x0708, 920, 0},
    {ACTOR_ACTION_COMBAT_ALERT, 921, 0},
    {0x0900, 922, 0},
    {0x0901, 1297, 0},
    {0x0910, 1298, 0},
    {0x0a00, 1068, 0},
    {0x0b00, 924, 0},
    {-1, -1, 0},
};

/* Main-game actor kinds: 0x75. */
MotionRegistry ActorMotions_same_75[12] = {
    {0x0000, 765, 0},
    {0x0003, 766, 0},
    {0x0001, 767, 0},
    {0x0002, 768, 0},
    {0x0100, 769, 0},
    {0x0103, 770, 0},
    {0x0101, 771, 0},
    {0x0102, 772, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 773, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 774, 0},
    {0x0900, 775, 0},
    {-1, -1, 0},
};

/* Main-game actor kinds: 0x73, 0x74. */
MotionRegistry ActorMotions_taka_73[17] = {
    {0x0000, 1190, 0},
    {0x0003, 1191, 0},
    {0x0001, 1199, 0},
    {0x0002, 1200, 0},
    {0x0100, 1192, 0},
    {0x0103, 1193, 0},
    {0x0104, 1194, 0},
    {0x0101, 1201, 0},
    {0x0102, 1202, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 1203, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 1204, 0},
    {0x0708, 1195, 0},
    {ACTOR_ACTION_COMBAT_ALERT, 1196, 0},
    {0x0900, 1197, 0},
    {0x0a00, 1205, 0},
    {0x0b00, 1198, 0},
    {-1, -1, 0},
};

/* Main-game actor kinds: 0x78. */
MotionRegistry ActorMotions_horse_78[7] = {
    {0x0000, 776, 0},
    {0x0100, 776, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 776, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 776, 0},
    {ACTOR_ACTION_IDLE_GESTURE, 777, 0},
    {ACTOR_ACTION_COMBAT_ALERT, 778, 0},
    {-1, -1, 0},
};

/* Main-game actor kinds: 0x7b. */
MotionRegistry ActorMotions_cat_7b[16] = {
    {0x0000, 779, 0},
    {0x0003, 780, 0},
    {0x0001, 781, 0},
    {0x0002, 782, 0},
    {0x0100, 783, 0},
    {0x0103, 784, 0},
    {0x0104, 785, 0},
    {0x0101, 781, 0},
    {0x0102, 782, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 788, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 789, 0},
    {ACTOR_ACTION_IDLE_GESTURE, 790, 0},
    {0x0708, 791, 0},
    {ACTOR_ACTION_COMBAT_ALERT, 792, 0},
    {ACTOR_ACTION_TAUNT, 793, 0},
    {-1, -1, 0},
};

/* Main-game actor kinds: 0x72. */
MotionRegistry ActorMotions_niwatori_72[16] = {
    {0x0000, 794, 0},
    {0x0003, 795, 0},
    {0x0001, 796, 0},
    {0x0002, 797, 0},
    {0x0100, 798, 0},
    {0x0103, 799, 0},
    {0x0104, 800, 0},
    {0x0101, 801, 0},
    {0x0102, 802, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 803, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 804, 0},
    {ACTOR_ACTION_IDLE_GESTURE, 805, 0},
    {0x0708, 806, 0},
    {ACTOR_ACTION_COMBAT_ALERT, 807, 0},
    {ACTOR_ACTION_TAUNT, 808, 0},
    {-1, -1, 0},
};
