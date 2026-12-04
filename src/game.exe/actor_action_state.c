#include "actor_control.h"

/* Dispatch copies the pad/action, then controllers can request a new action
 * and speed. A zero speed still permits a change when the action differs. */
short CurrentInput = 0;
short CurrentAction = 0;
short CurrentActionSpeed = 0;
