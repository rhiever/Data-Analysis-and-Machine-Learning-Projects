"""
ACV Decline Analysis for Tableau
Framework: Decomposition → Segmentation → Modeling
"""

import pandas as pd
import numpy as np
from sklearn.tree import DecisionTreeRegressor, export_text
from sklearn.preprocessing import LabelEncoder

# =============================================================================
# 0. SAMPLE DATA — replace with your actual data
# =============================================================================

df = pd.DataFrame({
    'account_id':        ['A001','A001','A001','A002','A002','A002','A003','A003',
                          'A004','A004','A005','A006','A006','A007','A008','A008',
                          'A009','A010','A010','A011'],
    'period':            ['FY23Q1','FY24Q1','FY25Q1','FY23Q1','FY24Q1','FY25Q1',
                          'FY23Q1','FY24Q1','FY24Q1','FY25Q1','FY23Q1','FY24Q1',
                          'FY25Q1','FY25Q1','FY23Q1','FY24Q1','FY25Q1','FY24Q1',
                          'FY25Q1','FY25Q1'],
    'segment':           ['Enterprise','Enterprise','Enterprise','SMB','SMB','SMB',
                          'Enterprise','Enterprise','Commercial','Commercial',
                          'SMB','Commercial','Commercial','Enterprise','Enterprise',
                          'Enterprise','SMB','Commercial','Commercial','SMB'],
    'industry':          ['Tech','Tech','Tech','Retail','Retail','Retail',
                          'Finance','Finance','Healthcare','Healthcare',
                          'Retail','Tech','Tech','Finance','Tech','Tech',
                          'Retail','Healthcare','Healthcare','Tech'],
    'geo':               ['NA','NA','NA','EMEA','EMEA','EMEA','NA','NA',
                          'APAC','APAC','EMEA','NA','NA','EMEA','NA','NA',
                          'NA','APAC','APAC','EMEA'],
    'sku':               ['Creator','Creator','Creator','Viewer','Viewer','Viewer',
                          'Creator','Creator','Explorer','Explorer',
                          'Viewer','Explorer','Explorer','Creator','Creator',
                          'Creator','Viewer','Explorer','Explorer','Viewer'],
    'transaction_type':  ['new','renewal','contraction','new','renewal','churn',
                          'new','churn','new','renewal',
                          'new','new','renewal','new','new',
                          'churn','new','new','contraction','new'],
    'acv':               [120000,110000,80000,15000,14000,14000,
                          200000,200000,45000,43000,
                          12000,50000,48000,180000,150000,
                          150000,10000,40000,30000,11000],
    'seats':             [50,50,35,30,30,30,80,80,20,20,
                          25,25,25,70,60,60,20,18,15,22],
    'acv_per_seat':      [2400,2200,2286,500,467,467,2500,2500,2250,2150,
                          480,2000,1920,2571,2500,2500,500,2222,2000,500],
    'account_tenure':    [0,4,8,0,4,8,0,4,0,4,
                          0,0,4,0,0,4,0,0,4,0],
    'cohort':            ['FY23','FY23','FY23','FY23','FY23','FY23',
                          'FY23','FY23','FY24','FY24',
                          'FY23','FY24','FY24','FY25','FY23','FY23',
                          'FY25','FY24','FY24','FY25'],
    'prior_period_acv':  [0,120000,110000,0,15000,14000,
                          0,200000,0,45000,
                          0,0,50000,0,0,150000,
                          0,0,40000,0],
})

# Derive fiscal year from period
df['fiscal_year'] = df['period'].str[:4]

print("Data shape:", df.shape)
print("Periods:", df['fiscal_year'].unique())
print("Transaction types:", df['transaction_type'].unique())
print()

# =============================================================================
# 1. WATERFALL DECOMPOSITION — where is the decline coming from?
# =============================================================================

print("=" * 70)
print("STEP 1: ACV WATERFALL DECOMPOSITION")
print("=" * 70)

waterfall = (
    df.groupby(['fiscal_year', 'transaction_type'])['acv']
    .sum()
    .unstack(fill_value=0)
)

# Churn and contraction are losses — make them negative for the waterfall
loss_types = ['churn', 'contraction']
gain_types = ['new', 'expansion', 'renewal']

for col in loss_types:
    if col in waterfall.columns:
        waterfall[col] = -waterfall[col]

# Net ACV per year
waterfall['net_acv'] = waterfall.sum(axis=1)

print("\nACV Waterfall by Fiscal Year:")
print(waterfall.to_string())
print()

# Year-over-year change
if len(waterfall) > 1:
    print("YoY Net ACV Change:")
    yoy = waterfall['net_acv'].diff()
    print(yoy.dropna().to_string())
    print()

# =============================================================================
# 2. VOLUME vs PRICE DECOMPOSITION — fewer deals or smaller deals?
# =============================================================================

print("=" * 70)
print("STEP 2: VOLUME vs PRICE (DEAL COUNT x AVG DEAL SIZE)")
print("=" * 70)

vol_price = df.groupby(['fiscal_year', 'transaction_type']).agg(
    deal_count=('acv', 'count'),
    total_acv=('acv', 'sum'),
    avg_deal_size=('acv', 'mean'),
    avg_seats=('seats', 'mean'),
    avg_acv_per_seat=('acv_per_seat', 'mean'),
).round(0)

print("\nVolume and Price by Year and Transaction Type:")
print(vol_price.to_string())
print()

# Focus on new logos
new_only = df[df['transaction_type'] == 'new']
new_summary = new_only.groupby('fiscal_year').agg(
    new_deal_count=('acv', 'count'),
    total_new_acv=('acv', 'sum'),
    avg_new_deal_size=('acv', 'mean'),
).round(0)

print("New Logo Trend:")
print(new_summary.to_string())
print()

# =============================================================================
# 3. SEGMENTED ANALYSIS — where is the decline concentrated?
# =============================================================================

print("=" * 70)
print("STEP 3: SEGMENTED ANALYSIS")
print("=" * 70)


def segment_summary(df, group_col):
    """Summarize ACV by a segment dimension across fiscal years."""
    summary = df.groupby(['fiscal_year', group_col]).agg(
        total_acv=('acv', 'sum'),
        deal_count=('acv', 'count'),
        avg_deal_size=('acv', 'mean'),
    ).round(0)
    return summary


# By Segment
print("\n--- By Segment ---")
print(segment_summary(df, 'segment').to_string())

# By Geo
print("\n--- By Geo ---")
print(segment_summary(df, 'geo').to_string())

# By Industry
print("\n--- By Industry ---")
print(segment_summary(df, 'industry').to_string())

# By SKU
print("\n--- By SKU ---")
print(segment_summary(df, 'sku').to_string())

# Mix shift detection (Simpson's Paradox check)
print("\n--- Mix Shift: Segment Share of Deals ---")
mix = (
    df.groupby(['fiscal_year', 'segment'])['acv']
    .count()
    .unstack(fill_value=0)
)
mix_pct = mix.div(mix.sum(axis=1), axis=0).round(3) * 100
print(mix_pct.to_string())
print()

# =============================================================================
# 4. COHORT ANALYSIS — are newer cohorts weaker or older cohorts churning?
# =============================================================================

print("=" * 70)
print("STEP 4: COHORT ANALYSIS")
print("=" * 70)

# Cohort ACV over time
cohort_trend = df.groupby(['cohort', 'fiscal_year']).agg(
    total_acv=('acv', 'sum'),
    account_count=('account_id', 'nunique'),
    avg_acv_per_account=('acv', 'mean'),
).round(0)

print("\nCohort Performance Over Time:")
print(cohort_trend.to_string())
print()

# Retention: for each cohort, what % of initial ACV is retained in later years?
cohort_pivot = df.groupby(['cohort', 'fiscal_year'])['acv'].sum().unstack(fill_value=0)
print("Cohort ACV Pivot (rows=cohort, cols=fiscal_year):")
print(cohort_pivot.to_string())

# Retention rate relative to first year
first_year_acv = cohort_pivot.apply(
    lambda row: row[row != 0].iloc[0] if (row != 0).any() else 0, axis=1
)
retention = cohort_pivot.div(first_year_acv, axis=0).round(3) * 100
print("\nRetention Rate (% of initial cohort ACV):")
print(retention.to_string())
print()

# =============================================================================
# 5. STATISTICAL DRIVERS — quantify feature importance on ACV change
# =============================================================================

print("=" * 70)
print("STEP 5: STATISTICAL DRIVERS ANALYSIS")
print("=" * 70)

# 5a. Regression: what features predict ACV amount?
print("\n--- Decision Tree: Features predicting ACV ---")

feature_cols = ['segment', 'industry', 'geo', 'sku', 'transaction_type', 'fiscal_year']
encoders = {}
df_model = df.copy()

for col in feature_cols:
    le = LabelEncoder()
    df_model[col + '_enc'] = le.fit_transform(df_model[col])
    encoders[col] = le

X = df_model[[c + '_enc' for c in feature_cols]]
y = df_model['acv']

tree = DecisionTreeRegressor(max_depth=3, min_samples_leaf=2, random_state=42)
tree.fit(X, y)

# Feature importance
importance = pd.Series(
    tree.feature_importances_,
    index=feature_cols
).sort_values(ascending=False)

print("\nFeature Importance (predicting ACV):")
for feat, imp in importance.items():
    bar = "#" * int(imp * 50)
    print(f"  {feat:<20s} {imp:.3f}  {bar}")

print("\nDecision Tree Rules:")
print(export_text(tree, feature_names=feature_cols, max_depth=3))

# 5b. Account-level ACV change analysis
print("\n--- Account-Level ACV Change ---")

# Compute per-account ACV change between periods
account_year_acv = df.groupby(['account_id', 'fiscal_year']).agg(
    total_acv=('acv', 'sum'),
    segment=('segment', 'first'),
    industry=('industry', 'first'),
    geo=('geo', 'first'),
    sku=('sku', 'first'),
    transaction_type=('transaction_type', 'first'),
).reset_index()

# Pivot to get ACV per year per account
acv_pivot = account_year_acv.pivot_table(
    index='account_id', columns='fiscal_year', values='total_acv', fill_value=0
)

years = sorted(acv_pivot.columns)
if len(years) >= 2:
    acv_pivot['acv_change'] = acv_pivot[years[-1]] - acv_pivot[years[0]]

    # Merge back account attributes
    account_attrs = (
        df.groupby('account_id')[['segment', 'industry', 'geo', 'sku']]
        .first()
    )
    acv_change_df = acv_pivot[['acv_change']].join(account_attrs)

    print(f"\nACV Change ({years[0]} → {years[-1]}) by Account:")
    print(acv_change_df.sort_values('acv_change').to_string())

    print(f"\nACV Change by Segment:")
    print(acv_change_df.groupby('segment')['acv_change'].agg(['sum', 'mean', 'count']).round(0).to_string())

    print(f"\nACV Change by Geo:")
    print(acv_change_df.groupby('geo')['acv_change'].agg(['sum', 'mean', 'count']).round(0).to_string())

    print(f"\nACV Change by Industry:")
    print(acv_change_df.groupby('industry')['acv_change'].agg(['sum', 'mean', 'count']).round(0).to_string())

print()

# =============================================================================
# SUMMARY
# =============================================================================

print("=" * 70)
print("SUMMARY: KEY DIAGNOSTICS TO INVESTIGATE")
print("=" * 70)
print("""
1. WATERFALL: Which component (new/expansion/churn/contraction) drives the decline?
2. VOLUME vs PRICE: Is it fewer deals or smaller deals (or both)?
3. SEGMENTS: Is the decline broad-based or concentrated in specific segments/geos/SKUs?
4. COHORTS: Are newer cohorts landing smaller, or are older cohorts churning faster?
5. DRIVERS: Which features (segment, geo, sku, etc.) best explain ACV variation?

Next steps:
- Replace sample data with actual Tableau ACV data
- Add time-series forecasting if you need projections
- Build dashboards on the waterfall and cohort views
- Deep-dive into the top 1-2 drivers identified above
""")
