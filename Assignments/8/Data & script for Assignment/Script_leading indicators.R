######################################################################################################
# Programs for Report: What Small Businesses Tell Us about the Economy That Wall Street Can't
# https://www.godaddy.com/research/wp-content/uploads/2026/02/GoDaddy-UCLA_What-Small-Businesses-Tell-Us-About-the-Economy-That-Wall-Street-Cant_20260220.pdf
# By William Yu, UCLA Anderson Forecast
# 3/25/2026
###################################################################################################### 
library(forecast)
library(tseries)
library(xts)
library(fredr)
library(quantmod)
library(dplyr)
library(zoo)
library(dynlm)
library(sandwich)
library(lmtest)
library(vars)
library(ggplot2)
library(tidyr)
library(readxl)   

# You need to get an Fred API key first -- https://fred.stlouisfed.org/docs/api/api_key.html
fredr_set_key("XXX")

start_date = as.Date("1990-01-01")
end_date   = Sys.Date()

############################################################
## 1. Get S&P 500 data (daily) and convert to quarterly returns
############################################################
spx = getSymbols("^GSPC",
                 src   = "yahoo",
                 from  = start_date,
                 to    = end_date,
                 auto.assign = FALSE)

spx_ad = Ad(spx)

spx_q = to.quarterly(spx_ad, OHLC = FALSE, indexAt = "lastof")
spx_ret = 100 * diff(log(spx_q))
colnames(spx_ret) = "spx_ret"

spx_q_avg = apply.quarterly(spx_ad, mean)
colnames(spx_q_avg) = "spx_avg"
spx_ret_avg = 100 * diff(log(spx_q_avg))
colnames(spx_ret_avg) = "spx_ret_avg"

spx_tr = Ad(getSymbols("^SP500TR", auto.assign = FALSE,
                       from = start_date, to = end_date))
spx_tr_q = to.quarterly(spx_tr, OHLC = FALSE, indexAt = "lastof")
spx_ret_total = 100 * diff(log(spx_tr_q))
colnames(spx_ret_total) = "spx_ret_total"

############################################################
## 2. Get macro data from FRED (real GDP, nonfarm payrolls)
############################################################
# Real GDP, chained 2017 dollars, quarterly (GDPC1)
gdp_df = fredr(
  series_id          = "GDPC1",
  observation_start  = start_date
)
gdp_xts = xts(gdp_df$value, order.by = gdp_df$date)
colnames(gdp_xts) = "gdp"

gdp_g = 100 * diff(log(gdp_xts))
colnames(gdp_g) = "gdp_g"

# Total nonfarm payrolls, monthly (PAYEMS)
emp_df = fredr(
  series_id          = "PAYEMS",
  observation_start  = start_date
)
emp_xts_m = xts(emp_df$value, order.by = emp_df$date)
colnames(emp_xts_m) = "emp"

# Convert to quarterly level (use last month of each quarter)
emp_xts_q = apply.quarterly(emp_xts_m, last)

emp_g = 100 * diff(log(emp_xts_q))
colnames(emp_g) = "emp_g"

############################################################
## 3. NEW: PCE (monthly) -> quarterly growth; Unemployment rate -> quarterly average level
############################################################
# Personal Consumption Expenditures (PCE), monthly, SAAR current dollars (PCE)
pce_df = fredr(
  series_id          = "PCE",
  observation_start  = start_date
)
pce_xts_m = xts(pce_df$value, order.by = pce_df$date)
colnames(pce_xts_m) = "pce"

# Convert to quarterly level aligned to quarter-end (use last month of quarter)
pce_xts_q = to.quarterly(pce_xts_m, OHLC = FALSE, indexAt = "lastof")

# Quarterly PCE growth (percent, log diff)
pce_g = 100 * diff(log(pce_xts_q))
colnames(pce_g) = "pce_g"

# Unemployment Rate (UNRATE), monthly, percent
unrate_df = fredr(
  series_id          = "UNRATE",
  observation_start  = start_date
)
unrate_xts_m = xts(unrate_df$value, order.by = unrate_df$date)
colnames(unrate_xts_m) = "unrate"

# Convert to quarterly average level (keep in percent level units)
unrate_q = apply.quarterly(unrate_xts_m, mean)
colnames(unrate_q) = "unrate_q"

############################################################
## 4. Import CPI and calculate Real Stock Returns (INDEX FIX APPLIED)
############################################################
cpi_df = fredr(
  series_id          = "CPIAUCSL",
  observation_start  = start_date
)

cpi_xts_m = xts(cpi_df$value, order.by = cpi_df$date)
colnames(cpi_xts_m) = "cpi"

cpi_xts_q = to.quarterly(cpi_xts_m, OHLC = FALSE, indexAt = "lastof")

inflation = 100 * diff(log(cpi_xts_q))
colnames(inflation) = "inflation"

temp_merge_1 = merge(spx_ret, inflation, all = FALSE)
spx_ret_real = temp_merge_1$spx_ret - temp_merge_1$inflation
colnames(spx_ret_real) = "spx_ret_real"

temp_merge_2 = merge(spx_ret_avg, inflation, all = FALSE)
spx_ret_avg_real = temp_merge_2$spx_ret_avg - temp_merge_2$inflation
colnames(spx_ret_avg_real) = "spx_ret_avg_real"

temp_merge_3 = merge(spx_ret_total, inflation, all = FALSE)
spx_ret_total_real = temp_merge_3$spx_ret_total - temp_merge_3$inflation
colnames(spx_ret_total_real) = "spx_ret_total_real"

############################################################
## 5. Put everything on a common quarterly index
############################################################
index(spx_ret)           = as.yearqtr(index(spx_ret))
index(spx_ret_avg)       = as.yearqtr(index(spx_ret_avg))
index(spx_ret_total)     = as.yearqtr(index(spx_ret_total))
index(spx_ret_real)      = as.yearqtr(index(spx_ret_real))
index(spx_ret_avg_real)  = as.yearqtr(index(spx_ret_avg_real))
index(spx_ret_total_real)= as.yearqtr(index(spx_ret_total_real))

index(gdp_g)     = as.yearqtr(index(gdp_g))
index(emp_g)     = as.yearqtr(index(emp_g))
index(inflation) = as.yearqtr(index(inflation))

index(pce_g)     = as.yearqtr(index(pce_g))
index(unrate_q)  = as.yearqtr(index(unrate_q))

# Merge and drop rows with any NA
data_q = na.omit(merge(
  spx_ret, spx_ret_avg, spx_ret_total,
  spx_ret_real, spx_ret_avg_real, spx_ret_total_real,
  inflation,
  gdp_g, emp_g,
  pce_g, unrate_q
))

df_q = data.frame(
  date_q = index(data_q),
  coredata(data_q)
)

str(df_q)

z = zoo(
  df_q[, c("spx_ret", "spx_ret_avg","spx_ret_total",
           "spx_ret_real", "spx_ret_avg_real", "spx_ret_total_real",
           "inflation",
           "gdp_g", "emp_g",
           "pce_g", "unrate_q")],
  order.by = df_q$date_q
)

############################################################
## 6. Adding a new variable -- establishment birth from excel file
############################################################
birth_path <- "C:/Users/wiyu/Box/GoDaddy/Y2025_research/Data/est_births.xlsx"
birth_wide <- read_excel(
  path  = birth_path,
  sheet = "BLS Data Series",
  skip  = 15
) %>%
  dplyr::select(Year, Qtr1, Qtr2, Qtr3, Qtr4) %>%
  mutate(across(everything(), ~ na_if(as.character(.), ""))) %>%  # turn "" into NA
  mutate(across(everything(), as.numeric))                        # make numeric

# Reshape to long quarterly format + build yearqtr index
birth_long <- birth_wide %>%
  pivot_longer(cols = starts_with("Qtr"),
               names_to = "qtr",
               values_to = "births") %>%
  mutate(
    qtr_num = as.integer(gsub("Qtr", "", qtr)),
    date_q  = as.yearqtr(paste(Year, qtr_num), format = "%Y %q")
  ) %>%
  arrange(date_q) %>%
  dplyr::select(date_q, births)

# Make a zoo series of the LEVELS
births_lvl <- zoo(matrix(birth_long$births, ncol = 1), order.by = birth_long$date_q)
colnames(births_lvl) <- "births_lvl"

## --- B) Compute quarterly growth rate (percent log-diff) ---
births_g <- 100 * diff(log(births_lvl))
colnames(births_g) <- "births_g"

## --- C) Merge into your existing quarterly zoo object z (common dates only) ---
# (z already uses yearqtr index)
z2 <- merge(z, births_g, all = FALSE)

############################################################
## 6. Visualization
############################################################
# Dual-axis plot (base R, no rescaling tricks)
# 1) Select series
plot_z <- z[, c("spx_ret_real", "gdp_g", "pce_g", "emp_g")]

# 2) Rename for legend
colnames(plot_z) <- c("Real stock returns", "GDP growth", "PCE growth", "Job growth")

# 3) Extract series
ret  <- plot_z[, "Real stock returns"]
gdp  <- plot_z[, "GDP growth"]
pce  <- plot_z[, "PCE growth"]
jobs <- plot_z[, "Job growth"]

par(mar = c(5, 4, 4, 6)) # bottom, left, top, right
# 4) Plot real stock returns (LEFT axis)
plot(
  ret,
  type = "l",
  col  = "black",
  lwd  = 2.5,
  xlab = "",   # suppress default x-axis label
  ylab = "Real stock returns (%)"
)

mtext(
  "Figure 1. Stock Returns and Macroeconomic Series Growth",
  side = 3, # top
  line = 1, # distance from plot
  adj = 0, # left aligned
  cex = 1.2, # title size
  font = 2 # bold (optional)
)

# Custom x-axis label: smaller, left-aligned, gray
mtext(
  "Sources: BEA, BLS, and Yahoo Finance",
  side = 1,
  line = 2.3,
  adj  = 0,        # left aligned
  cex  = 0.8,      # smaller font
  col  = "gray50"
)

# 5) Add macro series using RIGHT axis
par(new = TRUE)

plot(
  gdp,
  type = "l",
  col  = "blue",
  lwd  = 2,
  lty  = 2,
  axes = FALSE,
  xlab = "",
  ylab = "",
  ylim = c(-5, 5))

lines(pce,  col = "darkgreen", lwd = 2, lty = 3)
lines(jobs, col = "red",       lwd = 2, lty = 4)

# 6) Right y-axis (must match ylim)
axis(side = 4, at = seq(-5, 5, by = 1))
mtext("Macroeconomic series growth (%)", side = 4, line = 3)

# 7) Legend
legend(
  "bottomleft",
  legend = colnames(plot_z),
  col    = c("black", "blue", "darkgreen", "red"),
  lty    = c(1, 2, 3, 4),
  lwd    = c(2.5, 2, 2, 2),
  cex    = 0.65,   # <-- shrink legend
  bty    = "n"
)

############################################################
## 7. Regressions
############################################################
##
## Dynamic regression: DV--GDP growth
nrow(z); z
model01 = dynlm(gdp_g ~ L(spx_ret_avg_real, 0:4) + L(gdp_g, 1:4),  data = z)
summary(model01) # R2=0.27
coeftest(model01, vcov = NeweyWest(model01, prewhite = FALSE, adjust = TRUE))

mod_ardl = dynlm(gdp_g ~ L(gdp_g, 1:4),  data = z)
summary(mod_ardl) # R2=0.03
coeftest(mod_ardl, vcov = NeweyWest(mod_ardl, prewhite = FALSE, adjust = TRUE))

# Dynamic regression: DV--GDP growth
mod_ardl = dynlm(gdp_g ~ L(spx_ret_avg_real, 0:4),  data = z)
summary(mod_ardl) # R2=0.19
coeftest(mod_ardl, vcov = NeweyWest(mod_ardl, prewhite = FALSE, adjust = TRUE))

mod_ardl = dynlm(gdp_g ~ spx_ret_avg_real,  data = z)
summary(mod_ardl) # 
coeftest(mod_ardl, vcov = NeweyWest(mod_ardl, prewhite = FALSE, adjust = TRUE))

# Dynamic regression: DV -- Nonfarm payroll job growth
model03 = dynlm(emp_g ~ L(spx_ret_avg_real, 0:4) + L(emp_g, 1:4), data = z)
summary(model03) # R2=0.19
coeftest(model03, vcov = NeweyWest(model03, prewhite = FALSE, adjust = TRUE))

mod_ardl = dynlm(emp_g ~ L(emp_g, 1:4), data = z)
summary(mod_ardl) # R2=0.02
coeftest(mod_ardl, vcov = NeweyWest(mod_ardl, prewhite = FALSE, adjust = TRUE))

mod_ardl = dynlm(emp_g ~ L(spx_ret_avg_real, 0:4), data = z)
summary(mod_ardl)
coeftest(mod_ardl, vcov = NeweyWest(mod_ardl, prewhite = FALSE, adjust = TRUE))

mod_ardl = dynlm(emp_g ~ spx_ret_avg_real, data = z)
summary(mod_ardl)
coeftest(mod_ardl, vcov = NeweyWest(mod_ardl, prewhite = FALSE, adjust = TRUE))

# Correlation between GDP and job growth
mod_ardl = dynlm(emp_g ~ L(gdp_g, 0:4) + L(emp_g, 1:4), data = z)
summary(mod_ardl) # R2=0.86
coeftest(mod_ardl, vcov = NeweyWest(mod_ardl, prewhite = FALSE, adjust = TRUE))

mod_ardl = dynlm(emp_g ~ L(emp_g, 1:4), data = z)
summary(mod_ardl) # R2=0.02
coeftest(mod_ardl, vcov = NeweyWest(mod_ardl, prewhite = FALSE, adjust = TRUE))

mod_ardl = dynlm(emp_g ~ L(gdp_g, 0:4), data = z)
summary(mod_ardl) # R2=0.83
coeftest(mod_ardl, vcov = NeweyWest(mod_ardl, prewhite = FALSE, adjust = TRUE))

##
## Dynamic regression: DV--PCE growth
mod_ardl = dynlm(pce_g ~ L(spx_ret_avg_real, 0:4) + L(pce_g, 1:4),  data = z)
summary(mod_ardl) #R2=0.3
coeftest(mod_ardl, vcov = NeweyWest(mod_ardl, prewhite = FALSE, adjust = TRUE))

mod_ardl = dynlm(pce_g ~ L(pce_g, 1:4),  data = z)
summary(mod_ardl) #R2=0.14
coeftest(mod_ardl, vcov = NeweyWest(mod_ardl, prewhite = FALSE, adjust = TRUE))

## Dynamic regression: DV--Unemployment rates
model04 = dynlm(unrate_q ~ L(spx_ret_avg_real, 0:4) + L(unrate_q, 1:4),  data = z)
summary(model04)
coeftest(model04, vcov = NeweyWest(model04, prewhite = FALSE, adjust = TRUE))

mod_ardl = dynlm(unrate_q ~ L(unrate_q, 1:4),  data = z)
summary(mod_ardl)
coeftest(mod_ardl, vcov = NeweyWest(mod_ardl, prewhite = FALSE, adjust = TRUE))

# Dynamic regression: EV -- Establishment Births
model05 = dynlm(gdp_g ~ L(births_g, 0:4) + L(gdp_g, 1:4), data = z2)
summary(model05) # R2=0.45
coeftest(model05, vcov = NeweyWest(model05, prewhite = FALSE, adjust = TRUE))

mod_ardl = dynlm(pce_g ~ L(births_g, 0:4) + L(pce_g, 1:4), data = z2)
summary(mod_ardl) # R2=0.45
coeftest(mod_ardl, vcov = NeweyWest(mod_ardl, prewhite = FALSE, adjust = TRUE))

model07 = dynlm(emp_g ~ L(births_g, 0:4) + L(emp_g, 1:4), data = z2)
summary(model07) # R2=0.45
coeftest(model07, vcov = NeweyWest(model07, prewhite = FALSE, adjust = TRUE))

mod_ardl = dynlm(unrate_q ~ L(births_g, 0:4) + L(unrate_q, 1:4), data = z2)
summary(mod_ardl) # R2=0.45
coeftest(mod_ardl, vcov = NeweyWest(mod_ardl, prewhite = FALSE, adjust = TRUE))

##
## VAR
##
z2 = z[,c("spx_ret_avg_real","gdp_g")] 

var02 = VAR(z2, p=4, type="const")  
summary(var02)

# Null Hypothesis: X does not Granger - cause Y
grangertest(gdp_g ~ spx_ret_avg_real, order = 4, data=z2) # spx_return granger cause gdp_g, p=0.01
grangertest(spx_ret_avg_real ~ gdp_g, order = 4, data=z2) # gdp_g does not granger cause spx_return

imp01 = irf(var02, impulse="spx_ret_avg_real", response="gdp_g", ci=0.9, n.ahead=5, ortho=F, runs=500)
plot(imp01) 
imp02 = irf(var02, impulse="gdp_g", response="spx_ret_avg_real", ci=0.9, n.ahead=5, ortho=F, runs=500)
plot(imp02) 
