######################################################################################################
# H08b: Structural Time Series Models
# By William Yu, UCLA Anderson Forecast
# 4/1/2026
# Reference: State Space Models in R, Journal of Statistical Software, May 2011, 41(4)
# https://www.rdocumentation.org/packages/stats/versions/3.6.2/topics/StructTS
###################################################################################################### 
library(forecast)
library(xts)
library(fredr) 

nile = Nile
plot(nile)

fitNile = StructTS(Nile, "level")
# level: local level model
# trend: local linear trend
# BSM: a local trend with an additional seasonal component
fitNile

plot(nile, type = "o")
lines(fitted(fitNile), lty = "dashed", lwd = 2, col="blue")
lines(tsSmooth(fitNile), lty = "dotted", lwd = 4, col="red")

# Example: Oil Prices  # WTI Crude Oil Prices
x = fredr_series_observations("DCOILWTICO"); DCOILWTICO = xts(x$value, order.by = x$date)
oilm = apply.monthly(DCOILWTICO, colMeans, na.rm=T) 
m = nrow(oilm)-3              # Hold out final 3 months as a testset
oil = ts(oilm[1:m], frequency=12, start=c(1986,1))
plot(oil)

fit01 = StructTS(oil, "level")
fit02 = StructTS(oil, "trend")

## Compare Test-set forecast errors
auto.arima(oil) %>% forecast(h=3)
forecast(fit01, h = 3) 
forecast(fit02, h = 3) 
tail(oilm)

# Example: Retail Sales  # Total Retail and Food Services NSA
x = fredr_series_observations("RSAFSNA"); RSAFSNA = xts(x$value, order.by = x$date)
plot(RSAFSNA)
m = nrow(RSAFSNA)-4                   # Hold out the final 4 periods as testset
rs = ts(RSAFSNA[1:m], frequency=12, start=c(1992,1))
plot(rs)
        
fit03 = StructTS(rs, type = "BSM")
par(mfrow = c(4, 1)) 
plot(log(rs))
plot(cbind(fitted(fit03), resids=resid(fit03)))
par(mfrow = c(1, 1))
plot(forecast(fit03, h = 12))

arima_rs = auto.arima(rs) %>% forecast(h=4)
auto.arima(rs)
arima_rs
fcst03 = forecast(fit03, h = 4) 
fcst03
tail(RSAFSNA)

# RMSE for ARIMA model
fcst_arima = as.vector(arima_rs$mean)
rmse_arima = sqrt(mean((fcst_arima-as.vector(RSAFSNA[(m+1):(m+4),]))^2))
rmse_arima

# RMSE for State Space Model
fcst_sp = as.vector(fcst03$mean)
rmse_sp = sqrt(mean((fcst_sp-as.vector(RSAFSNA[(m+1):(m+4),]))^2))
rmse_sp

# May 2025 to AUgust 2025 - RMSE: ARIMA 9935, State Space 5771

# Example: S&P500
x = fredr_series_observations("SP500"); SP500 = xts(x$value, order.by = x$date)
p = length(SP500); p
plot(SP500)
m = nrow(SP500)-100  
sp500 = SP500[1:m,]

fit04 = StructTS(sp500, type = "trend")
plot(forecast(fit04, h = 100))

auto.arima(sp500) %>% forecast(h=100) %>% plot()
arima_sp500 = auto.arima(sp500) %>% forecast(h=100)

######################################################################################################
# KFAS for richer state space models
# Reference: J. Helske, KFAS: Exponential Family State Space Models in R
# https://www.jstatsoft.org/article/view/v078i10
# https://github.com/helske/KFAS
######################################################################################################
library(KFAS)

######################################################################################################
# Oil price with a local level model in KFAS
######################################################################################################
x = fredr_series_observations("DCOILWTICO")
DCOILWTICO = xts(x$value, order.by = x$date)
oilm = apply.monthly(DCOILWTICO, colMeans, na.rm = TRUE)

m2 = nrow(oilm) - 3
oil = ts(oilm[1:m2], frequency = 12, start = c(1986, 1))
plot(oil, main = "WTI crude oil price")

model_oil = SSModel(oil ~ SSMtrend(degree = 1, Q = list(NA)), H = NA)
fit_oil   = fitSSM(model_oil, inits = c(log(var(oil)), log(var(oil))), method = "BFGS")
out_oil   = KFS(fit_oil$model, smoothing = c("state", "signal"))

plot(oil, type = "o", main = "Oil price: actual vs smoothed level")
lines(out_oil$muhat, col = "red", lwd = 2)
legend("topleft", legend = c("Actual", "Smoothed level"), lty = 1, col = c("black", "red"), bty = "n")

predict(fit_oil$model, n.ahead = 3, interval = "prediction")

######################################################################################################
# Add an explanatory variable (xreg)
# xreg here is the oil price growth
######################################################################################################

###############################################################################
# Import oil price and CPI from FRED
###############################################################################
x1 = fredr_series_observations("WTISPLC")
WTISPLC = xts(x1$value, order.by = x1$date)
oilm = apply.monthly(WTISPLC, colMeans, na.rm = TRUE)
oilm = na.omit(oilm)
x2 = fredr_series_observations("CPIAUCSL")
CPIAUCSL = xts(x2$value, order.by = x2$date)
CPIAUCSL = na.omit(CPIAUCSL)

###############################################################################
# Construct monthly inflation and oil price growth
#    Using log differences * 100  -> approximately monthly % change
###############################################################################
oilg_xts = 100 * diff(log(oilm))
cpig_xts = 100 * diff(log(CPIAUCSL))
oilg_xts = na.omit(oilg_xts)
cpig_xts = na.omit(cpig_xts)

oilg = ts(oilg_xts, frequency=12, start=c(1970,1))
cpig = ts(cpig_xts, frequency=12, start=c(1970,1))
dat = as.data.frame(cbind(oilg, cpig))

###############################################################################
# Hold out final 6 months for forecast evaluation
###############################################################################
h = 6
n = length(cpig)
train_end = n - h

cpig_train = cpig[1:train_end]
oilg_train = oilg[1:train_end]

cpig_test = cpig[(train_end + 1):n]
oilg_test = oilg[(train_end + 1):n]

###############################################################################
# State space model:
#    CPI inflation = beta * oil price growth + latent local level + irregular
###############################################################################
model_inf = SSModel(
  cpig_train ~ oilg_train +
    SSMtrend(degree = 1, Q = list(matrix(NA))),
  H = matrix(NA)
)

###############################################################################
# Safer update function to avoid exploding variances
###############################################################################
updatefn_safe = function(pars, model) {
  vals = pmin(exp(pars), 1e6)
  
  # Observation variance
  model$H[1, 1, 1] = vals[1]
  
  # State variance for local level
  model$Q[1, 1, 1] = vals[2]
  
  model
}

###############################################################################
# Fit model
###############################################################################
init_var = var(cpig_train, na.rm = TRUE)

fit_inf = fitSSM(
  inits = log(c(init_var * 0.5, init_var * 0.1)),
  model = model_inf,
  updatefn = updatefn_safe,
  method = "BFGS"
)

###############################################################################
# Kalman filter / smoother
###############################################################################
out_inf = KFS(fit_inf$model, smoothing = c("state", "signal"))

###############################################################################
# Plot actual CPI inflation vs smoothed signal
###############################################################################
plot(cpig_train, type = "o",
     main = "CPI inflation: actual vs smoothed signal",
     ylab = "Percent", xlab = "Time")
lines(out_inf$muhat, col = "red", lwd = 2)
legend("topleft",
       legend = c("Actual CPI inflation", "Smoothed signal"),
       col = c("black", "red"),
       lty = 1, bty = "n")

coef(fit_inf$model)

###############################################################################
# Need future values of the explanatory variable.
# Keep oil growth fixed at last observed value.
###############################################################################
# future oil growth stays at the last observed value
future_oilg = rep(tail(oilg_train, 1), h)

# create future time series of NA responses
future_y = ts(
  rep(NA, h),
  start = c(end(time(cpig_train))[1], cycle(cpig_train)[length(cpig_train)] + 1),
  frequency = 12
)

# safer way to define the start of the future series
last_t = time(cpig)[train_end]
future_y = ts(rep(NA, h), start = last_t + 1/12, frequency = 12)


# build compatible forecast-period SSModel
newdata = SSModel(
  future_y ~ future_oilg +
    SSMtrend(degree = 1, Q = fit_inf$model$Q),
  H = fit_inf$model$H
)

# prediction
fcst_inf = predict(
  fit_inf$model,
  newdata = newdata,
  interval = "prediction",
  level = 0.95
)

fcst_inf
