#include "trial_map.h"

/* LoadTrialMapTheme selects theme + 1 and retains the original path case. */
const char TrialMapPackFormat[] = "%sedit\\map%02d.cab";
const char TrialMapPackDirectory[] = "o:\\cdimage\\trial\\cab\\";
const char TrialMapListFormat[] = "%sstage%02d\\stage%02d.LST";
const char TrialMapStageDirectory[] = "o:\\cdimage\\TRIAL\\STAGE\\";
const char TrialTerrainDefinitionFormat[] = "%sstage%02d\\stage%02d.UIT";
const char TrialObjectDefinitionFormat[] = "%sstage%02d\\stgobj%02d.UIT";
const char TrialTerrainTextureFormat[] = "%sstage%02d\\stage%02d.arc";
const char TrialObjectTextureFormat[] = "%sstage%02d\\objtim%02d.arc";
const char TrialTerrainModelFormat[] = "%sstage%02d\\mdl%02d.arc";
const char TrialObjectModelFormat[] = "%sstage%02d\\objmdl%02d.arc";
