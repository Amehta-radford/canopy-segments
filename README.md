# Canopy Customer Segments

Pipeline that groups Canopy customers by purchasing behavior with k-means, describes each group, and explains the groups with a shallow decision tree. Apache Airflow orchestrates the pipeline in a GitHub Codespace.

## Repository

| Path | Contents |
|---|---|
| `data/canopy_customers.csv` | 1,500 customers, 7 prepared features |
| `src/segments.py` | Functions for scaling, clustering, profiles, and the surrogate tree |
| `dags/canopy_segments.py` | Airflow DAG |
| `notebooks/development.ipynb` | Environment check, function tests, and experiments |
| `output/` | Files the DAG writes |
| `docs/graph_view.png` | Screenshot of a successful run in the Graph view |
| `tools/package_submission.py` | Creates the submission zip |

## Start

1. Open a codespace on this repository: **Code > Codespaces > Create codespace on main**. The first build installs Airflow and Jupyter and takes several minutes.
2. Open `notebooks/development.ipynb` and run **Step 0: Verify the Environment**.
3. To run the pipeline, start Airflow with `bash start_airflow.sh`, open port 8080 from the **Ports** tab, unpause **canopy_segments**, and trigger the DAG.

## Submit

Commit and push all work, then run `python tools/package_submission.py` and submit `canopy_segments_submission.zip` with the repository link.

---

## Results

The results below are from the completed development notebook and should be verified against the generated Airflow output files before submission.

### Number of Clusters

Chosen k: **5**

| k | Average distance to center | Silhouette score |
|---:|---:|---:|
| 4 | 0.3151 | 0.4445 |
| 5 | 0.2572 | 0.5052 |
| 6 | 0.2501 | 0.4311 |
| 7 | 0.2449 | 0.3818 |

The average distance decreased by approximately 18.4% from four to five clusters, with much smaller improvements beyond five. The silhouette score also peaked at five clusters, indicating better separation than the other tested configurations. Five clusters provide Marketing with distinct, manageable groups representing specialized, discount-oriented, loyal, dormant, and new customers.

### Cluster Descriptions

| Cluster | Customers | Description | Proposed name |
|---|---:|---|---|
| 0 | 299 | Purchases from 1.05 categories on average, with 5.94 orders per year, $69.88 average order value, and the highest return rate (25%). | Specialized Shoppers |
| 1 | 348 | Places 8.93 orders per year, has the lowest average order value ($34.89), and the highest discount share (75%). | Bargain Hunters |
| 2 | 300 | Has the highest purchase frequency (13.92 orders/year), average order value ($96.78), category diversity (6.06), and tenure (48.33 months), with a 4% return rate. | High-Value Loyalists |
| 3 | 298 | Has not ordered in 307.76 days on average and places only 2.02 orders per year. | Dormant Customers |
| 4 | 255 | Has an average tenure of 3.41 months, with 15.99 days since the last order and a 5% return rate. | New Customers |

The proposed names reflect the observed averages and are subject to Marketing approval.

### Surrogate Tree

Chosen depth: **4**

| Maximum depth | Agreement | Leaves | Correct assignments | Mismatches |
|---:|---:|---:|---:|---:|
| 3 | 82.20% | 8 | 1,233 | 267 |
| 4 | 98.33% | 13 | 1,475 | 25 |

Depth four improves agreement by 16.13 percentage points and correctly reproduces 242 additional customer assignments. Although it adds five leaves, each customer follows at most four decisions, keeping the rules reasonably readable. The improvement justifies the added complexity. Agreement measures reproduction of k-means assignments on the existing dataset, not performance on unseen customers.

### Tree Rules Compared with the Profiles

The tree uses discount share, days since last order, return rate, tenure months, average order value, and orders per year. It does not use categories purchased, although k-means uses all seven features.

The rules generally agree with the profiles. The root split uses discount share (approximately 0.57), helping identify Bargain Hunters, whose average discount share is 0.75. Recency helps identify Dormant Customers, whose average time since the last order is 307.76 days. Return rate and tenure help distinguish Specialized Shoppers, High-Value Loyalists, and New Customers. For example, among customers with discount share at most approximately 0.57, recency at most 112.5 days, and return rate at most approximately 0.11, the tree separates New Customers from High-Value Loyalists at nine months of tenure. These thresholds are conditional rules, not universal segment definitions.

The tree disagrees with k-means for 25 customers:

| K-means cluster | Tree prediction | Count | Customer IDs |
|---|---|---:|---|
| 0 | 2 | 6 | C10025, C10052, C10363, C10662, C10907, C10926 |
| 0 | 3 | 1 | C11159 |
| 0 | 4 | 3 | C10630, C11112, C11311 |
| 1 | 2 | 12 | C10075, C10144, C10208, C10350, C10413, C10502, C10626, C10783, C11085, C11141, C11214, C11278 |
| 4 | 0 | 1 | C11494 |
| 4 | 2 | 2 | C10608, C10779 |

The most common disagreement is Bargain Hunters classified as High-Value Loyalists (12 customers). For example, C10075 has a discount share of 0.54 and a return rate of zero, placing it on the low-discount, low-return branch. C10025 purchases from only one category, but the tree does not use category diversity and assigns it to High-Value Loyalists. C10630 has only one month of tenure and is assigned to New Customers, while C11159 has not ordered in 148 days and is assigned to Dormant Customers. These examples illustrate how individual tree thresholds can disagree with k-means, which considers all seven scaled features simultaneously.

### Effect of Feature Scaling

MinMaxScaler places all seven features on a common zero-to-one scale. Without scaling, larger numerical ranges such as recency and order value can dominate Euclidean distances. The largest unscaled cluster contains 593 customers, compared with 348 for the scaled model. The unscaled model also separates inactive customers into two groups with average recency of 376.92 and 253.76 days. The scaled model produces more balanced groups reflecting multiple aspects of purchasing behavior. The Adjusted Rand Index of 0.5231 confirms that the assignments differ substantially between the two approaches.
