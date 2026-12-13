import csv
csv.field_size_limit(10**7)
BASELINE = 2924
SIZES = [5000, 10000, 20000]
pool = []
with open("expansion_pool.csv") as f:
    r = csv.reader(f); next(r)
    for row in r:
        if row: pool.append(row[0])
print(f"pool available: {len(pool)}")
for N in SIZES:
    n_extra = N - BASELINE
    if n_extra > len(pool):
        print(f"SKIP {N}: need {n_extra}, have {len(pool)}"); continue
    with open(f"extra_{N}.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["chunk","source"])
        for c in pool[:n_extra]: w.writerow([c, "github_clean"])
    print(f"extra_{N}.csv: +{n_extra} modules (total KB ~{N})")
