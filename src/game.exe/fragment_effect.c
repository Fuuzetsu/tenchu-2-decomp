#include "model_fragment.h"
#include "memory.h"

FragmentEffect *CreateFragmentEffect(ModelInstance *model, VECTOR *bounds,
                                    VECTOR *velocity, short speed, short gravity)
{
    Effect *effect = AllocateEffect();
    FragmentEffect *fragments = (FragmentEffect *)effect->data;
    effect->kind = EFFECT_KIND_FRAGMENT;
    effect->handler = EFFECT_HANDLER_FRAGMENT;
    RegisterEffect(effect);
    fragments->age = 0;
    fragments->system = CreateModelFragments(model, bounds, velocity, speed, gravity);
    return fragments;
}

void DrawFragmentEffect(Effect *effect)
{
    FragmentEffect *fragments = (FragmentEffect *)effect->data;
    DrawModelFragments(fragments->system, &fragments->velocity);
    if (fragments->age++ > 60) {
        vfree(fragments->system);
        RemoveEffect(effect);
    }
}
