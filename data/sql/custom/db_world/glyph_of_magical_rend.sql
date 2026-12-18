-- ============================================================================
-- Glyph of Magical Rend - Warrior minor glyph
--
-- Item:             90050  Glyph of Magical Rend / Glifo de Desgarro mágico
-- Glyph aura spell: 90051  passive marker checked by the core patch
-- Apply spell:      90052  on-use effect that installs the glyph (GlyphProperties 9000)
-- Recipe spell:     90053  Inscription recipe requiring skill 290
-- GlyphProperties:  9000   minor glyph, icon SpellIcon 3113
-- SkillLineAbility: 30000  Inscription (773) recipe difficulty 290/295/300/305
--
-- Database: acore_world
-- Requires: the core patch glyph-of-magical-rend.patch (Rend bleed immunity bypass)
--           and the matching client DBC records (Spell/Item/GlyphProperties/
--           SkillLineAbility). Server DBC overlays are installed by this file.
--
-- The item row is cloned from the canonical minor Warrior glyph item
-- Glyph of Battle (43395), preserving its item class/subclass/display and
-- glyph item settings while replacing identity and on-use spell.
-- The three spell rows are cloned from canonical glyph templates:
--   90051 <- 58367  Glyph of Execution (passive dummy glyph aura)
--   90052 <- 58399  Glyph of Rending (SPELL_EFFECT_APPLY_GLYPH)
--   90053 <- 57156  Glyph of Execution (Inscription create-item recipe)
-- Their reagents are 1x Ethereal Ink (43124) + 1x Heavy Parchment (39501)
-- with the standard Virtuoso Inking Set tool requirement (totem category 121).
--
-- Safe to re-run: only project-owned rows are deleted/recreated.
-- ============================================================================

USE `acore_world`;

START TRANSACTION;

SET @GLYPH_ITEM             := 90050;
SET @SPELL_GLYPH_AURA       := 90051;
SET @SPELL_APPLY_GLYPH      := 90052;
SET @SPELL_RECIPE           := 90053;
SET @GLYPH_PROPERTIES_ID    := 9000;
SET @SKILL_LINE_ABILITY_ID  := 30000;
SET @BASE_GLYPH_ITEM        := 43395;
SET @INSCRIPTION_SKILL      := 773;
SET @TRAINER_REFERENCE_SPELL := 57156; -- canonical Inscription glyph recipe (req 285) used to locate trainer ids

-- ============================================================================
-- 1. SPELL DEFINITIONS (server DBC overlay)
-- ============================================================================

DELETE FROM `spell_dbc` WHERE `ID` IN (90051, 90052, 90053);
INSERT INTO `spell_dbc`
(`ID`, `Category`, `DispelType`, `Mechanic`, `Attributes`, `AttributesEx`, `AttributesEx2`, `AttributesEx3`, `AttributesEx4`, `AttributesEx5`, `AttributesEx6`, `AttributesEx7`, `ShapeshiftMask`, `unk_320_2`, `ShapeshiftExclude`, `unk_320_3`, `Targets`, `TargetCreatureType`, `RequiresSpellFocus`, `FacingCasterFlags`, `CasterAuraState`, `TargetAuraState`, `ExcludeCasterAuraState`, `ExcludeTargetAuraState`, `CasterAuraSpell`, `TargetAuraSpell`, `ExcludeCasterAuraSpell`, `ExcludeTargetAuraSpell`, `CastingTimeIndex`, `RecoveryTime`, `CategoryRecoveryTime`, `InterruptFlags`, `AuraInterruptFlags`, `ChannelInterruptFlags`, `ProcTypeMask`, `ProcChance`, `ProcCharges`, `MaxLevel`, `BaseLevel`, `SpellLevel`, `DurationIndex`, `PowerType`, `ManaCost`, `ManaCostPerLevel`, `ManaPerSecond`, `ManaPerSecondPerLevel`, `RangeIndex`, `Speed`, `ModalNextSpell`, `CumulativeAura`, `Totem_1`, `Totem_2`, `Reagent_1`, `Reagent_2`, `Reagent_3`, `Reagent_4`, `Reagent_5`, `Reagent_6`, `Reagent_7`, `Reagent_8`, `ReagentCount_1`, `ReagentCount_2`, `ReagentCount_3`, `ReagentCount_4`, `ReagentCount_5`, `ReagentCount_6`, `ReagentCount_7`, `ReagentCount_8`, `EquippedItemClass`, `EquippedItemSubclass`, `EquippedItemInvTypes`, `Effect_1`, `Effect_2`, `Effect_3`, `EffectDieSides_1`, `EffectDieSides_2`, `EffectDieSides_3`, `EffectRealPointsPerLevel_1`, `EffectRealPointsPerLevel_2`, `EffectRealPointsPerLevel_3`, `EffectBasePoints_1`, `EffectBasePoints_2`, `EffectBasePoints_3`, `EffectMechanic_1`, `EffectMechanic_2`, `EffectMechanic_3`, `ImplicitTargetA_1`, `ImplicitTargetA_2`, `ImplicitTargetA_3`, `ImplicitTargetB_1`, `ImplicitTargetB_2`, `ImplicitTargetB_3`, `EffectRadiusIndex_1`, `EffectRadiusIndex_2`, `EffectRadiusIndex_3`, `EffectAura_1`, `EffectAura_2`, `EffectAura_3`, `EffectAuraPeriod_1`, `EffectAuraPeriod_2`, `EffectAuraPeriod_3`, `EffectMultipleValue_1`, `EffectMultipleValue_2`, `EffectMultipleValue_3`, `EffectChainTargets_1`, `EffectChainTargets_2`, `EffectChainTargets_3`, `EffectItemType_1`, `EffectItemType_2`, `EffectItemType_3`, `EffectMiscValue_1`, `EffectMiscValue_2`, `EffectMiscValue_3`, `EffectMiscValueB_1`, `EffectMiscValueB_2`, `EffectMiscValueB_3`, `EffectTriggerSpell_1`, `EffectTriggerSpell_2`, `EffectTriggerSpell_3`, `EffectPointsPerCombo_1`, `EffectPointsPerCombo_2`, `EffectPointsPerCombo_3`, `EffectSpellClassMaskA_1`, `EffectSpellClassMaskA_2`, `EffectSpellClassMaskA_3`, `EffectSpellClassMaskB_1`, `EffectSpellClassMaskB_2`, `EffectSpellClassMaskB_3`, `EffectSpellClassMaskC_1`, `EffectSpellClassMaskC_2`, `EffectSpellClassMaskC_3`, `SpellVisualID_1`, `SpellVisualID_2`, `SpellIconID`, `ActiveIconID`, `SpellPriority`, `Name_Lang_enUS`, `Name_Lang_enGB`, `Name_Lang_koKR`, `Name_Lang_frFR`, `Name_Lang_deDE`, `Name_Lang_enCN`, `Name_Lang_zhCN`, `Name_Lang_enTW`, `Name_Lang_zhTW`, `Name_Lang_esES`, `Name_Lang_esMX`, `Name_Lang_ruRU`, `Name_Lang_ptPT`, `Name_Lang_ptBR`, `Name_Lang_itIT`, `Name_Lang_Unk`, `Name_Lang_Mask`, `NameSubtext_Lang_enUS`, `NameSubtext_Lang_enGB`, `NameSubtext_Lang_koKR`, `NameSubtext_Lang_frFR`, `NameSubtext_Lang_deDE`, `NameSubtext_Lang_enCN`, `NameSubtext_Lang_zhCN`, `NameSubtext_Lang_enTW`, `NameSubtext_Lang_zhTW`, `NameSubtext_Lang_esES`, `NameSubtext_Lang_esMX`, `NameSubtext_Lang_ruRU`, `NameSubtext_Lang_ptPT`, `NameSubtext_Lang_ptBR`, `NameSubtext_Lang_itIT`, `NameSubtext_Lang_Unk`, `NameSubtext_Lang_Mask`, `Description_Lang_enUS`, `Description_Lang_enGB`, `Description_Lang_koKR`, `Description_Lang_frFR`, `Description_Lang_deDE`, `Description_Lang_enCN`, `Description_Lang_zhCN`, `Description_Lang_enTW`, `Description_Lang_zhTW`, `Description_Lang_esES`, `Description_Lang_esMX`, `Description_Lang_ruRU`, `Description_Lang_ptPT`, `Description_Lang_ptBR`, `Description_Lang_itIT`, `Description_Lang_Unk`, `Description_Lang_Mask`, `AuraDescription_Lang_enUS`, `AuraDescription_Lang_enGB`, `AuraDescription_Lang_koKR`, `AuraDescription_Lang_frFR`, `AuraDescription_Lang_deDE`, `AuraDescription_Lang_enCN`, `AuraDescription_Lang_zhCN`, `AuraDescription_Lang_enTW`, `AuraDescription_Lang_zhTW`, `AuraDescription_Lang_esES`, `AuraDescription_Lang_esMX`, `AuraDescription_Lang_ruRU`, `AuraDescription_Lang_ptPT`, `AuraDescription_Lang_ptBR`, `AuraDescription_Lang_itIT`, `AuraDescription_Lang_Unk`, `AuraDescription_Lang_Mask`, `ManaCostPct`, `StartRecoveryCategory`, `StartRecoveryTime`, `MaxTargetLevel`, `SpellClassSet`, `SpellClassMask_1`, `SpellClassMask_2`, `SpellClassMask_3`, `MaxTargets`, `DefenseType`, `PreventionType`, `StanceBarOrder`, `EffectChainAmplitude_1`, `EffectChainAmplitude_2`, `EffectChainAmplitude_3`, `MinFactionID`, `MinReputation`, `RequiredAuraVision`, `RequiredTotemCategoryID_1`, `RequiredTotemCategoryID_2`, `RequiredAreasID`, `SchoolMask`, `RuneCostID`, `SpellMissileID`, `PowerDisplayID`, `EffectBonusMultiplier_1`, `EffectBonusMultiplier_2`, `EffectBonusMultiplier_3`, `SpellDescriptionVariableID`, `SpellDifficultyID`)
VALUES
(90051, 0, 0, 0, 192, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 101, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0.0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 4294967295, 0, 0, 6, 0, 0, 1, 1, 0, 0.0, 0.0, 0.0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 4, 0, 0, 0, 0, 0, 0.0, 0.0, 0.0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0.0, 0.0, 0.0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 'Glyph of Magical Rend', '', '', '', '', '', 'Glifo de Desgarro mágico', '', '', 'Glifo de Desgarro mágico', '', '', '', '', '', '', 16712190, '', '', '', '', '', '', '', '', '', '', '', '', '', '', '', '', 16712188, 'Your Rend ability can also affect elementals, undead, and other creatures normally immune to bleed effects.', '', '', '', '', '', 'Tu facultad Desgarrar también afecta a elementales, no muertos y otras criaturas normalmente inmunes a los efectos de sangrado.', '', '', 'Tu facultad Desgarrar también afecta a elementales, no muertos y otras criaturas normalmente inmunes a los efectos de sangrado.', '', '', '', '', '', '', 16712190, '', '', '', '', '', '', '', '', '', '', '', '', '', '', '', '', 16712188, 0, 0, 0, 0, 4, 0, 0, 0, 0, 0, 0, 0, 1.0, 1.0, 1.0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0.0, 0.0, 0.0, 0, 0),
(90052, 0, 0, 0, 268435456, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 131072, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 6, 0, 0, 63, 0, 0, 0, 101, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0.0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 4294967295, 0, 0, 74, 0, 0, 1, 0, 0, 0.0, 0.0, 0.0, 4294967295, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0.0, 0.0, 0.0, 0, 0, 0, 0, 0, 0, 9000, 0, 0, 0, 0, 0, 0, 0, 0, 0.0, 0.0, 0.0, 65536, 0, 0, 0, 0, 0, 0, 0, 0, 12369, 12369, 3267, 0, 0, 'Glyph of Magical Rend', '', '', '', '', '', 'Glifo de Desgarro mágico', '', '', 'Glifo de Desgarro mágico', '', '', '', '', '', '', 16712190, '', '', '', '', '', '', '', '', '', '', '', '', '', '', '', '', 16712188, 'Your Rend ability can also affect elementals, undead, and other creatures normally immune to bleed effects.', '', '', '', '', '', 'Tu facultad Desgarrar también afecta a elementales, no muertos y otras criaturas normalmente inmunes a los efectos de sangrado.', '', '', 'Tu facultad Desgarrar también afecta a elementales, no muertos y otras criaturas normalmente inmunes a los efectos de sangrado.', '', '', '', '', '', '', 16712190, '', '', '', '', '', '', '', '', '', '', '', '', '', '', '', '', 16712188, 0, 0, 0, 0, 4, 0, 0, 0, 0, 0, 0, 0, 1.0, 1.0, 1.0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0.0, 1.0, 0.0, 0, 0),
(90053, 0, 0, 0, 65568, 1024, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 14, 0, 0, 47, 0, 0, 0, 101, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0.0, 0, 0, 0, 0, 43124, 0, 0, 0, 0, 0, 39501, 0, 1, 0, 0, 0, 0, 0, 1, 0, 4294967295, 0, 0, 24, 0, 0, 1, 0, 0, 0.0, 0.0, 0.0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0.0, 0.0, 0.0, 0, 0, 0, 90050, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0.0, 0.0, 0.0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 10130, 0, 2557, 0, 0, 'Glyph of Magical Rend', '', '', '', '', '', 'Glifo de Desgarro mágico', '', '', 'Glifo de Desgarro mágico', '', '', '', '', '', '', 16712190, '', '', '', '', '', '', '', '', '', '', '', '', '', '', '', '', 16712188, '', '', '', '', '', '', '', '', '', '', '', '', '', '', '', '', 16712188, '', '', '', '', '', '', '', '', '', '', '', '', '', '', '', '', 16712188, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1.0, 1.0, 1.0, 0, 0, 0, 121, 0, 0, 1, 0, 0, 0, 0.0, 0.0, 0.0, 0, 0);

-- ============================================================================
-- 2. GLYPH PROPERTIES (server DBC overlay)
-- ============================================================================

DELETE FROM `glyphproperties_dbc`
WHERE `ID` = @GLYPH_PROPERTIES_ID OR `SpellID` = @SPELL_GLYPH_AURA;

INSERT INTO `glyphproperties_dbc`
(`ID`, `SpellID`, `GlyphSlotFlags`, `SpellIconID`)
VALUES
(@GLYPH_PROPERTIES_ID, @SPELL_GLYPH_AURA, 1, 3113);

-- ============================================================================
-- 3. INSCRIPTION RECIPE SKILL LINE (server DBC overlay)
-- ============================================================================

DELETE FROM `skilllineability_dbc`
WHERE `ID` = @SKILL_LINE_ABILITY_ID OR `Spell` = @SPELL_RECIPE;

INSERT INTO `skilllineability_dbc`
(`ID`, `SkillLine`, `Spell`, `RaceMask`, `ClassMask`, `ExcludeRace`, `ExcludeClass`,
 `MinSkillLineRank`, `SupercededBySpell`, `AcquireMethod`, `TrivialSkillLineRankHigh`,
 `TrivialSkillLineRankLow`, `CharacterPoints_1`, `CharacterPoints_2`)
VALUES
(@SKILL_LINE_ABILITY_ID, @INSCRIPTION_SKILL, @SPELL_RECIPE, 0, 0, 0, 0,
 1, 0, 0, 305, 295, 0, 0);

-- ============================================================================
-- 4. ITEM DBC OVERLAY AND ITEM TEMPLATE
-- ============================================================================

DELETE FROM `item_dbc` WHERE `ID` = @GLYPH_ITEM;

INSERT INTO `item_dbc`
(`ID`, `ClassID`, `SubclassID`, `Sound_Override_Subclassid`, `Material`, `DisplayInfoID`, `InventoryType`, `SheatheType`)
VALUES
(@GLYPH_ITEM, 16, 1, 0, 4, 58843, 0, 0);

DELETE FROM `item_template_locale` WHERE `ID` = @GLYPH_ITEM;
DELETE FROM `item_template` WHERE `entry` = @GLYPH_ITEM;

DROP TEMPORARY TABLE IF EXISTS `tmp_glyph_of_magical_rend_item`;

CREATE TEMPORARY TABLE `tmp_glyph_of_magical_rend_item`
LIKE `item_template`;

INSERT INTO `tmp_glyph_of_magical_rend_item`
SELECT *
FROM `item_template`
WHERE `entry` = @BASE_GLYPH_ITEM
LIMIT 1;

UPDATE `tmp_glyph_of_magical_rend_item`
SET
    `entry`        = @GLYPH_ITEM,
    `name`         = 'Glyph of Magical Rend',
    `spellid_1`    = @SPELL_APPLY_GLYPH,
    `description`  = '',
    `VerifiedBuild` = 0;

INSERT INTO `item_template`
SELECT *
FROM `tmp_glyph_of_magical_rend_item`;

DROP TEMPORARY TABLE `tmp_glyph_of_magical_rend_item`;

INSERT INTO `item_template_locale`
(`ID`, `locale`, `Name`, `Description`, `VerifiedBuild`)
VALUES
(@GLYPH_ITEM, 'esES', 'Glifo de Desgarro mágico', '', 0);

-- ============================================================================
-- 5. INSCRIPTION TRAINER RECIPE (required skill 290)
-- ============================================================================

DELETE FROM `trainer_spell` WHERE `SpellId` = @SPELL_RECIPE;

INSERT INTO `trainer_spell`
(`TrainerId`, `SpellId`, `MoneyCost`, `ReqSkillLine`, `ReqSkillRank`,
 `ReqAbility1`, `ReqAbility2`, `ReqAbility3`, `ReqLevel`, `VerifiedBuild`)
SELECT DISTINCT
    `TrainerId`, @SPELL_RECIPE, 19000, @INSCRIPTION_SKILL, 290,
    0, 0, 0, 0, 0
FROM `trainer_spell`
WHERE `SpellId` = @TRAINER_REFERENCE_SPELL
    AND `ReqSkillLine` = @INSCRIPTION_SKILL;

COMMIT;
