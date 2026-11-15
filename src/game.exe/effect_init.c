#include "effect.h"
#include "file.h"
#include "gpu_packets.h"
#include "memory.h"
#include "screen_effect.h"
#include "weather.h"

extern short EffectImagesPending;
extern char EffectArchivePath[];
extern GsSPRITE ExtraHitSparkSprite, EffectSprite20, ScreenOverlaySprite, SmallDigitSprite;
extern POLY_GT4 AlternateWeaponTrailQuad;

void InitEffects(void)
{
    void *archive;
    PointerBundle *images;
    GsIMAGE *image;

    EffectStorage = valloc(sizeof(Effect) * 64);
    if (EffectImagesPending != 0) {
        EffectImagesPending = 0;
        archive = LoadFile(EffectArchivePath);
        images = RelocatePointerBundle(archive);
        image = LoadTimImage((unsigned long *)images->entries[16]);
        InitEffectSprite(&HitSparkSprite, image, 5);
        InitEffectSprite(&ExtraHitSparkSprite, image, 5);
        image = LoadTimImage((unsigned long *)images->entries[18]);
        InitEffectSprite(&WeaponSparkSprite, image, 0);
        image = LoadTimImage((unsigned long *)images->entries[33]);
        InitEffectSprite(&RainSplashSprite, image, 5);
        RainSplashSprite.r = RainSplashSprite.g = RainSplashSprite.b = 40;
        image = LoadTimImage((unsigned long *)images->entries[20]);
        InitEffectSprite(&EffectSprite20, image, 5);
        image = LoadTimImage((unsigned long *)images->entries[32]);
        InitEffectSprite(&SnowSprite, image, 5);
        image = LoadTimImage((unsigned long *)images->entries[22]);
        InitEffectSprite(&SmokeSprite, image, 5);
        image = LoadTimImage((unsigned long *)images->entries[23]);
        InitEffectSprite(&SmallSmokeSprite, image, 5);
        image = LoadTimImage((unsigned long *)images->entries[24]);
        InitEffectSprite(&EmberSprite, image, 6);
        image = LoadTimImage((unsigned long *)images->entries[12]);
        InitEffectSprite(&FlameSprites[0], image, 5);
        image = LoadTimImage((unsigned long *)images->entries[13]);
        InitEffectSprite(&FlameSprites[1], image, 5);
        image = LoadTimImage((unsigned long *)images->entries[14]);
        InitEffectSprite(&FlameSprites[2], image, 5);
        image = LoadTimImage((unsigned long *)images->entries[15]);
        InitEffectSprite(&FlameSprites[3], image, 5);
        InitEffectSprite(&FlameSprites[4], image, 5);
        image = LoadTimImage((unsigned long *)images->entries[30]);
        InitEffectSprite(&ScreenOverlaySprite, image, 4);
        image = LoadTimImage((unsigned long *)images->entries[6]);
        InitEffectSprite(&ExplosionSprites[0], image, 5);
        image = LoadTimImage((unsigned long *)images->entries[7]);
        InitEffectSprite(&ExplosionSprites[1], image, 5);
        image = LoadTimImage((unsigned long *)images->entries[8]);
        InitEffectSprite(&ExplosionSprites[2], image, 5);
        image = LoadTimImage((unsigned long *)images->entries[9]);
        InitEffectSprite(&ExplosionSprites[3], image, 5);
        image = LoadTimImage((unsigned long *)images->entries[10]);
        InitEffectSprite(&ExplosionSprites[4], image, 5);
        image = LoadTimImage((unsigned long *)images->entries[25]);
        InitEffectSprite(&ExplosionSprites[5], image, 6);
        image = LoadTimImage((unsigned long *)images->entries[19]);
        InitEffectSprite(&DustSprite, image, 5);
        image = LoadTimImage((unsigned long *)images->entries[21]);
        InitEffectSprite(&HealingSprite, image, 5);
        HealingSprite.my = HealingSprite.h;
        image = LoadTimImage((unsigned long *)images->entries[17]);
        InitEffectFlatQuad(&WaterRippleQuad, image, 5);
        image = LoadTimImage((unsigned long *)images->entries[29]);
        InitEffectSprite(&WaterSplashSprite, image, 5);
        WaterSplashSprite.my = WaterSplashSprite.h;
        image = LoadTimImage((unsigned long *)images->entries[34]);
        InitEffectSprite(&BubbleSprite, image, 5);
        image = LoadTimImage((unsigned long *)images->entries[35]);
        InitEffectFlatQuad(&LeavesQuad, image, 5);
        image = LoadTimImage((unsigned long *)images->entries[26]);
        InitEffectFlatQuad(&WindDebrisQuad, image, 5);
        image = LoadTimImage((unsigned long *)images->entries[0]);
        InitEffectGouraudQuad(&WeaponTrailQuad, image, 5);
        image = LoadTimImage((unsigned long *)images->entries[28]);
        InitEffectGouraudQuad(&AlternateWeaponTrailQuad, image, 6);
        image = LoadTimImage((unsigned long *)images->entries[1]);
        InitEffectSprite(&BloodDropSprite, image, 0);
        image = LoadTimImage((unsigned long *)images->entries[2]);
        InitEffectFlatQuad(&SurfaceBloodQuad, image, 5);
        InitEffectSprite(&SubmergedBloodSprite, image, 5);
        image = LoadTimImage((unsigned long *)images->entries[3]);
        InitEffectFlatQuad(&WallBloodQuad, image, 5);
        image = LoadTimImage((unsigned long *)images->entries[4]);
        InitEffectFlatQuad(&BloodPoolQuad, image, 5);
        image = LoadTimImage((unsigned long *)images->entries[5]);
        BloodMaskClut = getClut(image->cx, image->cy);
        BloodMaskX = image->cx;
        BloodMaskY = image->cy;
        image = LoadTimImage((unsigned long *)images->entries[27]);
        InitEffectSprite(&SmallDigitSprite, image, 0);
        SmallDigitSprite.w = 4;
        SmallDigitSprite.h = 5;
        SmallDigitSprite.mx = 2;
        SmallDigitSprite.my = 3;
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
