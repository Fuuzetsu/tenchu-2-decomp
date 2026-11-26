#include "actor.h"
#include "actor_damage.h"
#include "audio.h"

/* Model/texture loading and the separate death-music call sites.
 * The two music paths have separate original addresses despite identical contents. */
char ModelFileFormat[] = "%s%s.mdl";
char WeaponDirectory[] = "o:\\cdimage\\game\\weapon\\";
char ActorDirectory[] = "o:\\cdimage\\game\\actor\\";
char ActorPackFormat[] = "%sgame\\tex%c%02d.cab";
char ActorPackDirectory[] = "o:\\cdimage\\game\\cab\\";
char ActorArchiveFormat[] = "%s%s.arc";
char DeathMusicPath[] = "\\TENCHU2\\XA\\MUSIC_J.XA;1";
char DamageDeathMusicPath[] = "\\TENCHU2\\XA\\MUSIC_J.XA;1";
