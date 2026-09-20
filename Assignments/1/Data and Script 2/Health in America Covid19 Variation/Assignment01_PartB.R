###############################################################################
# Assignment 1 - Part B
# Updated county COVID-19 mortality models
#
# The assignment refers to covid_deaths_new.csv. The supplied updated file is
# covid_deaths_usafacts_Jul2023.csv. This script uses its December 31, 2022
# county death totals and keeps every explanatory variable at its original
# value in new2.csv.
###############################################################################

# Run relative to this script when possible, so no personal setwd() is needed.
script_path <- local({
  file_arg <- grep("^--file=", commandArgs(trailingOnly = FALSE), value = TRUE)
  if (length(file_arg) > 0) {
    file_path <- sub("^--file=", "", file_arg[1])
    # Some R launchers encode spaces in --file paths as ~+~.
    file_path <- gsub("~\\+~", " ", file_path)
    normalizePath(file_path)
  } else {
    source_file <- tryCatch(sys.frame(1)$ofile, error = function(e) NULL)
    if (!is.null(source_file)) normalizePath(source_file) else NULL
  }
})

if (!is.null(script_path)) {
  setwd(dirname(script_path))
}

required_packages <- c("dplyr", "broom", "ggplot2", "maps", "RColorBrewer")
missing_packages <- required_packages[
  !vapply(required_packages, requireNamespace, logical(1), quietly = TRUE)
]

if (length(missing_packages) > 0) {
  stop(
    "Install the following packages before running this script: ",
    paste(missing_packages, collapse = ", ")
  )
}

suppressPackageStartupMessages({
  library(dplyr)
  library(broom)
  library(ggplot2)
  library(maps)
  library(RColorBrewer)
})

###############################################################################
# 1. Load data
###############################################################################

base_file <- "new2.csv"
death_file <- "covid_deaths_usafacts_Jul2023.csv"

if (!file.exists(base_file)) stop("Missing required file: ", base_file)
if (!file.exists(death_file)) stop("Missing required file: ", death_file)

base_data <- read.csv(base_file)
covid_death <- read.csv(death_file)

required_base_columns <- c(
  "county", "population", "statename", "a85a", "a7584", "a6574",
  "a5564", "a2034", "pdensity", "pop", "aindian", "black", "latino",
  "asian", "sparent", "mincome", "poverty", "chci", "lcp", "ur",
  "disable", "hi_pub", "demv", "hosp", "vcrime", "commute_p", "wfh",
  "computer", "p_nursehome", "p_liquor", "drinking", "prematured",
  "lowbirthw", "casep"
)
missing_base_columns <- setdiff(required_base_columns, names(base_data))
if (length(missing_base_columns) > 0) {
  stop("new2.csv is missing columns: ", paste(missing_base_columns, collapse = ", "))
}

required_death_columns <- c("countyFIPS", "X12.31.22")
missing_death_columns <- setdiff(required_death_columns, names(covid_death))
if (length(missing_death_columns) > 0) {
  stop(
    "The updated deaths file is missing columns: ",
    paste(missing_death_columns, collapse = ", ")
  )
}

###############################################################################
# 2. Replace only the dependent variable
###############################################################################

deaths_2022 <- covid_death %>%
  transmute(
    county = countyFIPS,
    death_2022 = X12.31.22
  ) %>%
  filter(county != 0)

if (anyDuplicated(deaths_2022$county)) {
  stop("The updated deaths file contains duplicate county FIPS values.")
}

model_data <- base_data %>%
  select(-any_of(c("death", "deathp", "death_2022"))) %>%
  left_join(deaths_2022, by = "county") %>%
  mutate(
    death = death_2022,
    deathp = 1000000 * death / population,
    # The case data remain at January 23, 2021, per the instructor's guidance.
    cfr = deathp / casep
  )

matched_counties <- sum(!is.na(model_data$death))
cat(
  "Matched December 31, 2022 deaths for", matched_counties,
  "of", nrow(model_data), "counties.\n"
)

###############################################################################
# 3. Re-estimate Model 1 and Model 5 with unchanged predictors
###############################################################################

model_1 <- lm(
  deathp ~ a85a + a7584 + a6574 + a5564 + a2034 + pdensity + pop +
    aindian + black + latino + asian + sparent + mincome + poverty +
    chci + lcp + ur + disable + hi_pub + demv + hosp + vcrime +
    commute_p + wfh + computer + p_nursehome + p_liquor + drinking +
    prematured + lowbirthw,
  data = model_data
)

model_5 <- lm(
  deathp ~ a85a + a7584 + a6574 + a5564 + a2034 + pdensity + pop +
    aindian + black + latino + asian + sparent + mincome + poverty +
    chci + lcp + ur + disable + hi_pub + demv + commute_p + wfh +
    computer + p_nursehome + p_liquor + drinking + prematured +
    lowbirthw + statename,
  data = model_data
)

cat("\nMODEL 1 - UPDATED DEATH RATE THROUGH DECEMBER 31, 2022\n")
print(summary(model_1))

cat("\nMODEL 5 - UPDATED DEATH RATE THROUGH DECEMBER 31, 2022\n")
print(summary(model_5))

###############################################################################
# 4. Save regression results
###############################################################################

output_dir <- "submission_outputs"
dir.create(output_dir, showWarnings = FALSE)

coefficient_results <- bind_rows(
  tidy(model_1) %>% mutate(model = "Model 1"),
  tidy(model_5) %>% mutate(model = "Model 5")
) %>%
  select(model, everything())

model_fit <- bind_rows(
  glance(model_1) %>% mutate(model = "Model 1", observations = nobs(model_1)),
  glance(model_5) %>% mutate(model = "Model 5", observations = nobs(model_5))
) %>%
  select(model, observations, r.squared, adj.r.squared, sigma, statistic, p.value)

write.csv(
  coefficient_results,
  file.path(output_dir, "part_b_model_coefficients.csv"),
  row.names = FALSE
)
write.csv(
  model_fit,
  file.path(output_dir, "part_b_model_fit.csv"),
  row.names = FALSE
)
capture.output(
  cat("MODEL 1\n"), print(summary(model_1)),
  cat("\nMODEL 5\n"), print(summary(model_5)),
  file = file.path(output_dir, "part_b_model_output.txt")
)

###############################################################################
# 5. Create appendix maps
###############################################################################

county_polygons <- map_data("county") %>%
  mutate(polyname = paste(region, subregion, sep = ",")) %>%
  left_join(county.fips, by = "polyname")

state_polygons <- map_data("state")

map_data_joined <- county_polygons %>%
  left_join(model_data %>% mutate(fips = county), by = "fips")

state_layer <- geom_polygon(
  aes(long, lat, group = group),
  data = state_polygons,
  fill = NA,
  color = "#1F2937",
  linewidth = 0.35,
  inherit.aes = FALSE
)

make_county_map <- function(variable, title, output_name) {
  breaks <- unique(quantile(
    map_data_joined[[variable]],
    probs = seq(0, 1, 0.1),
    na.rm = TRUE
  ))

  plot_data <- map_data_joined %>%
    mutate(decile = cut(
      .data[[variable]],
      breaks = breaks,
      include.lowest = TRUE
    ))

  plot_object <- ggplot(plot_data, aes(long, lat, group = group)) +
    geom_polygon(aes(fill = decile), color = "white", linewidth = 0.06) +
    coord_quickmap() +
    scale_fill_brewer(
      palette = "RdBu",
      direction = -1,
      na.value = "grey92"
    ) +
    state_layer +
    labs(title = title, fill = "Decile", x = NULL, y = NULL) +
    theme_void(base_size = 11) +
    theme(
      plot.title = element_text(hjust = 0.5, face = "bold", color = "#17365D"),
      legend.position = "right",
      plot.background = element_rect(fill = "white", color = NA),
      panel.background = element_rect(fill = "white", color = NA),
      legend.background = element_rect(fill = "white", color = NA)
    )

  ggsave(
    file.path(output_dir, output_name),
    plot_object,
    width = 11,
    height = 7,
    dpi = 220,
    bg = "white"
  )

  plot_object
}

death_rate_map <- make_county_map(
  "deathp",
  "County COVID-19 Death Rate through December 31, 2022",
  "part_b_death_rate_map.png"
)

case_rate_map <- make_county_map(
  "casep",
  "County COVID-19 Case Rate through January 23, 2021",
  "part_b_case_rate_map.png"
)

case_fatality_map <- make_county_map(
  "cfr",
  "County COVID-19 Case-Fatality Measure",
  "part_b_case_fatality_map.png"
)

cat("\nSaved regression tables, text output, and maps in:", output_dir, "\n")
