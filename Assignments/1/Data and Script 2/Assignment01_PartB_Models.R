# Assignment 1, Part B
# Re-estimate Models 1 and 5 using cumulative county deaths on December 31, 2022.
# All explanatory variables and county population values remain unchanged from new2.csv.

data_dir <- "/Users/shuramish/Documents/Harvard/Forcast/Assignments/1/Data and Script 2/Health in America Covid19 Variation"

model_data <- read.csv(file.path(data_dir, "new2.csv"), check.names = TRUE)
covid_death <- read.csv(
  file.path(data_dir, "covid_deaths_usafacts_Jul2023.csv"),
  check.names = TRUE
)

# Match the new cumulative death count to the existing analysis data by county FIPS.
model_data$death_123122 <- covid_death$X12.31.22[
  match(model_data$county, covid_death$countyFIPS)
]

# Replace only the dependent variable: deaths per one million residents.
model_data$deathp <- 1000000 * model_data$death_123122 / model_data$population

model1 <- lm(
  deathp ~ a85a + a7584 + a6574 + a5564 + a2034 + pdensity + pop +
    aindian + black + latino + asian + sparent + mincome + poverty + chci +
    lcp + ur + disable + hi_pub + demv + hosp + vcrime + commute_p + wfh +
    computer + p_nursehome + p_liquor + drinking + prematured + lowbirthw,
  data = model_data
)

model5 <- lm(
  deathp ~ a85a + a7584 + a6574 + a5564 + a2034 + pdensity + pop +
    aindian + black + latino + asian + sparent + mincome + poverty + chci +
    lcp + ur + disable + hi_pub + demv + commute_p + wfh + computer +
    p_nursehome + p_liquor + drinking + prematured + lowbirthw + statename,
  data = model_data
)

coefficient_table <- function(model, model_name) {
  values <- as.data.frame(coef(summary(model)))
  values$term <- rownames(values)
  rownames(values) <- NULL
  names(values)[1:4] <- c("estimate", "std_error", "t_statistic", "p_value")
  values$model <- model_name
  values[, c("model", "term", "estimate", "std_error", "t_statistic", "p_value")]
}

model_results <- rbind(
  coefficient_table(model1, "Model 1"),
  coefficient_table(model5, "Model 5")
)

model_fit <- data.frame(
  model = c("Model 1", "Model 5"),
  observations = c(nobs(model1), nobs(model5)),
  r_squared = c(summary(model1)$r.squared, summary(model5)$r.squared),
  adjusted_r_squared = c(
    summary(model1)$adj.r.squared,
    summary(model5)$adj.r.squared
  )
)

write.csv(
  model_results,
  file.path(data_dir, "part_b_model_coefficients.csv"),
  row.names = FALSE
)
write.csv(
  model_fit,
  file.path(data_dir, "part_b_model_fit.csv"),
  row.names = FALSE
)

cat("Counties with matched December 31, 2022 deaths:",
    sum(!is.na(model_data$death_123122)), "of", nrow(model_data), "\n\n")
cat("Model 1\n")
print(summary(model1))
cat("\nModel 5\n")
print(summary(model5))
cat("\nModel fit comparison\n")
print(model_fit)
