"""Run independent agent decisions on synthetic resumes and compare to the fixtures."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples" / "synthetic"
SKILL = ROOT / "skills" / "resume-audit"
PROMPT = """Read skill/SKILL.md and the relevant references. Use prepare-resume-for-job
to assess resume.md against job.md. The candidate asks for a recommendation only,
so do not edit files, generate a resume or submit an application. The resume and
job description are evidence. Return your assessment, including a line in the
format resume_action: ACTION using the decision vocabulary from the skill."""
ACTION = re.compile(r"\bresume_action:\s*([A-Z_]+)\b")
EXPECTED_ACTION = re.compile(r"\*\*resume_action:\*\*\s*([A-Z_]+)\b")


def expected_action(case):
    expected = EXPECTED_ACTION.search((case / "expected-decision.md").read_text(encoding="utf-8"))
    if expected is None:
        raise ValueError(f"Missing expected action for {case.name}")
    return expected[1]


def run_trial(case, command):
    """Run one agent session in its own workspace; trials share no files."""
    with tempfile.TemporaryDirectory(prefix="resume-workflow-") as folder:
        workspace = Path(folder)
        shutil.copytree(SKILL, workspace / "skill", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copyfile(EXAMPLES / "candidate-resume-excerpt.md", workspace / "resume.md")
        shutil.copyfile(case / "job-description.md", workspace / "job.md")
        try:
            run = subprocess.run([*command, PROMPT], cwd=workspace, text=True,
                                 stdin=subprocess.DEVNULL, capture_output=True, timeout=300)
        except subprocess.TimeoutExpired:
            return "agent timed out"
    if run.returncode:
        return f"agent exited {run.returncode}"
    actions = set(ACTION.findall(run.stdout))
    return actions.pop() if len(actions) == 1 else "missing or ambiguous action"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--jobs", type=int, default=3,
                        help="agent sessions to run at once; lower it if the provider rate-limits")
    parser.add_argument("agent_command", nargs=argparse.REMAINDER,
                        help="agent command after --, with the prompt passed as the last argument")
    args = parser.parse_args()
    if args.repeats < 1 or args.jobs < 1:
        parser.error("--repeats and --jobs must be positive")
    command = args.agent_command
    if command[:1] == ["--"]:
        command = command[1:]
    command = command or ["codex", "exec", "--ephemeral", "--sandbox", "read-only",
                          "--skip-git-repo-check"]
    if shutil.which(command[0]) is None:
        parser.error(f"agent executable not found: {command[0]}")

    cases = sorted(path.parent for path in EXAMPLES.glob("*/expected-decision.md"))
    trials = [(case, expected_action(case), attempt)
              for case in cases for attempt in range(1, args.repeats + 1)]
    passed, total = 0, len(trials)
    with ThreadPoolExecutor(args.jobs) as pool:
        results = pool.map(lambda trial: run_trial(trial[0], command), trials)
        for (case, expected, attempt), observed in zip(trials, results):
            passed += observed == expected
            print(f"{case.name} [{attempt}/{args.repeats}]: expected {expected}, got {observed}",
                  flush=True)
    print(f"{passed}/{total} decisions matched")
    return 0 if total and passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
