# Data dictionary

| Field | Meaning | Unit |
|---|---|---|
| `date` | Month represented by the observation | Month start |
| `geography` | United States or selected Zillow metro | Text |
| `home_value` | Zillow Home Value Index for the typical home | Dollars |
| `mortgage_rate` | Average 30-year fixed mortgage rate | Percent |
| `treasury_10y` | Ten-year Treasury constant-maturity yield | Percent |
| `credit_spread` | Baa corporate yield spread over the ten-year Treasury | Percentage points |
| `consumer_sentiment` | University of Michigan consumer sentiment index | Index |
| `median_household_income` | National median household income | Dollars per year |
| `income_anchor_ratio` | Metro 2024 ACS income divided by U.S. 2024 ACS income | Ratio |
| `local_income` | National income history multiplied by the metro anchor | Dollars per year |
| `monthly_payment` | Principal and interest for the representative home | Dollars per month |
| `affordability_burden` | Monthly payment divided by monthly household income | Percent |
| `unemployment_rate` | U.S. unemployment rate | Percent |
| `housing_permits` | Authorized privately owned housing units | Thousands, SAAR |
| `housing_starts` | Privately owned housing starts | Thousands, SAAR |
| `federal_funds_rate` | Effective federal funds rate | Percent |
| `cpi` | Consumer Price Index for all urban consumers | Index |
| `payroll_employment` | Total nonfarm payroll employment | Thousands of jobs |
| `real_disposable_income` | Real disposable personal income | Chained dollars |
| `months_supply` | Months of new-home supply at the current sales pace | Months |
| `new_home_sales` | New one-family houses sold | Thousands, SAAR |
| `rent_index` | Zillow observed rent index | Dollars per month |
| `for_sale_inventory` | Zillow for-sale inventory | Homes |
| `*_growth_12m` | Twelve-month percentage change | Percent |
| `burden_lag*` | Prior affordability burden at the named lag | Percentage points |

`rolling_predictions.csv` contains one row per geography, origin, target date, horizon, and model. `model_metrics.csv` summarizes those predictions. `final_forecasts.csv` contains forecasts from the latest available origin.
