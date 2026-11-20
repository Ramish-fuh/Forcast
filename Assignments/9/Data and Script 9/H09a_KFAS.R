######################################################################################################
# H09a Structural Time Series Model Using KFAS with regressors
# By William Yu, UCLA Anderson Forecast
# 11/5/2026
# https://github.com/helske/KFAS; https://cran.r-project.org/web/packages/KFAS/KFAS.pdf
###################################################################################################### 
# install.packages("KFAS")
library(KFAS)

# You could compare this method to the ones you tried in Assignment 5!!

set.seed(42)
n <- 100  # Number of observations

# --------------------------------------------------
# 1. Generate sales with trend and seasonality (determined by macroeconomy)
# --------------------------------------------------

time <- 1:n
trend <- 0.3 * time
seasonality <- 10 * sin(2 * pi * time / 12)
random_noise <- rnorm(n, mean = 0, sd = 3)

sales <- trend + seasonality + random_noise

plot(sales, type = "l",
     main = "Sales Before Campaign",
     xlab = "Time", ylab = "Sales")

# --------------------------------------------------
# 2. Add a marketing campaign variable, regressor (determined by micro/internal factors)
# --------------------------------------------------

campaign <- ifelse(time > 50 & time < 80, 1, 0)
sales <- sales + 5 * campaign

plot(sales, type = "l",
     main = "Sales with Marketing Campaign",
     xlab = "Time", ylab = "Sales")

# Combine into a data frame
data <- data.frame(
  time = time,
  sales = sales,
  campaign = campaign
)

# --------------------------------------------------
# 3. Prepare future observations
# --------------------------------------------------

horizon <- 50

newdata <- data.frame(
  time = (n + 1):(n + horizon),
  sales = rep(NA_real_, horizon),
  campaign = rep(0, horizon)
)

# Future sales are unknown (NA).
# Future campaign is assumed to be zero.
full_data <- rbind(data, newdata)

# --------------------------------------------------
# 4. Specify the structural time series model
# --------------------------------------------------

# Local linear trend: time-varying level and slope
# Seasonal component: 12-period dummy seasonality
# Regression component: marketing campaign

ss <- SSModel(
  sales ~
    SSMtrend(degree = 2, Q = list(NA, NA)) +
    SSMseasonal(period = 12, sea.type = "dummy", Q = NA) +
    campaign,
  data = full_data,
  H = NA
)

# --------------------------------------------------
# 5. Fit model by maximum likelihood
# --------------------------------------------------

# Four unknown variances:
#   Level disturbance
#   Slope disturbance
#   Seasonal disturbance
#   Observation error

initial_variance <- var(data$sales) / 10

fit <- fitSSM(
  model = ss,
  inits = rep(log(initial_variance), 4),
  method = "BFGS"
)

# Check optimization convergence
print(fit$optim.out$convergence)
# 0 generally indicates successful convergence.

# --------------------------------------------------
# 6. Kalman filtering and smoothing
# --------------------------------------------------

model <- fit$model

result <- KFS(
  model,
  filtering = c("state", "mean"),
  smoothing = c("state", "mean")
)

# Extract fitted and forecast values
all_predictions <- as.numeric(fitted(result))

fitted_values <- all_predictions[1:n]

pred <- all_predictions[
  (n + 1):(n + horizon)
]

# --------------------------------------------------
# 7. Plot observed vs fitted sales
# --------------------------------------------------

plot(time, data$sales,
     type = "l",
     col = "black", lwd = 2,
     main = "KFAS: Observed vs. Fitted Sales",
     xlab = "Time",
     ylab = "Sales")

lines(time, fitted_values,
      col = "red", lwd = 2)

legend("topleft",
       legend = c("Observed", "Fitted"),
       col = c("black", "red"),
       lty = 1, lwd = 2)

# --------------------------------------------------
# 8. Plot state-space components
# --------------------------------------------------

# Extract smoothed components
trend_component <- as.numeric(
  signal(result, states = "trend")$signal
)[1:n]

seasonal_component <- as.numeric(
  signal(result, states = "seasonal")$signal
)[1:n]

campaign_component <- as.numeric(
  signal(result, states = "regression")$signal
)[1:n]

# Plot components
par(mfrow = c(3, 1))

plot(time, trend_component,
     type = "l", col = "blue",
     main = "Estimated Trend",
     xlab = "Time", ylab = "Trend")

plot(time, seasonal_component,
     type = "l", col = "darkgreen",
     main = "Estimated Seasonality",
     xlab = "Time", ylab = "Seasonality")

plot(time, campaign_component,
     type = "l", col = "red",
     main = "Estimated Campaign Contribution",
     xlab = "Time", ylab = "Campaign Effect")

par(mfrow = c(1, 1))

# --------------------------------------------------
# 9. Examine marketing campaign coefficient
# --------------------------------------------------

# Extract regression coefficient
campaign_coef <- coef(
  result,
  states = "regression",
  last = TRUE
)

print(campaign_coef)

# Compare estimated effect with true effect of 5
cat("True campaign effect: 5\n")
cat("Estimated campaign coefficient:\n")
print(campaign_coef)

# Print estimated variance parameters
cat("Estimated observation variance:\n")
print(model$H)

cat("Estimated state disturbance variances:\n")
print(model$Q)

# --------------------------------------------------
# 10. Forecast the next 50 observations
# --------------------------------------------------

future_time <- (n + 1):(n + horizon)

plot(1:(n + horizon),
     all_predictions,
     type = "n",
     main = "KFAS Forecast for Sales with Campaign Effect",
     xlab = "Time",
     ylab = "Sales")

# Historical observations
lines(time, data$sales,
      col = "blue", lwd = 2)

# Forecast line
lines(future_time, pred,
      col = "red", lwd = 2)

# Forecast points
points(future_time, pred,
       col = "red", pch = 19,
       cex = 0.5)

# Forecast starting point
abline(v = n, lty = 2, col = "gray40")

legend("topleft",
       legend = c("Historical Data", "Forecast"),
       col = c("blue", "red"),
       lty = 1,
       lwd = 2)

# --------------------------------------------------
# 11. Display forecast values
# --------------------------------------------------

forecast_table <- data.frame(
  Time = future_time,
  Forecast = pred
)

print(forecast_table)

# --------------------------------------------------
# 12. Compute in-sample RMSE
# --------------------------------------------------

rmse <- sqrt(
  mean((data$sales - fitted_values)^2)
)

cat("In-sample RMSE:", rmse, "\n")

  