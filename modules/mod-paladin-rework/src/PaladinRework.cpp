/*
 * Local Paladin Retribution rework
 *
 * Improved Crusader Strike support for AzerothCore WotLK 3.3.5a.
 *
 * Required custom data:
 *   TalentID 1823  (Retribution Tier 8, Column 1; SpellRank_1 replaced)
 *   SpellID  90060 - Improved Crusader Strike / Golpe de cruzado mejorado
 *                    (passive talent marker)
 *   SpellID  90061 - Improved Crusader Strike debuff
 *                    (+5% Holy damage taken, 10 sec, max 2 stacks)
 *   SpellID  35395 - baseline Crusader Strike (learned from Paladin trainer at
 *                    level 6; bound to this script through spell_script_names)
 *
 * The talent check uses the player's active specialization so the effect
 * follows the actual talent tree state, including dual spec.
 */

#include "Player.h"
#include "ScriptMgr.h"
#include "SpellScript.h"

namespace PaladinRework
{
    enum CustomIds : uint32
    {
        SPELL_TALENT_IMPROVED_CRUSADER_STRIKE = 90060,
        SPELL_IMPROVED_CRUSADER_STRIKE_DEBUFF = 90061
    };
}

class spell_pal_crusader_strike_improved : public SpellScript
{
    PrepareSpellScript(spell_pal_crusader_strike_improved);

    void HandleCrusaderStrikeHit(SpellEffIndex /*effIndex*/)
    {
        Unit* caster = GetCaster();
        Unit* target = GetHitUnit();
        if (!caster || !target)
            return;

        Player* player = caster->ToPlayer();
        if (!player)
            return;

        if (!player->HasTalent(
                PaladinRework::SPELL_TALENT_IMPROVED_CRUSADER_STRIKE,
                player->GetActiveSpec()))
            return;

        caster->CastSpell(
            target,
            PaladinRework::SPELL_IMPROVED_CRUSADER_STRIKE_DEBUFF,
            true);
    }

    void Register() override
    {
        OnEffectHitTarget += SpellEffectFn(
            spell_pal_crusader_strike_improved::HandleCrusaderStrikeHit,
            EFFECT_0,
            SPELL_EFFECT_NORMALIZED_WEAPON_DMG);
    }
};

void Addmod_paladin_reworkScripts()
{
    RegisterSpellScript(spell_pal_crusader_strike_improved);
}
