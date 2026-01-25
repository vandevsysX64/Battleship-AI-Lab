#!/usr/bin/env python3
import argparse
import os
import sys
from typing import Any, Dict, List, Optional, Tuple
import Model_ENGINE


AI_KEY_TO_VALUE = {
    "random": None,
    "none": None,
    "0": 0,
    "1": 1,
    "2": 2,
    "3": 3,
    "4": 4,
    "4.1": 4.1,
    "5": 5,
    "5.1": 5.1,
    "all": "all",
}


def _ai_name(ai_type: Any) -> str:
    names = {
        None: "Random Move AI",
        0: "Constraint-Aware AI",
        1: "No-Adjacency Rule AI",
        2: "No-Singleton Ships AI",
        3: "Probabilistic Sampling AI",
        4: "Bayesian Belief Sampling AI",
        4.1: "Heuristic Bayesian Sampling AI",
        5: "Probabilistic-Bayesian Hybrid AI",
        5.1: "Probabilistic-Heuristic Bayesian Hybrid AI",
    }
    return names.get(ai_type, str(ai_type))


def parse_ai(value: str) -> Any:
    key = str(value).strip().lower()
    if key not in AI_KEY_TO_VALUE:
        raise ValueError(f"Unknown AI '{value}'. Use: random/none/0/1/2/3/4/4.1/5/5.1/all")
    return AI_KEY_TO_VALUE[key]


def _seed_for_run(sim_type: Optional[str], start_seed: int, i: int) -> Optional[int]:
    # reproducible: seed increments per simulation
    # academic: constant seed for all simulations
    # random/None: no seeding
    if sim_type == "reproducible":
        return int(start_seed + i)
    if sim_type == "academic":
        return int(start_seed)
    return None


def run_single_game(ai_type: Any, seed: Optional[int]) -> int:
    game = Model_ENGINE.Game(seed)
    #Keep default game.turn=2 => shooter is player2. Never switch turns in single-AI mode.
    while not game.over:
        if ai_type is None:
            game.random_AI(game.player2)
        else:
            game.basic_constrainted_AI(game.player2, AI_type=ai_type)
    return int(game.move_count)


def run_selfplay_game(ai1_type: Any, ai2_type: Any, seed: Optional[int], start_turn: int = 2) -> Dict[str, Any]:
    game = Model_ENGINE.Game(seed)
    game.turn = int(start_turn)  # 1 or 2

    while not game.over:
        if game.turn == 1:
            current_player = game.player1
            current_ai = ai1_type
        else:
            current_player = game.player2
            current_ai = ai2_type

        if current_ai is None:
            game.random_AI(current_player)
        else:
            game.basic_constrainted_AI(current_player, AI_type=current_ai)

        #Change turn only on miss (if not over)
        if (not game.over) and (not game.last_shot_was_hit):
            game.turn = 3 - game.turn

    total_moves = int(game.move_count)
    winner = int(game.winner) if game.winner is not None else int(game.turn)

    p1_shots = sum(1 for row in game.player1.search for cell in row if cell != "U")
    p2_shots = sum(1 for row in game.player2.search for cell in row if cell != "U")
    p1_hits = sum(1 for row in game.player1.search for cell in row if cell in ("H", "S"))
    p2_hits = sum(1 for row in game.player2.search for cell in row if cell in ("H", "S"))

    p1_misses = int(p1_shots - p1_hits)
    p2_misses = int(p2_shots - p2_hits)

    p1_acc = float(p1_hits / p1_shots) if p1_shots > 0 else 0.0
    p2_acc = float(p2_hits / p2_shots) if p2_shots > 0 else 0.0

    return {
        "moves": total_moves,
        "winner": winner,
        "p1_shots": int(p1_shots),
        "p2_shots": int(p2_shots),
        "p1_hits": int(p1_hits),
        "p2_hits": int(p2_hits),
        "p1_misses": p1_misses,
        "p2_misses": p2_misses,
        "p1_accuracy": p1_acc,
        "p2_accuracy": p2_acc,
    }


def save_reports_batch(results: Dict[str, List[int]], base_dir: str) -> None:
    os.environ.setdefault("MPLBACKEND", "Agg")

    import Statistics_OUTPUT

    per_ai_dir, comparison_dir = Statistics_OUTPUT.create_report_folders(base_dir=base_dir)
    Statistics_OUTPUT.write_ai_stats_to_pdf(results, output_dir=per_ai_dir)
    Statistics_OUTPUT.plot_ai_move_distributions(results, output_dir=per_ai_dir)

    Statistics_OUTPUT.write_ai_comparison_report(results, output_dir=comparison_dir)
    Statistics_OUTPUT.plot_ai_mean_moves(results, output_dir=comparison_dir)
    Statistics_OUTPUT.plot_ai_boxplots(results, output_dir=comparison_dir)


def save_reports_selfplay(records: List[Dict[str, Any]], base_dir: str, ai1: Any, ai2: Any, sim_type: str, seed: int) -> None:
    os.environ.setdefault("MPLBACKEND", "Agg")

    import Statistics_OUTPUT

    out_dir, plots_dir = Statistics_OUTPUT.create_ai_vs_ai_report_folders(base_dir=base_dir)

    Statistics_OUTPUT.write_ai_vs_ai_summary_pdf(
        selfplay_records=records,
        output_dir=out_dir,
        plots_dir=plots_dir,
        ai1_name=_ai_name(ai1),
        ai2_name=_ai_name(ai2),
        sim_type=sim_type,
        start_seed=seed,
    )
    Statistics_OUTPUT.plot_selfplay_move_distribution(records, output_dir=plots_dir, ai1_name=_ai_name(ai1), ai2_name=_ai_name(ai2))
    Statistics_OUTPUT.plot_selfplay_shot_split_by_moves(records, output_dir=plots_dir, ai1_name=_ai_name(ai1), ai2_name=_ai_name(ai2))
    Statistics_OUTPUT.plot_selfplay_accuracy_comparison(records, output_dir=plots_dir, ai1_name=_ai_name(ai1), ai2_name=_ai_name(ai2))


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="battleship-cli", add_help=True)

    sub = p.add_subparsers(dest="cmd", required=True)

    #Batch
    p_batch = sub.add_parser("batch", help="Run batch simulations for one AI or all AIs.")
    p_batch.add_argument("--ai", required=True, help="AI type: random/0/1/2/3/4/4.1/5/5.1/all")
    p_batch.add_argument("--n", type=int, default=1000, help="Number of simulations")
    p_batch.add_argument("--sim_type", choices=["random", "reproducible", "academic"], default="reproducible")
    p_batch.add_argument("--seed", type=int, default=42, help="Start seed (used for reproducible/academic)")
    p_batch.add_argument("--report", action="store_true", help="Generate PDF/plots in reports folder")
    p_batch.add_argument("--out", default="reports", help="Base output folder for reports")

    #Self-play
    p_self = sub.add_parser("selfplay", help="Run AI vs AI self-play simulations.")
    p_self.add_argument("--ai1", required=True, help="AI type for Player 1: random/0/1/2/3/4/4.1/5/5.1")
    p_self.add_argument("--ai2", required=True, help="AI type for Player 2: random/0/1/2/3/4/4.1/5/5.1")
    p_self.add_argument("--n", type=int, default=1000, help="Number of games")
    p_self.add_argument("--sim_type", choices=["random", "reproducible", "academic"], default="reproducible")
    p_self.add_argument("--seed", type=int, default=42, help="Start seed (used for reproducible/academic)")
    p_self.add_argument("--start_turn", type=int, choices=[1, 2], default=2, help="Who starts each game: 1 or 2")
    p_self.add_argument("--report", action="store_true", help="Generate PDF/plots in reports folder")
    p_self.add_argument("--out", default="reports", help="Base output folder for reports")

    return p


def cmd_batch(args: argparse.Namespace) -> int:
    ai = parse_ai(args.ai)
    sim_type = args.sim_type
    seed0 = int(args.seed)
    n = int(args.n)

    if ai == "all":
        ai_list = [None, 0, 1, 2, 3, 4, 4.1, 5, 5.1]
    else:
        ai_list = [ai]

    results: Dict[str, List[int]] = {}

    for ai_type in ai_list:
        moves: List[int] = []
        for i in range(n):
            seed = _seed_for_run(sim_type, seed0, i)
            moves.append(run_single_game(ai_type, seed))

        results[f"Type {ai_type} AI data"] = moves
        print(f"[Done] {_ai_name(ai_type)} : mean moves = {sum(moves)/len(moves):.2f}")

    if args.report:
        save_reports_batch(results, base_dir=args.out)
        print(f"[Saved] Reports in: {args.out}")

    return 0


def cmd_selfplay(args: argparse.Namespace) -> int:
    ai1 = parse_ai(args.ai1)
    ai2 = parse_ai(args.ai2)
    if ai1 == "all" or ai2 == "all":
        raise ValueError("selfplay does not support 'all'. Choose explicit ai1 and ai2.")

    sim_type = args.sim_type
    seed0 = int(args.seed)
    n = int(args.n)
    start_turn = int(args.start_turn)

    records: List[Dict[str, Any]] = []
    p1_wins = 0
    p2_wins = 0

    for i in range(n):
        seed = _seed_for_run(sim_type, seed0, i)
        rec = run_selfplay_game(ai1, ai2, seed, start_turn=start_turn)
        records.append(rec)
        if rec["winner"] == 1:
            p1_wins += 1
        else:
            p2_wins += 1

    print(f"[Done] {_ai_name(ai1)} (P1) vs {_ai_name(ai2)} (P2)")
    print(f"       Score: {p1_wins}-{p2_wins} (n={n})")

    if args.report:
        save_reports_selfplay(records, base_dir=args.out, ai1=ai1, ai2=ai2, sim_type=sim_type, seed=seed0)
        print(f"[Saved] Reports in: {args.out}")

    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.cmd == "batch":
            return cmd_batch(args)
        if args.cmd == "selfplay":
            return cmd_selfplay(args)
        return 2
    except Exception as e:
        print(f"[Error] {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
