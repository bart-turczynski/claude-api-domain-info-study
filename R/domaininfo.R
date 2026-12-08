# Claude's domain_info answers for the Tranco top 100,000.
#
# Ported from news-ai-access R/domaininfo.R, whose 2026-11-10
# run asked 49,913 names. The request, parsing, storage, resume, 429 and
# Retry-After handling and stop rules are that runner's, unchanged; the names
# come from a stored Tranco list instead of the census frame and its chains,
# and the frame/chain/per-target tables are dropped.
#
# The endpoint answers one bare host with {"domain", "can_fetch"}. It is
# case-insensitive, ignores a trailing dot and matches suffixes on label
# boundaries; a URL or host:port answers true even for a listed host, so only
# bare hosts are sent. Claude Code's WebFetch sends new URL(url).hostname
# (2.1.322), so the bare registrable domain is what a fetch of it looks up.
#
# Four parts:
# - tranco_names(): the names, from the stored Tranco list. Offline.
# - run_domaininfo(): asks the endpoint for each name without an answer yet,
#   one request at a time, appending every attempt to answers.tsv. Network.
# - refetch_domaininfo(): the entry point (`Rscript run.R --refetch`): builds
#   the names, runs, and resumes after a stop.
# - run_domaininfo_offline(): the table and counts from the stored run.

domaininfo_config_fields <- c("endpoint", "user_agent", "vantage", "tranco_list_id",
                              "tranco_file", "top_n", "run_dir",
                              "interval_min_s", "interval_max_s", "seed", "timeout_s",
                              "retry_after_min_s", "retry_after_cap_s", "max_consecutive_429",
                              "max_consecutive_failures", "max_attempts", "retry_base_s",
                              "stop_pause_s", "max_stops", "derived_dir")

read_domaininfo_config <- function(path = "config/domaininfo.dcf") {
  lines <- readLines(path, warn = FALSE, encoding = "UTF-8")
  lines <- lines[nzchar(trimws(lines)) & !startsWith(lines, "#")]
  tc <- textConnection(lines)
  on.exit(close(tc))
  m <- read.dcf(tc)
  if (nrow(m) != 1L) stop(path, ": expected one record, found ", nrow(m), call. = FALSE)
  raw <- as.list(m[1L, ])
  missing <- setdiff(domaininfo_config_fields, names(raw))
  unknown <- setdiff(names(raw), domaininfo_config_fields)
  if (length(missing) > 0L || length(unknown) > 0L) {
    stop(path, ": missing field(s) [", paste(missing, collapse = ", "),
         "], unknown field(s) [", paste(unknown, collapse = ", "), "]", call. = FALSE)
  }
  one <- function(key) if (is.na(raw[[key]])) "" else trimws(raw[[key]])
  num <- function(key, integer = FALSE, min = 0) {
    v <- suppressWarnings(as.numeric(one(key)))
    if (length(v) != 1L || is.na(v) || v < min) {
      stop(path, ": ", key, " must be a number of at least ", min, call. = FALSE)
    }
    if (integer) {
      if (v != round(v)) stop(path, ": ", key, " must be whole", call. = FALSE)
      v <- as.integer(v)
    }
    v
  }
  cfg <- list(
    endpoint = one("endpoint"),
    user_agent = one("user_agent"),
    vantage = one("vantage"),
    tranco_list_id = one("tranco_list_id"),
    tranco_file = one("tranco_file"),
    top_n = num("top_n", integer = TRUE, min = 1),
    run_dir = one("run_dir"),
    interval_min_s = num("interval_min_s"),
    interval_max_s = num("interval_max_s"),
    seed = num("seed", integer = TRUE),
    timeout_s = num("timeout_s", min = 1),
    retry_after_min_s = num("retry_after_min_s"),
    retry_after_cap_s = num("retry_after_cap_s"),
    max_consecutive_429 = num("max_consecutive_429", integer = TRUE, min = 1),
    max_consecutive_failures = num("max_consecutive_failures", integer = TRUE, min = 1),
    max_attempts = num("max_attempts", integer = TRUE, min = 1),
    retry_base_s = num("retry_base_s"),
    stop_pause_s = num("stop_pause_s"),
    max_stops = num("max_stops", integer = TRUE),
    derived_dir = one("derived_dir")
  )
  if (!grepl("^https://[^/?#]+/[^?#]*$", cfg$endpoint)) {
    stop(path, ": endpoint must be an https URL with no query", call. = FALSE)
  }
  if (cfg$interval_max_s < cfg$interval_min_s) {
    stop(path, ": interval_max_s is below interval_min_s", call. = FALSE)
  }
  if (cfg$retry_after_cap_s < cfg$retry_after_min_s) {
    stop(path, ": retry_after_cap_s is below retry_after_min_s", call. = FALSE)
  }
  for (k in c("user_agent", "vantage", "tranco_list_id", "tranco_file", "run_dir",
              "derived_dir")) {
    if (!nzchar(cfg[[k]])) stop(path, ": ", k, " must be set", call. = FALSE)
  }
  cfg
}

# Paths in cfg made absolute against root, unless already absolute.
domaininfo_config_paths <- function(cfg, root) {
  abs <- function(p) ifelse(grepl("^(/|[A-Za-z]:)", p), p, file.path(root, p))
  for (k in c("tranco_file", "run_dir", "derived_dir")) cfg[[k]] <- abs(cfg[[k]])
  cfg
}

# ---- names -----------------------------------------------------------------

# A host as the endpoint should get it: lower case, no trailing dot; NA for an
# IP literal, a host with no dot, or anything that is not letters, digits,
# hyphens, underscores and dots (a Tranco list is already IDNA-encoded).
domaininfo_host <- function(x) {
  h <- sub("[.]$", "", tolower(trimws(as.character(x))))
  ok <- !is.na(h) & grepl("^[a-z0-9_-]+([.][a-z0-9_-]+)+$", h) & !grepl("^[0-9.]+$", h)
  h[!ok] <- NA_character_
  h
}

# The first top_n rows of a stored Tranco list (CSV "rank,domain", no header):
# a data frame of name and rank, in rank order. Stops unless the ranks run
# 1..top_n, every name is a host the endpoint can be asked about, and no name
# repeats.
tranco_names <- function(path, top_n) {
  t <- utils::read.csv(path, header = FALSE, col.names = c("rank", "domain"),
                       colClasses = c("integer", "character"), nrows = top_n,
                       na.strings = character(), strip.white = FALSE)
  if (nrow(t) != top_n || !identical(t$rank, seq_len(top_n))) {
    stop(path, ": expected ranks 1 to ", top_n, call. = FALSE)
  }
  h <- domaininfo_host(t$domain)
  bad <- is.na(h) | h != t$domain
  if (any(bad)) {
    stop(path, ": ", sum(bad), " row(s) not a bare lower-case host (",
         paste(utils::head(t$domain[bad], 5L), collapse = ", "), ")", call. = FALSE)
  }
  if (anyDuplicated(h)) stop(path, ": repeated names", call. = FALSE)
  data.frame(name = h, rank = t$rank)
}

# ---- stored attempts ---------------------------------------------------------

domaininfo_answer_cols <- c("time", "name", "attempt", "final", "http_status", "can_fetch",
                            "echoed", "retry_after", "error", "body")

# A field for one tab-separated line: backslash, tab, CR and LF escaped. A
# U+0001 in the text is dropped, since the reader uses it as a placeholder.
domaininfo_field <- function(x) {
  x <- ifelse(is.na(x), "", as.character(x))
  x <- gsub("\001", "", x, fixed = TRUE)
  x <- gsub("\\", "\\\\", x, fixed = TRUE)
  x <- gsub("\t", "\\t", x, fixed = TRUE)
  x <- gsub("\r", "\\r", x, fixed = TRUE)
  gsub("\n", "\\n", x, fixed = TRUE)
}

domaininfo_unescape <- function(x) {
  x <- gsub("\\\\", "\001", x, fixed = TRUE)
  x <- gsub("\\t", "\t", x, fixed = TRUE)
  x <- gsub("\\r", "\r", x, fixed = TRUE)
  x <- gsub("\\n", "\n", x, fixed = TRUE)
  gsub("\001", "\\", x, fixed = TRUE)
}

domaininfo_append <- function(path, row) {
  vals <- vapply(domaininfo_answer_cols, function(k) domaininfo_field(row[[k]]), character(1L))
  con <- file(path, open = "ab")
  on.exit(close(con))
  writeLines(enc2utf8(paste(vals, collapse = "\t")), con, sep = "\n", useBytes = TRUE)
}

# A run killed mid-write leaves a last line without its newline: end it, so
# the next append starts a line of its own (the torn line is then dropped on
# read).
domaininfo_repair_tail <- function(path) {
  size <- file.size(path)
  if (is.na(size) || size == 0L) return(invisible())
  con <- file(path, "rb")
  seek(con, size - 1L)
  last <- readBin(con, "raw", 1L)
  close(con)
  if (!identical(last, as.raw(0x0A))) cat("\n", file = path, append = TRUE)
  invisible()
}

# The stored attempts of a run, every field as text, unescaped. A line with
# the wrong number of fields, or whose final field is not TRUE or FALSE (a
# line torn by a kill), is dropped with a warning.
read_domaininfo_answers <- function(run_dir) {
  p <- file.path(run_dir, "answers.tsv")
  lines <- readLines(p, warn = FALSE, encoding = "UTF-8")
  if (length(lines) < 1L || lines[1L] != paste(domaininfo_answer_cols, collapse = "\t")) {
    stop(p, ": unexpected header", call. = FALSE)
  }
  lines <- lines[-1L]
  lines <- lines[nzchar(lines)]
  empty <- as.data.frame(stats::setNames(rep(list(character()), length(domaininfo_answer_cols)),
                                         domaininfo_answer_cols))
  if (!length(lines)) return(empty)
  # A sentinel field keeps a trailing empty field (an empty body), which
  # strsplit would drop; stored text holds no U+0001 (domaininfo_field).
  parts <- lapply(strsplit(paste0(lines, "\t\001"), "\t", fixed = TRUE),
                  function(x) x[-length(x)])
  ok <- lengths(parts) == length(domaininfo_answer_cols)
  ok[ok] <- vapply(parts[ok], function(x) x[4L] %in% c("TRUE", "FALSE"), logical(1L))
  if (any(!ok)) warning(p, ": dropped ", sum(!ok), " malformed line(s)", call. = FALSE)
  if (!any(ok)) return(empty)
  m <- matrix(unlist(parts[ok]), ncol = length(domaininfo_answer_cols), byrow = TRUE)
  out <- as.data.frame(m, stringsAsFactors = FALSE)
  names(out) <- domaininfo_answer_cols
  for (k in domaininfo_answer_cols) out[[k]] <- domaininfo_unescape(out[[k]])
  out
}

# ---- the run -----------------------------------------------------------------

# One GET. Returns a list with http_status (NA on a transport failure),
# retry_after, body (text) and error (NA, or the transport error's message).
domaininfo_request <- function(name, endpoint, user_agent, timeout_s) {
  req <- httr2::request(endpoint)
  req <- httr2::req_url_query(req, domain = name)
  req <- httr2::req_user_agent(req, user_agent)
  req <- httr2::req_headers(req, Accept = "application/json")
  req <- httr2::req_timeout(req, timeout_s)
  req <- httr2::req_error(req, is_error = function(resp) FALSE)
  resp <- tryCatch(httr2::req_perform(req), error = function(e) e)
  if (inherits(resp, "error")) {
    return(list(http_status = NA_integer_, retry_after = NA_character_, body = "",
                error = paste0("transport: ", conditionMessage(resp))))
  }
  ra <- httr2::resp_header(resp, "retry-after")
  body <- tryCatch(httr2::resp_body_string(resp, encoding = "UTF-8"),
                   error = function(e) "")
  list(http_status = as.integer(httr2::resp_status(resp)),
       retry_after = if (is.null(ra)) NA_character_ else ra,
       body = body, error = NA_character_)
}

# A 200's body read: can_fetch TRUE/FALSE and the echoed domain, or an error.
# Only a JSON object with a logical can_fetch counts; names match exactly.
domaininfo_parse <- function(body, name) {
  # parse_json, not fromJSON: fromJSON reads a URL or a file path it is given.
  j <- tryCatch(jsonlite::parse_json(body, simplifyVector = TRUE), error = function(e) NULL)
  bad <- list(can_fetch = NA, echoed = NA_character_, error = "bad_body")
  if (!is.list(j) || is.data.frame(j)) return(bad)
  cf <- j[["can_fetch", exact = TRUE]]
  if (!is.logical(cf) || length(cf) != 1L || is.na(cf)) return(bad)
  d <- j[["domain", exact = TRUE]]
  echoed <- if (is.character(d) && length(d) == 1L) d else NA_character_
  err <- if (!identical(echoed, name)) "echo_mismatch" else NA_character_
  list(can_fetch = cf, echoed = echoed, error = err)
}

# The run directory's lock, a directory made with one exclusive create and
# holding the owner's pid: refused while another live process holds it; a
# lock left by a dead process is taken over once. Returns the lock's path, to
# unlink(recursive = TRUE) on exit.
domaininfo_lock <- function(run_dir) {
  dir.create(run_dir, recursive = TRUE, showWarnings = FALSE)
  lock <- file.path(run_dir, "lock")
  for (try in 1:2) {
    if (dir.create(lock, showWarnings = FALSE)) {
      writeLines(as.character(Sys.getpid()), file.path(lock, "pid"))
      return(lock)
    }
    pid <- suppressWarnings(as.integer(readLines(file.path(lock, "pid"), warn = FALSE)[1L]))
    if (length(pid) == 1L && !is.na(pid) && isTRUE(tools::pskill(pid, 0L))) {
      stop(run_dir, ": another process (pid ", pid, ") is running this run", call. = FALSE)
    }
    unlink(lock, recursive = TRUE)
  }
  stop(run_dir, ": could not take the run's lock", call. = FALSE)
}

# Ask the endpoint for every name in names (tranco_names()) that has no answer
# yet in run_dir/answers.tsv (a final row with can_fetch TRUE or FALSE), one
# request at a time, in the order given. The first call writes names.tsv and
# run.dcf; a later call must find the same names (names_sha256) and resumes,
# asking again every name whose last final row was a failure.
#
# Each attempt is one row of answers.tsv; a name's last row in a session has
# final TRUE, unless the session stopped on it. attempt counts the name's
# tries since its last final row (a resumed name goes on counting); a 429 row
# has attempt 0 and does not count. A 429 waits Retry-After (at least
# retry_after_min_s); a 5xx or transport failure waits Retry-After or
# retry_base_s times the attempt, whichever is longer, and is retried up to
# max_attempts; any other status is final.
#
# The run stops, to be resumed, after max_consecutive_429 answers of 429 in a
# row, after max_consecutive_failures failed requests in a row (anything but
# a 200 with a readable body), or when a Retry-After asks for more than
# retry_after_cap_s. Names that failed in an earlier session are asked last,
# so a block of them cannot stop every resume before the rest are asked.
# Returns list(status = "done" or "stopped", wait = seconds the server asked
# for or NA, reason, answered = names answered in this session).
#
# extra_meta: more fields for run.dcf on the first call (the list id).
# hold_lock FALSE: the caller holds the run's lock (refetch_domaininfo()).
# now, sleep, runif and request are injectable for tests.
run_domaininfo <- function(names, run_dir, cfg, extra_meta = list(),
                           now = Sys.time, sleep = Sys.sleep, runif = stats::runif,
                           request = domaininfo_request, log = message, hold_lock = TRUE) {
  stopifnot(is.data.frame(names), "name" %in% names(names), !anyDuplicated(names$name))
  dir.create(run_dir, recursive = TRUE, showWarnings = FALSE)
  if (hold_lock) {
    lock <- domaininfo_lock(run_dir)
    on.exit(unlink(lock, recursive = TRUE), add = TRUE)
  }
  names_path <- file.path(run_dir, "names.tsv")
  names_lines <- c(paste(names(names), collapse = "\t"),
                   do.call(paste, c(lapply(names, function(x) {
                     if (is.logical(x)) ifelse(x, "TRUE", "FALSE") else domaininfo_field(x)
                   }), sep = "\t")))
  names_sha <- unname(tools::sha256sum(bytes = charToRaw(enc2utf8(
    paste0(paste(names_lines, collapse = "\n"), "\n")))))
  dcf_path <- file.path(run_dir, "run.dcf")
  answers_path <- file.path(run_dir, "answers.tsv")
  if (file.exists(dcf_path)) {
    old <- read.dcf(dcf_path)
    if (!identical(unname(old[1L, "names_sha256"]), names_sha)) {
      stop(run_dir, ": names differ from the run's names.tsv (names_sha256)", call. = FALSE)
    }
  } else {
    write_atomic(function(p) {
      con <- file(p, open = "wb")
      on.exit(close(con))
      writeLines(enc2utf8(names_lines), con, sep = "\n", useBytes = TRUE)
    }, names_path)
    meta <- data.frame(
      run_id = basename(run_dir),
      started = utc_stamp(now()),
      endpoint = cfg$endpoint,
      user_agent = cfg$user_agent,
      vantage = cfg$vantage,
      n_names = nrow(names),
      names_sha256 = names_sha,
      interval_s = paste(cfg$interval_min_s, cfg$interval_max_s),
      seed = cfg$seed,
      timeout_s = cfg$timeout_s,
      retry_after_s = paste(cfg$retry_after_min_s, cfg$retry_after_cap_s),
      max_consecutive = paste(cfg$max_consecutive_429, cfg$max_consecutive_failures),
      max_attempts = cfg$max_attempts,
      retry_base_s = cfg$retry_base_s,
      r_version = R.version.string,
      httr2_version = as.character(utils::packageVersion("httr2")),
      stringsAsFactors = FALSE)
    for (k in names(extra_meta)) meta[[k]] <- as.character(extra_meta[[k]])
    write_atomic(function(p) write.dcf(meta, p, width = 10000L), dcf_path)
  }
  if (!file.exists(answers_path)) {
    write_atomic(function(p) {
      con <- file(p, open = "wb")
      on.exit(close(con))
      writeLines(paste(domaininfo_answer_cols, collapse = "\t"), con, sep = "\n")
    }, answers_path)
  }
  domaininfo_repair_tail(answers_path)
  a <- read_domaininfo_answers(run_dir)
  answered <- a$name[a$final == "TRUE" & a$can_fetch %in% c("TRUE", "FALSE")]
  todo <- names$name[!names$name %in% answered]
  failed_before <- todo %in% a$name[a$final == "TRUE"]
  todo <- c(todo[!failed_before], todo[failed_before])
  # Tries since each pending name's last final row.
  prior <- integer()
  if (nrow(a)) {
    pend <- a[a$name %in% todo, , drop = FALSE]
    pend$i <- seq_len(nrow(pend))
    last_final <- tapply(ifelse(pend$final == "TRUE", pend$i, 0L), pend$name, max)
    after <- pend$i > last_final[pend$name] & pend$attempt != "0"
    prior <- table(pend$name[after])
  }
  log(sprintf("domain_info: %d names, %d answered, %d to ask", nrow(names),
              length(unique(answered)), length(todo)))
  # A seed per resume, so a resumed run does not replay the same waits.
  set.seed(cfg$seed + nrow(a))
  in_a_row_429 <- 0L
  in_a_row_fail <- 0L
  first <- TRUE
  n_answered <- 0L
  stopped <- function(reason, wait = NA_real_, left) {
    log(sprintf("domain_info: stopped (%s); %d of %d names left", reason, left, length(todo)))
    list(status = "stopped", wait = wait, reason = reason, answered = n_answered)
  }
  for (i in seq_along(todo)) {
    name <- todo[i]
    attempt <- if (name %in% names(prior)) as.integer(prior[[name]]) else 0L
    repeat {
      if (!first) sleep(runif(1L, cfg$interval_min_s, cfg$interval_max_s))
      first <- FALSE
      t <- now()
      r <- request(name, cfg$endpoint, cfg$user_agent, cfg$timeout_s)
      st <- r$http_status
      row <- list(time = utc_stamp(t), name = name, attempt = attempt + 1L, final = FALSE,
                  http_status = st, can_fetch = NA, echoed = NA,
                  retry_after = r$retry_after, error = r$error, body = r$body)
      wait_asked <- parse_retry_after(r$retry_after, now = t)
      if (!is.na(st) && st == 200L) {
        p <- domaininfo_parse(r$body, name)
        row$can_fetch <- p$can_fetch
        row$echoed <- p$echoed
        row$error <- p$error
        row$final <- TRUE
        domaininfo_append(answers_path, row)
        in_a_row_429 <- 0L
        if (is.na(p$can_fetch)) {
          in_a_row_fail <- in_a_row_fail + 1L
        } else {
          in_a_row_fail <- 0L
          n_answered <- n_answered + 1L
        }
        break
      }
      in_a_row_fail <- in_a_row_fail + 1L
      if (!is.na(st) && st == 429L) {
        in_a_row_429 <- in_a_row_429 + 1L
        row$attempt <- 0L
        domaininfo_append(answers_path, row)
        if (in_a_row_429 >= cfg$max_consecutive_429) {
          return(stopped(sprintf("%d answers of 429 in a row", in_a_row_429), wait_asked,
                         length(todo) - i + 1L))
        }
        if (!is.na(wait_asked) && wait_asked > cfg$retry_after_cap_s) {
          return(stopped(sprintf("Retry-After %s s over the cap", wait_asked), wait_asked,
                         length(todo) - i + 1L))
        }
        sleep(max(if (is.na(wait_asked)) 0 else wait_asked, cfg$retry_after_min_s))
        next
      }
      in_a_row_429 <- 0L
      attempt <- attempt + 1L
      transient <- is.na(st) || st >= 500L
      if (transient && attempt < cfg$max_attempts) {
        domaininfo_append(answers_path, row)
        if (in_a_row_fail >= cfg$max_consecutive_failures) {
          return(stopped(sprintf("%d failed requests in a row", in_a_row_fail), wait_asked,
                         length(todo) - i + 1L))
        }
        if (!is.na(wait_asked) && wait_asked > cfg$retry_after_cap_s) {
          return(stopped(sprintf("Retry-After %s s over the cap", wait_asked), wait_asked,
                         length(todo) - i + 1L))
        }
        sleep(max(cfg$retry_base_s * attempt, if (is.na(wait_asked)) 0 else wait_asked))
        next
      }
      if (is.na(row$error)) row$error <- paste0("http_", st)
      row$final <- TRUE
      domaininfo_append(answers_path, row)
      break
    }
    if (in_a_row_fail >= cfg$max_consecutive_failures) {
      return(stopped(sprintf("%d failed requests in a row", in_a_row_fail), NA_real_,
                     length(todo) - i))
    }
    if (i %% 500L == 0L) log(sprintf("domain_info: %d of %d asked", i, length(todo)))
  }
  log("domain_info: done")
  list(status = "done", wait = NA_real_, reason = "", answered = n_answered)
}

# The longest pause the entry point waits out after a stop; a server that
# asks for longer gives the run up, to be resumed by hand.
domaininfo_max_pause_s <- 6 * 3600

# The entry point of `Rscript run.R --refetch`: reads the Tranco list, then
# runs into run_dir, resuming after each stop once stop_pause_s (or the
# server's longer Retry-After, up to domaininfo_max_pause_s) has passed. It
# gives up after max_stops stops in a row that answered no name, or when the
# server asks for a longer pause. It holds the run's lock for the whole loop,
# pauses included. Returns the last run_domaininfo() result.
refetch_domaininfo <- function(root, sleep = Sys.sleep, log = message, ...) {
  cfg <- domaininfo_config_paths(read_domaininfo_config(
    file.path(root, "config", "domaininfo.dcf")), root)
  names <- tranco_names(cfg$tranco_file, cfg$top_n)
  log(sprintf("domain_info: Tranco list %s, top %d", cfg$tranco_list_id, nrow(names)))
  extra <- list(tranco_list_id = cfg$tranco_list_id, tranco_file = basename(cfg$tranco_file),
                tranco_file_sha256 = unname(tools::sha256sum(cfg$tranco_file)))
  lock <- domaininfo_lock(cfg$run_dir)
  on.exit(unlink(lock, recursive = TRUE), add = TRUE)
  stops <- 0L
  repeat {
    res <- run_domaininfo(names, cfg$run_dir, cfg, extra_meta = extra, sleep = sleep,
                          log = log, hold_lock = FALSE, ...)
    if (res$status == "done") break
    if (res$answered > 0L) stops <- 0L
    if (stops >= cfg$max_stops) break
    stops <- stops + 1L
    pause <- max(cfg$stop_pause_s, if (is.na(res$wait)) 0 else res$wait)
    if (pause > domaininfo_max_pause_s) {
      log(sprintf("domain_info: the server asks for a %.0f s pause, over %d s", pause,
                  domaininfo_max_pause_s))
      break
    }
    log(sprintf("domain_info: stop %d of %d in a row; resuming in %.0f s", stops,
                cfg$max_stops, pause))
    sleep(pause)
  }
  if (res$status != "done") log("domain_info: gave up after ", stops, " stop(s); resume later")
  invisible(res)
}

# ---- the table -----------------------------------------------------------------

domaininfo_output_files <- c("domaininfo-names.csv", "domaininfo-summary.csv")

# One row per name of the run: its rank, the last final answer (can_fetch
# true, false, or empty with an error), the HTTP status and when it was
# asked; not_asked for a name with no final row.
domaininfo_table <- function(run_dir) {
  nm <- utils::read.delim(file.path(run_dir, "names.tsv"), colClasses = "character",
                          quote = "", na.strings = character(), encoding = "UTF-8")
  a <- read_domaininfo_answers(run_dir)
  f <- a[a$final == "TRUE", , drop = FALSE]
  f <- f[!duplicated(f$name, fromLast = TRUE), , drop = FALSE]
  i <- match(nm$name, f$name)
  out <- nm
  out$run_id <- basename(run_dir)
  out$can_fetch <- ifelse(is.na(i), "", tolower(f$can_fetch[i]))
  out$http_status <- ifelse(is.na(i), "", f$http_status[i])
  out$error <- ifelse(is.na(i), "not_asked", f$error[i])
  out$asked_at <- ifelse(is.na(i), "", f$time[i])
  out
}

# Rank bands for the counts: upper bounds of each band, inclusive.
domaininfo_bands <- c(1000L, 10000L, 100000L)

# Counts, all names and by rank band: names, true, false, and no answer, and
# the first and last asked_at.
domaininfo_summary <- function(tab) {
  rank <- as.integer(tab$rank)
  lo <- c(1L, utils::head(domaininfo_bands, -1L) + 1L)
  groups <- c(list(all = rep(TRUE, nrow(tab))),
              stats::setNames(lapply(seq_along(domaininfo_bands), function(i) {
                rank >= lo[i] & rank <= domaininfo_bands[i]
              }), sprintf("rank_%d_%d", lo, domaininfo_bands)))
  rows <- lapply(names(groups), function(k) {
    x <- tab[groups[[k]], , drop = FALSE]
    t <- x$asked_at[nzchar(x$asked_at)]
    data.frame(run_id = if (nrow(tab)) tab$run_id[1L] else "", group = k, names = nrow(x),
               can_fetch_true = sum(x$can_fetch == "true"),
               can_fetch_false = sum(x$can_fetch == "false"),
               no_answer = sum(x$can_fetch == ""),
               first_asked = if (length(t)) min(t) else "",
               last_asked = if (length(t)) max(t) else "")
  })
  do.call(rbind, rows)
}

# The offline step: the table and counts of the configured run, when it is
# there. Writes domaininfo_output_files and domaininfo.sha256 into
# derived_dir; returns their paths, or NULL.
run_domaininfo_offline <- function(root) {
  cfg <- domaininfo_config_paths(read_domaininfo_config(
    file.path(root, "config", "domaininfo.dcf")), root)
  if (!file.exists(file.path(cfg$run_dir, "answers.tsv"))) {
    message("domain_info run not found: ", cfg$run_dir, "; table not built.")
    return(invisible(NULL))
  }
  tab <- domaininfo_table(cfg$run_dir)
  out <- list(tab, domaininfo_summary(tab))
  dir.create(cfg$derived_dir, recursive = TRUE, showWarnings = FALSE)
  paths <- file.path(cfg$derived_dir, domaininfo_output_files)
  for (i in seq_along(paths)) {
    write_atomic(function(p) write_csv_bytes(out[[i]], p), paths[i])
  }
  write_atomic(function(p) {
    con <- file(p, open = "wb")
    on.exit(close(con))
    writeLines(paste0(unname(tools::sha256sum(paths)), "  ", domaininfo_output_files), con,
               sep = "\n")
  }, file.path(cfg$derived_dir, "domaininfo.sha256"))
  message("Built the domain_info table from ", cfg$run_dir, " into ", cfg$derived_dir, ".")
  invisible(paths)
}
