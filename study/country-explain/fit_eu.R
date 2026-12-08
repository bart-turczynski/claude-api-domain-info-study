# The test of prereg-eu-2026-12-03.md: does removing press-family non-news names
# take away the EU lift outside news? Same model as fit_newsclass.R, rows rebuilt per name by eu_prep.py.
# Usage: Rscript study/country-explain/fit_eu.R <work> [bootstrap draws, default 999]
# Reads <work>/countries-cfst.csv and <work>/eu/rows.csv. Prints coefficients only.
suppressMessages(library(mgcv))
args <- commandArgs(TRUE); W <- args[1]; B <- if (length(args) > 1) as.integer(args[2]) else 999L
cv <- read.csv(file.path(W, "countries-cfst.csv"))
rw <- read.csv(file.path(W, "eu", "rows.csv"), na.strings = "")
nw <- 0
g <- function(dd) withCallingHandlers(
  gam(y ~ news * (eu + log_gdp + close_us) + s(code, bs = "re") + s(code, news, bs = "re") + offset(log(e)),
      family = poisson, data = dd, method = "REML"),
  warning = function(w) { nw <<- nw + 1; invokeRestart("muffleWarning") })
fmt <- function(b, se) sprintf("×%.2f [%.2f–%.2f]", exp(b), exp(b - 1.96 * se), exp(b + 1.96 * se))
cov_for <- function(a) {
  base <- subset(cv, assignment == a & !is.na(log_gdp) & !is.na(cfst_us))
  b <- subset(base, claude == 1)
  b$close_us <- -(b$cfst_us - mean(base$cfst_us)) / sd(base$cfst_us)
  b[, c("code", "eu", "log_gdp", "close_us")]
}
rows_for <- function(v, a, cvs) {
  dd <- merge(rw[rw$view == v & rw$assignment == a, c("code", "news", "y", "e")], cvs, by = "code")
  dd <- subset(dd, e > 0); dd$code <- factor(dd$code); dd
}
eu_other <- function(m) c(b = unname(coef(m)["eu"]), se = sqrt(vcov(m)["eu", "eu"]))

for (a in c("A", "B", "C")) {
  cvs <- cov_for(a)
  cat(sprintf("\n===== Assignment %s%s\n", a, if (a == "A") " (primary)" else " (sensitivity)"))
  # Code check: section 7 input rebuilt per name (reference sample included), coefficients only.
  nw <- 0; m7 <- g(rows_for("sec7", a, cvs)); e7 <- eu_other(m7)
  cat(sprintf("  code check, section 7 rebuilt: EU other %s, EU news %s\n", fmt(e7["b"], e7["se"]),
              fmt(coef(m7)["eu"] + coef(m7)["news:eu"],
                  sqrt(vcov(m7)["eu", "eu"] + vcov(m7)["news:eu", "news:eu"] + 2 * vcov(m7)["eu", "news:eu"]))))
  full <- rows_for("full", a, cvs); ret <- rows_for("retained", a, cvs)
  # The plan: a country that loses its other row (it had one in the full rows) is dropped from the
  # retained fit only, both rows. A country with no other row in the full rows keeps its news row in both.
  lost <- setdiff(as.character(full$code[full$news == 0]), as.character(ret$code[ret$news == 0]))
  ret <- droplevels(subset(ret, !(code %in% lost)))
  nw <- 0; mf <- g(full); mr <- g(ret); w0 <- nw
  ef <- eu_other(mf); er <- eu_other(mr)
  cat(sprintf("  full:     %d countries, other refusals %d; EU other %s\n", nlevels(full$code),
              sum(full$y[full$news == 0]), fmt(ef["b"], ef["se"])))
  cat(sprintf("  retained: %d countries, other refusals %d; EU other %s; countries losing their other row: %d\n",
              nlevels(ret$code), sum(ret$y[ret$news == 0]), fmt(er["b"], er["se"]), length(lost)))
  d0 <- ef["b"] - er["b"]
  rm_ <- function(e) sum(full$y[full$news == 0 & full$eu == e]) - sum(ret$y[ret$news == 0 & ret$eu == e])
  tot_ <- function(e) sum(full$y[full$news == 0 & full$eu == e])
  cat(sprintf("  [not in the plan] other-name refusals removed: EU %d of %d, non-EU %d of %d\n",
              rm_(1), tot_(1), rm_(0), tot_(0)))
  # Country cluster bootstrap of Delta: draw countries with replacement, relabel duplicates, refit both.
  set.seed(20261203)
  codes <- levels(full$code); picks <- replicate(B, sample(codes, replace = TRUE), simplify = FALSE)
  one <- function(pick) {
    mk <- function(dd) do.call(rbind, lapply(seq_along(pick), function(j) {
      x <- dd[dd$code == pick[j], ]; if (nrow(x)) x$code <- paste0(pick[j], "#", j); x }))
    fb <- mk(full); rb <- mk(ret)
    if (length(unique(fb$eu)) < 2 || length(unique(rb$eu[rb$news == 0])) < 2) return(c(NA, 0))
    fb$code <- factor(fb$code); rb$code <- factor(rb$code)
    nw <<- 0
    r <- tryCatch(eu_other(g(fb))["b"] - eu_other(g(rb))["b"], error = function(e) NA_real_)
    c(unname(r), nw)
  }
  res <- do.call(rbind, parallel::mclapply(picks, one, mc.cores = max(1L, parallel::detectCores() - 2L)))
  ds <- res[, 1]; fail <- sum(is.na(ds)); nw <- sum(res[, 2])
  q <- quantile(ds, c(.025, .975), na.rm = TRUE)
  cat(sprintf("  Delta = log RR_full - log RR_retained: %.3f [%.3f, %.3f] (bootstrap %d draws, %d failed, %d warnings; %d in the two main fits)\n",
              d0, q[1], q[2], B, fail, nw, w0))
  cat(sprintf("  share of the log effect removed: %.0f%%; RR_retained / RR_full = ×%.2f [%.2f–%.2f]\n",
              100 * d0 / ef["b"], exp(-d0), exp(-q[2]), exp(-q[1])))
  half <- d0 >= ef["b"] / 2; reach1 <- er["b"] - 1.96 * er["se"] <= 0
  cat(sprintf("  pre-stated M0 criterion (more than half the log effect gone and the retained interval reaching 1): %s; the EU multiplier %s after removal\n",
              if (half && reach1) "met, supports M0" else "not met", if (d0 > 0) "falls" else "rises"))
  # Descriptive: leave one member state out (full model).
  euc <- unique(as.character(full$code[full$eu == 1]))
  loo <- sapply(euc, function(s) { dd <- droplevels(subset(full, code != s)); unname(exp(eu_other(g(dd))["b"])) })
  o <- sort(loo)
  cat(sprintf("  [descriptive] leave one EU state out, EU other multiplier: min ×%.2f (without %s), max ×%.2f (without %s); below ×1.5: %s\n",
              o[1], names(o)[1], o[length(o)], names(o)[length(o)],
              if (any(o < 1.5)) paste(names(o)[o < 1.5], collapse = ", ") else "none"))
}
