src <- readLines("scripts/country_pooling.R"); end <- grep("^byar <- ", src) - 1
eval(parse(text = src[1:end]))
rt <- function(p) read.csv(p, colClasses = "character", na.strings = NULL, encoding = "UTF-8")
g <- rt("config/country-m49.csv"); al <- rt("config/country-wikidata-aliases.csv")
d <- rt("data/derived/domaininfo-names.csv"); wd <- rt("data/derived/wikidata-facts.csv"); cr <- rt("data/derived/crux-features.csv")
a <- country_assignments(d$name, wd, cr, g, al)
of <- rt("data/derived/owner-families.csv")
o <- of[match(d$name, of$domain), ]
w <- wd[match(d$name, wd$domain), ]
out <- data.frame(name = d$name, rank = d$rank, can_fetch = d$can_fetch, A = a$A, B = a$B, C = a$C,
                  family_label = o$family_label, n_label = o$n_label, family_wd = o$family_wd, n_wd = o$n_wd,
                  wd_owners = o$wd_owners, wd_label = w$wd_label, wd_p31 = w$wd_p31_label)
write.csv(out, commandArgs(TRUE)[1], row.names = FALSE, na = "")
