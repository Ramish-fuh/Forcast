from pathlib import Path

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
RESULTS = ROOT / "results"
FIGURES = ROOT / "figures"
SUBMISSION = ROOT / "Submission"

ZILLOW_URL = (
    "https://files.zillowstatic.com/research/public_csvs/zhvi/"
    "Metro_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv"
)
ZILLOW_INVENTORY_URL = (
    "https://files.zillowstatic.com/research/public_csvs/invt_fs/"
    "Metro_invt_fs_uc_sfrcondo_sm_month.csv"
)
ZILLOW_RENT_URL = (
    "https://files.zillowstatic.com/research/public_csvs/zori/"
    "Metro_zori_uc_sfrcondomfr_sm_month.csv"
)

FRED_SERIES = {
    "mortgage_rate": "MORTGAGE30US",
    "unemployment_rate": "UNRATE",
    "housing_permits": "PERMIT",
    "housing_starts": "HOUST",
    "federal_funds_rate": "FEDFUNDS",
    "cpi": "CPIAUCSL",
    "median_household_income": "MEHOINUSA646N",
    "consumer_sentiment": "UMCSENT",
    "treasury_10y": "GS10",
    "payroll_employment": "PAYEMS",
    "real_disposable_income": "DSPIC96",
    "credit_spread": "BAA10Y",
    "months_supply": "MSACSR",
    "new_home_sales": "HSN1F",
}

# Fixed before model fitting. Zillow's first row is the United States.
METROS = [
    "New York, NY",
    "Los Angeles, CA",
    "Chicago, IL",
    "Dallas, TX",
    "Houston, TX",
    "Washington, DC",
    "Miami, FL",
    "Philadelphia, PA",
    "Atlanta, GA",
    "Phoenix, AZ",
]

HORIZONS = (3, 6, 12)
DOWN_PAYMENT = 0.20
MORTGAGE_TERM_YEARS = 30
MIN_TRAIN_MONTHS = 84

