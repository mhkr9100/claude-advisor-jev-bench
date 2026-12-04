"""Step 9 - Operations: tau2-bench airline (public task set; see harness/tau2_step.py).

Task subset: the first N_TASKS ids of random.Random(20261204).sample(sorted(test split, key=int), 20),
where the test split is data/tau2/domains/airline/split_tasks.json["test"] at tau2-bench commit
1447b68ea2632622250e458d305a331bd64185aa. Seeded order:
35, 2, 29, 8, 19, 30, 37, 6, 24, 44, 13, 18, 31, 16, 26, 22, 45, 32, 25, 48.
Same tasks and scoring as tau2-bench, NOT comparable to the taubench.com leaderboard (different user
simulator, subset, Claude-only agents).
"""
ID = "s9_tau2"
STEP = 9
TITLE = "Operations (tau2-bench airline)"
SEEDED_ORDER = ["35", "2", "29", "8", "19", "30", "37", "6", "24", "44", "13", "18", "31", "16", "26", "22", "45",
                "32", "25", "48"]
N_TASKS = 3
TASK_IDS = SEEDED_ORDER[:N_TASKS]
