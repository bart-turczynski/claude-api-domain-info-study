# Figures for the paper draft, built only from committed outputs.
# Run from the repository root: Rscript scripts/paper_figures.R
# Writes paper/figures/*.svg. Another folder and PDF instead of SVG, as scripts/paper_build.py asks
# for: Rscript scripts/paper_figures.R <folder> pdf
# Base R graphics and jsonlite. The typeface is the paper's, Latin Modern Roman, from the TeX installation.
# Inputs:
#   study/country-pooling.csv                        fig1 (claim W09)
#   study/country-explain/eu_news.out                fig2 (W14, W15)
#   study/ut1-categories.csv                         fig3 (W04 to W08)
#   study/news-like-rates.csv                        fig4 (W02)
#   study/deal-comparison/by_owner_size.out          fig4, fig6 (W24, L10)
#   study/deal-comparison/full-100k/results.json     fig4, fig6 (W24, L09)
#   study/siblings/*.txt                             fig5 (H04, H04b, H04c)
#   study/country-explain/ledger_deals.out           fig5 (L05c)
#   study/dispute-comparison/full-100k/results.json  fig6 (L03)
# No figure names a domain: countries, groups and categories only.
# Style: black and one gray, a second line also dashed; values printed at the points or in a column;
# an open point marks weak evidence (the interval includes 1, or fewer than 100 sites); one type
# size; no titles, the caption explains.

args <- commandArgs(TRUE)
out_dir <- if (length(args) >= 1) args[[1]] else "paper/figures"
device <- if (length(args) >= 2) args[[2]] else "svg"
stopifnot(length(args) <= 2, device %in% c("svg", "pdf"))
dir.create(out_dir, showWarnings = FALSE, recursive = TRUE)

# Point fontconfig at the TeX fonts only, before the first device opens.
if (!nzchar(Sys.which("kpsewhich"))) stop("kpsewhich is not installed: the figures take their typeface from TeX")
font <- suppressWarnings(system2("kpsewhich", "lmroman10-regular.otf", stdout = TRUE))
if (length(font) != 1 || !file.exists(font)) stop("kpsewhich finds no lmroman10-regular.otf (TeX package lm)")
conf <- file.path(tempdir(), "fonts.conf")
writeLines(c('<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd"><fontconfig>',
             sprintf("<dir>%s</dir><cachedir>%s</cachedir></fontconfig>", dirname(font), tempdir())), conf)
Sys.setenv(FONTCONFIG_FILE = conf)

gray <- "#8c8c8c"  # 3.4:1 on white, over the 3:1 that WCAG asks of graphics
S <- 4  # drawn at four times the size and scaled back on inclusion: cairo rounds glyph positions at 9 pt
hair <- 0.6 * S; thin <- 1.1 * S
num <- function(x) as.numeric(gsub("[,%]", "", x))
fmt <- function(x) format(x, big.mark = ",", trim = TRUE)
# The outputs hold three decimals, so a final 5 can round either way. The unrounded values decide:
# 3.31476 and 2.94530 (study/deal-comparison/findings.md, "Unrounded companion figures"); 2.0546 and
# 3.5747 (UT1 phishing and warez, from the expected counts that the exact Poisson limits imply).
ties <- c("2.055" = "2.05", "3.315" = "3.31", "2.945" = "2.95", "3.575" = "3.57")
half_up <- function(x, d) {
  z <- formatC(floor(x * 10^d + 0.5 + 1e-7) / 10^d, format = "f", digits = d)
  t <- ties[formatC(x, format = "f", digits = 3)]
  hit <- d == 2 & !is.na(t) & abs(x - round(x, 3)) < 1e-9
  z[hit] <- t[hit]
  z
}
one <- function(lines, pattern) {
  m <- regmatches(lines, regexec(pattern, lines, perl = TRUE)); m <- m[lengths(m) > 0]
  stopifnot(length(m) == 1); num(m[[1]][-1])
}
fig <- function(name, h, draw) {
  open <- if (device == "pdf") grDevices::cairo_pdf else grDevices::svg
  open(file.path(out_dir, paste0(name, ".", device)), width = 6.5 * S, height = h * S, pointsize = 9 * S, family = "Latin Modern Roman")
  par(cex = 1, cex.axis = 1, cex.lab = 1, tcl = -0.2, mgp = c(1.9, 0.4, 0), lend = 1, xpd = NA)
  draw(); invisible(dev.off())
}
xin <- function(i) grconvertX(i * S, "inches", "user")
yin <- function(i) grconvertY(i * S, "inches", "user")
mai <- function(...) par(mai = c(...) * S)
lab <- function(i, y, s, adj = 0, font = 1) if (length(s)) text(xin(i), grconvertY(grconvertY(y, "user", "inches") - strheight("0", "inches") / 2, "inches", "user"), s, adj = c(adj, 0), font = font)
ax <- function(side, at, labels = at) axis(side, at, labels, lwd = 0, lwd.ticks = hair, las = 1)
# A value beside (side 2 or 4) or above (3) a point; white behind it, so that no line runs through it.
val <- function(x, y, s, side = 3, gap = 0.06, white = FALSE) {
  px <- grconvertX(x, "user", "inches"); py <- grconvertY(y, "user", "inches")
  w <- strwidth(s, "inches"); h <- strheight("0", "inches"); side <- rep_len(side, length(s))
  cx <- px + ifelse(side == 4, 1, ifelse(side == 2, -1, 0)) * (gap * S + w / 2)
  cy <- py + (side == 3) * (gap * S + h / 2)
  X <- function(i) grconvertX(i, "inches", "user"); Y <- function(i) grconvertY(i, "inches", "user")
  if (white) rect(X(cx - w / 2 - 0.02 * S), Y(cy - h / 2 - 0.015 * S), X(cx + w / 2 + 0.02 * S), Y(cy + h / 2 + 0.015 * S), col = "white", border = NA)
  text(X(cx), Y(cy - h / 2), s, adj = c(0.5, 0))
}
within <- function(x, lim) stopifnot(length(x) > 0, !anyNA(x), x >= lim[1], x <= lim[2])  # nothing is drawn off its axis
weak <- function(lo, hi) lo <= 1 & hi >= 1
dot <- function(x, y, open = FALSE, col = "black", pch = 21) points(x, y, pch = pch, col = col, bg = ifelse(open, "white", col), cex = 1.05, lwd = thin)
# Rows of ratios on a log axis with a printed column: d has label, est, lo, hi; NA est is a heading.
forest <- function(d, y, xlim, ticks, axis_in, col_in, xlab) {
  mai(0.45, axis_in[1], 0.22, 6.5 - axis_in[2])
  plot(NA, xlim = xlim, ylim = c(min(y) - 0.6, max(y) + 0.5), log = "x", axes = FALSE, ann = FALSE, xaxs = "i", yaxs = "i")
  segments(1, par("usr")[3], 1, par("usr")[4], lty = 3, lwd = 0.8 * S)
  segments(xlim[1], par("usr")[3], xlim[2], par("usr")[3], lwd = hair)
  ax(1, ticks); mtext(xlab, 1, line = 1.5)
  h <- is.na(d$est)
  lab(0.05, y[h], d$label[h], font = 1)
  lab(if (any(h)) 0.2 else 0.05, y[!h], d$label[!h])
  e <- d[!h, ]; ye <- y[!h]
  within(c(e$est, e$lo, e$hi), xlim)
  segments(e$lo, ye, e$hi, ye, lwd = thin)
  dot(e$est, ye, weak(e$lo, e$hi))
  lab(col_in, ye, half_up(e$est, 2), adj = 1)
  lab(col_in + 0.1, ye, paste0("(", half_up(e$lo, 2), "–", half_up(e$hi, 2), ")"))
  text(xin(col_in - 0.3), par("usr")[4], "Ratio (95% interval)", adj = c(0, -0.3))
}

# Figure file 4: refusal by popularity and by owner size.
rates <- read.csv("study/news-like-rates.csv")
bands <- c("1-1k", "1k-10k", "10k-50k", "50k-100k")
band <- function(g) { r <- rates[rates$group == g, ]; r <- r[match(bands, r$band), ]; stopifnot(!anyNA(r$names)); r }
nl <- band("news-like"); ot <- band("other")
a <- 100 * cbind(nl$refused / nl$names, ot$refused / ot$names)
few <- nl$names < 100
own <- readLines("study/deal-comparison/by_owner_size.out")
s9 <- one(own, "^\\s+1-9, comparison, no\\s+([\\d,]+)\\s+([\\d,]+)\\s"); s10 <- one(own, "^\\s+10\\+, comparison, no\\s+([\\d,]+)\\s+([\\d,]+)\\s")
deal <- jsonlite::fromJSON("study/deal-comparison/full-100k/results.json", simplifyVector = FALSE)
cell <- deal$overlap[[5]]  # no deal, lawsuit or opt-out, owners of one domain
s1 <- c(cell$refused, cell$roots)
o <- rbind(s1, c(s9[2] - s1[1], s9[1] - s1[2]), rev(s10)); stopifnot(all(o == rbind(c(316, 4020), c(131, 853), c(19, 56))))
within(a, c(0.25, 80)); within(100 * o[, 1] / o[, 2], c(0, 40))
fig("fig4-popularity", 2.6, function() {
  layout(matrix(1:2, 1), widths = c(3.7, 2.8)); par(cex = 1)
  mai(0.58, 0.35, 0.32, 0.75)
  plot(NA, xlim = c(0.7, 4.15), ylim = c(0.25, 80), log = "y", axes = FALSE, ann = FALSE, xaxs = "i", yaxs = "i")
  segments(0.7, 0.25, 0.7, 80, lwd = hair); segments(0.7, 0.25, 4.15, 0.25, lwd = hair)
  ax(2, c(0.5, 1, 2, 5, 10, 20, 50)); ax(1, 1:4, gsub("-", "–", bands)); mtext("Popularity rank", 1, line = 1.5)
  lines(1:4, a[, 1], lwd = thin); lines(1:4, a[, 2], lwd = thin, lty = 2, col = gray)
  dot(1:4, a[, 1], few); dot(1:4, a[, 2], col = gray)
  val(1:4, a[, 1], half_up(a[, 1], 1)); val(1:4, a[, 2], half_up(a[, 2], 2))
  lab(grconvertX(4, "user", "inches") / S + 0.1, a[4, ], c("News-like", "Other"))
  text(xin(0.05), yin(2.5), "Refused (%), log scale", adj = c(0, 0.5))
  mai(0.58, 0.35, 0.32, 0.1); r <- 100 * o[, 1] / o[, 2]
  plot(NA, xlim = c(0.6, 3.4), ylim = c(0, 40), axes = FALSE, ann = FALSE, xaxs = "i", yaxs = "i")
  segments(0.6, 0, 0.6, 40, lwd = hair); segments(0.6, 0, 3.4, 0, lwd = hair)
  ax(2, seq(0, 40, 10)); ax(1, 1:3, c("1", "2–9", "10+")); mtext(paste(fmt(o[, 1]), "of", fmt(o[, 2])), 1, at = 1:3, line = 1.25)
  mtext("Domains per owner", 1, line = 2.3)
  lines(1:3, r, lwd = thin); dot(1:3, r, o[, 2] < 100)
  val(1:3 - c(0, 0.08, 0), r, half_up(r, 1), c(3, 3, 2), 0.08)
  text(xin(3.75), yin(2.5), "News-like refused (%)", adj = c(0, 0.5))
})

# Figure file 6: deals and lawsuits.
deal <- jsonlite::fromJSON("study/deal-comparison/full-100k/results.json")
su <- jsonlite::fromJSON("study/dispute-comparison/full-100k/results.json")$primary
cells <- own[(grep("^===== Cells 1", own) + 1):(grep("^===== Cells 2", own) - 1)]
size <- function(s) one(cells, paste0("^\\s+", s, "\\s+\\d+\\s+\\d+\\s+\\d+\\s+\\d+\\s+[\\d.]+\\s+([\\d.]+)\\s+([\\d.]+)\\s+([\\d.]+)\\s"))
R <- function(l, v = c(NA, NA, NA)) data.frame(label = l, est = v[1], lo = v[2], hi = v[3])
p <- deal$primary; co <- deal$companion
b <- rbind(R("Deal, no lawsuit"), R("Sites", c(p$oe_site, p$ci_site)), R("Owners", c(p$oe_owner, p$ci_owner)),
  R("Sites, owner has <10 domains", size("1-9")), R("Sites, owner has 10+ domains", size("10\\+")),
  R("Any deal"), R("Sites", c(co$oe_site, co$ci_site)), R("Owners", c(co$oe_owner, co$ci_owner)),
  R("Lawsuit"), R("Sites", c(su$oe_domain, su$ci_domain)), R("Owners", c(su$oe_owner, su$ci_owner)))
yb <- -(seq_len(nrow(b)) + c(rep(0, 5), rep(0.4, 3), rep(0.8, 3)))
fig("fig6-ties", 2.95, function() forest(b, yb, c(0.3, 8), c(0.5, 1, 2, 4, 8), c(2.15, 5.05), 5.55, "Refused / expected, log scale"))

# Figure file 5: signs of restricting AI access.
av <- readLines("study/siblings/agent-view-study.txt"); nw <- readLines("study/siblings/news-ai-access-study.txt")
rob <- function(l) sapply(c("listed", "not listed"), function(g) { x <- one(av, paste0("^  disallow ", l, ", ", g, ": (\\d+) of (\\d+) ")); 100 * x[1] / x[2] })
led <- one(readLines("study/country-explain/ledger_deals.out"), "^\\s+news-like\\s+in ledger (\\d+)/(\\d+) \\([\\d.]+%\\), not (\\d+)/(\\d+)")
ref <- led[1] + led[3]; alw <- led[2] + led[4] - ref; stopifnot(ref == 1076, alw == 5025)
srv <- sapply(c("on", "not on"), function(g) { x <- one(nw, paste0("^", g, " the blocklist: \\d+ domains, (\\d+) with a clear answer, (\\d+) refused")); 100 * x[2] / x[1] })
v <- rbind(rob("any Anthropic bot"), rob("ClaudeBot"), rob("GPTBot"), 100 * c(led[1] / ref, (led[2] - led[1]) / alw), srv)
within(v, c(0, 75))
fig("fig5-signs", 3.05, function() {
  mai(0.45, 2.0, 0.05, 0.75); yc <- -c(1, 2, 3, 4.9, 6.8)
  plot(NA, xlim = c(0, 75), ylim = c(-7.4, 0.2), axes = FALSE, ann = FALSE, xaxs = "i", yaxs = "i")
  rect(0, yc, v[, 1], yc + 0.38, col = "black", border = NA); rect(0, yc - 0.42, v[, 2], yc - 0.04, col = gray, border = NA)
  segments(0, -7.4, 75, -7.4, lwd = hair); ax(1, c(0, 25, 50, 75)); mtext("Sites (%)", 1, line = 1.5)
  pc <- function(x) c(half_up(x[1:4], 1), half_up(x[5], 2))
  val(v[, 1], yc + 0.19, paste0(pc(v[, 1]), c("  on blocklist", rep("", 4))), 4)
  val(v[, 2], yc - 0.23, paste0(pc(v[, 2]), c("  not on blocklist", rep("", 4))), 4)
  lab(0.2, yc, c("Disallows any Anthropic bot", "Disallows ClaudeBot", "Disallows GPTBot", "Opted out of Common Crawl", "Turns away a research bot"))
  lab(0.05, c(-0.2, -4.1, -6.0), c("Top 3,000, readable robots.txt", "News-like, top 100k", "News, clear server response"))
})

# Figure file 1: countries, one panel per way of assigning a country.
assign <- c(A = "ccTLD", B = "Wikidata HQ", C = "CrUX audience")
pool <- read.csv("study/country-pooling.csv", colClasses = c(code = "character"))
codes <- c(fr = "France", de = "Germany", gb = "United Kingdom", pl = "Poland", us = "United States", cn = "China", ru = "Russia")
panels <- function(n_draw, xlim, ticks, ylim, xlab, left = 1.15) {
  w <- (6.5 - left) / 3; layout(matrix(1:3, 1), widths = c(left + w, w, w)); par(cex = 1)
  for (i in 1:3) {
    mai(0.45, if (i == 1) left + 0.08 else 0.08, 0.25, 0.08)
    plot(NA, xlim = xlim, ylim = ylim, log = "x", axes = FALSE, ann = FALSE, xaxs = "i", yaxs = "i")
    segments(1, ylim[1], 1, ylim[2], lty = 3, lwd = 0.8 * S); segments(xlim[1], ylim[1], xlim[2], ylim[1], lwd = hair)
    ax(1, ticks); mtext(assign[[i]], 3, line = 0.4); if (i == 2) mtext(xlab, 1, line = 1.5)
    n_draw(names(assign)[i], i == 1)
  }
}
fig("fig1-countries", 3.1, function() panels(function(k, first) {
  s <- pool[pool$level == "country" & pool$assignment == k & pool$code %in% names(codes), ]; y <- -match(s$code, names(codes))
  within(c(s$pooled_ratio, s$pooled_lower, s$pooled_upper), c(0.02, 8)); stopifnot(nrow(s) == length(codes))
  segments(s$pooled_lower, y, s$pooled_upper, y, lwd = thin); dot(s$pooled_ratio, y, weak(s$pooled_lower, s$pooled_upper))
  val(s$pooled_ratio, y, half_up(s$pooled_ratio, 2), white = TRUE)
  if (first) lab(0.05, -seq_along(codes), codes)
}, c(0.02, 8), c(0.1, 1, 5), c(-7.5, -0.4), "Refused / expected, log scale"))

# Figure file 2: EU and non-EU.
eu <- readLines("study/country-explain/eu_news.out"); blocks <- split(eu, cumsum(grepl("^===== ", eu)))
groups <- c("EU, news-like", "non-EU, news-like", "EU, other", "non-EU, other")
m <- sapply(names(assign), function(k) {
  bl <- blocks[[which(sapply(blocks, function(x) grepl(paste0("^===== Assignment ", k, " "), x[1])))]]
  sapply(groups, function(g) one(bl, paste0("^\\s+", g, "\\s+\\d+\\s+\\d+\\s+[\\d.]+\\s+([\\d.]+)\\s")))
})
within(m, c(0.35, 5))
for (g in c("all kept, news-like", "all kept, other"))  # the dotted line: 1 by construction
  stopifnot(one(eu, paste0("^\\s+", g, "\\s+\\d+\\s+\\d+\\s+[\\d.]+\\s+([\\d.]+)\\s")) == 1)
fig("fig2-eu", 2.1, function() panels(function(k, first) {
  y <- -c(1, 2, 3.4, 4.4); dot(m[, k], y); val(m[, k], y, half_up(m[, k], 2), ifelse(m[, k] < 1, 2, 4), 0.08)
  if (first) lab(0.05, y, c("News-like, EU", "News-like, non-EU", "Other, EU", "Other, non-EU"))
}, c(0.35, 5), c(0.5, 1, 2, 4), c(-5, -0.4), "Refused / expected, log scale", left = 1.3))

# Figure file 3: UT1 categories, roots only.
ut <- read.csv("study/ut1-categories.csv"); ut <- ut[ut$kind == "root", ]
cats <- c(press = "Press", warez = "Piracy", vpn = "VPN", redirector = "Redirector", adult = "Adult", gambling = "Gambling", phishing = "Phishing", malware = "Malware")
u <- ut[match(names(cats), ut$category), ]
k <- data.frame(label = unname(cats), est = u$ratio_rank_news, lo = u$ratio_rank_news_lo, hi = u$ratio_rank_news_hi)
fig("fig3-categories", 2.4, function() {
  forest(k, -seq_len(8), c(0.15, 30), c(0.2, 1, 5, 25), c(2.15, 5.05), 5.55, "Refused / expected, log scale")
  lab(1.95, -seq_len(8), paste(fmt(u$refused), "of", fmt(u$names)), adj = 1)
  text(xin(1.95), par("usr")[4], "Refused", adj = c(1, -0.3))
})
cat("wrote", length(list.files(out_dir, pattern = paste0(device, "$"))), "figures to", out_dir, "\n")
