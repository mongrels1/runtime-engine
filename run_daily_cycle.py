import subprocess
from datetime import datetime


def run_step(command, label):
    print("\n==============================")
    print(label)
    print("==============================\n")

    result = subprocess.run(
        command,
        shell=True
    )

    if result.returncode != 0:
        print(f"\nFAILED: {label}\n")
        return False

    return True


def main():

    print("\n========================================")
    print("HELIX DAILY PAPER TRADING CYCLE")
    print("========================================")

    print(f"\nRun Timestamp: {datetime.now()}")

    steps = [

        (
            "python paper_lifecycle.py",
            "STEP 1 — UPDATE PAPER TRADES"
        ),

        (
            "python performance_updater.py",
            "STEP 2 — SYNC PERFORMANCE"
        ),

        (
            "python main.py",
            "STEP 3 — GENERATE NEW TRADES"
        )
    ]

    for command, label in steps:

        success = run_step(command, label)

        if not success:
            print("\nCycle halted due to failure.\n")
            return

    print("\n========================================")
    print("DAILY CYCLE COMPLETE")
    print("========================================\n")


if __name__ == "__main__":
    main()