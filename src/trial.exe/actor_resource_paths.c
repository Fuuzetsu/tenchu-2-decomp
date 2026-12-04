#include "actor_damage.h"
#include "audio.h"

/* TRIAL stores its archive format before the actor directory, unlike GAME. */
char ModelFileFormat[] = "%s%s.mdl";
char WeaponDirectory[] = "o:\\cdimage\\game\\weapon\\";
char ActorArchiveFormat[] = "%s%s.arc";
char ActorDirectory[] = "o:\\cdimage\\game\\actor\\";
/* Physics and damage retain separate copies of the same XA archive path. */
char DeathMusicPath[] = "\\TENCHU2\\XA\\MUSIC_J.XA;1";
char DamageDeathMusicPath[] = "\\TENCHU2\\XA\\MUSIC_J.XA;1";
