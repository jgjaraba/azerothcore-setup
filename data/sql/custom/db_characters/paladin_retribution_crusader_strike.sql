-- ============================================================================
-- Paladin Retribution rework: acore_characters migration
--
-- Run this migration against acore_characters while the worldserver is
-- stopped, BEFORE starting the updated worldserver with the new Talent.dbc /
-- talent_dbc data. Existing character_talent rows holding the old Crusader
-- Strike talent spell 35395 reference no talent rank in the new Talent table,
-- which triggers an ASSERT in Player::_LoadTalents during character login.
--
-- This file is intentionally outside the acore_world manifest and is not run
-- by scripts/apply-db-world.sh. It is idempotent and safe to run again.
--
-- Deployment order:
--   1. Stop the old worldserver (no characters online or logging in).
--   2. Apply this migration:
--        mysql --login-path=azeroth-dev --database=acore_characters \
--          < data/sql/custom/db_characters/paladin_retribution_crusader_strike.sql
--   3. Apply data/sql/custom/db_world/paladin_retribution_crusader_strike.sql
--      (or the full acore_world manifest) and install the updated server
--      binaries and client patches.
--   4. Start the updated worldserver.
--
-- Pre-checks (run before applying):
--   SELECT COUNT(*) FROM `character_talent` WHERE `spell` = 35395;
--   SELECT COUNT(*) FROM `characters` c
--   LEFT JOIN `character_spell` cs ON cs.`guid` = c.`guid` AND cs.`spell` = 35395
--   WHERE c.`class` = 2 AND c.`level` >= 6 AND cs.`guid` IS NULL;
--
-- Post-checks (run after applying):
--   SELECT COUNT(*) FROM `character_talent` WHERE `spell` = 35395; -- must be 0
--   SELECT COUNT(*) FROM `character_talent` WHERE `spell` = 90060;
--   SELECT COUNT(*) FROM `characters` c
--   LEFT JOIN `character_spell` cs ON cs.`guid` = c.`guid` AND cs.`spell` = 35395
--   WHERE c.`class` = 2 AND c.`level` >= 6 AND cs.`guid` IS NULL; -- must be 0
-- ============================================================================

USE `acore_characters`;

START TRANSACTION;

-- 1. Characters that spent the old Retribution talent point on Crusader
--    Strike (35395) keep that point in the same slot, now mapped to the
--    replacement Improved Crusader Strike talent marker spell (90060).
--    90060 is a new custom spell, so the update cannot collide with an
--    existing character_talent row.
UPDATE `character_talent`
SET `spell` = 90060
WHERE `spell` = 35395;

-- 2. Crusader Strike is now a baseline Paladin ability taught at level 6.
--    Grant it to every existing Paladin of level 6 or higher in all talent
--    specializations, preserving any existing character_spell row while
--    normalizing its specMask to all specs (the core's SPEC_MASK_ALL).
INSERT INTO `character_spell` (`guid`, `spell`, `specMask`)
SELECT `guid`, 35395, 255
FROM `characters`
WHERE `class` = 2
  AND `level` >= 6
ON DUPLICATE KEY UPDATE `specMask` = 255;

COMMIT;
