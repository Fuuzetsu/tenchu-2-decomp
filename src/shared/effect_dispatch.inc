#include "actor.h"
#include "screen_effect.h"
#include "scratchpad.h"
#include "weather.h"

void DrawEffects(void)
{
    Effect *effect = &EffectList;

    SetScratchpadStack((void *)0x1f8003fc);
    while (effect = effect->next)
        EffectDrawFunctions[effect->handler](effect);
    ResetScratchpadStack();

    if (WeatherEnabled) {
        SetScratchpadStack((void *)0x1f8003fc);
        WeatherDraw();
        ResetScratchpadStack();
        if (WeatherAfterUpdate)
            WeatherAfterUpdate();
    }
#ifdef CAMPAIGN_MAP_EFFECTS
    UpdateMapEffects(CurrentMap);
#endif
    FlameSprites[4].u = FlameSprites[GameTick & 3].u;
    FlameSprites[4].v = FlameSprites[GameTick & 3].v;
}
