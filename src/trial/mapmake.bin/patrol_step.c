#include "trial_editor.h"

/* Destination obstacles and directed ramp/height links. The interactive caller
 * checks map edges; patrol validation does not, so coordinates stay unchecked. */
short CanTrialPatrolStep(short direction, short column, short row)
{
    short dx = 0, dz = 0;
    TrialMapCell *from = &TrialMapLayout[row][column], *to;
    short from_height = from->heights >> 8, to_height;

    if (direction == 0)
        dz = -1;
    else if (direction == 1)
        dx = 1;
    else if (direction == 2)
        dz = 1;
    else
        dx = -1;
    to = &TrialMapLayout[row + dz][column + dx];
    to_height = to->heights >> 8;
    if (!(to->action & TRIAL_TERRAIN_OBJECT_BRUSH) && (to->action & TRIAL_TERRAIN_PATROL_EXCLUSIONS))
        return 0;
    if ((to->action & TRIAL_TERRAIN_TRAP_MASK) == TRIAL_TERRAIN_TRAP_SWITCH)
        return 0;
    if (to->object != TRIAL_MAP_NO_OBJECT) {
        if ((TrialObjectDefinitions[to->object].flags & TRIAL_OBJECT_DETAIL_MASK) ||
            (TrialObjectDefinitions[to->object].flags & TRIAL_OBJECT_ACTION_MASK) == TRIAL_OBJECT_EXPLOSIVE)
            return 0;
    }
    if (from_height != to_height) {
        if (from_height < to_height) {
            if (!(from->action & TRIAL_TERRAIN_SLOPES)) {
                if ((to->action & TRIAL_TERRAIN_SLOPE_ONE_LEVEL) && from_height == to_height - 1 &&
                    to->terrain_rotation == direction)
                    goto accepted;
                if (!(to->action & TRIAL_TERRAIN_SLOPE_TWO_LEVELS) || to_height - from_height != 2 ||
                    to->terrain_rotation != direction)
                    goto height_rejected;
                goto accepted;
            } else {
                if ((to->action & TRIAL_TERRAIN_SLOPE_ONE_LEVEL) && from_height == to_height - 1 &&
                    to->terrain_rotation == direction &&
                    from->terrain_rotation == to->terrain_rotation)
                    goto accepted;
                if ((to->action & TRIAL_TERRAIN_SLOPE_TWO_LEVELS) && (to_height - from_height == 2 ||
                    ((from->action & TRIAL_TERRAIN_SLOPE_ONE_LEVEL) && to_height - from_height == 1)) &&
                    to->terrain_rotation == direction &&
                    (from->terrain_rotation == to->terrain_rotation ||
                     ((from->terrain_rotation + 2) & 3) == to->terrain_rotation))
                    goto accepted;
                return 0;
            }
        } else {
            if (!(to->action & TRIAL_TERRAIN_SLOPES)) {
                if ((from->action & TRIAL_TERRAIN_SLOPE_ONE_LEVEL) && to_height == from_height - 1 &&
                    ((from->terrain_rotation + 2) & 3) == direction)
                    goto accepted;
                if (!(from->action & TRIAL_TERRAIN_SLOPE_TWO_LEVELS) || from_height - to_height != 2 ||
                    ((from->terrain_rotation + 2) & 3) != direction)
                    return 0;
accepted:
                return 1;
            } else {
                if ((from->action & TRIAL_TERRAIN_SLOPE_ONE_LEVEL) && to_height == from_height - 1 &&
                    ((to->terrain_rotation + 2) & 3) == direction &&
                    ((from->terrain_rotation + 2) & 3) ==
                        ((to->terrain_rotation + 2) & 3))
                    goto accepted;
                if ((from->action & TRIAL_TERRAIN_SLOPE_TWO_LEVELS) && (from_height - to_height == 2 ||
                    ((to->action & TRIAL_TERRAIN_SLOPE_ONE_LEVEL) && from_height - to_height == 1)) &&
                    (to->terrain_rotation == direction ||
                     ((to->terrain_rotation + 2) & 3) == direction) &&
                    ((from->terrain_rotation + 2) & 3) == direction)
                    return 1;
            }
        }
height_rejected:
        return 0;
    } else {
        if (from->action & TRIAL_TERRAIN_SLOPES) {
            if ((to->action & TRIAL_TERRAIN_SLOPES) &&
                from->terrain_rotation != ((to->terrain_rotation + 2) & 3))
                return 0;
        } else {
            if ((to->action & TRIAL_TERRAIN_SLOPES) &&
                ((to->terrain_rotation + 2) & 3) != direction)
                return 0;
        }
    }
    return 1;
}
