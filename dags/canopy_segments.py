
"""Canopy customer segmentation pipeline.

Tasks:
  evaluate_k        writes output/k_evaluation.csv
  assign_clusters   writes output/cluster_assignments.csv
  profile_clusters  writes output/cluster_profile.csv
  train_surrogate   writes output/tree_rules.txt and output/tree_agreement.csv

Dependencies: evaluate_k runs first; assign_clusters runs next; profile_clusters and
train_surrogate both need the assignments and run in parallel.
"""

import sys
from datetime import datetime
from pathlib import Path

from airflow.sdk import dag, task

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "src"))
DATA = PROJECT / "data" / "canopy_customers.csv"
OUT = PROJECT / "output"

K = 5
TREE_DEPTH = 4


@dag(schedule=None, start_date=datetime(2025, 1, 1), catchup=False, tags=["canopy"])
def canopy_segments():

    @task
    def evaluate_k():
        """Write the elbow and silhouette measurements for every k in K_RANGE."""
        import segments as s

        customers = s.load_customers(DATA)
        X = s.scale_features(customers)
        evaluation = s.evaluate_k(X)

        s.write_csv(evaluation, OUT / "k_evaluation.csv")

    @task
    def assign_clusters():
        """Write each customer's cluster for k = K."""
        import segments as s

        customers = s.load_customers(DATA)
        X = s.scale_features(customers)
        assignments = s.assign_clusters(customers, X, K)

        s.write_csv(assignments, OUT / "cluster_assignments.csv")

    @task
    def profile_clusters():
        """Write the size and feature averages of each cluster."""
        import segments as s
        import pandas as pd

        customers = s.load_customers(DATA)
        assignments = pd.read_csv(OUT / "cluster_assignments.csv")

        profiles = s.profile_clusters(customers, assignments)

        s.write_csv(profiles, OUT / "cluster_profile.csv")

    @task
    def train_surrogate():
        """Write the tree rules and the tree's agreement with the clusters."""
        import segments as s
        import pandas as pd

        customers = s.load_customers(DATA)
        assignments = pd.read_csv(OUT / "cluster_assignments.csv")

        tree = s.train_surrogate(customers, assignments, TREE_DEPTH)
        score = s.agreement(tree, customers, assignments)
        rules = s.tree_rules(tree)

        OUT.mkdir(parents=True, exist_ok=True)

        (OUT / "tree_rules.txt").write_text(
            rules, encoding="utf-8"
        )

        agreement_table = pd.DataFrame([{
            "tree_depth": TREE_DEPTH,
            "agreement": round(score, 4)
        }])

        s.write_csv(agreement_table, OUT / "tree_agreement.csv")

    evaluation = evaluate_k()
    assignments = assign_clusters()
    profiles = profile_clusters()
    surrogate = train_surrogate()

    evaluation >> assignments >> [profiles, surrogate]


canopy_segments()
