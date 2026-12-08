# The tld_language_hint column (study/labels.md Field 3, Q8).
#
# A fixed rule from the domain's ending. It is never a model output and never
# evidence for a method's `language` column. The suffix is the public suffix
# from rurl::get_tld (ICANN section, so co.uk and com.au stay whole). Its last
# label, when config/tld-language.csv has a row for it, gives that country's
# language; anything else is unknown. The name's wording is not used.
#
# Four parts:
# - tld_language_table(): reads and checks config/tld-language.csv.
# - tld_suffix(): the public suffix of each name, from rurl.
# - tld_language_hint(): the hint for suffixes, from the table. Pure.
# - run_tld_language_offline(): `Rscript run.R --tld-hint`. Reads the stored
#   Tranco list and the table, writes data/derived/tld-language-hint.csv
#   (gitignored), its manifest tld-language-hint.sha256 (tracked) and the
#   versions sidecar tld-language-hint.json (tracked). Needs rurl; reads no raw
#   run and no network.

tld_language_script_tags <- c("zh-Hans", "zh-Hant", "sr-Cyrl", "sr-Latn")

# The lookup table: columns code, language, note. code is the lower-case last
# label of a suffix (two or three letters, or an xn-- IDN code); language is up
# to three BCP 47 codes separated by ";", most prominent first, or `unknown`
# alone for a repurposed or non-country code, whose note says why. Stops on a
# duplicate code, an upper-case or malformed code, an empty language or an
# empty piece of one, more than three languages, a region subtag, a language
# that is not a code, or unknown with anything else or with no note.
tld_language_table <- function(path) {
  t <- utils::read.csv(path, colClasses = "character", na.strings = character(),
                       encoding = "UTF-8")
  if (!identical(names(t), c("code", "language", "note"))) {
    stop(path, ": columns must be code, language, note", call. = FALSE)
  }
  code <- t$code
  if (anyDuplicated(code)) {
    stop(path, ": duplicate code ", code[anyDuplicated(code)], call. = FALSE)
  }
  for (i in seq_along(code)) {
    if (grepl("[A-Z]", code[i])) {
      stop(path, ": code ", code[i], " must be lower-case", call. = FALSE)
    }
    if (!grepl("^([a-z]{2,3}|xn--[a-z0-9-]+)$", code[i])) {
      stop(path, ": code ", code[i], " must be two or three letters or an xn-- IDN code",
           call. = FALSE)
    }
    lang <- t$language[i]
    if (!nzchar(lang)) stop(path, ": code ", code[i], " has an empty language", call. = FALSE)
    if (grepl("unknown", lang, fixed = TRUE)) {
      if (lang != "unknown") {
        stop(path, ": code ", code[i], " gives unknown, which has to be the only value",
             call. = FALSE)
      }
      if (!nzchar(t$note[i])) {
        stop(path, ": code ", code[i], " gives unknown and needs a note saying why",
             call. = FALSE)
      }
      next
    }
    if (startsWith(lang, ";") || endsWith(lang, ";") || grepl(";;", lang, fixed = TRUE)) {
      stop(path, ": code ", code[i], " has an empty language piece", call. = FALSE)
    }
    tags <- strsplit(lang, ";", fixed = TRUE)[[1L]]
    if (length(tags) > 3L) {
      stop(path, ": code ", code[i], " gives ", length(tags), " languages; at most three",
           call. = FALSE)
    }
    for (tg in tags) {
      if (grepl("-", tg, fixed = TRUE) && !(tg %in% tld_language_script_tags)) {
        stop(path, ": code ", code[i], " language '", tg, "' has a region subtag or a ",
             "script not allowed here (only ", paste(tld_language_script_tags, collapse = ", "),
             ")", call. = FALSE)
      }
      if (!(tg %in% tld_language_script_tags) && !grepl("^[a-z]{2,3}$", tg)) {
        stop(path, ": code ", code[i], " language '", tg, "' is not a language code",
             call. = FALSE)
      }
    }
  }
  data.frame(code = code, language = t$language, note = t$note, stringsAsFactors = FALSE)
}

# The one rurl guard: rurl 3.1.0 or later. Called by the suffix and the build.
tld_need_rurl <- function() {
  if (!requireNamespace("rurl", quietly = TRUE) || utils::packageVersion("rurl") < "3.1.0") {
    stop("the tld hint needs the rurl package, version 3.1.0 or later (CRAN or r-universe)",
         call. = FALSE)
  }
  invisible(TRUE)
}

# The public suffix of each name, from rurl (ICANN section). NA for a name with
# no known suffix. Vectorised; no network.
tld_suffix <- function(names) {
  tld_need_rurl()
  as.character(rurl::get_tld(names, source = "icann"))
}

# The hint for each public suffix: the table's language for its last label, or
# unknown (no row, or no suffix). Pure: the table and suffixes are the only input.
tld_language_hint <- function(suffix, table) {
  last <- sub(".*[.]", "", suffix)
  hit <- match(last, table$code)
  out <- rep("unknown", length(suffix))
  ok <- !is.na(hit)
  out[ok] <- table$language[hit[ok]]
  out
}

tld_language_versions <- function() {
  list(rurl = as.character(utils::packageVersion("rurl")),
       pslr = as.character(utils::packageVersion("pslr")))
}

# The column for names (tranco_names(): name and rank). The versions are not
# in it: they go to the sidecar, so the CSV's bytes depend on the hints and
# suffixes only.
tld_language_rows <- function(nm, table) {
  suffix <- tld_suffix(nm$name)
  data.frame(rank = as.integer(nm$rank), name = nm$name, suffix = suffix,
             tld_language_hint = tld_language_hint(suffix, table),
             stringsAsFactors = FALSE)
}

# The entry point of `Rscript run.R --tld-hint`. Writes the CSV and its manifest
# (tracked) and the sidecar tld-language-hint.json (tracked): the rurl and pslr
# versions that made the CSV. The PSL snapshot is pslr's, so a new pslr can
# change suffixes. Returns the CSV's path.
run_tld_language_offline <- function(root) {
  tld_need_rurl()
  cfg <- domaininfo_config_paths(read_domaininfo_config(
    file.path(root, "config", "domaininfo.dcf")), root)
  table <- tld_language_table(file.path(root, "config", "tld-language.csv"))
  nm <- tranco_names(cfg$tranco_file, cfg$top_n)
  rows <- tld_language_rows(nm, table)
  dir.create(cfg$derived_dir, recursive = TRUE, showWarnings = FALSE)
  csv <- file.path(cfg$derived_dir, "tld-language-hint.csv")
  write_atomic(function(p) write_csv_bytes(rows, p), csv)
  write_atomic(function(p) {
    con <- file(p, open = "wb")
    on.exit(close(con))
    writeLines(paste0(unname(tools::sha256sum(csv)), "  ", basename(csv)), con, sep = "\n")
  }, file.path(cfg$derived_dir, "tld-language-hint.sha256"))
  v <- tld_language_versions()
  write_atomic(function(p) {
    writeLines(as.character(jsonlite::toJSON(
      list(rurl_version = v$rurl, pslr_version = v$pslr, names = nrow(rows)),
      auto_unbox = TRUE, pretty = TRUE)), p)
  }, file.path(cfg$derived_dir, "tld-language-hint.json"))
  message("Built the tld language hint for ", nrow(rows), " names into ", cfg$derived_dir, ".")
  invisible(csv)
}
