# Entry point.
#
#   Rscript run.R --refetch   ask domain_info about the Tranco top 100k
#                             (network; resumes a stopped run)
#   Rscript run.R             the table and counts from the stored run
#                             (offline)
#   Rscript run.R --tld-hint  the tld_language_hint column (offline; needs rurl)
#
# Settings: config/domaininfo.dcf. Code: R/domaininfo.R, R/tld_language.R.

args <- commandArgs(trailingOnly = TRUE)
unknown <- setdiff(args, c("--refetch", "--tld-hint"))
if (length(unknown) > 0L) {
  stop("unknown argument(s): ", paste(unknown, collapse = " "), call. = FALSE)
}
if (all(c("--refetch", "--tld-hint") %in% args)) {
  stop("--refetch and --tld-hint are separate runs", call. = FALSE)
}

root <- local({
  f <- sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE))
  if (length(f) == 1L) dirname(normalizePath(f)) else getwd()
})
for (f in list.files(file.path(root, "R"), pattern = "[.]R$", full.names = TRUE)) {
  source(f, local = FALSE)
}

if ("--refetch" %in% args) {
  res <- refetch_domaininfo(root)
  quit(save = "no", status = if (identical(res$status, "done")) 0L else 1L)
}
if ("--tld-hint" %in% args) {
  run_tld_language_offline(root)
  quit(save = "no", status = 0L)
}
run_domaininfo_offline(root)
