######################################################################################################
# H09b: Google Causal Impact by KFAS
# By William Yu, UCLA Anderson Forecast
# 11/5/2026
# https://google.github.io/CausalImpact/CausalImpact.html
# https://static.googleusercontent.com/media/research.google.com/en//pubs/archive/41854.pdf
######################################################################################################
library(KFAS)

# ------------------------------------------------------------
# 1. Generate simulated data
# ------------------------------------------------------------
set.seed(123)
n <- 100
pre_period <- 1:70
post_period <- 71:100

# Generate two control variables
# Neither is affected by the intervention
control1 <- 90 + as.numeric(
  arima.sim( model = list(order = c(1, 0, 0), ar = 0.8), n = n )
)

control2 <- 110 + as.numeric(
  arima.sim( model = list(order = c(1, 0, 0), ar = 0.6), n = n )
)

# Generate sales based on the controls
sales_without_intervention <- 30 + 0.5 * control1 + 0.2 * control2 + rnorm(n, sd = 1)

# Add the advertising effect after day 70
sales <- sales_without_intervention
sales[post_period] <- sales[post_period] + 30


data <- data.frame(
  time = 1:n,
  sales = sales,
  control1 = control1,
  control2 = control2
)

# ------------------------------------------------------------
# 2. Create counterfactual data
# ------------------------------------------------------------

# IMPORTANT:
# Hide post-intervention sales from the model.
# The controls remain observed throughout.

cf_data <- data

cf_data$sales[post_period] <- NA_real_

# ------------------------------------------------------------
# 3. Specify the state-space model
# ------------------------------------------------------------

# Measurement equation:
#
# sales_t = level_t + beta1*control1_t +
#           beta2*control2_t + error_t
#
# State equation:
#
# level_(t+1) = level_t + state_error_t
#
# This is a local-level model with two regressors.

ss <- SSModel(
  sales ~
    SSMtrend(degree = 1, Q = NA) +
    control1 + control2,
  data = cf_data,
  H = NA
)

# ------------------------------------------------------------
# 4. Estimate parameters using pre-intervention data
# ------------------------------------------------------------

# Post-intervention sales are NA, so KFAS uses
# only observations 1:70 to estimate the model.

initial_var <- var(data$sales[pre_period])

fit <- fitSSM(
  model = ss,
  inits = rep(log(initial_var / 10), 2),
  method = "BFGS"
)

model <- fit$model

cat("Optimization convergence:",
    fit$optim.out$convergence, "\n")

# ------------------------------------------------------------
# 5. Kalman filtering and smoothing
# ------------------------------------------------------------

result <- KFS(
  model,
  filtering = c("state", "mean"),
  smoothing = c("state", "mean")
)

# ------------------------------------------------------------
# 6. Estimate counterfactual sales
# ------------------------------------------------------------

# Smoothed observation means
counterfactual <- as.numeric(fitted(result))

# Obtain 95% prediction intervals
# These describe uncertainty in future sales
# assuming there had been no intervention.

forecast_pi <- predict(
  model,
  interval = "prediction",
  level = 0.95
)

# Extract post-intervention predictions
predicted_sales <- counterfactual[post_period]

lower_95 <- forecast_pi[post_period, 2]
upper_95 <- forecast_pi[post_period, 3]

# ------------------------------------------------------------
# 7. Calculate causal impact
# ------------------------------------------------------------

actual_post <- data$sales[post_period]

# Pointwise causal effects
point_effect <- actual_post - predicted_sales

# Cumulative causal effects
cumulative_effect <- cumsum(point_effect)

# Summary statistics
avg_effect <- mean(point_effect)
total_effect <- sum(point_effect)

avg_actual <- mean(actual_post)
avg_counterfactual <- mean(predicted_sales)

relative_effect <- 100 * avg_effect / avg_counterfactual

# ------------------------------------------------------------
# 8. Print summary
# ------------------------------------------------------------

cat("\n====================================\n")
cat("       CAUSAL IMPACT SUMMARY\n")
cat("====================================\n")

cat("Pre-intervention: Days 1-70\n")
cat("Post-intervention: Days 71-100\n\n")

cat("Average Actual Sales:",
    round(avg_actual, 2), "\n")

cat("Average Counterfactual Sales:",
    round(avg_counterfactual, 2), "\n")

cat("Average Daily Effect:",
    round(avg_effect, 2), "\n")

cat("Cumulative Effect:",
    round(total_effect, 2), "\n")

cat("Relative Effect (%):",
    round(relative_effect, 2), "\n")

cat("\nTrue Daily Effect: 30\n")
cat("True Cumulative Effect: 900\n")

# ------------------------------------------------------------
# 9. Prepare effect estimates
# ------------------------------------------------------------

impact_data <- data.frame(
  time = post_period,
  actual = actual_post,
  counterfactual = predicted_sales,
  lower_95 = lower_95,
  upper_95 = upper_95,
  point_effect = point_effect,
  cumulative_effect = cumulative_effect
)

print(impact_data)

# ------------------------------------------------------------
# 10. Plot causal impact results
# ------------------------------------------------------------

par(mfrow = c(3, 1),
    mar = c(4, 4, 3, 1))

# Plot 1: Actual vs Counterfactual

plot(data$time, data$sales,
     type = "l",
     col = "black",
     lwd = 2,
     xlab = "Time",
     ylab = "Sales",
     main = "Actual vs Counterfactual Sales",
     ylim = range(c(data$sales,
                    predicted_sales,
                    lower_95, upper_95)))

# Counterfactual prediction intervals
polygon(
  c(post_period, rev(post_period)),
  c(lower_95, rev(upper_95)),
  col = adjustcolor("lightblue", alpha.f = 0.4),
  border = NA
)

lines(data$time, data$sales,
      col = "black", lwd = 2)

lines(post_period, predicted_sales,
      col = "blue", lwd = 2, lty = 2)

abline(v = 70.5, col = "red", lty = 2)

legend("topleft",
       legend = c("Actual", "Counterfactual",
                  "95% Prediction Interval"),
       col = c("black", "blue", "lightblue"),
       lty = c(1, 2, 1),
       lwd = c(2, 2, 5),
       bty = "n")

# Plot 2: Pointwise Treatment Effect

plot(post_period, point_effect,
     type = "l",
     col = "blue",
     lwd = 2,
     xlab = "Time",
     ylab = "Sales Difference",
     main = "Pointwise Causal Effect")

abline(h = 0, col = "black", lty = 2)
abline(h = 30, col = "red", lty = 2)

legend("topleft",
       legend = c("Estimated", "True Effect = 30"),
       col = c("blue", "red"),
       lty = 2:2,
       bty = "n")

# Plot 3: Cumulative Treatment Effect

plot(post_period, cumulative_effect,
     type = "l",
     col = "darkgreen",
     lwd = 2,
     xlab = "Time",
     ylab = "Cumulative Sales",
     main = "Cumulative Causal Impact")

lines(post_period,
      30 * seq_along(post_period),
      col = "red", lwd = 2, lty = 2)

legend("topleft",
       legend = c("Estimated", "True Cumulative Effect"),
       col = c("darkgreen", "red"),
       lty = c(1, 2),
       bty = "n")

par(mfrow = c(1, 1))

# ------------------------------------------------------------
# 11. Evaluate simulation accuracy
# ------------------------------------------------------------

# Because this is simulated data, we know
# what would have happened without treatment.

rmse_counterfactual <- sqrt(mean(
  (predicted_sales -
     sales_without_intervention[post_period])^2
))

cat("\nCounterfactual RMSE:",
    round(rmse_counterfactual, 2), "\n")

cat("Estimated Cumulative Effect:",
    round(total_effect, 2), "\n")

cat("True Cumulative Effect: 900\n")

