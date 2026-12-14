#!/usr/bin/env python3
"""Generate deterministic 121-card, 3-hero, 6-boss, 6-board catalog with Daoist lore & voice lines.

Writes single-source-of-truth definitions into:
  - server-platform/go/lf_lobby/internal/fairplay/cards_data.go
  - server-battle/internal/sim/cards_data.go
  - client/Assets/StreamingAssets/cards_catalog.json
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COLLECTION_JSON = ROOT / "art" / "cards" / "collection.json"

HEROES = [
    {
        "id": "hero-01",
        "name": "沈青岚",
        "faction": "f01",
        "faction_name": "剑修",
        "title": "青竹御风剑修",
        "max_hp": 30,
        "hero_power_id": "hp_sword_slash",
        "hero_power_name": "剑气斩",
        "hero_power_cost": 2,
        "hero_power_desc": "消耗2灵气：对敌方目标造成2点剑气伤害。",
        "portrait_art": "characters/hero-01/avatar-512.png",
        "power_art": "characters/hero-01/power.png",
        "lore": "霜松剑坪最年轻的执剑师兄，总爱在竹影下听风练剑，输了棋也会笑称下次再来。",
        "voice_line": "“风起竹动，请道友赐教！”",
    },
    {
        "id": "hero-02",
        "name": "苏小铃",
        "faction": "f02",
        "faction_name": "符师",
        "title": "星纹传令符师",
        "max_hp": 30,
        "hero_power_id": "hp_talisman_draw",
        "hero_power_name": "灵符引",
        "hero_power_cost": 2,
        "hero_power_desc": "消耗2灵气：造成1点灵符伤害并获得1点护甲，本回合抽1张牌。",
        "portrait_art": "characters/hero-02/avatar-512.png",
        "power_art": "characters/hero-02/power.png",
        "lore": "腰挂铜铃、袖藏朱砂笔的符阵奇才，闲时爱用纸鹤给山门同门捎带热汤圆。",
        "voice_line": "“铃响符成，这一招你可得看仔细啦！”",
    },
    {
        "id": "hero-03",
        "name": "胡百草",
        "faction": "f03",
        "faction_name": "丹修",
        "title": "青炉回春丹修",
        "max_hp": 30,
        "hero_power_id": "hp_alchemy_heal",
        "hero_power_name": "回春丹",
        "hero_power_cost": 2,
        "hero_power_desc": "消耗2灵气：为己方英雄或全体队友恢复3点元气。",
        "portrait_art": "characters/hero-03/avatar-512.png",
        "power_art": "characters/hero-03/power.png",
        "lore": "竹海丹房白眉长老，炉火三十年不断，逢人便塞一颗温补回春丸。",
        "voice_line": "“莫急莫慌，先饮这盏回春露再论胜负。”",
    },
]

BOSSES = [
    {"id": "enemy-01", "name": "守门小道", "board_id": "board-01", "base_hp": 26, "hp_per_extra_player": 18, "base_atk": 2, "title": "天游道院试炼守门", "portrait_art": "characters/enemy-01/avatar-512.png", "lore": "天游道院清晨扫阶的小道童，对每位入山访客都要考校三招。", "voice_line": "“道友留步，过了我这关才算入门！”"},
    {"id": "enemy-02", "name": "竹影剑客", "board_id": "board-02", "base_hp": 32, "hp_per_extra_player": 22, "base_atk": 3, "title": "桃溪渡剑意试锋", "portrait_art": "characters/enemy-02/avatar-512.png", "lore": "常年独坐桃溪竹筏，以竹枝为剑，专破华而不实的招式。", "voice_line": "“剑势将起，诸位可曾架好守势？”"},
    {"id": "enemy-03", "name": "云铃符师", "board_id": "board-03", "base_hp": 36, "hp_per_extra_player": 24, "base_atk": 3, "title": "竹海丹房符阵考官", "portrait_art": "characters/enemy-03/avatar-512.png", "lore": "善布五行困阵，尤喜出题考验多人协力破盾的默契。", "voice_line": "“云铃三响，阵眼已现，合力破之！”"},
    {"id": "enemy-04", "name": "赤炉药翁", "board_id": "board-04", "base_hp": 40, "hp_per_extra_player": 26, "base_atk": 4, "title": "云台雷阁丹火宗师", "portrait_art": "characters/enemy-04/avatar-512.png", "lore": "丹火与雷法双修的倔脾气长老，最欣赏临危不乱的配合。", "voice_line": "“炉火正旺，且看你们能否扛住这记重劈！”"},
    {"id": "enemy-05", "name": "雷台守将", "board_id": "board-05", "base_hp": 46, "hp_per_extra_player": 30, "base_atk": 4, "title": "霜松剑坪天雷护法", "portrait_art": "characters/enemy-05/avatar-512.png", "lore": "镇守霜松剑坪的雷甲大将，出招前必亮明雷印，公平堂堂。", "voice_line": "“天雷已点名，护阵还是强攻，请自择！”"},
    {"id": "enemy-06", "name": "星坛掌教", "board_id": "board-06", "base_hp": 54, "hp_per_extra_player": 34, "base_atk": 5, "title": "太虚星坛绝顶宗主", "portrait_art": "characters/enemy-06/avatar-512.png", "lore": "立于太虚星坛观星论道，每逢新春便设局与天下道友切磋。", "voice_line": "“星斗移位，同心破局者方见真章。”"},
]

BOARDS = [
    {"id": "board-01", "name": "天游道院", "dlc_id": "", "theme": "default"},
    {"id": "board-02", "name": "桃溪渡", "dlc_id": "", "theme": "default"},
    {"id": "board-03", "name": "竹海丹房", "dlc_id": "", "theme": "default"},
    {"id": "board-04", "name": "云台雷阁", "dlc_id": "", "theme": "default"},
    {"id": "board-05", "name": "霜松剑坪", "dlc_id": "dlc_spring_jade_realm", "theme": "spring_jade"},
    {"id": "board-06", "name": "太虚星坛", "dlc_id": "dlc_star_altar_chronicles", "theme": "star_altar"},
]

FACTION_FLAVOR = {
    "f01": ("霜松剑坪门下", "剑锋所指，清风先至。"),
    "f02": ("云台符阁传人", "朱砂落纸，灵韵立生。"),
    "f03": ("竹海丹房一脉", "温火炼药，济世回春。"),
    "neutral": ("山间游历奇客", "偶遇牌桌，顺手助阵。"),
    "token": ("符阵召来灵影", "随召即现，护主不辞。"),
}

SPECIAL_LORE = {
    "collectible-f01-minion-01": ("总把木剑背得歪歪扭扭的小剑童，听风就能辨出对手下张牌的路数。", "“师兄看好了，风从左边来！”"),
    "collectible-f01-minion-14": ("一剑问心不问胜负，常在腊月扫雪煮茶待客。", "“心定，则万剑皆归于一。”"),
    "collectible-f02-minion-13": ("戴圆金眼镜的天书守卷人，每一局精彩拆招都会记进竹简。", "“此招甚妙，容我记上一笔！”"),
    "collectible-f02-minion-14": ("紫府符宗执掌玉印，落印之处百邪退散。", "“玉印镇坛，万符听令！”"),
    "collectible-f02-spell-06": ("借用玄镜映法之理，化敌之术为己用，乃符师最令对手头疼的奇招。", "“借你一招，原样奉还！”"),
    "collectible-f03-minion-11": ("腰悬大葫芦的醉仙，逢年过节必给全桌道友添酒助兴。", "“先干一杯，血条交给我兜底！”"),
    "collectible-f03-spell-08": ("九转回生印，令己方全员焕发生机并留存护身回生之力。", "“九转归元，生生不息！”"),
    "system-compensation-01": ("后手道友专享的借气灵符，零耗即引一缕天地灵气抢占先机。", "“借得清风一缕，先手何惧！”"),
}


def parse_index(cid: str) -> int:
    m = re.search(r"(\d+)$", cid)
    return int(m.group(1)) if m else 1


def build_cards() -> list[dict]:
    raw = json.loads(COLLECTION_JSON.read_text(encoding="utf-8"))
    out = []
    for entry in raw["cards"]:
        cid = entry["id"]
        name = entry["name"]
        faction = entry["faction"]
        ctype = entry["type"]
        collectible = bool(entry["collectible"])
        idx = parse_index(cid)

        rarity = "common"
        cost = 1
        attack = 0
        health = 0
        durability = 0
        effect = "none"
        effect_value = 0
        taunt = False
        rush = False
        summon_token = ""

        if cid == "system-compensation-01":
            rarity = "system"
            cost = 0
            effect = "temp_mana"
            effect_value = 1
        elif faction == "token":
            rarity = "token"
            cost = max(1, min(4, (idx + 1) // 3))
            attack = 1 + (idx % 3)
            health = 1 + ((idx + 1) % 3)
            taunt = idx in (2, 9)
        elif ctype == "minion":
            if faction == "neutral":
                cost = min(8, 1 + (idx - 1) * 7 // 17)
                rarity = "legendary" if idx >= 17 else ("rare" if idx >= 11 else "common")
            else:
                cost = min(8, 1 + (idx - 1) * 7 // 13)
                rarity = "legendary" if idx >= 13 else ("rare" if idx >= 9 else "common")
            if faction == "f01":
                attack = max(1, cost + (1 if idx % 3 != 0 else 0))
                health = max(1, cost + 1)
            elif faction == "f02":
                attack = max(1, cost - (1 if idx % 4 == 0 else 0))
                health = max(1, cost + (1 if idx % 3 == 0 else 0))
            elif faction == "f03":
                attack = max(1, cost)
                health = max(2, cost + 2)
            else:
                attack = max(1, cost - (1 if idx % 4 == 0 else 0))
                health = max(1, cost + 1)
            taunt = idx in (3, 8, 9, 15) or (faction == "neutral" and idx == 2) or (faction == "f03" and idx == 6)
            rush = (faction == "f01" and idx in (2, 6, 13)) or (faction == "f02" and idx == 2) or (faction == "f03" and idx == 4)
            if faction == "neutral" and idx == 1:
                attack = 2
                health = 1
            if idx % 5 == 0:
                effect = "battlecry_draw"
                effect_value = 1
            elif faction == "f03" and idx % 3 == 0:
                effect = "battlecry_heal"
                effect_value = 2 + cost // 3
            elif faction == "f02" and idx % 3 == 1:
                effect = "battlecry_damage"
                effect_value = 1 + cost // 4
            elif idx in (7, 14):
                effect = "battlecry_summon"
                summon_token = f"token-{((idx - 1) % 12) + 1:02d}"
                effect_value = 1
        elif ctype == "spell":
            cost = min(7, 1 + (idx - 1) * 6 // (11 if faction == "neutral" else 7))
            rarity = "rare" if idx >= 6 else "common"
            if cid == "collectible-f02-spell-06":
                # Borrowed from xuanming A41 玄镜映法: copy last non-boss spell effect!
                effect = "copy_last_spell"
                effect_value = 3
            elif cid == "collectible-f03-spell-08":
                # Borrowed from xuanming A26 生生不息: team heal + rebirth armor blessing
                effect = "rebirth_blessing"
                effect_value = 5
            elif cid == "collectible-f02-spell-03":
                # Borrowed from xuanming A35 断脉: shield shatter & suppress boss heal
                effect = "shield_break"
                effect_value = 4
            elif faction == "f01":
                if idx in (4, 5):
                    effect = "armor_and_draw"
                    effect_value = 2 + cost
                else:
                    effect = "damage"
                    effect_value = 2 + cost
            elif faction == "f02":
                if idx in (2, 4):
                    effect = "armor_and_draw"
                    effect_value = max(1, cost)
                elif idx == 5:
                    effect = "draw"
                    effect_value = 2
                elif idx == 7:
                    effect = "aoe_damage"
                    effect_value = 4
                else:
                    effect = "damage"
                    effect_value = 1 + cost
            elif faction == "f03":
                if idx == 2:
                    effect = "armor_and_draw"
                    effect_value = 2 + cost
                elif idx in (4, 7):
                    effect = "damage"
                    effect_value = 2 + cost
                elif idx == 5:
                    effect = "aoe_damage"
                    effect_value = 3
                else:
                    effect = "heal_team"
                    effect_value = 3 + cost
            else:
                if idx % 3 == 0:
                    if cost <= 2:
                        effect = "armor_and_draw"
                        effect_value = 2
                    else:
                        effect = "draw"
                        effect_value = 4 if cost >= 7 else (3 if cost >= 5 else 2)
                elif idx % 3 == 1:
                    effect = "heal_team"
                    effect_value = 2 + cost
                else:
                    effect = "damage"
                    effect_value = 1 + cost
        elif ctype == "relic":
            if faction == "neutral":
                cost = min(6, 1 + idx)
            else:
                cost = min(6, 2 + idx)
            rarity = "rare" if idx >= 2 else "common"
            attack = max(2, (cost + 1) // 2 + 1)
            durability = 2 if cost <= 3 else (3 if cost <= 5 else 4)
            effect = "equip_relic"
            effect_value = attack

        if cid in SPECIAL_LORE:
            lore, voice = SPECIAL_LORE[cid]
        else:
            origin, motto = FACTION_FLAVOR.get(faction, ("天游道院旧录", "随缘入局，点到为止。"))
            kind_cn = {"minion": "灵侍", "spell": "灵符法术", "relic": "随身法器"}.get(ctype, "灵符")
            lore = f"{origin}所藏{kind_cn}「{name}」，{motto}"
            voice = f"“{name}在此，请道友接招！”"

        out.append({
            "id": cid,
            "name": name,
            "faction": faction,
            "type": ctype,
            "rarity": rarity,
            "collectible": collectible,
            "cost": cost,
            "attack": attack,
            "health": health,
            "durability": durability,
            "taunt": taunt,
            "rush": rush,
            "effect": effect,
            "effect_value": effect_value,
            "summon_token": summon_token,
            "art_path": f"cards/art/{cid}.jpg",
            "lore": lore,
            "voice_line": voice,
            "max_copies": 1 if rarity == "legendary" else (2 if collectible else 0),
            "combat_bonus": 0,
        })
    return out


def build_starter_decks(cards: list[dict]) -> dict[str, list[str]]:
    """Build balanced 30-card starter decks (18 minions + 10 spells + 2 relics) per faction."""
    by_faction: dict[str, list[dict]] = {}
    for c in cards:
        if c["collectible"]:
            by_faction.setdefault(c["faction"], []).append(c)

    neut_minions = [c for c in by_faction["neutral"] if c["type"] == "minion" and c["rarity"] != "legendary"]
    neut_spells = [c for c in by_faction["neutral"] if c["type"] == "spell"]
    neut_draw = [c for c in neut_spells if c["effect"] == "draw"]
    neut_utility_spell = neut_draw[0] if neut_draw else neut_spells[0]

    preferred_spells = {
        "f01": {"collectible-f01-spell-01", "collectible-f01-spell-04", "collectible-f01-spell-06", "collectible-f01-spell-08"},
        "f02": {"collectible-f02-spell-02", "collectible-f02-spell-03", "collectible-f02-spell-06", "collectible-f02-spell-07"},
        "f03": {"collectible-f03-spell-02", "collectible-f03-spell-04", "collectible-f03-spell-07", "collectible-f03-spell-08"},
    }

    decks: dict[str, list[str]] = {}
    for f in ("f01", "f02", "f03"):
        deck: list[str] = []
        f_minions = [c for c in by_faction[f] if c["type"] == "minion" and c["rarity"] != "legendary"]
        f_leg = [c for c in by_faction[f] if c["type"] == "minion" and c["rarity"] == "legendary"]
        f_spells = [c for c in by_faction[f] if c["type"] == "spell" and c["rarity"] != "legendary"]
        f_relics = [c for c in by_faction[f] if c["type"] == "relic" and c["rarity"] != "legendary"]

        # 18 minions: 6x2 faction curve + 1 faction legendary + 2x2 neutral + 1 flex neutral minion
        for idx_pick in (0, 1, 2, 3, 4, 6):
            c = f_minions[idx_pick]
            deck.extend([c["id"], c["id"]])
        sig_leg = [c for c in f_leg if c["id"].endswith("-14")]
        deck.append((sig_leg[0] if sig_leg else f_leg[-1])["id"])
        for nc in neut_minions[:2]:
            deck.extend([nc["id"], nc["id"]])
        deck.append(neut_minions[3]["id"])

        # 10 spells: 4x2 core faction spells + 2x neutral draw spell
        chosen_spells = [c for c in f_spells if c["id"] in preferred_spells[f]]
        for c in chosen_spells[:4]:
            deck.extend([c["id"], c["id"]])
        deck.extend([neut_utility_spell["id"], neut_utility_spell["id"]])

        # 2 relics: 2x primary faction relic
        deck.extend([f_relics[0]["id"], f_relics[0]["id"]])

        assert len(deck) == 30, f"{f} deck size {len(deck)} != 30"
        by_id = {c["id"]: c for c in cards}
        counts: dict[str, int] = {}
        for cid in deck:
            counts[cid] = counts.get(cid, 0) + 1
            assert counts[cid] <= by_id[cid]["max_copies"], f"{f} copy overflow on {cid}"
        decks[f] = deck
    return decks


def go_literal_str(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)


def render_go_file(pkg: str, cards: list[dict], starter_decks: dict[str, list[str]]) -> str:
    lines = [
        f"package {pkg}",
        "",
        "// Code generated by tools/generate_card_catalog.py from art/cards/collection.json; DO NOT EDIT.",
        "",
        "type CardDef struct {",
        '\tID          string `json:"id"`',
        '\tName        string `json:"name"`',
        '\tFaction     string `json:"faction"`',
        '\tType        string `json:"type"`',
        '\tRarity      string `json:"rarity"`',
        '\tCollectible bool   `json:"collectible"`',
        '\tCost        int    `json:"cost"`',
        '\tAttack      int    `json:"attack"`',
        '\tHealth      int    `json:"health"`',
        '\tDurability  int    `json:"durability"`',
        '\tTaunt       bool   `json:"taunt"`',
        '\tRush        bool   `json:"rush"`',
        '\tEffect      string `json:"effect"`',
        '\tEffectValue int    `json:"effect_value"`',
        '\tSummonToken string `json:"summon_token"`',
        '\tArtPath     string `json:"art_path"`',
        '\tLore        string `json:"lore"`',
        '\tVoiceLine   string `json:"voice_line"`',
        '\tMaxCopies   int    `json:"max_copies"`',
        '\tCombatBonus int    `json:"combat_bonus"`',
        "}",
        "",
        "type HeroDef struct {",
        '\tID            string `json:"id"`',
        '\tName          string `json:"name"`',
        '\tFaction       string `json:"faction"`',
        '\tFactionName   string `json:"faction_name"`',
        '\tTitle         string `json:"title"`',
        '\tMaxHP         int    `json:"max_hp"`',
        '\tHeroPowerID   string `json:"hero_power_id"`',
        '\tHeroPowerName string `json:"hero_power_name"`',
        '\tHeroPowerCost int    `json:"hero_power_cost"`',
        '\tHeroPowerDesc string `json:"hero_power_desc"`',
        '\tPortraitArt   string `json:"portrait_art"`',
        '\tPowerArt      string `json:"power_art"`',
        '\tLore          string `json:"lore"`',
        '\tVoiceLine     string `json:"voice_line"`',
        "}",
        "",
        "type BossDef struct {",
        '\tID               string `json:"id"`',
        '\tName             string `json:"name"`',
        '\tBoardID          string `json:"board_id"`',
        '\tBaseHP           int    `json:"base_hp"`',
        '\tHPPerExtraPlayer int    `json:"hp_per_extra_player"`',
        '\tBaseAtk          int    `json:"base_atk"`',
        '\tTitle            string `json:"title"`',
        '\tPortraitArt      string `json:"portrait_art"`',
        '\tLore             string `json:"lore"`',
        '\tVoiceLine        string `json:"voice_line"`',
        "}",
        "",
        "type BoardDef struct {",
        '\tID    string `json:"id"`',
        '\tName  string `json:"name"`',
        '\tDLCID string `json:"dlc_id"`',
        '\tTheme string `json:"theme"`',
        "}",
        "",
        "var AllHeroes = []HeroDef{",
    ]
    for h in HEROES:
        lines.append(
            f'\t{{ID: {go_literal_str(h["id"])}, Name: {go_literal_str(h["name"])}, Faction: {go_literal_str(h["faction"])}, '
            f'FactionName: {go_literal_str(h["faction_name"])}, Title: {go_literal_str(h["title"])}, MaxHP: {h["max_hp"]}, '
            f'HeroPowerID: {go_literal_str(h["hero_power_id"])}, HeroPowerName: {go_literal_str(h["hero_power_name"])}, '
            f'HeroPowerCost: {h["hero_power_cost"]}, HeroPowerDesc: {go_literal_str(h["hero_power_desc"])}, '
            f'PortraitArt: {go_literal_str(h["portrait_art"])}, PowerArt: {go_literal_str(h["power_art"])}, '
            f'Lore: {go_literal_str(h["lore"])}, VoiceLine: {go_literal_str(h["voice_line"])}}},'
        )
    lines.append("}")
    lines.append("")
    lines.append("var AllBosses = []BossDef{")
    for b in BOSSES:
        lines.append(
            f'\t{{ID: {go_literal_str(b["id"])}, Name: {go_literal_str(b["name"])}, BoardID: {go_literal_str(b["board_id"])}, '
            f'BaseHP: {b["base_hp"]}, HPPerExtraPlayer: {b["hp_per_extra_player"]}, BaseAtk: {b["base_atk"]}, '
            f'Title: {go_literal_str(b["title"])}, PortraitArt: {go_literal_str(b["portrait_art"])}, '
            f'Lore: {go_literal_str(b["lore"])}, VoiceLine: {go_literal_str(b["voice_line"])}}},'
        )
    lines.append("}")
    lines.append("")
    lines.append("var AllBoards = []BoardDef{")
    for bd in BOARDS:
        lines.append(
            f'\t{{ID: {go_literal_str(bd["id"])}, Name: {go_literal_str(bd["name"])}, DLCID: {go_literal_str(bd["dlc_id"])}, Theme: {go_literal_str(bd["theme"])}}},'
        )
    lines.append("}")
    lines.append("")
    lines.append("var AllCards = []CardDef{")
    for c in cards:
        lines.append(
            f'\t{{ID: {go_literal_str(c["id"])}, Name: {go_literal_str(c["name"])}, Faction: {go_literal_str(c["faction"])}, '
            f'Type: {go_literal_str(c["type"])}, Rarity: {go_literal_str(c["rarity"])}, Collectible: {str(c["collectible"]).lower()}, '
            f'Cost: {c["cost"]}, Attack: {c["attack"]}, Health: {c["health"]}, Durability: {c["durability"]}, '
            f'Taunt: {str(c["taunt"]).lower()}, Rush: {str(c["rush"]).lower()}, Effect: {go_literal_str(c["effect"])}, '
            f'EffectValue: {c["effect_value"]}, SummonToken: {go_literal_str(c["summon_token"])}, ArtPath: {go_literal_str(c["art_path"])}, '
            f'Lore: {go_literal_str(c["lore"])}, VoiceLine: {go_literal_str(c["voice_line"])}, '
            f'MaxCopies: {c["max_copies"]}, CombatBonus: 0}},'
        )
    lines.append("}")
    lines.append("")
    lines.append("var StarterDecks = map[string][]string{")
    for f, ids in starter_decks.items():
        joined = ", ".join(go_literal_str(x) for x in ids)
        lines.append(f'\t{go_literal_str(f)}: {{{joined}}},')
    lines.append("}")
    lines.append("")
    lines.append("var CardByID = func() map[string]CardDef {")
    lines.append("\tm := make(map[string]CardDef, len(AllCards))")
    lines.append("\tfor _, c := range AllCards { m[c.ID] = c }")
    lines.append("\treturn m")
    lines.append("}()")
    lines.append("")
    lines.append("var HeroByID = func() map[string]HeroDef {")
    lines.append("\tm := make(map[string]HeroDef, len(AllHeroes))")
    lines.append("\tfor _, h := range AllHeroes { m[h.ID] = h }")
    lines.append("\treturn m")
    lines.append("}()")
    lines.append("")
    lines.append("var BossByID = func() map[string]BossDef {")
    lines.append("\tm := make(map[string]BossDef, len(AllBosses))")
    lines.append("\tfor _, b := range AllBosses { m[b.ID] = b }")
    lines.append("\treturn m")
    lines.append("}()")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    cards = build_cards()
    assert len(cards) == 121
    starter_decks = build_starter_decks(cards)

    targets = [
        (ROOT / "server-platform" / "go" / "lf_lobby" / "internal" / "fairplay" / "cards_data.go", "fairplay"),
        (ROOT / "server-battle" / "internal" / "sim" / "cards_data.go", "sim"),
    ]
    for path, pkg in targets:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render_go_file(pkg, cards, starter_decks), encoding="utf-8")

    unity_json = ROOT / "client" / "Assets" / "StreamingAssets" / "cards_catalog.json"
    unity_json.parent.mkdir(parents=True, exist_ok=True)
    starter_list = [{"faction": f, "card_ids": ids} for f, ids in starter_decks.items()]
    payload = {
        "schema": "lingfuduiyi.catalog.v2",
        "total_cards": len(cards),
        "heroes": HEROES,
        "bosses": BOSSES,
        "boards": BOARDS,
        "cards": cards,
        "starter_decks": starter_list,
    }
    unity_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"CATALOG_V2_OK cards={len(cards)} lore_filled={sum(1 for c in cards if c['lore'])}")


if __name__ == "__main__":
    main()
