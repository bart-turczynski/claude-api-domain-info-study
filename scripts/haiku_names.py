"""Haiku name-only labels for the Tranco names: site type, news publisher and scope,
language, as study/labels.md v1 defines them, through the Message Batches API.

The prompt is study/haiku-prompt-v1.md (its fenced block, sent byte for byte); the
model, effort, schema and prompt are recorded in the raw run's run.json. The model
sees the name only ("Domain: <name>"): no page content, no Wikidata, Curlie or
can_fetch data.

Usage (every path has a repo-relative default; only submit and fetch need the
anthropic package and network, everything else is stdlib only under python3 -I):
  python3 -I scripts/haiku_names.py requests [--raw-dir data/raw/haiku-names-YYYYMMDD]
          [--tranco ...] [--prompt ...] [--sample N --seed S]
      -> <raw-dir>/run.json (model, effort, max_tokens, prompt and its sha256, schema,
         Tranco sha256) and <raw-dir>/requests.jsonl (custom_id, rank, name per line).
         custom_id is r + the six-digit rank (the API allows [a-zA-Z0-9_-]{1,64}).
  <python with anthropic> -I scripts/haiku_names.py submit --raw-dir ...
      NETWORK, PAID. Submits the next round: round 1 is every request; each later
      round is the names whose answer failed (errored, expired, canceled, missing,
      max_tokens, refusal, malformed, schema, enum, language), up to --max-rounds.
      Batches are capped by count and bytes; each batch id is stored as soon as it
      is created (round-NN/batch-KKK.json), and a rerun creates only the missing ones.
  <python with anthropic> -I scripts/haiku_names.py fetch --raw-dir ...
      NETWORK. Polls each stored batch until it ends, then stores its results as
      returned (round-NN/results-KKK.jsonl, one JSON object per line). Results already
      stored are not read again. --no-wait checks once and exits.
  python3 -I scripts/haiku_names.py manifest [--raw-dir ...]
      -> data/raw/haiku-names-YYYYMMDD.sha256 (sha256sum format)
  python3 -I scripts/haiku_names.py columns [--raw-dir ...] [--out ...]
      -> data/derived/haiku-columns.csv, one row per request: site_type_haiku,
         news_publisher_haiku, news_scope_haiku, language_haiku, evidence_haiku,
         recognized_haiku, status_haiku (ok or the failure kind), round_haiku;
         and its .json sidecar (the run, prompt sha256, model, stats)
  python3 -I scripts/haiku_names.py counts [--columns ...] [--out study/haiku-counts.csv]
      -> names per value of each field; every field sums to the names
  python3 -I scripts/haiku_names.py agreement --rerun-dir ... [--raw-dir ...] [--out ...]
      -> per-field agreement between two runs with the same prompt and model, on
         the names both answered (keyed by name)
--raw-dir defaults to the latest data/raw/haiku-names-YYYYMMDD/ (requests: today, UTC);
submit and fetch take it explicitly.
"""
import csv, hashlib, json, os, random, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python3 -I leaves it off
import external_sources as es  # noqa: E402

RunError = es.RunError
ROOT = es.ROOT
SOURCE = "haiku-names"
PROMPT_FILE = os.path.join(ROOT, "study/haiku-prompt-v1.md")
RAW_PREFIX = os.path.join(ROOT, "data/raw/haiku-names-")
COLUMNS_OUT = os.path.join(ROOT, "data/derived/haiku-columns.csv")
COUNTS_OUT = os.path.join(ROOT, "study/haiku-counts.csv")

MODEL = "claude-haiku-5-5"
EFFORT = "low"
MAX_TOKENS = 1024  # adaptive thinking counts toward it; the pilot's answers took about 95-117
USER_TEMPLATE = "Domain: {name}"
CHUNK = 10000  # requests per batch (the API allows 100,000 and 256 MB)
MAX_BATCH_BYTES = 200_000_000
MAX_ROUNDS = 3  # the first round and two reruns of the failures

SITE_TYPES = ("editorial", "reference", "community", "entertainment", "commerce", "corporate",
              "online_service", "infrastructure", "finance", "public_civic", "education_research",
              "adult", "gambling", "parked_spam", "no_fit", "unknown")
PUBLISHER = ("yes", "no", "unknown")
SCOPES = ("general", "local", "specialist", "unknown", "none")
FIELDS = ("recognized", "site_type", "news_publisher", "news_scope", "language", "evidence")
SCHEMA = {
    "type": "object",
    "properties": {
        "recognized": {"type": "boolean"},
        "site_type": {"type": "string", "enum": list(SITE_TYPES)},
        "news_publisher": {"type": "string", "enum": list(PUBLISHER)},
        "news_scope": {"type": "string", "enum": list(SCOPES)},
        "language": {"type": "string"},
        "evidence": {"type": "string"},
    },
    "required": list(FIELDS),
    "additionalProperties": False,
}
LANG_SPECIAL = ("unknown", "mul", "zxx")
LANG_SUBTAG = re.compile(r"([a-z]{2,3})(?:-([A-Z][a-z]{3}))?")
LANG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "iso639-languages.txt")
SCRIPT_REQUIRED = {"zh": ("Hans", "Hant"), "sr": ("Cyrl", "Latn")}  # labels.md v1, Field 3
_languages = None
CUSTOM_ID = re.compile(r"^r([0-9]{6})$")
COLS = ["rank", "domain", "site_type_haiku", "news_publisher_haiku", "news_scope_haiku", "language_haiku",
        "evidence_haiku", "recognized_haiku", "status_haiku", "round_haiku"]
DOMAIN, STATUS = COLS.index("domain"), COLS.index("status_haiku")
LABEL_FIELDS = ("site_type", "news_publisher", "news_scope", "language")
COUNT_COLS = ["field", "value", "names", "share"]
AGREE_COLS = ["field", "names_compared", "agree", "share"]
FAILED, NONE = "(failed)", "(none)"


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def rel(path):
    """Repo-relative path for the run record, or the basename for a path outside it."""
    r = os.path.relpath(os.path.abspath(path), ROOT)
    return os.path.basename(path) if r.startswith("..") else r


def write_json(path, obj):
    es.write_atomic(path, (json.dumps(obj, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))


# ---- prompt and requests ---------------------------------------------------------

def read_prompt(path):
    """The text of the one ````text fenced block in the prompt file."""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    blocks = re.findall(r"^````text\n(.*?)\n````$", text, re.S | re.M)
    if len(blocks) != 1 or text.count("````text") != 1:
        raise RunError(f"{path}: expected exactly one ````text fenced block, found {len(blocks)}")
    return blocks[0]


def custom_id(rank):
    return f"r{rank:06d}"


def rank_of(cid):
    m = CUSTOM_ID.match(cid)
    if not m:
        raise RunError(f"not a custom_id of this script: {cid!r}")
    return int(m.group(1))


def request_params(run, name):
    """The Messages API params of one request: identical for every name but the user turn."""
    return {
        "model": run["model"],
        "max_tokens": run["max_tokens"],
        "output_config": {"effort": run["effort"], "format": {"type": "json_schema", "schema": run["schema"]}},
        "system": [{"type": "text", "text": run["prompt"], "cache_control": {"type": "ephemeral"}}],
        "messages": [{"role": "user", "content": run["user_template"].format(name=name)}],
    }


def make_requests(tranco_path, prompt_path, raw_dir, sample=None, seed=None, now=es.utc_now):
    """Write run.json and requests.jsonl; a raw dir already holding the same run is left
    as it is, one holding another run is refused."""
    rows = es.load_tranco(tranco_path)
    prompt = read_prompt(prompt_path)
    n_list = len(rows)
    if sample is not None:
        if seed is None or sample < 1 or sample > n_list:
            raise RunError(f"--sample needs --seed and 1 <= N <= {n_list}")
        rows = sorted(random.Random(seed).sample(rows, sample))
    lines = "".join(json.dumps({"custom_id": custom_id(r), "rank": r, "name": n}, ensure_ascii=False) + "\n"
                    for r, n in rows).encode("utf-8")
    want = {"source": SOURCE, "model": MODEL, "effort": EFFORT, "max_tokens": MAX_TOKENS,
            "prompt_file": rel(prompt_path), "prompt_sha256": sha256_text(prompt), "prompt": prompt,
            "schema": SCHEMA, "user_template": USER_TEMPLATE,
            "tranco_file": rel(tranco_path), "tranco_sha256": es.sha256(tranco_path), "tranco_names": n_list,
            "sample": None if sample is None else {"n": sample, "seed": seed},
            "n_requests": len(rows), "requests_sha256": hashlib.sha256(lines).hexdigest()}
    run_path = os.path.join(raw_dir, "run.json")
    if os.path.exists(run_path):
        run = es.load_json(run_path)
        diff = [k for k in want if run.get(k) != want[k]]
        if diff:
            raise RunError(f"{raw_dir} holds a different run ({', '.join(diff)} differ); use another --raw-dir")
        read_requests(raw_dir)
    else:
        os.makedirs(raw_dir, exist_ok=True)
        es.write_atomic(os.path.join(raw_dir, "requests.jsonl"), lines)
        run = dict(want, created_utc=now())
        write_json(run_path, run)
    one = len(json.dumps(request_params(run, "example.com")))
    print(f"{raw_dir}: {run['n_requests']} requests, model {MODEL}, effort {EFFORT}, prompt "
          f"{run['prompt_file']} sha256 {run['prompt_sha256'][:12]}, about {one // 4} input tokens per request "
          f"(bytes / 4, before the schema's own overhead)")
    return run


def read_run(raw_dir):
    run = es.load_json(os.path.join(raw_dir, "run.json"))
    if not isinstance(run, dict) or run.get("source") != SOURCE:
        raise RunError(f"{raw_dir}: not a {SOURCE} run")
    return run


def read_requests(raw_dir):
    """[(custom_id, rank, name)] from requests.jsonl, checked against run.json."""
    run = read_run(raw_dir)
    path = os.path.join(raw_dir, "requests.jsonl")
    if es.sha256(path) != run["requests_sha256"]:
        raise RunError(f"{path} does not match run.json (requests_sha256)")
    with open(path, encoding="utf-8") as f:
        out = []
        for l in f:
            d = json.loads(l)
            out.append((d["custom_id"], d["rank"], d["name"]))
    return out


# ---- one result ---------------------------------------------------------------------

def languages():
    """The language subtags of LANG_FILE (ISO 639-1, and 639-3 where no 639-1 code exists)."""
    global _languages
    if _languages is None:
        with open(LANG_FILE, encoding="utf-8") as f:
            _languages = frozenset(c for l in f if not l.startswith("#") for c in l.split())
    return _languages


def valid_code(p):
    m = LANG_SUBTAG.fullmatch(p)
    if not m or m.group(1) not in languages():
        return False
    lang, script = m.groups()
    if lang in SCRIPT_REQUIRED:
        return script in SCRIPT_REQUIRED[lang]
    return True


def valid_language(v):
    if v in LANG_SPECIAL:
        return True
    parts = v.split(";")
    return (1 <= len(parts) <= 3 and len(set(parts)) == len(parts)
            and all(valid_code(p) for p in parts))


def parse_result(raw):
    """One stored batch result -> (status, answer or None, notes).

    status is "ok" or the failure kind: the result type (errored, expired, canceled),
    a stop reason other than end_turn (max_tokens, refusal, ...), malformed (no text
    or not a JSON object), schema (fields or types), enum, language. An ok answer is
    normalised by labels.md v1: an unrecognised name gets unknown for site_type,
    news_publisher and language (note forced_unknown); news_scope is empty unless
    news_publisher is yes (scope_dropped), and unknown if a publisher has none
    (scope_missing); evidence is one line."""
    result = raw.get("result") or {}
    kind = result.get("type")
    if kind != "succeeded":
        return str(kind), None, []
    msg = result.get("message") or {}
    stop = msg.get("stop_reason")
    if stop != "end_turn":
        return str(stop), None, []
    texts = [b.get("text", "") for b in msg.get("content") or [] if b.get("type") == "text"]
    try:
        a = json.loads("".join(texts)) if texts else None
    except ValueError:
        a = None
    if not isinstance(a, dict):
        return "malformed", None, []
    if set(a) != set(FIELDS) or not isinstance(a["recognized"], bool) or \
            not all(isinstance(a[k], str) for k in FIELDS[1:]):
        return "schema", None, []
    if a["site_type"] not in SITE_TYPES or a["news_publisher"] not in PUBLISHER or a["news_scope"] not in SCOPES:
        return "enum", None, []
    if not valid_language(a["language"]):
        return "language", None, []
    a = {k: a[k] for k in FIELDS}
    notes = []
    if not a["recognized"] and (a["site_type"], a["news_publisher"], a["news_scope"], a["language"]) != \
            ("unknown", "unknown", "none", "unknown"):
        a.update(site_type="unknown", news_publisher="unknown", news_scope="none", language="unknown")
        notes.append("forced_unknown")
    if a["news_publisher"] != "yes":
        if a["news_scope"] != "none":
            notes.append("scope_dropped")
        a["news_scope"] = ""
    elif a["news_scope"] == "none":
        a["news_scope"] = "unknown"
        notes.append("scope_missing")
    a["evidence"] = " ".join(a["evidence"].split())
    return "ok", a, notes


# ---- rounds on disk ---------------------------------------------------------------------

def round_dir(raw_dir, n):
    return os.path.join(raw_dir, f"round-{n:02d}")


def batch_file(raw_dir, n, k, kind):
    ext = "jsonl" if kind == "results" else "json"
    return os.path.join(round_dir(raw_dir, n), f"{kind}-{k:03d}.{ext}")


def list_rounds(raw_dir):
    """[(n, round record)] in order, checked to be 1..N."""
    ns = sorted(int(m.group(1)) for d in os.listdir(raw_dir) for m in [re.fullmatch(r"round-([0-9]{2})", d)] if m)
    if ns != list(range(1, len(ns) + 1)):
        raise RunError(f"{raw_dir}: rounds are not 1..{len(ns)}: {ns}")
    out = []
    for n in ns:
        path = os.path.join(round_dir(raw_dir, n), "round.json")
        try:
            out.append((n, es.load_json(path)))
        except FileNotFoundError:
            raise RunError(f"{path} missing: the round has no record; was it written by another tool?") from None
    return out


def round_chunks(rec):
    ids, out, i = rec["custom_ids"], [], 0
    for size in rec["chunk_sizes"]:
        out.append(ids[i:i + size])
        i += size
    return out


def round_state(raw_dir, n, rec):
    """(batches created, results stored) of one round."""
    k = len(rec["chunk_sizes"])
    created = sum(os.path.exists(batch_file(raw_dir, n, i, "batch")) for i in range(k))
    stored = sum(os.path.exists(batch_file(raw_dir, n, i, "results")) for i in range(k))
    return created, stored


def load_round(raw_dir, n, rec):
    """{custom_id: stored result} of one complete round; an id answered twice, or not
    asked in this round, is refused."""
    asked = set(rec["custom_ids"])
    out = {}
    for k in range(len(rec["chunk_sizes"])):
        path = batch_file(raw_dir, n, k, "results")
        with open(path, "rb") as f:
            for lineno, l in enumerate(f, 1):
                try:
                    r = json.loads(l.decode("utf-8"))
                    cid = r["custom_id"]
                except (ValueError, KeyError, TypeError) as e:  # UnicodeDecodeError is a ValueError
                    raise RunError(f"{path}:{lineno}: not a batch result ({e!r})") from None
                if cid not in asked:
                    raise RunError(f"{path}: {cid} was not asked in round {n}")
                if cid in out:
                    raise RunError(f"{path}: duplicate custom_id {cid} in round {n}")
                out[cid] = r
    return out


def outcomes(raw_dir, rounds):
    """{custom_id: (round, status, answer, notes)} after the given rounds (later rounds
    replace the failures they reran), and the status counts of each round."""
    final, per_round = {}, {}
    for n, rec in rounds:
        stored = load_round(raw_dir, n, rec)
        counts = {}
        for cid in rec["custom_ids"]:
            raw = stored.get(cid)
            status, a, notes = parse_result(raw) if raw is not None else ("missing", None, [])
            final[cid] = (n, status, a, notes)
            counts[status] = counts.get(status, 0) + 1
        per_round[str(n)] = dict(sorted(counts.items()))
    return final, per_round


def complete_rounds(raw_dir):
    rounds = list_rounds(raw_dir)
    if not rounds:
        raise RunError(f"{raw_dir}: nothing submitted yet")
    for n, rec in rounds:
        if round_state(raw_dir, n, rec) != (len(rec["chunk_sizes"]),) * 2:
            raise RunError(f"{raw_dir}: round {n} is not complete; run submit and fetch to finish it")
    return rounds


# ---- network: submit and fetch -----------------------------------------------------------

def make_client(max_retries):
    try:
        import anthropic
    except ImportError:
        raise RunError("the anthropic package is not importable here: run submit and fetch with an interpreter "
                       "that has it, e.g. uv run --with anthropic python -I scripts/haiku_names.py ...") from None
    return anthropic.Anthropic(max_retries=max_retries, timeout=900.0)


def as_dict(obj):
    if isinstance(obj, dict):
        return obj
    if hasattr(obj, "to_dict"):
        return obj.to_dict(mode="json")
    return obj.model_dump(mode="json")


def chunk_sizes(sizes, chunk, max_bytes):
    out, n, b = [], 0, 0
    for s in sizes:
        if n and (n == chunk or b + s > max_bytes):
            out.append(n)
            n, b = 0, 0
        n, b = n + 1, b + s
    if n:
        out.append(n)
    return out


def submit(raw_dir, client=None, chunk=CHUNK, max_bytes=MAX_BATCH_BYTES, max_rounds=MAX_ROUNDS,
           now=es.utc_now, log=None):
    """Create the batches of the next round (or the missing batches of the current one).
    Returns (round, [batch ids created]) or None when there is nothing to submit."""
    log = log or sys.stdout
    if chunk < 1 or max_bytes < 1:
        raise RunError("--chunk and --max-bytes must be at least 1")
    run = read_run(raw_dir)
    reqs = read_requests(raw_dir)
    name_of = {c: nm for c, _, nm in reqs}
    rounds = list_rounds(raw_dir)
    if rounds and round_state(raw_dir, *rounds[-1])[0] < len(rounds[-1][1]["chunk_sizes"]):
        n, rec = rounds[-1]
    elif rounds and round_state(raw_dir, *rounds[-1])[1] < len(rounds[-1][1]["chunk_sizes"]):
        print(f"round {rounds[-1][0]} is submitted but not fetched: run fetch first", file=log)
        return None
    else:
        if rounds:
            final, _ = outcomes(raw_dir, rounds)
            ids = [c for c, _, _ in reqs if final[c][1] != "ok"]
            if not ids:
                print("every request has an answer: nothing to rerun", file=log)
                return None
            if len(rounds) >= max_rounds:
                print(f"max_rounds ({max_rounds}) reached: {len(ids)} failures left, not rerun", file=log)
                return None
        else:
            ids = [c for c, _, _ in reqs]
        n = len(rounds) + 1
        sizes = [len(json.dumps({"custom_id": c, "params": request_params(run, name_of[c])})) for c in ids]
        rec = {"round": n, "custom_ids": ids, "chunk_sizes": chunk_sizes(sizes, chunk, max_bytes),
               "created_utc": now()}
        os.makedirs(round_dir(raw_dir, n), exist_ok=True)
        write_json(os.path.join(round_dir(raw_dir, n), "round.json"), rec)
    made = []
    for k, ids in enumerate(round_chunks(rec)):
        path = batch_file(raw_dir, n, k, "batch")
        if os.path.exists(path):
            continue
        # No SDK retries: batches.create is not idempotent, and a retry after a timeout whose
        # first attempt did reach the API would create a second paid batch the run does not
        # know about. A failed create stops submit; check the Console, then rerun submit,
        # which creates only the batches with no stored id.
        client = client or make_client(max_retries=0)
        batch = client.messages.batches.create(
            requests=[{"custom_id": c, "params": request_params(run, name_of[c])} for c in ids])
        write_json(path, {"id": batch.id, "created_utc": now(), "n_requests": len(ids),
                          "first": ids[0], "last": ids[-1]})
        made.append(batch.id)
        print(f"round {n} batch {k}: {batch.id}, {len(ids)} requests", file=log)
    return n, made


def fetch(raw_dir, client=None, wait=True, poll=60.0, sleep=None, now=es.utc_now, log=None):
    """Store the results of every ended batch not stored yet. Returns True when every
    batch of every round has its results stored."""
    import time
    sleep = sleep or time.sleep
    log = log or sys.stdout
    rounds = list_rounds(raw_dir)
    if not rounds:
        raise RunError(f"{raw_dir}: nothing submitted yet; run submit first")
    done = True
    for n, rec in rounds:
        k_all = len(rec["chunk_sizes"])
        for k in range(k_all):
            bpath, rpath = batch_file(raw_dir, n, k, "batch"), batch_file(raw_dir, n, k, "results")
            if os.path.exists(rpath):
                continue
            if not os.path.exists(bpath):
                done = False
                continue
            bid = es.load_json(bpath)["id"]
            client = client or make_client(max_retries=5)  # retrieve and results are reads: safe to retry
            while True:
                status = as_dict(client.messages.batches.retrieve(bid))
                write_json(batch_file(raw_dir, n, k, "status"), dict(status, checked_utc=now()))
                if status.get("processing_status") == "ended":
                    break
                print(f"round {n} batch {k} ({bid}): {status.get('processing_status')}, "
                      f"{status.get('request_counts')}", file=log)
                if not wait:
                    break
                sleep(poll)
            if status.get("processing_status") != "ended":
                done = False
                continue
            body = "".join(json.dumps(as_dict(r), ensure_ascii=False, sort_keys=True) + "\n"
                           for r in client.messages.batches.results(bid))
            es.write_atomic(rpath, body.encode("utf-8"))
            print(f"round {n} batch {k} ({bid}): {body.count(chr(10))} results stored", file=log)
    return done


def manifest(raw_dir, out=None):
    """raw_dir.sha256: sha256sum lines, paths relative to the raw dir's parent."""
    read_requests(raw_dir)
    complete_rounds(raw_dir)
    raw_dir = os.path.normpath(raw_dir)
    parent = os.path.dirname(raw_dir)
    out = out or raw_dir + ".sha256"
    files = []
    for d, _, fs in os.walk(raw_dir):
        files += [os.path.join(d, f) for f in fs if not f.endswith(".part") and f != ".DS_Store"]
    rels = sorted(os.path.relpath(p, parent) for p in files)
    with open(out, "w", newline="") as f:
        f.writelines(f"{es.sha256(os.path.join(parent, r))}  {r}\n" for r in rels)
    return out, len(rels)


# ---- columns, counts, agreement ---------------------------------------------------------

def haiku_columns(raw_dir):
    """One row per request (COLS), in rank order, and run statistics."""
    reqs = read_requests(raw_dir)
    rounds = complete_rounds(raw_dir)
    final, per_round = outcomes(raw_dir, rounds)
    rows = []
    stats = {"names": len(reqs), "ok": 0, "failed": 0, "rounds": len(rounds), "forced_unknown": 0,
             "scope_dropped": 0, "scope_missing": 0, "status": {}, "round_status": per_round}
    for cid, rank, name in reqs:
        n, status, a, notes = final.get(cid, (0, "missing", None, []))
        stats["status"][status] = stats["status"].get(status, 0) + 1
        if a is None:
            stats["failed"] += 1
            rows.append([rank, name, "", "", "", "", "", "", status, n])
            continue
        stats["ok"] += 1
        for note in notes:
            stats[note] += 1
        rows.append([rank, name, a["site_type"], a["news_publisher"], a["news_scope"], a["language"],
                     a["evidence"], "true" if a["recognized"] else "false", status, n])
    stats["status"] = dict(sorted(stats["status"].items()))
    return rows, stats


def columns_provenance(raw_dir, stats):
    run = read_run(raw_dir)
    results = {}
    for n, rec in list_rounds(raw_dir):
        for k in range(len(rec["chunk_sizes"])):
            p = batch_file(raw_dir, n, k, "results")
            results[os.path.relpath(p, raw_dir)] = es.sha256(p)
    return {"source": SOURCE, "raw_run": os.path.basename(os.path.normpath(raw_dir)),
            "run_json_sha256": es.sha256(os.path.join(raw_dir, "run.json")), "model": run["model"],
            "effort": run["effort"], "prompt_file": run["prompt_file"], "prompt_sha256": run["prompt_sha256"],
            "languages_file": rel(LANG_FILE), "languages_sha256": es.sha256(LANG_FILE),
            "results_sha256": results, "stats": stats}


def read_columns(columns_path):
    try:
        with open(columns_path, newline="", encoding="utf-8") as f:
            r = csv.reader(f)
            header = next(r, None)
            if header != COLS:
                raise RunError(f"{columns_path}: header is {header}, expected {COLS}")
            rows = []
            for lineno, row in enumerate(r, 2):
                if len(row) != len(COLS):
                    raise RunError(f"{columns_path}:{lineno}: expected {len(COLS)} fields, got {len(row)}")
                rows.append(dict(zip(COLS, row)))
    except (UnicodeDecodeError, csv.Error) as e:
        raise RunError(f"{columns_path}: unreadable columns file ({e})") from None
    return rows


def counts(columns_path):
    """[field, value, names, share] for site_type, news_publisher, news_scope, language
    and status; a failed name counts as (failed), an ok name with no scope as (none).
    The columns file must hold as many rows as its sidecar says were asked."""
    prov_path = es.provenance_path(columns_path)
    try:
        prov = es.load_json(prov_path)
    except FileNotFoundError:
        raise RunError(f"{prov_path} missing: rerun columns") from None
    rows = read_columns(columns_path)
    total = prov.get("stats", {}).get("names")
    if len(rows) != total:
        raise RunError(f"{columns_path}: {len(rows)} rows, but the run asked {total} names")
    order = {"site_type": list(SITE_TYPES), "news_publisher": list(PUBLISHER),
             "news_scope": ["general", "local", "specialist", "unknown", NONE]}
    out = []
    for field in LABEL_FIELDS + ("status",):
        tally = {}
        for r in rows:
            if field == "status":
                v = r["status_haiku"]
            elif r["status_haiku"] != "ok":
                v = FAILED
            else:
                v = r[field + "_haiku"] or NONE
            tally[v] = tally.get(v, 0) + 1
        if field in order:
            unexpected = set(tally) - set(order[field]) - {FAILED}
            if unexpected:
                raise RunError(f"{columns_path}: {field} values outside labels.md v1: {sorted(unexpected)}")
            values = [v for v in order[field] + [FAILED] if v in tally]
        elif field == "status":
            values = (["ok"] if "ok" in tally else []) + sorted(v for v in tally if v != "ok")
        else:
            values = sorted((v for v in tally if v != FAILED), key=lambda v: (-tally[v], v)) + \
                ([FAILED] if FAILED in tally else [])
        if sum(tally.values()) != total:
            raise RunError(f"{columns_path}: {field} counts sum to {sum(tally.values())}, not {total}")
        out += [[field, v, tally[v], f"{tally[v] / total:.4f}" if total else ""] for v in values]
    return out


def agreement(raw_dir, rerun_dir):
    """[field, names_compared, agree, share] over the names both runs answered, keyed
    by name; the two runs must share model, effort, schema and prompt."""
    a, b = read_run(raw_dir), read_run(rerun_dir)
    for k in ("model", "effort", "max_tokens", "schema", "prompt_sha256", "user_template"):
        if a.get(k) != b.get(k):
            raise RunError(f"{raw_dir} and {rerun_dir} differ in {k} (prompt or model): not a rerun")
    ra = {r[DOMAIN]: r for r in haiku_columns(raw_dir)[0] if r[STATUS] == "ok"}
    rb = {r[DOMAIN]: r for r in haiku_columns(rerun_dir)[0] if r[STATUS] == "ok"}
    both = sorted(set(ra) & set(rb))
    idx = {f: COLS.index(f + "_haiku") for f in LABEL_FIELDS}
    out = []
    for field in LABEL_FIELDS + ("all_four",):
        cols = list(idx.values()) if field == "all_four" else [idx[field]]
        agree = sum(1 for nm in both if all(ra[nm][c] == rb[nm][c] for c in cols))
        out.append([field, len(both), agree, f"{agree / len(both):.4f}" if both else ""])
    return out


# ---- command line ------------------------------------------------------------------------

def default_new_dir():
    import datetime
    return RAW_PREFIX + datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d")


def cmd_requests(a):
    if a.sample is not None and not a.raw_dir:
        # the dated default is where latest_raw_dir looks for the full run
        raise RunError("--sample needs --raw-dir (e.g. data/raw/haiku-names-check-YYYYMMDD)")
    make_requests(a.tranco, a.prompt, a.raw_dir or default_new_dir(), a.sample, a.seed)


def cmd_submit(a):
    submit(a.raw_dir, chunk=a.chunk, max_bytes=a.max_bytes, max_rounds=a.max_rounds)


def cmd_fetch(a):
    done = fetch(a.raw_dir, wait=not a.no_wait, poll=a.poll)
    if done:
        _, stats = haiku_columns(a.raw_dir)
        print(f"{a.raw_dir}: every submitted batch stored; {stats['ok']} ok, {stats['failed']} failed "
              f"{stats['status']}; run submit again to rerun the failures")
    else:
        print(f"{a.raw_dir}: batches still processing; run fetch again")


def cmd_manifest(a):
    out, n = manifest(a.raw_dir or es.latest_raw_dir(RAW_PREFIX), a.out)
    print(f"wrote {out}: {n} files")


def cmd_columns(a):
    raw_dir = a.raw_dir or es.latest_raw_dir(RAW_PREFIX)
    rows, stats = haiku_columns(raw_dir)
    es.write_csv(a.out, COLS, rows)
    with open(es.provenance_path(a.out), "w", encoding="utf-8", newline="") as f:
        f.write(json.dumps(columns_provenance(raw_dir, stats), indent=1, sort_keys=True) + "\n")
    print(f"wrote {a.out}: {len(rows)} rows from {raw_dir}; {stats['ok']} ok, {stats['failed']} failed "
          f"{stats['status']}, forced_unknown {stats['forced_unknown']}, scope_dropped {stats['scope_dropped']}, "
          f"scope_missing {stats['scope_missing']}")


def cmd_counts(a):
    rows = counts(a.columns)
    es.write_csv(a.out, COUNT_COLS, rows)
    print(f"wrote {a.out}: {len(rows)} rows")


def cmd_agreement(a):
    rows = agreement(a.raw_dir or es.latest_raw_dir(RAW_PREFIX), a.rerun_dir)
    if a.out:
        es.write_csv(a.out, AGREE_COLS, rows)
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(AGREE_COLS)
    w.writerows(rows)


def parser():
    import argparse
    p = argparse.ArgumentParser(prog="haiku_names.py", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    raw_help = "default: the latest data/raw/haiku-names-YYYYMMDD/"
    c = sub.add_parser("requests", help="build run.json and requests.jsonl (no network)")
    c.add_argument("--raw-dir", help="default: data/raw/haiku-names-<today UTC>/")
    c.add_argument("--tranco", default=es.TRANCO)
    c.add_argument("--prompt", default=PROMPT_FILE)
    c.add_argument("--sample", type=int, help="only N names, drawn with --seed (the prompt check, the rerun)")
    c.add_argument("--seed", type=int)
    c.set_defaults(func=cmd_requests)
    c = sub.add_parser("submit", help="NETWORK, PAID: create the next round's batches")
    c.add_argument("--raw-dir", required=True)
    c.add_argument("--chunk", type=int, default=CHUNK, help="requests per batch")
    c.add_argument("--max-bytes", type=int, default=MAX_BATCH_BYTES, help="request bytes per batch")
    c.add_argument("--max-rounds", type=int, default=MAX_ROUNDS, help="the first round plus reruns")
    c.set_defaults(func=cmd_submit)
    c = sub.add_parser("fetch", help="NETWORK: store the results of ended batches")
    c.add_argument("--raw-dir", required=True)
    c.add_argument("--no-wait", action="store_true", help="check once instead of polling until they end")
    c.add_argument("--poll", type=float, default=60.0, help="seconds between status checks")
    c.set_defaults(func=cmd_fetch)
    c = sub.add_parser("manifest", help="raw run -> data/raw/<run>.sha256")
    c.add_argument("--raw-dir", help=raw_help)
    c.add_argument("--out", help="default: <raw-dir>.sha256")
    c.set_defaults(func=cmd_manifest)
    c = sub.add_parser("columns", help="raw run -> one row per name")
    c.add_argument("--raw-dir", help=raw_help)
    c.add_argument("--out", default=COLUMNS_OUT, help="its provenance goes next to it, as .json")
    c.set_defaults(func=cmd_columns)
    c = sub.add_parser("counts", help="columns -> names per value of each field")
    c.add_argument("--columns", default=COLUMNS_OUT)
    c.add_argument("--out", default=COUNTS_OUT)
    c.set_defaults(func=cmd_counts)
    c = sub.add_parser("agreement", help="two runs -> per-field agreement on the names both answered")
    c.add_argument("--raw-dir", help=raw_help)
    c.add_argument("--rerun-dir", required=True)
    c.add_argument("--out")
    c.set_defaults(func=cmd_agreement)
    return p


def main(argv):
    a = parser().parse_args(argv)
    try:
        a.func(a)
    except RunError as e:
        sys.exit(f"error: {e}")


if __name__ == "__main__":
    main(sys.argv[1:])
