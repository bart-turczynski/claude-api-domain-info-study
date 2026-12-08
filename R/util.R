# Small helpers, copied from news-ai-access (R/fetch_queue.R, R/fetch_http.R,
# R/frame_build.R) so this repo stands on its own.

utc_stamp <- function(t) format(t, "%Y-%m-%dT%H:%M:%OS3Z", tz = "UTC")

write_atomic <- function(write_fn, path) {
  tmp <- paste0(path, ".partial")
  write_fn(tmp)
  if (!file.rename(tmp, path)) stop("could not write ", path, call. = FALSE)
  invisible(path)
}

# Seconds to wait from a Retry-After value (seconds or an HTTP date), or NA.
parse_retry_after <- function(value, now = Sys.time()) {
  if (is.null(value) || length(value) != 1L || is.na(value)) return(NA_real_)
  value <- trimws(value)
  if (grepl("^[0-9]+$", value)) return(as.numeric(value))
  old <- Sys.getlocale("LC_TIME")
  on.exit(Sys.setlocale("LC_TIME", old), add = TRUE)
  Sys.setlocale("LC_TIME", "C")
  t <- as.POSIXct(strptime(value, "%a, %d %b %Y %H:%M:%S GMT", tz = "UTC"))
  if (length(t) != 1L || is.na(t)) return(NA_real_)
  max(0, as.numeric(difftime(t, now, units = "secs")))
}

# CSV written by hand so that the bytes depend on the values only: UTF-8, LF,
# character fields quoted, NA empty, logicals TRUE/FALSE.
csv_lines <- function(df) {
  field <- function(x) {
    if (is.character(x)) {
      out <- paste0("\"", gsub("\"", "\"\"", enc2utf8(x), fixed = TRUE), "\"")
    } else {
      out <- as.character(x)
    }
    out[is.na(x)] <- ""
    out
  }
  header <- paste0("\"", names(df), "\"", collapse = ",")
  if (nrow(df) == 0L) return(header)
  body <- do.call(paste, c(lapply(df, field), sep = ","))
  c(header, body)
}

write_csv_bytes <- function(df, path) {
  con <- file(path, open = "wb")
  on.exit(close(con))
  writeLines(enc2utf8(csv_lines(df)), con, sep = "\n", useBytes = TRUE)
  invisible(path)
}
