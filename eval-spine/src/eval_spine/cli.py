"""
Command-line interface for Eval Spine.

Commands:
    eval-spine init-db              Create database tables.
    eval-spine seed-dataset         Load/refresh the golden dataset.
    eval-spine run-eval             Run the evaluation engine, print a summary.
    eval-spine ci-gate              Run evaluation + apply the deployment gate;
                                     exits non-zero if the gate fails (for CI).
"""
from __future__ import annotations

import argparse
import sys

from eval_spine.db.session import init_db, session_scope
from eval_spine.gate.deployment_gate import evaluate_gate
from eval_spine.golden_dataset.loader import seed_golden_dataset
from eval_spine.logging_config import configure_logging, get_logger

logger = get_logger(__name__)


def cmd_init_db(_: argparse.Namespace) -> int:
    init_db()
    print("Database schema created.")
    return 0


def cmd_seed_dataset(_: argparse.Namespace) -> int:
    init_db()
    with session_scope() as session:
        count = seed_golden_dataset(session)
    print(f"Seeded {count} golden dataset examples.")
    return 0


def cmd_run_eval(args: argparse.Namespace) -> int:
    from eval_spine.engine.evaluation_engine import EvaluationEngine

    init_db()
    with session_scope() as session:
        engine = EvaluationEngine(session)
        run = engine.run(label=args.label)
        session.flush()
        _print_run_summary(run)
    return 0


def cmd_ci_gate(args: argparse.Namespace) -> int:
    from eval_spine.engine.evaluation_engine import EvaluationEngine

    init_db()
    with session_scope() as session:
        engine = EvaluationEngine(session)
        run = engine.run(label=args.label)
        session.flush()
        _print_run_summary(run)

        decision = evaluate_gate(run)
        run.gate_passed = decision.passed
        run.gate_reason = decision.reason
        session.flush()

        print("\n" + "=" * 70)
        print(f"DEPLOYMENT GATE: {'PASSED ✅' if decision.passed else 'BLOCKED ❌'}")
        print(f"Reason: {decision.reason}")
        print("=" * 70)

        if not decision.passed:
            return 1
    return 0


def _print_run_summary(run) -> None:  # noqa: ANN001
    print("\n" + "-" * 70)
    print(f"Evaluation Run: {run.id} (label={run.label})")
    print(f"Agent model: {run.agent_model}  |  Judge model: {run.judge_model}")
    print(f"Total examples:       {run.total_examples}")
    print(f"Overall accuracy:     {run.overall_accuracy:.2%}")
    print(f"Intent accuracy:      {run.intent_accuracy:.2%}")
    print(f"Average LLM score:    {run.average_llm_score:.2f} / 10")
    print(f"Hallucination rate:   {run.hallucination_rate:.2%}")
    print(f"Failed responses:     {run.failed_count} / {run.total_examples}")
    print("-" * 70)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="eval-spine", description="AI Evaluation Harness CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init-db", help="Create database tables.").set_defaults(func=cmd_init_db)
    sub.add_parser("seed-dataset", help="Load the golden dataset.").set_defaults(func=cmd_seed_dataset)

    run_parser = sub.add_parser("run-eval", help="Run the evaluation engine.")
    run_parser.add_argument("--label", default=None, help="Label for this run (e.g. git SHA).")
    run_parser.set_defaults(func=cmd_run_eval)

    gate_parser = sub.add_parser("ci-gate", help="Run evaluation and enforce the deployment gate.")
    gate_parser.add_argument("--label", default=None, help="Label for this run (e.g. git SHA).")
    gate_parser.set_defaults(func=cmd_ci_gate)

    return parser


def main(argv: list[str] | None = None) -> int:
    configure_logging()
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except Exception as exc:  # noqa: BLE001
        logger.exception("Command failed: %s", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
