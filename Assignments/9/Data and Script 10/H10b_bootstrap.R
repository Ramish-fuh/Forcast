######################################################################################################
# H10b: Stock Market Bootstrap Simulation + Volatility Cluster 
# By William Yu, UCLA Anderson Forecast
# 11/12/2025
###################################################################################################### 
# install.packages(c("quantmod","dplyr","lubridate","ggplot2","zoo","scales"), Ncpus = 2)
library(quantmod)
library(dplyr)
library(lubridate)
library(ggplot2)
library(zoo)
library(scales)

set.seed(42)

# ---------------------------
# 1) Download ~40 years of monthly total-return data
# ---------------------------
end_date   = Sys.Date()
start_date = end_date %m-% years(40)

get_yahoo = function(ticker) {
  suppressWarnings(try(getSymbols(ticker, src = "yahoo",
                                  from = start_date, to = end_date,
                                  auto.assign = FALSE), silent = TRUE))
}

x = get_yahoo("^SP500TR")  # total return index: Both price changes and dividends 
# And assuming dividends are reinvested in the index.
is_error = inherits(x, "try-error") || is.null(x)

if (is_error) {
  message("Falling back to ^GSPC (price index).") 
  # Only the changes in stock prices of the 500 component companies
  x = get_yahoo("^GSPC")
}

if (inherits(x, "try-error") || is.null(x)) stop("Could not download index data.")

px = Ad(x)
px_m = to.monthly(px, indexAt = "lastof", OHLC = FALSE)

# use log monthly returns
r_m = diff(log(px_m)) %>% na.omit()
colnames(r_m) = "r"

# quick sanity check
summary(as.numeric(r_m))

# --------------------------------------
# Quick CAGR check 1985–latest
# --------------------------------------
cagr = function(x) {
  n_years <- as.numeric(difftime(last(index(x)), first(index(x)), units="days"))/365.25
  (as.numeric(last(x))/as.numeric(first(x)))^(1/n_years) - 1
}

message("CAGR TR (^SP500TR): ", scales::percent(cagr(px), accuracy=0.01))

# --------------------------------------
# Monte Carlo vs Bootstrap Simulation
# --------------------------------------

# Monte Carlo: assume normal distribution
mc_paths = matrix(rnorm(240*1000, mean=mean(r_m), sd=sd(r_m)), 240, 1000)

# Bootstrap: resample actual monthly returns
boot_paths = matrix(sample(as.numeric(r_m), 240*1000, replace=TRUE), 240, 1000)

# Compare quantiles (e.g., worst 1% monthly returns)
quantile(mc_paths, 0.01)
quantile(boot_paths, 0.01)

# ---------------------------
# 2) Builds moving block bootstrap function (monthly)
#    Preserves some serial dependence / volatility clustering seen in history, rather than IID shuffling.
#    Run 10,000 simulated paths for 20 years (monthly)
# ---------------------------
boot_paths_hist = function(r_vec, n_months = 240, n_paths = 10000, block_len = 6, seed = NULL) {
  # r_vec: a numeric vector of historical monthly log returns.
  # length (in months) for each sampled block (e.g., 6); longer = more dependence preserved.
  if (!is.null(seed)) set.seed(seed)
  r_vec = as.numeric(r_vec)
  n_hist = length(r_vec)
  # starting indices for blocks (circular for wrap-around sampling)
  starts = 1:n_hist
  
  # number of blocks needed per path
  n_blocks = ceiling(n_months / block_len)
  
  # storage
  out = matrix(NA_real_, nrow = n_months, ncol = n_paths)
  
  for (p in 1:n_paths) {
    rs = numeric(0)
    # sample starting points for each block
    s_idx = sample(starts, size = n_blocks, replace = TRUE) # replace=T is bootstrap
    for (s in s_idx) {
      idx = s:(s + block_len - 1)
      # circular wrap
      idx = ((idx - 1) %% n_hist) + 1
      rs = c(rs, r_vec[idx])
      if (length(rs) >= n_months) break
    }
    out[, p] = rs[1:n_months]
  }
  out
}

# ---------------------------
# 3) Simulation parameters
# ---------------------------
N_MONTHS      = 20 * 12      # 20 years monthly
N_PATHS       = 10000
BLOCK_LEN     = 6            # 6-month blocks
START_WEALTH  = 100000

# ---------------------------
# 4) Run simulations (historical block bootstrap)
# ---------------------------
sim_R = boot_paths_hist(r_vec = r_m[,1],
                         n_months = N_MONTHS,
                         n_paths  = N_PATHS,
                         block_len = BLOCK_LEN,
                         seed = 123)

# convert returns to wealth paths
sim_growth = exp(apply(sim_R, 2, cumsum))
sim_wealth = START_WEALTH * sim_growth

# terminal wealth distribution
terminal = sim_wealth[N_MONTHS, ]
quantiles = quantile(terminal, probs = c(0.05, 0.10, 0.25, 0.50, 0.75, 0.90, 0.95))
print(round(quantiles, 0))

# ---------------------------
# 5) Stress test: –40% shock in month 1, then bootstrap for the rest
# ---------------------------
shock = log(0.60)  # –40% = multiply by 0.6
sim_R_stress = boot_paths_hist(r_vec = r_m[,1],
                                n_months = N_MONTHS - 1,
                                n_paths  = N_PATHS,
                                block_len = BLOCK_LEN,
                                seed = 456)

sim_R_stress = rbind(rep(shock, N_PATHS), sim_R_stress)
sim_growth_stress = exp(apply(sim_R_stress, 2, cumsum))
sim_wealth_stress = START_WEALTH * sim_growth_stress
terminal_stress = sim_wealth_stress[N_MONTHS, ]
quantiles_stress = quantile(terminal_stress, probs = c(0.05, 0.10, 0.25, 0.50, 0.75, 0.90, 0.95))
print(round(quantiles_stress, 0))

# ---------------------------
# 6) Example visuals (distribution + example paths)
# ---------------------------

# Histogram of terminal wealth (base case)
df_term = data.frame(terminal = terminal)
p1 = ggplot(df_term, aes(x = terminal)) +
  geom_histogram(bins = 300) +
  scale_x_continuous(labels = label_dollar()) +
  labs(title = "20-Year Terminal Wealth (Bootstrap from ~40 Years of S&P 500 History)",
       subtitle = paste0(N_PATHS, " paths, monthly block bootstrap (", BLOCK_LEN, "-month blocks)"),
       x = "Ending portfolio value ($)", y = "Count") +
  theme_minimal(base_size = 12)

print(p1)

# Overlay percentiles
pct_lbl = paste(names(quantiles), label_dollar()(quantiles), collapse = " | ")
message("Base-case percentiles: ", pct_lbl)

# Stress histogram
df_term_s = data.frame(terminal = terminal_stress)
p2 = ggplot(df_term_s, aes(x = terminal)) +
  geom_histogram(bins = 80) +
  scale_x_continuous(labels = label_dollar()) +
  labs(title = "Stress Test: –40% Shock in Month 1",
       subtitle = paste0(N_PATHS, " paths; remaining months bootstrapped"),
       x = "Ending portfolio value ($)", y = "Count") +
  theme_minimal(base_size = 12)

print(p2)

# Sample a few paths vs median
k = 30
sample_idx = sample(1:N_PATHS, k)

# Take the sampled wealth matrix (240 x k) and prepend month-0 wealth
sample_mat = sim_wealth[, sample_idx, drop = FALSE]            # 240 x k
sample_mat_with0 = rbind(rep(START_WEALTH, k), sample_mat)     # 241 x k

# Long dataframe for ggplot
df_paths = data.frame(month = 0:N_MONTHS, sample_mat_with0) |>
  tidyr::pivot_longer(-month, names_to = "series", values_to = "wealth")

# Median path (add month 0)
median_path = apply(sim_wealth, 1, median)
df_median = data.frame(month = 0:N_MONTHS,
                        wealth = c(START_WEALTH, median_path))

p3 = ggplot() +
  geom_line(data = df_paths, aes(x = month, y = wealth, group = series), alpha = 0.25) +
  geom_line(data = df_median, aes(x = month, y = wealth), linewidth = 1.1) +
  scale_y_continuous(labels = scales::label_dollar()) +
  labs(title = "Sample Simulated Wealth Paths (Base Case) with Median",
       x = "Month", y = "Wealth ($)") +
  theme_minimal(base_size = 12)

print(p3)

# ---------------------------
# 7) Quick summary table
# ---------------------------
summ = tibble::tibble(
  Scenario = c("Base", "Stress (-40% in month 1)"),
  P05 = c(quantiles[1], quantiles_stress[1]),
  P25 = c(quantiles[3], quantiles_stress[3]),
  P50 = c(quantiles[4], quantiles_stress[4]),
  P75 = c(quantiles[5], quantiles_stress[5]),
  P95 = c(quantiles[7], quantiles_stress[7])
)

print(dplyr::mutate(summ, dplyr::across(-Scenario, round, 0)))

# ---------------------------
# 8) Compute VaR/ES from a vector of losses (positive = loss)
# ---------------------------

risk_stats <- function(loss, cl = 0.95) {
  VaR <- as.numeric(quantile(loss, cl, na.rm = TRUE, type = 7))
  ES  <- mean(loss[loss >= VaR], na.rm = TRUE)
  list(VaR = VaR, ES = ES)
}

# ---------- 1) 1-month VaR/ES (historical) ----------
# r_m are log returns; convert to simple returns
r1m = exp(as.numeric(r_m)) - 1
# Define losses = -returns
loss_1m = -r1m

one_month_95 = risk_stats(loss_1m, 0.95)
one_month_99 = risk_stats(loss_1m, 0.99)

cat("\n[Historical 1-month]\n")
cat("VaR95:", scales::percent(one_month_95$VaR), 
    " ES95:", scales::percent(one_month_95$ES), "\n")
cat("VaR99:", scales::percent(one_month_99$VaR), 
    " ES99:", scales::percent(one_month_99$ES), "\n")

# Dollar VaR/ES for current starting wealth
cat("Dollar VaR95 (1m):", scales::dollar(START_WEALTH * one_month_95$VaR), 
    " | ES95:", scales::dollar(START_WEALTH * one_month_95$ES), "\n")
cat("Dollar VaR99 (1m):", scales::dollar(START_WEALTH * one_month_99$VaR), 
    " | ES99:", scales::dollar(START_WEALTH * one_month_99$ES), "\n")

# ---------- 2) 12-month VaR/ES (historical, overlapping windows) ----------
k = 12
# rolling 12m log-return sum -> convert to simple return
r12m_log = zoo::rollapply(as.numeric(r_m), width = k, by = 1, align = "right", FUN = sum, na.rm = TRUE)
r12m = exp(r12m_log) - 1
loss_12m = -r12m

twelve_month_95 = risk_stats(loss_12m, 0.95)
twelve_month_99 = risk_stats(loss_12m, 0.99)

cat("\n[Historical 12-month]\n")
cat("VaR95:", scales::percent(twelve_month_95$VaR), 
    " ES95:", scales::percent(twelve_month_95$ES), "\n")
cat("VaR99:", scales::percent(twelve_month_99$VaR), 
    " ES99:", scales::percent(twelve_month_99$ES), "\n")

cat("Dollar VaR95 (12m):", scales::dollar(START_WEALTH * twelve_month_95$VaR), 
    " | ES95:", scales::dollar(START_WEALTH * twelve_month_95$ES), "\n")
cat("Dollar VaR99 (12m):", scales::dollar(START_WEALTH * twelve_month_99$VaR), 
    " | ES99:", scales::dollar(START_WEALTH * twelve_month_99$ES), "\n")