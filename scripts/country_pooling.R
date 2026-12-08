# See study/country-pooling.md for the offline rebuild.
library(mgcv)

read_table <- function(path) {
  read.csv(path, colClasses = "character", na.strings = NULL, encoding = "UTF-8")
}

country_assignments <- function(domains, wd, crux, geography, aliases) {
  # Same repurposed endings as study/probe-20261113/geo.py.
  repurposed <- strsplit(
    "io co tv me ai ly fm gg to cc ws la so sh ac gl is im st vc ag re pw su nu ms cx mu bz lc ps eu vg cd tk ml ga cf gq",
    " ", fixed = TRUE
  )[[1]]
  ending <- sub("^.*[.]", "", domains)
  ending[ending == "uk"] <- "gb"
  ending[!ending %in% geography$country | ending %in% repurposed] <- ""

  fold <- function(x) tolower(gsub("’", "'", x, fixed = TRUE))
  labels <- c(setNames(aliases$country, fold(aliases$label)),
              setNames(geography$country, fold(geography$m49_name)))
  wd <- wd[match(domains, wd$domain), ]
  parts <- function(value) {
    if (is.na(value)) return(character())
    pieces <- strsplit(value, "[;|]")[[1]]
    pieces[nzchar(pieces)]
  }
  wikidata <- vapply(seq_along(domains), function(i) {
    location <- parts(wd$wd_p159_country_label[i])
    if (!length(location)) location <- parts(wd$wd_p17_label[i])
    codes <- unique(unname(na.omit(labels[fold(location)])))
    if (length(codes) == 1L) codes else ""
  }, character(1))

  crux <- crux[match(domains, crux$domain), ]
  audience <- rep("", length(domains))
  single <- which(crux$audience_class == "narrow" &
                    crux$audience_countries %in% c(geography$country, "xk"))
  audience[single] <- crux$audience_countries[single]
  list(A = ending, B = wikidata, C = audience)
}

byar <- function(observed, expected, z) {
  lower <- pmax(0, observed * (1 - 1 / (9 * pmax(observed, 1)) -
                               z / (3 * sqrt(pmax(observed, 1))))^3)
  next_count <- observed + 1
  upper <- next_count * (1 - 1 / (9 * next_count) + z / (3 * sqrt(next_count)))^3
  cbind(lower / expected, upper / expected)
}

direction <- function(lower, upper) {
  ifelse(lower > 1, "above", ifelse(upper < 1, "below", "unclear"))
}

log_prediction <- function(model, design) {
  covariance <- vcov(model, unconditional = !is.null(model$Vc))
  data.frame(log_ratio = drop(design %*% coef(model)),
             se = sqrt(rowSums((design %*% covariance) * design)))
}

add_rule_results <- function(rows, suffix, floor) {
  counts <- rows[[paste0("names", suffix)]]
  observed <- rows[[paste0("refusals", suffix)]]
  expected <- rows[[paste0("expected", suffix)]]
  eligible <- counts >= floor & rows$level != "unassigned"
  available <- expected > 0
  ratio <- lower <- upper <- adjusted_lower <- adjusted_upper <- rep(NA_real_, nrow(rows))
  ratio[available] <- observed[available] / expected[available]
  unadjusted <- byar(observed[available], expected[available], 1.96)
  lower[available] <- unadjusted[, 1]
  upper[available] <- unadjusted[, 2]
  if (any(eligible)) {
    adjusted <- byar(observed[eligible], expected[eligible], qnorm(1 - 0.025 / sum(eligible)))
    adjusted_lower[eligible] <- adjusted[, 1]
    adjusted_upper[eligible] <- adjusted[, 2]
  }
  rows[[paste0("unpooled_ratio", suffix)]] <- ratio
  rows[[paste0("unpooled_lower", suffix)]] <- lower
  rows[[paste0("unpooled_upper", suffix)]] <- upper
  rows[[paste0("rule_eligible", suffix)]] <- eligible
  rows[[paste0("rule_lower", suffix)]] <- adjusted_lower
  rows[[paste0("rule_upper", suffix)]] <- adjusted_upper
  adjusted_direction <- direction(adjusted_lower, adjusted_upper)
  rows[[paste0("rule_direction", suffix)]] <- adjusted_direction
  rows[[paste0("rule_unadjusted_only", suffix)]] <- ifelse(
    eligible, adjusted_direction == "unclear" & direction(lower, upper) != "unclear", NA
  )
  rows
}

fit_assignment <- function(domain_counts, codes, regions, assignment) {
  country_cells <- aggregate(cbind(names, refusals, expected) ~ country + news + band,
                             transform(domain_counts, country = codes), sum)
  assigned <- subset(country_cells, nzchar(country))
  assigned$country <- factor(assigned$country)
  assigned$continent <- factor(unname(regions[as.character(assigned$country)]))
  stopifnot(!anyNA(assigned$continent), all(assigned$expected > 0))
  model <- gam(refusals ~ 0 + offset(log(expected)) +
                 s(continent, bs = "re") + s(country, bs = "re"),
               family = poisson(), method = "REML", data = assigned)
  if (!isTRUE(model$converged) || !identical(model$outer.info$conv, "full convergence")) {
    stop("mgcv did not converge for assignment ", assignment)
  }

  # The prediction matrix omits the offset, giving log multipliers directly.
  prediction <- assigned[!duplicated(assigned$country), ]
  design <- predict(model, prediction, type = "lpmatrix")
  countries <- log_prediction(model, design)
  first_in_continent <- !duplicated(prediction$continent)
  continent_design <- design[first_in_continent, , drop = FALSE]
  country_term <- model$smooth[[2L]]
  continent_design[, country_term$first.para:country_term$last.para] <- 0
  continental <- log_prediction(model, continent_design)
  predictions <- rbind(
    data.frame(level = "country", code = prediction$country, countries),
    data.frame(level = "continent", code = prediction$continent[first_in_continent], continental)
  )

  # Distinguish the fitted continent effect from the unpooled continent total.
  country_cells$level <- ifelse(nzchar(country_cells$country), "country", "unassigned")
  country_cells$code <- ifelse(nzchar(country_cells$country), country_cells$country, "unassigned")
  continent_cells <- transform(assigned, level = "continent", code = as.character(continent))
  cells <- rbind(country_cells, continent_cells[names(country_cells)])
  cells <- transform(cells, names_news = names * news, refusals_news = refusals * news,
                     expected_news = expected * news)
  rows <- aggregate(cbind(names, refusals, expected, names_news, refusals_news, expected_news) ~
                      level + code, cells, sum)
  stopifnot(sum(rows$names[rows$level != "continent"]) == nrow(domain_counts),
            sum(rows$refusals[rows$level != "continent"]) == sum(domain_counts$refusals))
  rows$continent <- ifelse(rows$level == "continent", rows$code, unname(regions[rows$code]))
  rows <- merge(rows, predictions, by = c("level", "code"), all.x = TRUE)
  stopifnot(!anyDuplicated(rows[c("level", "code")]),
            all(is.finite(rows$log_ratio[rows$level != "unassigned"])),
            all(is.finite(rows$se[rows$level != "unassigned"])))
  rows$pooled_ratio <- exp(rows$log_ratio)
  rows$pooled_lower <- exp(rows$log_ratio - qnorm(0.975) * rows$se)
  rows$pooled_upper <- exp(rows$log_ratio + qnorm(0.975) * rows$se)
  rows$pooled_direction <- direction(rows$pooled_lower, rows$pooled_upper)
  rows$log_ratio <- rows$se <- NULL
  rows <- add_rule_results(add_rule_results(rows, "", 600), "_news", 60)
  rows$assignment <- assignment
  cat(sprintf("%s: continent SD %.6f, country SD %.6f, smoothing uncertainty correction %s\n",
              assignment, 1 / sqrt(model$sp["s(continent)"]),
              1 / sqrt(model$sp["s(country)"]), !is.null(model$Vc)))
  rows[order(match(rows$level, c("country", "continent", "unassigned")), -rows$names, rows$code),
       c("assignment", setdiff(names(rows), "assignment"))]
}

run <- function(source, news_path, output) {
  geography <- read_table("config/country-m49.csv")
  aliases <- read_table("config/country-wikidata-aliases.csv")
  read_derived <- function(file) read_table(file.path(source, "data", "derived", file))
  domains <- read_derived("domaininfo-names.csv")
  wd <- read_derived("wikidata-facts.csv")
  crux <- read_derived("crux-features.csv")
  news <- unique(unlist(jsonlite::fromJSON(news_path), use.names = FALSE))
  ranks <- as.integer(domains$rank)
  stopifnot(nrow(domains) == 100000, !anyDuplicated(domains$name),
            identical(sort(ranks), seq_len(nrow(domains))),
            all(domains$can_fetch %in% c("true", "false")),
            !anyDuplicated(wd$domain), !anyDuplicated(crux$domain),
            all(news %in% domains$name))
  flag <- domains$name %in% news
  band <- cut(ranks, c(0, 1000, 10000, 50000, 100000), labels = FALSE)
  refused <- as.integer(domains$can_fetch == "false")
  rate <- ave(refused, flag, band, FUN = mean)
  counts <- data.frame(names = 1L, refusals = refused, expected = rate, news = flag, band = band)
  assignments <- country_assignments(domains$name, wd, crux, geography, aliases)
  # CrUX uses XK for Kosovo. Preserve its observed audience assignment in Europe.
  regions <- c(setNames(geography$continent, geography$country), xk = "Europe")
  rows <- do.call(rbind, Map(function(codes, label) fit_assignment(counts, codes, regions, label),
                             assignments, names(assignments)))
  write.csv(rows, output, row.names = FALSE, na = "", fileEncoding = "UTF-8")
}

args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 3L) stop("Usage: Rscript scripts/country_pooling.R INPUT_REPO NEWS_SETS_JSON OUTPUT")
run(args[1], args[2], args[3])
