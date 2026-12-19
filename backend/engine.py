"""
Sunday Golf Tracker - 1 Group Casual Golf Engine (3–6 Players)
Game Modes: TEAMS, FREE_FOR_ALL & WOLF
Features:
- Handicap (TOR) Hole Allocator (OUT/IN)
- Turbo Holes & Multipliers
- Penetrate (Chuan) Sweep Bonus
- Best X Balls (Hand Count) Match Resolver
- Free-For-All All-vs-All Pairwise Combinations
- Zero-Sum Points & Cash Distribution
"""

from typing import Dict, List, Any, Optional, Set, Tuple
import copy
import itertools

DEFAULT_PLAYERS = [
    {
        "id": "p1",
        "name": "PLAYER 1",
        "color": "#FFFFFF",
        "hcp_out": 0,
        "hcp_in": 0,
        "default_team": "left"
    },
    {
        "id": "p2",
        "name": "PLAYER 2",
        "color": "#1E293B",
        "hcp_out": 0,
        "hcp_in": 0,
        "default_team": "left"
    },
    {
        "id": "p3",
        "name": "PLAYER 3",
        "color": "#EF4444",
        "hcp_out": 0,
        "hcp_in": 0,
        "default_team": "right"
    },
    {
        "id": "p4",
        "name": "PLAYER 4",
        "color": "#3B82F6",
        "hcp_out": 0,
        "hcp_in": 0,
        "default_team": "right"
    }
]

DEFAULT_PLAYER_COLORS = [
    "#FFFFFF",  # P1: White
    "#1E293B",  # P2: Black
    "#EF4444",  # P3: Red
    "#3B82F6",  # P4: Blue
    "#10B981",  # P5: Green
    "#F59E0B"   # P6: Yellow
]

DEFAULT_PLAYER_NAMES = [
    "PLAYER 1",
    "PLAYER 2",
    "PLAYER 3",
    "PLAYER 4",
    "PLAYER 5",
    "PLAYER 6"
]

DEFAULT_SETTINGS = {
    "game_mode": "TEAMS",          # "TEAMS", "FREE_FOR_ALL", "WOLF", or "TGL"
    "hand_count": 2,               # Best X Balls (1 to num_players)
    "cash_per_point": 100,         # Cash per point / hole
    "currency": "THB",             # Currency code: THB (฿), USD ($), EUR (€), etc.
    "turbo": True,                 # Turbo hole enabled (default checked)
    "turbo_multiplier": 2,         # Multiplier on turbo holes (default 2 for TEAMS/FFA/TGL, num_players for WOLF)
    "turbo_handicap": False,       # Allow handicap on turbo holes (default unchecked)
    "penetrate": True,             # Penetrate / Chuan bonus enabled (default checked)
    "penetrate_bonus": 1,          # Additional point when all hands are won
    "lone_wolf_bonus": 1,          # Additional point per opponent when Lone Wolf wins
    "tgl_hammers": 3,              # Starting hammers per team in TGL mode
    "birdie_point": 2,             # Points for birdie
    "eagle_point": 3,              # Points for eagle
    "albatross_point": 4           # Points for albatross
}

DEFAULT_HOLES = [
    {"hole": 1, "par": 4, "handicap": 7, "is_turbo": False},
    {"hole": 2, "par": 4, "handicap": 11, "is_turbo": False},
    {"hole": 3, "par": 3, "handicap": 15, "is_turbo": False},
    {"hole": 4, "par": 5, "handicap": 3, "is_turbo": False},
    {"hole": 5, "par": 4, "handicap": 1, "is_turbo": False},
    {"hole": 6, "par": 4, "handicap": 9, "is_turbo": False},
    {"hole": 7, "par": 3, "handicap": 17, "is_turbo": False},
    {"hole": 8, "par": 5, "handicap": 5, "is_turbo": False},
    {"hole": 9, "par": 4, "handicap": 13, "is_turbo": True},
    {"hole": 10, "par": 4, "handicap": 8, "is_turbo": False},
    {"hole": 11, "par": 5, "handicap": 4, "is_turbo": False},
    {"hole": 12, "par": 3, "handicap": 16, "is_turbo": False},
    {"hole": 13, "par": 4, "handicap": 2, "is_turbo": False},
    {"hole": 14, "par": 4, "handicap": 10, "is_turbo": False},
    {"hole": 15, "par": 4, "handicap": 12, "is_turbo": False},
    {"hole": 16, "par": 3, "handicap": 18, "is_turbo": False},
    {"hole": 17, "par": 5, "handicap": 6, "is_turbo": False},
    {"hole": 18, "par": 4, "handicap": 14, "is_turbo": True}
]


def allocate_player_handicap_holes(player: Dict[str, Any], holes: List[Dict[str, Any]], turbo_handicap: bool = False) -> Set[int]:
    """
    Determines which hole numbers (1-18) this player receives a -1 handicap stroke.
    Rules:
    - Front 9 (H1-H9): apply to non-Par 3 holes. If turbo_handicap is False, skip turbo holes.
      Sort remaining candidate holes by stroke handicap index (least handicap index = hardest hole first).
      Allocate to the top `hcp_out` holes.
    - Back 9 (H10-H18): apply to non-Par 3 holes. If turbo_handicap is False, skip turbo holes.
      Sort remaining candidate holes by stroke handicap index.
      Allocate to the top `hcp_in` holes.
    """
    hcp_out = int(player.get("hcp_out", 0) or 0)
    hcp_in = int(player.get("hcp_in", 0) or 0)
    
    h_out_candidates = []
    h_in_candidates = []

    for h in holes:
        h_num = int(h["hole"])
        par = int(h.get("par", 4))
        is_turbo = bool(h.get("is_turbo", False))
        hcp_index = int(h.get("handicap", 9))

        # Skip Par 3s
        if par == 3:
            continue
        # Skip turbo holes if turbo_handicap is False
        if not turbo_handicap and is_turbo:
            continue

        if 1 <= h_num <= 9:
            h_out_candidates.append((hcp_index, h_num))
        elif 10 <= h_num <= 18:
            h_in_candidates.append((hcp_index, h_num))

    # Sort candidate holes by handicap index ascending (lowest index = hardest first)
    h_out_candidates.sort(key=lambda x: x[0])
    h_in_candidates.sort(key=lambda x: x[0])

    allocated: Set[int] = set()

    for _, h_num in h_out_candidates[:max(0, hcp_out)]:
        allocated.add(h_num)

    for _, h_num in h_in_candidates[:max(0, hcp_in)]:
        allocated.add(h_num)

    return allocated


def get_all_players_handicap_map(players: List[Dict[str, Any]], holes: List[Dict[str, Any]], turbo_handicap: bool = False) -> Dict[str, Set[int]]:
    """
    Returns a dict { player_id: set_of_handicap_hole_numbers }
    """
    res = {}
    for p in players:
        p_id = p.get("id", "")
        res[p_id] = allocate_player_handicap_holes(p, holes, turbo_handicap)
    return res


def get_played_hole_order(starting_hole: int = 1) -> List[int]:
    """Returns the sequence of 18 holes based on starting hole (1 or 10)."""
    if int(starting_hole) == 10:
        return [10, 11, 12, 13, 14, 15, 16, 17, 18, 1, 2, 3, 4, 5, 6, 7, 8, 9]
    return list(range(1, 19))


def compute_wolf_turbo_holes(players: List[Dict[str, Any]], holes: List[Dict[str, Any]], starting_hole: int = 1) -> List[int]:
    """
    Wolf mode turbo hole assignment:
    - Alternates search between front 9 (starting at 9 downwards) and back 9 (starting at 18 downwards)
    - Skips Par 3 holes
    - Ensures each wolf only gets 1 turbo hole
    - Avoids duplicate turbo holes
    """
    n = len(players)
    if n == 0:
        return [9, 18]

    hole_par_map = {int(h.get("hole", i + 1)): int(h.get("par", 4)) for i, h in enumerate(holes)}
    turbo_holes: List[int] = []
    turbo_wolves: List[str] = []

    # If starting hole is 10, the front 9 of the round is 10-18 (ends at 18) and back 9 is 1-9 (ends at 9)
    # If starting hole is 1, the front 9 is 1-9 (ends at 9) and back 9 is 10-18 (ends at 18)
    first_start, first_min = (18, 10) if starting_hole == 10 else (9, 1)
    second_start, second_min = (9, 1) if starting_hole == 10 else (18, 10)

    for count in range(n):
        if count % 2 == 0:
            turbo_hole = first_start
            min_hole = first_min
        else:
            turbo_hole = second_start
            min_hole = second_min

        while turbo_hole >= min_hole and (
            hole_par_map.get(turbo_hole, 4) == 3 or
            get_wolf_rotation_for_hole(turbo_hole, players, starting_hole)["wolf"]["id"] in turbo_wolves or
            turbo_hole in turbo_holes
        ):
            turbo_hole -= 1

        # Fallback if all holes in this half are exhausted or par 3
        if turbo_hole < min_hole:
            start_search = first_start if count % 2 == 0 else second_start
            for h in range(start_search, min_hole - 1, -1):
                w_id = get_wolf_rotation_for_hole(h, players, starting_hole)["wolf"]["id"]
                if w_id not in turbo_wolves and h not in turbo_holes:
                    turbo_hole = h
                    break

        if turbo_hole >= 1:
            turbo_holes.append(turbo_hole)
            w_id = get_wolf_rotation_for_hole(turbo_hole, players, starting_hole)["wolf"]["id"]
            turbo_wolves.append(w_id)

    return sorted(list(set(turbo_holes)))


def get_wolf_rotation_for_hole(hole_num: int, players: List[Dict[str, Any]], starting_hole: int = 1) -> Dict[str, Any]:
    """
    For a given hole (1-18), determines:
    - wolf_player: Player object who is the wolf
    - tee_order: List of Player objects in the order they tee off (Wolf tees off LAST)
    - default_team_a: [wolf_id]
    - default_team_b: [other player_ids in tee order]
    """
    n = len(players)
    if n == 0:
        return {"wolf": None, "tee_order": [], "default_team_a": [], "default_team_b": []}

    played_seq = get_played_hole_order(starting_hole)
    try:
        hole_pos = played_seq.index(int(hole_num))
    except ValueError:
        hole_pos = int(hole_num) - 1

    wolf_idx = hole_pos % n
    wolf = players[wolf_idx]

    # Tee off order: the player after the wolf tees off 1st, then 2nd... up to Wolf who tees off last
    tee_order = []
    for i in range(1, n):
        idx = (wolf_idx + i) % n
        tee_order.append(players[idx])
    tee_order.append(wolf)

    sheep = [p for p in tee_order if p["id"] != wolf["id"]]

    return {
        "wolf": wolf,
        "tee_order": tee_order,
        "default_team_a": [wolf["id"]],
        "default_team_b": [p["id"] for p in sheep]
    }


def get_raw_score_weight(raw_score: int, par: int, settings: Dict[str, Any]) -> int:
    """
    Returns the point weight of a raw score relative to par:
    - Albatross (<= par - 3): albatross_point (default 4)
    - Eagle (== par - 2): eagle_point (default 3)
    - Birdie (== par - 1): birdie_point (default 2)
    - Par or worse: 1
    """
    diff = raw_score - par
    if diff <= -3:
        return int(settings.get("albatross_point", 4) or 4)
    elif diff == -2:
        return int(settings.get("eagle_point", 3) or 3)
    elif diff == -1:
        return int(settings.get("birdie_point", 2) or 2)
    return 1


def calculate_hole_points(
    hole_num: int,
    hole_spec: Dict[str, Any],
    team_a_ids: List[str],
    team_b_ids: List[str],
    player_scores: Dict[str, Optional[int]],
    player_handicap_map: Dict[str, Set[int]],
    settings: Dict[str, Any],
    players_dict: Dict[str, Dict[str, Any]],
    hammer_point: int = 0,
    conceded_team: Optional[str] = None
) -> Dict[str, Any]:
    """
    Calculates point outcome for a single hole between Team A and Team B.
    Follows pseudocode for hand matching, turbo multiplier, penetrate (chuan) bonus,
    TGL hammer multiplier & conceding, under-par raw tiebreakers, and zero-sum player distribution.
    """
    par = int(hole_spec.get("par", 4))
    is_turbo = bool(hole_spec.get("is_turbo", False))
    turbo_enabled = bool(settings.get("turbo", False))
    turbo_mult = int(settings.get("turbo_multiplier", 2) or 2)
    penetrate_enabled = bool(settings.get("penetrate", False))
    penetrate_bonus = int(settings.get("penetrate_bonus", 1) or 1)
    raw_lwb = settings.get("lone_wolf_bonus")
    try:
        lone_wolf_bonus = max(0, int(raw_lwb)) if raw_lwb is not None else 1
    except (ValueError, TypeError):
        lone_wolf_bonus = 1
    game_mode = str(settings.get("game_mode", "NORMAL")).upper()
    setting_hand_count = int(settings.get("hand_count", 2) or 2)

    try:
        hammer_point = max(0, int(hammer_point or 0))
    except (ValueError, TypeError):
        hammer_point = 0

    base_mult = turbo_mult if (turbo_enabled and is_turbo) else 1
    effective_mult = base_mult + (hammer_point if game_mode == "TGL" else 0)

    # Filter team_a_ids and team_b_ids strictly to valid players in players_dict
    valid_team_a_ids = [pid for pid in team_a_ids if pid in players_dict]
    valid_team_b_ids = [pid for pid in team_b_ids if pid in players_dict]

    # TGL Concede handling: resolves cash regardless of player scores (even if no scores entered yet)
    if game_mode == "TGL" and conceded_team in ("team_a", "team_b") and valid_team_a_ids and valid_team_b_ids:
        hand_count = min(setting_hand_count, len(valid_team_a_ids), len(valid_team_b_ids))
        if hand_count < 1:
            hand_count = 1

        is_penetrate = bool(penetrate_enabled and hand_count > 1)
        sweep_bonus = penetrate_bonus if is_penetrate else 0
        concede_pts = (hand_count * effective_mult) + sweep_bonus

        # Positive won_point => Team A won (Team B conceded); Negative => Team B won (Team A conceded)
        won_point = -concede_pts if conceded_team == "team_a" else concede_pts
        hand_won_count = -hand_count if conceded_team == "team_a" else hand_count

        point_deltas: Dict[str, float] = {p_id: 0.0 for p_id in players_dict}
        n_a = len(valid_team_a_ids)
        n_b = len(valid_team_b_ids)
        if won_point > 0:  # Team A won, Team B conceded
            for pid in valid_team_b_ids:
                point_deltas[pid] = -float(won_point)
            for pid in valid_team_a_ids:
                point_deltas[pid] = float(won_point) * (n_b / n_a)
        else:  # Team B won, Team A conceded
            for pid in valid_team_a_ids:
                point_deltas[pid] = float(won_point)
            for pid in valid_team_b_ids:
                point_deltas[pid] = -float(won_point) * (n_a / n_b)

        return {
            "played": True,
            "conceded": True,
            "conceded_team": conceded_team,
            "hammer_point": hammer_point,
            "effective_multiplier": effective_mult,
            "won_point": won_point,
            "base_points": hand_count if won_point > 0 else -hand_count,
            "hand_count": hand_count,
            "hand_won_count": hand_won_count,
            "hand_details": [],
            "is_turbo": is_turbo,
            "is_penetrate": is_penetrate,
            "is_lone_wolf_bonus": False,
            "point_deltas": point_deltas,
            "team_a_sorted": [],
            "team_b_sorted": []
        }

    # Collect team A & team B player data for this hole
    team_a_data = []
    for pid in valid_team_a_ids:
        raw_score = player_scores.get(pid)
        if raw_score is not None:
            has_hcp = (hole_num in player_handicap_map.get(pid, set()))
            net_score = (raw_score - 1) if has_hcp else raw_score
            team_a_data.append({
                "id": pid,
                "player": players_dict[pid],
                "raw_score": raw_score,
                "net_score": net_score,
                "has_hcp": has_hcp
            })

    team_b_data = []
    for pid in valid_team_b_ids:
        raw_score = player_scores.get(pid)
        if raw_score is not None:
            has_hcp = (hole_num in player_handicap_map.get(pid, set()))
            net_score = (raw_score - 1) if has_hcp else raw_score
            team_b_data.append({
                "id": pid,
                "player": players_dict[pid],
                "raw_score": raw_score,
                "net_score": net_score,
                "has_hcp": has_hcp
            })

    # If any team is empty or missing scores, hole cannot be resolved
    if not team_a_data or not team_b_data:
        return {
            "played": False,
            "won_point": 0,
            "base_points": 0,
            "hand_count": 0,
            "hand_won_count": 0,
            "is_turbo": is_turbo,
            "is_penetrate": False,
            "is_lone_wolf_bonus": False,
            "point_deltas": {p: 0.0 for p in players_dict},
            "team_a_sorted": team_a_data,
            "team_b_sorted": team_b_data
        }

    # Sort players in team_a and team_b by lowest net score
    team_a_data.sort(key=lambda p: (p["net_score"], p["raw_score"]))
    team_b_data.sort(key=lambda p: (p["net_score"], p["raw_score"]))

    # Determine hand count: min(settings.hand_count, len(team_a), len(team_b))
    hand_count = min(setting_hand_count, len(team_a_data), len(team_b_data))
    if hand_count < 1:
        hand_count = 1

    won_point = 0
    hand_won_count = 0
    hand_details = []

    for hand in range(hand_count):
        p_a = team_a_data[hand]
        p_b = team_b_data[hand]

        raw_a = p_a["raw_score"]
        raw_b = p_b["raw_score"]
        w_a = get_raw_score_weight(raw_a, par, settings)
        w_b = get_raw_score_weight(raw_b, par, settings)

        # 1. Team A wins hand on Net Score
        if p_a["net_score"] < p_b["net_score"]:
            hand_won_count += 1
            pts = w_a
            won_point += pts
            hand_details.append({"hand": hand + 1, "winner": "team_a", "points": pts, "p_a": p_a, "p_b": p_b})

        # 2. Team B wins hand on Net Score
        elif p_b["net_score"] < p_a["net_score"]:
            hand_won_count -= 1
            pts = w_b
            won_point -= pts
            hand_details.append({"hand": hand + 1, "winner": "team_b", "points": -pts, "p_a": p_a, "p_b": p_b})

        # 3. Tied Net Score: Under-Par Raw Tiebreaker
        else:
            if raw_a != raw_b and min(raw_a, raw_b) < par:
                if raw_a < raw_b:
                    pts = w_a - w_b
                    won_point += pts
                    hand_won_count += 1
                    hand_details.append({"hand": hand + 1, "winner": "team_a", "points": pts, "p_a": p_a, "p_b": p_b, "reason": "raw_underpar_bonus"})
                else:
                    pts = w_b - w_a
                    won_point -= pts
                    hand_won_count -= 1
                    hand_details.append({"hand": hand + 1, "winner": "team_b", "points": -pts, "p_a": p_a, "p_b": p_b, "reason": "raw_underpar_bonus"})
            else:
                # Standard True Tie
                hand_details.append({"hand": hand + 1, "winner": "tie", "points": 0, "p_a": p_a, "p_b": p_b})

    base_points = won_point

    # Turbo & TGL Hammer multiplier
    if game_mode == "TGL":
        won_point = won_point * effective_mult
    elif turbo_enabled and is_turbo:
        won_point = won_point * turbo_mult

    # Penetrate (Chuan) bonus if hand_count > 1 and all hands won
    is_penetrate = False
    if penetrate_enabled and hand_count > 1:
        if hand_won_count == hand_count: # Team A won all hands
            won_point += penetrate_bonus
            is_penetrate = True
        elif -hand_won_count == hand_count: # Team B won all hands
            won_point -= penetrate_bonus
            is_penetrate = True

    # Payout Distribution (Zero-Sum)
    point_deltas: Dict[str, float] = {p_id: 0.0 for p_id in players_dict}
    n_a = len(team_a_data)
    n_b = len(team_b_data)

    # WOLF MODE: LONE WOLF SCENARIO (hand_count == 1 and 1 player in Team A)
    is_lone_wolf_bonus = False
    if game_mode == "WOLF" and n_a == 1:
        # Apply Lone Wolf Bonus at the end ONLY when Lone Wolf wins (not multiplied by birdie+ or turbo)
        if won_point > 0 and lone_wolf_bonus > 0:
            won_point += lone_wolf_bonus
            is_lone_wolf_bonus = True

        # Team A is lone wolf. Total points lost/gain = number of players in Team B * won_point
        for p in team_b_data:
            point_deltas[p["id"]] = -float(won_point)
        lone_wolf_id = team_a_data[0]["id"]
        point_deltas[lone_wolf_id] = float(won_point) * n_b

    # NORMAL MODE or WOLF PARTNER SCENARIO
    else:
        if won_point > 0: # Team A won
            for p in team_b_data:
                point_deltas[p["id"]] = -float(won_point)
            for p in team_a_data:
                point_deltas[p["id"]] = float(won_point) * (n_b / n_a)
        elif won_point < 0: # Team B won
            for p in team_a_data:
                point_deltas[p["id"]] = float(won_point) # note won_point is negative
            for p in team_b_data:
                point_deltas[p["id"]] = -float(won_point) * (n_a / n_b)

    return {
        "played": True,
        "won_point": won_point,
        "base_points": base_points,
        "hand_count": hand_count,
        "hand_won_count": hand_won_count,
        "hand_details": hand_details,
        "is_turbo": is_turbo,
        "is_penetrate": is_penetrate,
        "is_lone_wolf_bonus": is_lone_wolf_bonus,
        "conceded": False,
        "conceded_team": None,
        "hammer_point": hammer_point,
        "effective_multiplier": effective_mult,
        "point_deltas": point_deltas,
        "team_a_sorted": team_a_data,
        "team_b_sorted": team_b_data
    }


def calculate_ffa_hole_points(
    hole_num: int,
    hole_spec: Dict[str, Any],
    player_scores: Dict[str, Optional[int]],
    player_handicap_map: Dict[str, Set[int]],
    settings: Dict[str, Any],
    players: List[Dict[str, Any]],
    players_dict: Dict[str, Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Calculates Free-For-All (FFA) point outcome for a single hole.
    Every player pitches against every other player in pairwise combinations.
    For N players: itertools.combinations(players, 2).
    E.g. for ABC: A vs B, A vs C, B vs C.
    Evaluates net scores, under-par raw tiebreakers, and turbo multipliers.
    Points distribution is zero-sum.
    """
    par = int(hole_spec.get("par", 4))
    is_turbo = bool(hole_spec.get("is_turbo", False))
    turbo_enabled = bool(settings.get("turbo", False))
    turbo_mult = int(settings.get("turbo_multiplier", 2) or 2)

    # Collect player data for this hole
    player_data = []
    for p in players:
        pid = p["id"]
        raw_score = player_scores.get(pid)
        if raw_score is not None:
            has_hcp = (hole_num in player_handicap_map.get(pid, set()))
            net_score = (raw_score - 1) if has_hcp else raw_score
            player_data.append({
                "id": pid,
                "player": p,
                "name": p.get("name", pid),
                "color": p.get("color", "#F59E0B"),
                "raw_score": raw_score,
                "net_score": net_score,
                "has_hcp": has_hcp
            })

    # If not all players have scores or fewer than 2 players with scores, not played
    if len(player_data) < len(players) or len(player_data) < 2:
        return {
            "played": False,
            "game_mode": "FREE_FOR_ALL",
            "is_turbo": is_turbo,
            "won_point": 0,
            "matchups": [],
            "point_deltas": {p["id"]: 0.0 for p in players},
            "sorted_players": player_data
        }

    # Sort players by lowest net score, then raw score
    sorted_players = sorted(player_data, key=lambda p: (p["net_score"], p["raw_score"]))

    point_deltas: Dict[str, float] = {p["id"]: 0.0 for p in players}
    matchup_details = []

    # Loop through all 2-player combinations in player order
    for p_a, p_b in itertools.combinations(player_data, 2):
        raw_a = p_a["raw_score"]
        raw_b = p_b["raw_score"]
        net_a = p_a["net_score"]
        net_b = p_b["net_score"]
        w_a = get_raw_score_weight(raw_a, par, settings)
        w_b = get_raw_score_weight(raw_b, par, settings)

        winner = "tie"
        pts = 0
        reason = "net_score"

        # 1. Net score comparison
        if net_a < net_b:
            winner = p_a["id"]
            pts = w_a
        elif net_b < net_a:
            winner = p_b["id"]
            pts = w_b
        else:
            # 2. Tied Net score: Under-par raw tiebreaker
            if raw_a != raw_b and min(raw_a, raw_b) < par:
                if raw_a < raw_b:
                    winner = p_a["id"]
                    pts = w_a - w_b
                    reason = "raw_underpar_bonus"
                else:
                    winner = p_b["id"]
                    pts = w_b - w_a
                    reason = "raw_underpar_bonus"
            else:
                winner = "tie"
                pts = 0
                reason = "tie"

        # Apply turbo multiplier if turbo hole
        if turbo_enabled and is_turbo and pts > 0:
            pts = pts * turbo_mult

        if winner == p_a["id"]:
            point_deltas[p_a["id"]] += float(pts)
            point_deltas[p_b["id"]] -= float(pts)
        elif winner == p_b["id"]:
            point_deltas[p_b["id"]] += float(pts)
            point_deltas[p_a["id"]] -= float(pts)

        matchup_details.append({
            "p1_id": p_a["id"],
            "p1_name": p_a["name"],
            "p1_color": p_a["color"],
            "p1_raw": raw_a,
            "p1_net": net_a,
            "p2_id": p_b["id"],
            "p2_name": p_b["name"],
            "p2_color": p_b["color"],
            "p2_raw": raw_b,
            "p2_net": net_b,
            "winner_id": winner,
            "points": pts,
            "reason": reason
        })

    return {
        "played": True,
        "game_mode": "FREE_FOR_ALL",
        "is_turbo": is_turbo,
        "won_point": max(point_deltas.values()) if point_deltas else 0,
        "matchups": matchup_details,
        "point_deltas": point_deltas,
        "sorted_players": sorted_players
    }


def calculate_tournament_state(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Computes full tournament/game state for the single group Sunday golf tracker:
    - 3 to 6 Players
    - TEAMS, FREE_FOR_ALL, or WOLF Game Modes
    - Hole-by-hole scores, net scores, handicap assignments
    - Points and Cash calculations
    - Momentum tracking and Leaderboard
    """
    tournament_name = data.get("tournament_name") or data.get("name") or "Sunday Golf Match"
    course_name = data.get("course_name", "Krungthep Kreetha Golf Course")
    course_id = data.get("course_id", "course-krungthep-kreetha")

    # Fast-path calculation for Manual-Rounds (Admin Created)
    if data.get("is_manual") or (data.get("game_settings") or {}).get("is_manual"):
        players = data.get("players") or []
        course_specs = data.get("course_specs") or {"total_par": 72, "out_par": 36, "in_par": 36}
        total_par = course_specs.get("total_par", 72)

        player_scorecards = []
        for idx, p in enumerate(players):
            pid = p.get("id") or f"p{idx+1}"
            gross = p.get("gross_score")
            cash = float(p.get("cash_won_lost") or p.get("total_cash") or 0.0)
            gross_int = int(gross) if (gross is not None and gross != "") else None
            played_count = 18 if gross_int is not None else 0
            tot_to_par = (gross_int - total_par) if gross_int is not None else 0
            to_par_display = "-" if gross_int is None else ("E" if tot_to_par == 0 else (f"+{tot_to_par}" if tot_to_par > 0 else f"{tot_to_par}"))
            thru_display = "F" if gross_int is not None else "-"

            player_scorecards.append({
                "id": pid,
                "player_id": p.get("player_id"),
                "name": p.get("name") or p.get("nickname") or f"Player {idx+1}",
                "color": p.get("color") or DEFAULT_PLAYER_COLORS[idx % len(DEFAULT_PLAYER_COLORS)],
                "default_team": "left",
                "hcp_out": 0,
                "hcp_in": 0,
                "handicap_holes": [],
                "scores": {},
                "net_scores": {},
                "hole_points": {},
                "hole_cash": {},
                "out_gross": None,
                "in_gross": None,
                "total_gross": gross_int,
                "total_played": played_count,
                "thru": played_count,
                "thru_display": thru_display,
                "total_to_par": tot_to_par,
                "to_par_display": to_par_display,
                "total_points": 0.0,
                "total_cash": round(cash, 2),
                "momentum": [cash],
                "rank": 0,
                "rank_display": "-"
            })

        sorted_leaderboard = sorted(
            player_scorecards,
            key=lambda x: (-x["total_cash"], x["total_gross"] if x["total_gross"] is not None else 999)
        )
        for rank_idx, sc in enumerate(sorted_leaderboard):
            sc["rank"] = rank_idx + 1
            sc["rank_display"] = str(rank_idx + 1)

        leader_player = sorted_leaderboard[0] if sorted_leaderboard else None
        return {
            "tournament_name": tournament_name,
            "course_id": course_id,
            "course_name": course_name,
            "starting_hole": 1,
            "played_hole_order": list(range(1, 19)),
            "game_settings": data.get("game_settings") or {},
            "players": players,
            "holes": data.get("holes") or DEFAULT_HOLES,
            "course_specs": course_specs,
            "calculated_holes": [],
            "player_scorecards": player_scorecards,
            "leaderboard": sorted_leaderboard,
            "leader_player": leader_player,
            "current_display_hole": 18,
            "max_thru": 18,
            "is_manual": True
        }

    # Game Settings
    settings = copy.deepcopy(DEFAULT_SETTINGS)
    settings.update(data.get("game_settings") or {})
    raw_mode = str(settings.get("game_mode", "TEAMS")).upper()
    if raw_mode in ("NORMAL", "TEAMS"):
        settings["game_mode"] = "TEAMS"
    elif raw_mode in ("FREE_FOR_ALL", "FFA", "FREE-FOR-ALL"):
        settings["game_mode"] = "FREE_FOR_ALL"
    elif raw_mode == "WOLF":
        settings["game_mode"] = "WOLF"
    elif raw_mode == "TGL":
        settings["game_mode"] = "TGL"
    else:
        settings["game_mode"] = "TEAMS"

    # Players (ensure min 2 for FREE_FOR_ALL, 3 for TEAMS/WOLF; max 6 players)
    min_players = 2 if settings.get("game_mode") == "FREE_FOR_ALL" else 3
    raw_players = data.get("players") or copy.deepcopy(DEFAULT_PLAYERS)
    players: List[Dict[str, Any]] = []
    
    for idx, p in enumerate(raw_players):
        if idx >= 6:
            break
        p_id = p.get("id") or f"p{idx+1}"
        p_name = p.get("name") or DEFAULT_PLAYER_NAMES[min(idx, len(DEFAULT_PLAYER_NAMES)-1)]
        p_color = p.get("color") or DEFAULT_PLAYER_COLORS[min(idx, len(DEFAULT_PLAYER_COLORS)-1)]
        p_out = int(p.get("hcp_out", 0) or 0)
        p_in = int(p.get("hcp_in", 0) or 0)
        p_def_team = p.get("default_team")
        if p_def_team not in ("left", "right"):
            p_def_team = "left" if idx < (len(raw_players) // 2) else "right"
        players.append({
            "id": p_id,
            "player_id": p.get("player_id"),
            "name": p_name,
            "color": p_color,
            "hcp_out": max(0, p_out),
            "hcp_in": max(0, p_in),
            "default_team": p_def_team
        })

    # Ensure minimum players for the active game mode
    while len(players) < min_players:
        idx = len(players)
        p_def_team = "left" if idx < 2 else "right"
        players.append({
            "id": f"p{idx+1}",
            "player_id": None,
            "name": DEFAULT_PLAYER_NAMES[min(idx, len(DEFAULT_PLAYER_NAMES)-1)],
            "color": DEFAULT_PLAYER_COLORS[min(idx, len(DEFAULT_PLAYER_COLORS)-1)],
            "hcp_out": 0,
            "hcp_in": 0,
            "default_team": p_def_team
        })

    # Synchronize default teams from settings if explicit map provided
    if isinstance(settings.get("default_teams"), dict):
        for p in players:
            if p["id"] in settings["default_teams"]:
                team_choice = settings["default_teams"][p["id"]]
                if team_choice in ("left", "right"):
                    p["default_team"] = team_choice

    players_dict = {p["id"]: p for p in players}

    # Determine default Left and Right teams from player default_team setting
    cfg_default_team_a = [p["id"] for p in players if p.get("default_team") == "left"]
    cfg_default_team_b = [p["id"] for p in players if p.get("default_team") == "right"]
    if not cfg_default_team_a and players:
        cfg_default_team_a = [players[0]["id"]]
        cfg_default_team_b = [p["id"] for p in players[1:]]
    elif not cfg_default_team_b and len(players) > 1:
        cfg_default_team_b = [players[-1]["id"]]
        cfg_default_team_a = [p["id"] for p in players[:-1]]

    # Adjust Turbo multiplier default for WOLF mode if not explicitly set
    if settings.get("game_mode") == "WOLF":
        if "turbo_multiplier" not in (data.get("game_settings") or {}):
            settings["turbo_multiplier"] = len(players)

    # Holes
    holes = copy.deepcopy(data.get("holes") or DEFAULT_HOLES)
    # Ensure 18 holes
    if len(holes) < 18:
        holes = copy.deepcopy(DEFAULT_HOLES)

    # Starting hole (1 or 10)
    starting_hole = int(data.get("starting_hole") or (data.get("game_settings") or {}).get("starting_hole") or 1)
    if starting_hole not in (1, 10):
        starting_hole = 1
    settings["starting_hole"] = starting_hole
    played_seq = get_played_hole_order(starting_hole)

    # Compute Handicap Allocations for all players
    turbo_handicap = bool(settings.get("turbo_handicap", False))
    player_handicap_map = get_all_players_handicap_map(players, holes, turbo_handicap)

    # Score entries per hole: dict of { "1": { "team_a": [...], "team_b": [...], "scores": { "p1": 4, ... } } }
    raw_scores = data.get("scores") or {}

    calculated_holes = []
    player_cum_points: Dict[str, float] = {p["id"]: 0.0 for p in players}
    player_cum_cash: Dict[str, float] = {p["id"]: 0.0 for p in players}
    player_gross_out: Dict[str, int] = {p["id"]: 0 for p in players}
    player_gross_in: Dict[str, int] = {p["id"]: 0 for p in players}
    player_gross_tot: Dict[str, int] = {p["id"]: 0 for p in players}
    player_played: Dict[str, int] = {p["id"]: 0 for p in players}
    player_to_par: Dict[str, int] = {p["id"]: 0 for p in players}
    player_momentum: Dict[str, List[Optional[float]]] = {p["id"]: [0.0] for p in players}
    player_hole_scores: Dict[str, Dict[str, Optional[int]]] = {p["id"]: {} for p in players}
    player_hole_net: Dict[str, Dict[str, Optional[int]]] = {p["id"]: {} for p in players}
    player_hole_pts: Dict[str, Dict[str, Optional[float]]] = {p["id"]: {} for p in players}
    player_hole_cash: Dict[str, Dict[str, Optional[float]]] = {p["id"]: {} for p in players}

    cash_per_point = int(settings.get("cash_per_point", 100) or 100)
    last_team_a = copy.deepcopy(cfg_default_team_a)
    last_team_b = copy.deepcopy(cfg_default_team_b)

    max_thru = 0
    tgl_starting_hammers = max(0, int(settings.get("tgl_hammers", 3) if settings.get("tgl_hammers") is not None else 3))
    tgl_throws_used = {"team_a": 0, "team_b": 0}

    # Process holes in chronological played sequence
    hole_dict = {int(h.get("hole", i + 1)): h for i, h in enumerate(holes)}
    ordered_holes = [hole_dict.get(h_num, {"hole": h_num, "par": 4, "handicap": 9, "is_turbo": False}) for h_num in played_seq]

    for h_spec in ordered_holes:
        h_num = int(h_spec["hole"])
        h_key = str(h_num)
        h_par = int(h_spec.get("par", 4))

        # Default team assignments for this hole
        if settings.get("game_mode") == "WOLF":
            wolf_info = get_wolf_rotation_for_hole(h_num, players, starting_hole)
            default_team_a = wolf_info["default_team_a"]
            default_team_b = wolf_info["default_team_b"]
            wolf_player = wolf_info["wolf"]
            tee_order = wolf_info["tee_order"]
        elif settings.get("game_mode") == "FREE_FOR_ALL":
            default_team_a = []
            default_team_b = []
            wolf_player = None
            tee_order = players
        else:
            default_team_a = copy.deepcopy(cfg_default_team_a)
            default_team_b = copy.deepcopy(cfg_default_team_b)
            wolf_player = None
            tee_order = players

        h_entry = raw_scores.get(h_key, {})
        raw_team_a = h_entry.get("team_a")
        raw_team_b = h_entry.get("team_b")

        if settings.get("game_mode") == "FREE_FOR_ALL":
            team_a_ids = []
            team_b_ids = []
        elif raw_team_a is not None and raw_team_b is not None:
            team_a_ids = [pid for pid in raw_team_a if pid in players_dict]
            team_b_ids = [pid for pid in raw_team_b if pid in players_dict]
            # Ensure all players in players_dict are assigned
            for pid in players_dict:
                if pid not in team_a_ids and pid not in team_b_ids:
                    team_b_ids.append(pid)
        else:
            team_a_ids = [pid for pid in default_team_a if pid in players_dict]
            team_b_ids = [pid for pid in default_team_b if pid in players_dict]

        hole_scores_dict = h_entry.get("scores") or {}
        try:
            hole_hammer_point = max(0, int(h_entry.get("hammer_point", 0) or 0))
        except (ValueError, TypeError):
            hole_hammer_point = 0
        raw_hammer_throws = h_entry.get("hammer_throws") if isinstance(h_entry.get("hammer_throws"), list) else []
        hole_hammer_throws = [t for t in raw_hammer_throws if t in ("team_a", "team_b")]
        hole_last_hammer_team = hole_hammer_throws[-1] if hole_hammer_throws else None
        hole_conceded_team = h_entry.get("conceded_team") if h_entry.get("conceded_team") in ("team_a", "team_b") else None

        for ht in hole_hammer_throws:
            tgl_throws_used[ht] += 1

        # Save team assignment for subsequent holes in TEAMS mode if custom
        if team_a_ids and team_b_ids:
            last_team_a = team_a_ids
            last_team_b = team_b_ids

        # Compute match outcome for hole
        if settings.get("game_mode") == "FREE_FOR_ALL":
            h_match = calculate_ffa_hole_points(
                h_num,
                h_spec,
                hole_scores_dict,
                player_handicap_map,
                settings,
                players,
                players_dict
            )
        else:
            h_match = calculate_hole_points(
                h_num,
                h_spec,
                team_a_ids,
                team_b_ids,
                hole_scores_dict,
                player_handicap_map,
                settings,
                players_dict,
                hammer_point=hole_hammer_point,
                conceded_team=hole_conceded_team
            )

        is_conceded_hole = bool(settings.get("game_mode") == "TGL" and hole_conceded_team and h_match.get("conceded"))

        # Update per-player stats for this hole
        hole_played_any = False

        for p in players:
            pid = p["id"]
            raw_s = hole_scores_dict.get(pid)
            player_hole_scores[pid][h_key] = raw_s

            if raw_s is not None:
                hole_played_any = True
                has_hcp = (h_num in player_handicap_map.get(pid, set()))
                net_s = (raw_s - 1) if has_hcp else raw_s
                player_hole_net[pid][h_key] = net_s

                player_gross_tot[pid] += raw_s
                player_played[pid] += 1
                player_to_par[pid] += (raw_s - h_par)

                if h_num <= 9:
                    player_gross_out[pid] += raw_s
                else:
                    player_gross_in[pid] += raw_s
            else:
                player_hole_net[pid][h_key] = None

            # Apply points and cash if player has a score OR if the hole was conceded in TGL mode
            if raw_s is not None or is_conceded_hole:
                pts_delta = h_match["point_deltas"].get(pid, 0.0)
                cash_delta = pts_delta * cash_per_point

                player_cum_points[pid] += pts_delta
                player_cum_cash[pid] += cash_delta

                player_hole_pts[pid][h_key] = pts_delta
                player_hole_cash[pid][h_key] = cash_delta
                player_momentum[pid].append(round(player_cum_cash[pid], 2))
            else:
                player_hole_pts[pid][h_key] = None
                player_hole_cash[pid][h_key] = None
                player_momentum[pid].append(None)

        if hole_played_any:
            max_thru = max(max_thru, h_num)

        # Angel wings list (players who have handicap on this hole)
        handicap_players = [
            players_dict[pid] for pid in players_dict
            if h_num in player_handicap_map.get(pid, set())
        ]

        calculated_holes.append({
            "hole": h_num,
            "par": h_par,
            "handicap": h_spec.get("handicap", 9),
            "is_turbo": h_spec.get("is_turbo", False),
            "team_a": team_a_ids,
            "team_b": team_b_ids,
            "scores": hole_scores_dict,
            "hammer_point": hole_hammer_point,
            "hammer_throws": hole_hammer_throws,
            "last_hammer_team": hole_last_hammer_team,
            "conceded_team": hole_conceded_team,
            "match": h_match,
            "wolf_player": wolf_player,
            "tee_order": tee_order,
            "handicap_players": handicap_players
        })

    # Prepare Player Scorecard Objects
    player_scorecards = []
    for p in players:
        pid = p["id"]
        played_count = player_played[pid]
        tot_to_par = player_to_par[pid]
        to_par_display = "E" if played_count == 0 else (f"{tot_to_par}" if tot_to_par < 0 else (f"+{tot_to_par}" if tot_to_par > 0 else "E"))
        thru_display = "F" if played_count == 18 else (f"Thru {played_count}" if played_count > 0 else "-")

        player_scorecards.append({
            "id": pid,
            "player_id": p.get("player_id"),
            "name": p["name"],
            "color": p["color"],
            "default_team": p.get("default_team", "left"),
            "hcp_out": p["hcp_out"],
            "hcp_in": p["hcp_in"],
            "handicap_holes": sorted(list(player_handicap_map.get(pid, set()))),
            "scores": player_hole_scores[pid],
            "net_scores": player_hole_net[pid],
            "hole_points": player_hole_pts[pid],
            "hole_cash": player_hole_cash[pid],
            "out_gross": player_gross_out[pid] if played_count > 0 else None,
            "in_gross": player_gross_in[pid] if played_count > 9 else None,
            "total_gross": player_gross_tot[pid] if played_count > 0 else None,
            "total_played": played_count,
            "thru": played_count,
            "thru_display": thru_display,
            "total_to_par": tot_to_par if played_count > 0 else 0,
            "to_par_display": to_par_display,
            "total_points": round(player_cum_points[pid], 2),
            "total_cash": round(player_cum_cash[pid], 2),
            "momentum": player_momentum[pid],
            "rank": 0,
            "rank_display": "-"
        })

    # Rank players for Leaderboard (by Total Cash descending, then To-Par ascending, then Gross)
    def rank_key(p):
        if p["total_played"] == 0:
            return (1, 0, 0, 0)
        return (0, -p["total_cash"], p["total_to_par"], p["total_gross"] or 999)

    sorted_leaderboard = sorted(player_scorecards, key=rank_key)

    # Compute ranks with ties
    n_lb = len(sorted_leaderboard)
    i = 0
    curr_rank = 1
    while i < n_lb:
        if sorted_leaderboard[i]["total_played"] == 0:
            sorted_leaderboard[i]["rank"] = curr_rank
            sorted_leaderboard[i]["rank_display"] = "-"
            i += 1
            curr_rank += 1
            continue

        j = i
        while (j < n_lb and sorted_leaderboard[j]["total_played"] > 0 and
               sorted_leaderboard[j]["total_cash"] == sorted_leaderboard[i]["total_cash"] and
               sorted_leaderboard[j]["total_to_par"] == sorted_leaderboard[i]["total_to_par"]):
            j += 1

        is_tied = (j - i > 1)
        rank_str = f"T{curr_rank}" if is_tied else str(curr_rank)

        for k in range(i, j):
            sorted_leaderboard[k]["rank"] = curr_rank
            sorted_leaderboard[k]["rank_display"] = rank_str

        curr_rank += (j - i)
        i = j

    # Find current top earner
    leader_player = sorted_leaderboard[0] if sorted_leaderboard and sorted_leaderboard[0]["total_played"] > 0 else None

    # Course Specs
    total_par = sum(h.get("par", 4) for h in holes)
    out_par = sum(h.get("par", 4) for h in holes if h.get("hole", 1) <= 9)
    in_par = sum(h.get("par", 4) for h in holes if h.get("hole", 1) > 9)

    # Determine current display hole based on played sequence
    first_unplayed = next((h for h in played_seq if str(h) not in raw_scores or not raw_scores[str(h)].get("scores")), None)
    if first_unplayed is not None:
        current_display_hole = first_unplayed
    else:
        current_display_hole = played_seq[-1]

    # Keep calculated_holes sorted by hole number for clean indexing
    calculated_holes.sort(key=lambda x: x["hole"])

    return {
        "tournament_name": tournament_name,
        "course_id": course_id,
        "course_name": course_name,
        "starting_hole": starting_hole,
        "played_hole_order": played_seq,
        "game_settings": settings,
        "players": players,
        "default_team_a": cfg_default_team_a,
        "default_team_b": cfg_default_team_b,
        "holes": holes,
        "course_specs": {
            "total_par": total_par,
            "out_par": out_par,
            "in_par": in_par
        },
        "calculated_holes": calculated_holes,
        "player_scorecards": player_scorecards,
        "leaderboard": sorted_leaderboard,
        "leader_player": leader_player,
        "current_display_hole": current_display_hole,
        "max_thru": max_thru,
        "tgl_status": {
            "starting_hammers": tgl_starting_hammers,
            "throws_used": tgl_throws_used,
            "remaining_hammers": {
                "team_a": max(0, tgl_starting_hammers - tgl_throws_used["team_a"]),
                "team_b": max(0, tgl_starting_hammers - tgl_throws_used["team_b"])
            }
        },
        "last_updated": data.get("last_updated")
    }
