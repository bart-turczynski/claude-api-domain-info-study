-- Pandoc filter for the paper build; run by scripts/paper_build.py, before citeproc.
--   [value]{c=ID}, [x]{.lit}   keep the text, drop the tag
--   [text]{.placeholder}       made by paper_build.py from [[PLACEHOLDER ...]]; shown bold, in brackets
--   <!-- ... -->               dropped (pandoc would copy comments into the HTML)
--   other raw HTML or LaTeX    refused: pandoc drops it from the other format without a word
--   {#fig:id}, {#tbl:id}       numbered by order of appearance; LaTeX numbers its own captions,
--                              every other format gets "Figure N: " or "Table N: " here
--   @fig:id, @tbl:id           "Figure N" or "Table N", linked; a note in brackets after it stays
--   figures/x.svg              in LaTeX, the PDF export in the folder named by paper-figures
--   lang                       dropped in LaTeX, where paper_build.py sets it without loading babel
-- Anything it cannot resolve stops the build.

local errors = {}
local function fail(msg) errors[#errors + 1] = msg end

local is_latex = FORMAT:match("latex") ~= nil
local NAMES = { fig = "Figure", tbl = "Table" }
local numbers = {}

local function xref_kind(id) return NAMES[id:match("^(%a+):") or ""] end

-- Number one kind of block. Only captioned blocks count, because LaTeX counts captions.
local function numberer(kind)
  local n = 0
  return function(el)
    local id = el.identifier
    if #el.caption.long == 0 then
      if xref_kind(id) then fail("no caption on #" .. id) end
      return nil
    end
    n = n + 1
    if id ~= "" then
      if xref_kind(id) ~= NAMES[kind] then fail("a " .. NAMES[kind] .. " id must start " .. kind .. ": #" .. id) end
      if numbers[id] then fail("duplicate id #" .. id) end
      numbers[id] = n
    end
    if is_latex then return nil end
    local first = el.caption.long[1]
    first.content:insert(1, pandoc.Str(NAMES[kind] .. "\u{a0}" .. n .. ": "))
    el.caption.long[1] = first
    return el
  end
end

local function resolve(cite, has_bib)
  local refs = 0
  for _, c in ipairs(cite.citations) do
    if xref_kind(c.id) then refs = refs + 1 end
  end
  if refs == 0 then
    if not has_bib then fail("citation @" .. cite.citations[1].id .. " but no references.bib") end
    return nil
  end
  if refs < #cite.citations then
    fail("figure or table reference mixed with a citation: " .. pandoc.utils.stringify(cite.content))
    return nil
  end
  local out = pandoc.Inlines {}
  local first = cite.citations[1]
  -- `@fig:a [left; @fig:b]`: pandoc puts the bracket's content in the same citation.
  local bracket = first.mode == "AuthorInText" and (#first.suffix > 0 or #cite.citations > 1)
  for i, c in ipairs(cite.citations) do
    if i > 1 and not (i == 2 and bracket and #first.suffix == 0) then out:extend { pandoc.Str(";"), pandoc.Space() } end
    if #c.prefix > 0 then
      out:extend(c.prefix)
      out:insert(pandoc.Space())
    end
    if numbers[c.id] then
      out:insert(pandoc.Link(xref_kind(c.id) .. "\u{a0}" .. numbers[c.id], "#" .. c.id))
    else
      fail("reference to unknown @" .. c.id)
    end
    if i == 1 and bracket then out:extend { pandoc.Space(), pandoc.Str("[") } end
    out:extend(c.suffix)
  end
  if bracket then out:insert(pandoc.Str("]")) end
  return out
end

local function span(el)
  if el.classes:includes("placeholder") then
    local out = pandoc.Inlines { pandoc.Str("[[") }
    out:extend(el.content)
    out:insert(pandoc.Str("]]"))
    return pandoc.Strong(out)
  end
  if el.attributes.c or el.classes:includes("lit") then return el.content end
end

local function drop_comments(el)
  local text = el.format:match("html") and el.text:gsub("<!%-%-.-%-%->", "") or el.text
  if text:match("^%s*$") then return {} end
  fail("raw " .. el.format .. ", which only one output format would show: " .. text)
end

local function leftover(el)
  -- The last three are a comment that pandoc reads as text ("--" becomes a dash outside code).
  for _, mark in ipairs { "{c=", "{.lit", "{.placeholder", "{#fig:", "{#tbl:", "<!--", "<!–", "<!—" } do
    if el.text:find(mark, 1, true) then fail("leftover tag in the text: " .. el.text) end
  end
end

local function image(figures)
  return function(el)
    if xref_kind(el.identifier) then fail("not a figure of its own paragraph: #" .. el.identifier) end
    if not (is_latex and el.src:match("%.svg$")) then return nil end
    local name = el.src:match("^figures/([^/]+)%.svg$")
    local path = name and figures and (figures .. "/" .. name .. ".pdf")
    local fh = path and io.open(path, "rb")
    if not fh then
      fail("no PDF export of " .. el.src)
      return nil
    end
    fh:close()
    el.src = path
    return el
  end
end

function Pandoc(doc)
  local has_bib = doc.meta["paper-bib"] ~= nil
  local figures = doc.meta["paper-figures"] and pandoc.utils.stringify(doc.meta["paper-figures"])
  doc.meta["paper-bib"], doc.meta["paper-figures"] = nil, nil
  if is_latex then doc.meta.lang = nil end
  doc = doc:walk { Span = span, RawInline = drop_comments, RawBlock = drop_comments }
  if #doc.blocks == 0 then fail("the draft has no text") end
  doc = doc:walk { Figure = numberer("fig"), Table = numberer("tbl") }
  doc = doc:walk {
    Cite = function(el) return resolve(el, has_bib) end,
    Image = image(figures),
    Str = leftover, Code = leftover, CodeBlock = leftover, Math = leftover,
  }
  if #errors > 0 then error(table.concat(errors, "\n"), 0) end
  return doc
end
