#include "effect.h"
#include "file.h"
#include "gpu_packets.h"
#include "hud.h"
#include "memory.h"
#include "screen_effect.h"
#include "weather.h"

void InitEffects(short map)
{
    void *archive;
    PointerBundle *images;
    GsIMAGE *image;

    EffectStorage = valloc(sizeof(Effect) * EFFECT_SLOT_COUNT);
    if (EffectImagesPending != 0) {
        EffectImagesPending = 0;
        archive = LoadFile(EffectArchivePath);
        images = RelocatePointerBundle(archive);
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_HIT_SPARK]);
        InitEffectSprite(&HitSparkSprite, image, 5);
        InitEffectSprite(&ExtraHitSparkSprite, image, 5);
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_WEAPON_SPARK]);
        InitEffectSprite(&WeaponSparkSprite, image, 0);
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_RAIN_SPLASH]);
        InitEffectSprite(&RainSplashSprite, image, 5);
        RainSplashSprite.r = RainSplashSprite.g = RainSplashSprite.b = 40;
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_UNKNOWN_20]);
        InitEffectSprite(&EffectSprite20, image, 5);
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_SNOW]);
        InitEffectSprite(&SnowSprite, image, 5);
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_SMOKE]);
        InitEffectSprite(&SmokeSprite, image, 5);
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_SMALL_SMOKE]);
        InitEffectSprite(&SmallSmokeSprite, image, 5);
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_EMBER]);
        InitEffectSprite(&EmberSprite, image, 6);
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_FLAME_0]);
        InitEffectSprite(&FlameSprites[0], image, 5);
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_FLAME_1]);
        InitEffectSprite(&FlameSprites[1], image, 5);
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_FLAME_2]);
        InitEffectSprite(&FlameSprites[2], image, 5);
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_FLAME_3]);
        InitEffectSprite(&FlameSprites[3], image, 5);
        InitEffectSprite(&FlameSprites[4], image, 5);
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_SCREEN_OVERLAY]);
        InitEffectSprite(&ScreenOverlaySprite, image, 4);
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_EXPLOSION_0]);
        InitEffectSprite(&ExplosionSprites[0], image, 5);
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_EXPLOSION_1]);
        InitEffectSprite(&ExplosionSprites[1], image, 5);
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_EXPLOSION_2]);
        InitEffectSprite(&ExplosionSprites[2], image, 5);
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_EXPLOSION_3]);
        InitEffectSprite(&ExplosionSprites[3], image, 5);
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_EXPLOSION_4]);
        InitEffectSprite(&ExplosionSprites[4], image, 5);
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_SMOKE_PUFF]);
        InitEffectSprite(&ExplosionSprites[EFFECT_EXPLOSION_SMOKE_FRAME], image, 6);
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_DUST]);
        InitEffectSprite(&DustSprite, image, 5);
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_HEALING]);
        InitEffectSprite(&HealingSprite, image, 5);
        HealingSprite.my = HealingSprite.h;
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_WATER_RIPPLE]);
        InitEffectFlatQuad(&WaterRippleQuad, image, 5);
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_WATER_SPLASH]);
        InitEffectSprite(&WaterSplashSprite, image, 5);
        WaterSplashSprite.my = WaterSplashSprite.h;
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_BUBBLE]);
        InitEffectSprite(&BubbleSprite, image, 5);
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_LEAVES]);
        InitEffectFlatQuad(&LeavesQuad, image, 5);
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_WIND_DEBRIS]);
        InitEffectFlatQuad(&WindDebrisQuad, image, 5);
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_WEAPON_TRAIL]);
        InitEffectGouraudQuad(&WeaponTrailQuad, image, 5);
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_ACTOR_SHADOW]);
        InitEffectGouraudQuad(&ActorShadowQuad, image, 6);
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_BLOOD_DROP]);
        InitEffectSprite(&BloodDropSprite, image, 0);
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_SURFACE_BLOOD]);
        InitEffectFlatQuad(&SurfaceBloodQuad, image, 5);
        InitEffectSprite(&SubmergedBloodSprite, image, 5);
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_WALL_BLOOD]);
        InitEffectFlatQuad(&WallBloodQuad, image, 5);
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_BLOOD_POOL]);
        InitEffectFlatQuad(&BloodPoolQuad, image, 5);
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_BLOOD_MASK]);
        BloodMaskClut = getClut(image->cx, image->cy);
        BloodMaskX = image->cx;
        BloodMaskY = image->cy;
        image = LoadTimImage((unsigned long *)images->entries[EFFECT_IMAGE_HUD_DIGIT]);
        InitEffectSprite(&HudDigit, image, 0);
        HudDigit.w = 4;
        HudDigit.h = 5;
        HudDigit.mx = 2;
        HudDigit.my = 3;
        vfree(archive);

        SetSprt(&ScreenBlendPage0Left);
        setRGB0(&ScreenBlendPage0Left, 64, 64, 64);
        ScreenBlendPage0Left.u0 = 0;
        ScreenBlendPage0Left.v0 = 0;
        ScreenBlendPage0Left.x0 = -160;
        ScreenBlendPage0Left.y0 = -120;
        ScreenBlendPage0Left.w = 160;
        ScreenBlendPage0Left.h = 240;
        setSemiTrans(&ScreenBlendPage0Left, 1);

        SetSprt(&ScreenBlendPage0Right);
        setRGB0(&ScreenBlendPage0Right, 64, 64, 64);
        ScreenBlendPage0Right.u0 = 32;
        ScreenBlendPage0Right.v0 = 0;
        ScreenBlendPage0Right.x0 = 0;
        ScreenBlendPage0Right.y0 = -120;
        ScreenBlendPage0Right.w = 160;
        ScreenBlendPage0Right.h = 240;
        setSemiTrans(&ScreenBlendPage0Right, 1);

        SetSprt(&ScreenBlendPage1UpperLeft);
        setRGB0(&ScreenBlendPage1UpperLeft, 64, 64, 64);
        ScreenBlendPage1UpperLeft.u0 = 0;
        ScreenBlendPage1UpperLeft.v0 = 240;
        ScreenBlendPage1UpperLeft.x0 = -160;
        ScreenBlendPage1UpperLeft.y0 = -120;
        ScreenBlendPage1UpperLeft.w = 160;
        ScreenBlendPage1UpperLeft.h = 16;
        setSemiTrans(&ScreenBlendPage1UpperLeft, 1);

        SetSprt(&ScreenBlendPage1LowerLeft);
        setRGB0(&ScreenBlendPage1LowerLeft, 64, 64, 64);
        ScreenBlendPage1LowerLeft.u0 = 0;
        ScreenBlendPage1LowerLeft.v0 = 0;
        ScreenBlendPage1LowerLeft.x0 = -160;
        ScreenBlendPage1LowerLeft.y0 = -104;
        ScreenBlendPage1LowerLeft.w = 160;
        ScreenBlendPage1LowerLeft.h = 224;
        setSemiTrans(&ScreenBlendPage1LowerLeft, 1);

        SetSprt(&ScreenBlendPage1UpperRight);
        setRGB0(&ScreenBlendPage1UpperRight, 64, 64, 64);
        ScreenBlendPage1UpperRight.u0 = 32;
        ScreenBlendPage1UpperRight.v0 = 240;
        ScreenBlendPage1UpperRight.x0 = 0;
        ScreenBlendPage1UpperRight.y0 = -120;
        ScreenBlendPage1UpperRight.w = 160;
        ScreenBlendPage1UpperRight.h = 16;
        setSemiTrans(&ScreenBlendPage1UpperRight, 1);

        SetSprt(&ScreenBlendPage1LowerRight);
        setRGB0(&ScreenBlendPage1LowerRight, 64, 64, 64);
        ScreenBlendPage1LowerRight.u0 = 32;
        ScreenBlendPage1LowerRight.v0 = 0;
        ScreenBlendPage1LowerRight.x0 = 0;
        ScreenBlendPage1LowerRight.y0 = -104;
        ScreenBlendPage1LowerRight.w = 160;
        ScreenBlendPage1LowerRight.h = 224;
        setSemiTrans(&ScreenBlendPage1LowerRight, 1);
    }
    ResetEffects();
}
