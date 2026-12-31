# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Tool-calling harness for any OpenAI-compatible model endpoint.

Connects to `MODEL_BASE_URL` using `MODEL_API_KEY` and `MODEL_NAME`. The model
works in the task container through four built-in tools (`bash`, `read_file`,
`write_file`, `edit_file`) plus the task's own MCP tools, and finishes when it
provides a complete answer without calling a tool. That answer becomes the final
message. Calls go to the Chat Completions API, or to the Responses API for
OpenAI's GPT-6 models (`RESPONSES_MODELS`).

Optional environment variables: `MAX_OUTPUT_TOKENS` (default `32000`),
`COMPACT_AT_TOKENS` (default `150000`), and `REASONING_EFFORT` (default `max`
for Claude, GLM, GPT-6 and DeepSeek-V4, `high` for other models).
"""

from __future__ import annotations

import asyncio
import base64
import io
import json
import os
import posixpath
import re
import sys
import types
from typing import Any

import openai
import taskbridge

MODEL = os.environ.get("MODEL_NAME", "")
# The model's highest reasoning level: max for Claude, GLM, GPT-6 and
# DeepSeek-V4, high for the others (Gemini refuses max). REASONING_EFFORT
# overrides it.
MAX_EFFORT_MODELS = ("claude", "glm", "gpt-6", "deepseek-v4")
EFFORT = os.environ.get("REASONING_EFFORT") or (
    "max" if any(m in MODEL.lower() for m in MAX_EFFORT_MODELS) else "high"
)
# OpenAI's GPT-6 models only support function tools combined with
# reasoning_effort on the Responses API. Other models also switch to
# /v1/responses if /v1/chat/completions returns a 400 directing them there.
RESPONSES_MODELS = ("gpt-6",)
RESPONSES_ONLY = re.compile(
    r"/v1/responses|not supported.{0,80} in /v1/chat/completions"
)
# Claude reuses a cached prompt prefix only where a request marks one
# (marked()); other models cache on their own.
CACHE_MARK = "claude" in MODEL.lower()
COMPACT_AT_TOKENS = int(os.environ.get("COMPACT_AT_TOKENS", "150000"))
TOOL_RESULT_CHARS = int(os.environ.get("TOOL_RESULT_CHARS", "30000"))
# MCP tools are offered as functions up to this many characters of JSON in all
DIRECT_MCP_CHARS = 40_000
# functions one request may offer (OpenAI's limit), the built-in four included
MAX_TOOLS = 128
# cut old tool results only if the prompt then falls to this share of the
# threshold; otherwise replace the old turns with notes
CUT_ENOUGH = 0.5
# no compaction once this share of the model budget is used: from there on it
# costs more calls than it saves (1: always compact, for a model whose long
# prompts are dearer)
COMPACT_UNTIL = float(os.environ.get("COMPACT_UNTIL", "0.7"))
# shorter notes cannot stand for the turns they would replace
MIN_NOTES_CHARS = 1000
# Pictures (view_image): the long side in pixels, which is the most Claude takes
# when a request holds more than 20 of them; how many characters of picture data
# one conversation may hold (requests are limited to 32 MB); and the prompt
# tokens one counts for in estimate_prompt_tokens()
IMAGE_SIDE = 2000
IMAGE_DATA_CHARS = 20_000_000
IMAGE_TOKENS = 3000
KEEP_RECENT_RESULTS = int(os.environ.get("KEEP_RECENT_RESULTS", "12"))
# The endpoint refusing the model's own malformed output: sample again
BAD_GENERATION = re.compile(
    r"failed to parse tool call|tool_use_failed|failed to call a function"
    r"|invalid tool call|tool call validation failed",
    re.I,
)
BAD_GENERATION_RETRIES = int(os.environ.get("BAD_GENERATION_RETRIES", "6"))
# Rate limits (HTTP 429): wait as long as the provider asks, up to this many times
RATE_LIMIT_RETRIES = int(os.environ.get("RATE_LIMIT_RETRIES", "40"))
RETRY_AFTER_RE = re.compile(
    r"try again in ([\d.]+)ms|try again in (?:(\d+)h)?(?:(\d+)m(?!s))?(?:([\d.]+)s)?",
    re.I,
)


def rate_limit_wait(exc: Any) -> float | None:
  """Seconds the provider asks us to wait before retrying, if it says."""
  headers = getattr(getattr(exc, "response", None), "headers", None) or {}
  value = headers.get("retry-after")
  if value:
    try:
      return float(value)
    except ValueError:
      pass
  match = RETRY_AFTER_RE.search(str(exc))
  if not match:
    return None
  if match.group(1):
    return float(match.group(1)) / 1000
  h, m, s = (float(g) if g else 0.0 for g in match.groups()[1:])
  return h * 3600 + m * 60 + s
# What one task may spend on model calls, in USD (0: no limit). At
# BUDGET_WARN of it the model is told to wrap up; at all of it the run ends.
COST_BUDGET_USD = float(os.environ.get("COST_BUDGET_USD", "0"))
BUDGET_WARN = float(os.environ.get("BUDGET_WARN", "0.7"))
# 1: ask the model to check its deliverables once before the run ends
FINAL_REVIEW = os.environ.get("FINAL_REVIEW", "1") == "1"
# USD per million tokens: input that is not read from the cache (for Claude, the
# price of a one-hour cache write), cached input, output. MODEL_PRICES
# ("8,0.2,20") sets them for a model that is not listed.
PRICES = {"claude-opus-5-5": (8.0, 0.2, 20.0)}
# The model's own check of its deliverables. The harness runs it before the run
# may end, so that a failure cannot be left to the summary.
CHECK_SCRIPT = "/tmp/acceptance_check.py"
CHECK_SPEC = f"""It is {CHECK_SCRIPT}. It takes no arguments; opens only the files at their final paths, with a \
standard reader as their recipient would, and the source documents; shares no code or convention with your design; runs \
in less than five minutes; prints one line per item beginning with PASS or FAIL; and exits with 1 if any item fails. \
Where it disagrees with the design, suspect the design: change the check only where it misreads a source document. \
Items: every row of your requirements file, in every load case (required, delivered, margin); every requirement, and \
every source your work uses, that has no row in a register the task asks for; every declared total, count and result \
against the value recomputed from the source data; every name, key and option word against its source list or template; \
every empty required field."""
# how often a finished answer is sent back to be checked or repaired
MAX_REVIEWS = 4
# (share of the budget, what the model is told when it is reached)
BUDGET_STEPS = (
    (
        0.5,
        "Half of the budget is used. If any deliverable is not yet at its final"
        " path, write a complete version of it now, before any more analysis."
        " Then run the acceptance check on everything but prose."
        f" {CHECK_SPEC}",
    ),
    (
        BUDGET_WARN,
        "From now on only close gaps, cheapest first: a deliverable that is"
        " missing, a hard requirement that fails or was never checked, a"
        " requirement without a register row, a question without an answer,"
        " values that differ between files. Stop optimizing. Keep the last good"
        " package until the new one is better. Then answer with your summary.",
    ),
    (
        0.88,
        "Only a few calls are left. Write or repackage the deliverables now,"
        " then answer with your summary.",
    ),
)
# replies in a row that may be lost to thinking before the run gives up
MAX_LOST_REPLIES = 5
FINISH_MARGIN_SEC = 180
RETRY_WAITS = (5, 15, 30, 60) + (120,) * 14  # rides out a 30-minute outage
# How endpoints word an error saying the conversation no longer fits (xAI's:
# "maximum prompt length is N but the request contains M tokens"). OpenAI's
# error for too many tools ("'tools': array too long") does not match.
CONTEXT_FULL = re.compile(
    r"context.?(length|window|size|limit)|maximum context|too many"
    r" tokens|prompt is too long|maximum prompt length"
    r"|(input|prompt|request|messages?)\b[^.]{0,40}(too long|exceed)"
    r"|exceed[^.]{0,40}(token|context)"
    # Groq: "Request too large for model ... (TPM): Limit 8000, Requested 9575"
    r"|request too large",
    re.I,
)
# The context window and the prompt's share of it, as vLLM, OpenAI, Anthropic,
# Gemini and xAI word them in such an error.
WINDOW_RE = re.compile(
    r"maximum context length (?:is |of )?(\d+)"
    r"|context (?:window|length|size)(?: limit)?(?: is| of)? (\d+)"
    r"|tokens? > (\d+) maximum|maximum number of tokens allowed \((\d+)\)"
    r"|maximum prompt length is (\d+)"
    r"|Limit (\d+), Requested \d+",
    re.I,
)
PROMPT_RE = re.compile(
    r"(\d+) input tokens|(\d+) in the messages|prompt is too long: (\d+)"
    r"|input token count \((\d+)\)|request contains (\d+) tokens"
    r"|Limit \d+, Requested (\d+)",
    re.I,
)
MIN_OUTPUT = 1024  # the fewest output tokens to ask for
# characters an unread tool result keeps, however full the context
UNREAD_KEEP = 600
# tokens left free in the window, since tokenizers count a little differently
CONTEXT_MARGIN = 1024
# How endpoints word an error refusing a parameter or value outright, unlike one
# that names a smaller maximum.
UNSUPPORTED = re.compile(
    r"unsupported|unrecogni[sz]ed|unknown|not supported|does not support|not"
    r" (allowed|permitted)"
    r"|extra (inputs|fields)|unexpected",
    re.I,
)
# The standard fields of a streamed tool call, of its function, and of a reply's
# delta. Any other field an endpoint sends goes back with the message: Gemini
# refuses a tool call without its thought signature, which comes in the call's
# extra_content.
CALL_FIELDS = {"index", "id", "type", "function"}
FUNCTION_FIELDS = {"name", "arguments"}
DELTA_FIELDS = {
    "role",
    "content",
    "tool_calls",
    "function_call",
    "refusal",
    "audio",
    "annotations",
    "reasoning_content",
    "reasoning",
}

client = openai.AsyncOpenAI(
    base_url=os.environ.get("MODEL_BASE_URL"),
    api_key=os.environ.get("MODEL_API_KEY") or "none",
    max_retries=0,
    timeout=900,
)

SYSTEM = """You are an expert engineer working on a task in a Linux container. Your tools act inside it: bash (it \
starts in {workdir}), read_file, write_file, edit_file and view_image. The container has no internet access.{mcp}

How to work:
- Read the whole task, then look at the files you were given before choosing an approach.
- Look at drawings, scans, charts and photos with view_image, PDF sheets too: extracted text loses what is drawn, marked \
or crossed out. Check the pages, plots and drawings you produce the same way.
- Work in small, verified steps. Compute numbers with code rather than by hand, and check units.
- When the task says how the result is checked (a time limit, a format, a test), check it that way yourself.
- Write each deliverable exactly where, under the name and in the format the task asks for. Write it early, then \
improve it.
- Produce office and binary formats (docx, xlsx, pdf, ...) with code, such as python3 and the libraries in the \
container, so they are real files of that format.
- You have about {minutes} minutes in total; the time left is shown after the results of your tools.{budget}

How a practicing engineer works a project folder (do the same):
- Start with the brief, criteria and basis-of-design documents. List every deliverable, its exact path, format and \
required contents (sheets, columns, files inside an archive) before computing anything.
- Folders often hold superseded revisions, drafts and documents for other projects or buildings. Decide which \
document governs each input (latest issued revision, project-specific over generic, owner or authority letters over \
older criteria) and record that choice with its source file.
- Take every parameter from the documents and cite where it came from; do not assume a code value when the project \
states one. If a value is truly missing, state the assumption explicitly.
- When the documents publish a procedure or a worked/verification example, implement every stage of it from the text, not \
from memory, reproduce the example, and let the design call that same code. Test separately what the example lacks \
(this project's geometry, uneven input).
- Keep units explicit in variable names and tables; convert once, at the input. Averaging, lumping or snapping to the \
nearest point is an assumption to test, unless a document prescribes it. Before sizing, check that what goes in comes \
out with the right distribution and signs, and compare each governing demand with a hand estimate.
- In your own results, equal values for different items, values that ignore a design change, impossible signs or ratios, \
or a limit that no permitted option can meet point to an error in your model or reading: find it first.
- In a review, memo, reply or decision, check the record against itself: every revision and date a document cites \
against the one issued, every number stated in two places, every step, notice, test, signature and deadline the \
procedure requires against what was done. Report each discrepancy with both values and their sources, even where it \
changes nothing, and leave nothing in scope unchecked. State each rule that decides the matter with the facts that meet \
or miss it, who decides, the deadline and who must sign, and show the working behind each key figure so that a reader \
can reproduce it. Then make the call yourself, at the top: what is approved, held or refused, from when, and who has to \
do what, by when, before that changes.
- Fill provided templates rather than inventing new layouts; keep their sheet names, headers and order, leave no \
required field empty, and copy keys, product names and the project's own terms letter by letter.
- Build calculated deliverables with one script from one set of results, and rerun build, check and packaging together \
after every change; do not type or patch results by hand.
- Safety and feasibility come before economy: a design that breaks one hard requirement in one load case has failed, \
however cheap it is, even if your summary says so. Check every requirement in every load case on the delivered files \
with {check}, which shares no code with the design; it is run again before the run may end. Where a reviewer's \
model could give other numbers than yours, keep about 5% margin, not 1 or 2%.
- Record requirements as you read, at the latest before you design or write: in {reqs}, one row for every rule or value \
that binds this project, the brief's own included (document; clause, table or note; number and unit as printed; what it \
binds). Many have no clause number: geometry and levels, tables of permitted products, drawing notes, properties in a \
model or data file, opening paragraphs, methods, file formats. Where a document repeats, adopts or points to another, \
open both and give each its own row.
- Fill any register or compliance table from that file, by the task's own rules for rows (normally one requirement, \
document and clause each, a plain number, nothing superseded). Then go backwards: every governing document you opened \
and every table, product, dimension and method you used needs a row.
- Run long computations in the background, limited to a few minutes, and use the waiting time for other \
deliverables. Never poll with sleep: wait once, in the call that also uses the result.

When the work is done, answer without calling a tool: a short summary of what you delivered (the path of each file) \
and the key results, ending with the line "{done}". That answer is graded together with your files. A reply without \
a tool call and without that line does not end the run, so never announce a next step without calling the tool for it."""

# where the model collects the project's requirements while it reads
REQUIREMENTS_FILE = "/tmp/requirements.csv"
DONE_MARK = "WORK COMPLETE"  # how the model says that its answer is final

NOT_DONE_PROMPT = f"""You called no tool, and your reply does not end with the line "{DONE_MARK}", so the run goes on. \
Continue the work with tool calls now. Only if every deliverable is complete at its final path, answer with your \
final summary and that line."""

LOST_REPLY_PROMPT = """Your last reply used its whole output limit of {limit} tokens on thinking, and nothing of it was \
kept. Do not work the problem out in your head: call a tool now, take one small step, and let a script do the \
calculations."""

BUDGET_LINE = """
- The run also stops when its model budget is used up, usually after 50 to 60 tool calls, sooner if you read or write \
a lot. This overrides any step count in the task. The share used is shown after the results of your tools: have a \
complete first version of every deliverable at its final path by half, then check and repair it; economy last, only \
while no hard requirement fails, until a pass gains less than about 2%. Combine related commands in one call, and use \
your own files instead of reopening documents."""

REVIEW_PROMPT = f"""Before the run ends, prove that the delivered files meet the brief; a summary is no proof.
- Prose (memo, letter, report): reread it beside the brief, the record and your requirements file; it needs no script. Is \
every question answered, every rule compared with what the record shows, every figure sourced, every discrepancy \
reported with both values?
- Everything else: bring the acceptance check up to date, or write it now, and run it. {CHECK_SPEC}
Repair what fails, cheapest first, then rebuild, repackage and check again; keep the last good package until the new one \
is better. Then answer with your complete final summary, written for the client (leave this review and the script out \
of it): it replaces the one you just gave. End it with the line "{DONE_MARK}" again."""

FAILED_PROMPT = f"""Your acceptance check was run on the delivered files, and it is not clean. Repair the causes, \
hard requirements first, then rebuild, repackage and run it again. If a limit seems out of reach, look for the error in \
your own model or reading first. Then answer with your complete final summary, written for the client (leave the script \
out of it), and the line "{DONE_MARK}"."""

MCP_DIRECT = """

The task also offers its own tools (the functions named <server>__<tool>)."""

MCP_CATALOG = """

The task also offers its own tools, listed below by server. Call mcp_find to see a tool's parameters, then mcp_call \
to run it.
{catalog}"""

SUMMARY_PROMPT = """The conversation is getting long, so the earlier turns will be removed. Write notes that let you \
continue without them and without opening the documents again: what the task requires (each deliverable with its path \
and format); every requirement, input value and exact product name or key that is not yet in your files, one line each \
with its document and clause; every file you created or changed (with its path and state); the numbers and decisions so \
far; and what remains to do. Be specific. Answer with the notes only, without calling a tool."""


def tool(
    name: str, description: str, required: list[str], **properties: Any
) -> dict[str, Any]:
  """Builds an OpenAI function-tool definition dictionary.

  Args:
    name: Tool function name.
    description: Human-readable tool description.
    required: List of required parameter names.
    **properties: Parameter JSON Schema definitions keyed by parameter name.

  Returns:
    An OpenAI function-tool specification dictionary.
  """
  return {
      "type": "function",
      "function": {
          "name": name,
          "description": description,
          "parameters": {
              "type": "object",
              "properties": properties,
              "required": required,
          },
      },
  }


TOOLS = [
    tool(
        "bash",
        "Run a bash command in the task container and return its exit code and"
        " output. Each call starts a new shell in the working directory: only"
        " files persist between calls.",
        ["command"],
        command={"type": "string"},
        timeout_sec={
            "type": "integer",
            "description": (
                "Stop the command after this many seconds (default 120, at most"
                " 600). Start anything longer in the background and let it"
                " write its result to a file."
            ),
        },
    ),
    tool(
        "read_file",
        "Read a text file from the task container.",
        ["path"],
        path={"type": "string"},
    ),
    tool(
        "write_file",
        "Create or overwrite a file in the task container; parent directories"
        " are created.",
        ["path", "content"],
        path={"type": "string"},
        content={"type": "string"},
        append={
            "type": "boolean",
            "description": (
                "Add to the end of the file instead (write a large file in"
                " parts)."
            ),
        },
    ),
    tool(
        "edit_file",
        "Replace exact text in a file. old_text must occur exactly once unless"
        " replace_all is true.",
        ["path", "old_text", "new_text"],
        path={"type": "string"},
        old_text={"type": "string"},
        new_text={"type": "string"},
        replace_all={"type": "boolean"},
    ),
]
IMAGE_TOOL = tool(
    "view_image",
    "Look at a picture file (png, jpg, gif, webp, tif) or at one page of a PDF:"
    " a drawing, a marked-up sheet, a chart, a scan, a photo, or a page or plot"
    " you made. What is drawn is not in extracted text. Look at the whole sheet"
    " first, then enlarge the regions you need to read.",
    ["path"],
    path={"type": "string"},
    page={
        "type": "integer",
        "description": "Page of a PDF, counted from 1 (default 1).",
    },
    region={
        "type": "array",
        "items": {"type": "number"},
        "description": (
            "The part to enlarge, as [left, top, right, bottom] in fractions of"
            " the width and height from 0 to 1 (default: everything)."
        ),
    },
)
MCP_TOOLS = [
    tool(
        "mcp_find",
        "Show the description and parameters of the task's own tools that match"
        " a query.",
        ["query"],
        query={
            "type": "string",
            "description": "A tool name, or words describing what you need.",
        },
    ),
    tool(
        "mcp_call",
        "Run one of the task's own tools.",
        ["tool", "arguments"],
        tool={"type": "string", "description": "The tool's name as listed."},
        arguments={"type": "object"},
    ),
]


def clip(text: str, limit: int = TOOL_RESULT_CHARS) -> str:
  """Truncates `text` in the middle if it exceeds `limit` characters.

  Args:
    text: String to clip.
    limit: Maximum character length before truncation.

  Returns:
    The original string if within `limit`, or a middle-truncated string.
  """
  if len(text) <= limit:
    return text
  head = limit * 2 // 3
  return (
      f"{text[:head]}\n[... {len(text) - limit} characters cut"
      f" ...]\n{text[-(limit - head):]}"
  )


def picture(data: bytes, page: int, region: Any) -> tuple[str, str]:
  """Renders a picture file, or a page of a PDF, for the model.

  Args:
    data: The file.
    page: The page of a PDF (or of a multi-page tif), counted from 1.
    region: `[left, top, right, bottom]` as fractions, or None for all of it.

  Returns:
    What is shown, in words, and the picture as a data URL.

  Raises:
    ValueError: If the page or the region does not exist.
  """
  # pylint: disable=g-import-not-at-top
  from PIL import Image

  box = [min(max(float(x), 0.0), 1.0) for x in region or (0, 0, 1, 1)]
  if len(box) != 4 or box[2] - box[0] < 0.005 or box[3] - box[1] < 0.005:
    raise ValueError(
        "region is [left, top, right, bottom] in fractions from 0 to 1"
    )
  left, top, right, bottom = box
  if b"%PDF-" in data[:1024]:
    import pypdfium2

    pdf = pypdfium2.PdfDocument(data)
    if not 1 <= page <= len(pdf):
      raise ValueError(f"the PDF has {len(pdf)} page(s)")
    sheet = pdf[page - 1]
    w, h = sheet.get_size()
    shown = max(w * (right - left), h * (bottom - top))
    image = sheet.render(
        scale=IMAGE_SIDE / shown,
        crop=(w * left, h * (1 - bottom), w * (1 - right), h * top),
    ).to_pil()
    what = f"page {page} of {len(pdf)}, {w / 72:.1f} x {h / 72:.1f} in"
  else:
    Image.MAX_IMAGE_PIXELS = 400_000_000
    image = Image.open(io.BytesIO(data))
    if page > 1:
      image.seek(page - 1)
    w, h = image.size
    what = f"{w} x {h} pixels"
    image = image.crop((
        int(w * left), int(h * top), round(w * right), round(h * bottom)
    ))
    # small details are read better when they are enlarged
    scale = min(IMAGE_SIDE / max(image.size), 3.0)
    if scale < 1 or (scale > 1 and region):
      image = image.convert("RGBA" if "A" in image.getbands() else "RGB")
      image = image.resize(
          [max(1, round(x * scale)) for x in image.size],
          Image.Resampling.LANCZOS,
      )
  if "A" in image.getbands() or "transparency" in image.info:
    image = image.convert("RGBA")
    paper = Image.new("RGBA", image.size, "white")
    image = Image.alpha_composite(paper, image)
  image = image.convert("RGB")
  if region:
    what += f", region {[round(x, 3) for x in box]}"
  # few colours suit drawings and keep thin lines sharp; photos need a jpeg
  data = {}
  for kind, im, options in (
      ("png", image.quantize(64, dither=Image.Dither.NONE), {"optimize": True}),
      ("jpeg", image, {"quality": 85}),
  ):
    out = io.BytesIO()
    im.save(out, kind, **options)
    data[kind] = out.getvalue()
  kind = (
      "png"
      if len(data["png"]) < max(400_000, len(data["jpeg"]))
      else "jpeg"
  )
  encoded = base64.b64encode(data[kind]).decode()
  return what, f"data:image/{kind};base64,{encoded}"


def picture_parts(message: dict[str, Any]) -> list[dict[str, Any]]:
  """Returns the pictures in `message`."""
  content = message.get("content")
  if not isinstance(content, list):
    return []
  return [p for p in content if p.get("type") == "image_url"]


def parse_arguments(call: dict[str, Any]) -> dict[str, Any] | str:
  """Parses a tool call's arguments into a dict or returns an error string.

  Rewrites `call["arguments"]` as canonical JSON (`"{}"` when invalid) because
  endpoints reject conversations containing malformed tool-call arguments.

  Args:
    call: Tool-call dictionary with an `arguments` JSON string field.

  Returns:
    The parsed arguments dictionary, or an error string for the model.
  """

  def reject(constant):
    raise ValueError(f"{constant} is not valid JSON")

  try:
    args = json.loads(call["arguments"] or "{}", parse_constant=reject)
    if not isinstance(args, dict):
      raise ValueError("the arguments must be a JSON object")
    call["arguments"] = (
        json.dumps(args, ensure_ascii=False)
        .encode("utf-8", "replace")
        .decode("utf-8")
    )
    return args
  except ValueError as exc:
    call["arguments"] = "{}"
    return (
        f"error: the arguments are not a valid JSON object ({exc}); send the"
        " call again"
    )


def unique_name(name: str, taken: Any) -> str:
  """Truncates `name` to 64 chars and appends `_2`, `_3`, ... if in `taken`.

  Args:
    name: Desired function name.
    taken: Collection or mapping of already-used function names.

  Returns:
    A unique function name of at most 64 characters.
  """
  candidate, n = name[:64], 1
  while candidate in taken:
    n += 1
    candidate = f"{name[:63 - len(str(n))]}_{n}"
  return candidate


def visible(text: str) -> str:
  """Strips `<think>...</think>` reasoning blocks from `text`.

  Args:
    text: Assistant response content string.

  Returns:
    The trimmed response text with inline `<think>` blocks removed.
  """
  return re.sub(r"<think>.*?(</think>|$)", "", text or "", flags=re.S).strip()


def extra_fields(part: Any, known: set[str]) -> dict[str, Any]:
  """Extracts non-null extra fields from a streamed SDK object `part`.

  The OpenAI SDK stores undeclared provider fields in `part.model_extra`.

  Args:
    part: Streamed Pydantic model object (delta, tool call, or function).
    known: Set of standard field names to exclude.

  Returns:
    Dictionary of extra fields not in `known` whose values are not `None`.
  """
  fields = getattr(part, "model_extra", None) or {}
  return {
      k: v
      for k, v in fields.items()
      if k not in known and k not in REFUSED_FIELDS and v is not None
  }


# Extra message fields an endpoint refused when we echoed them back (for example
# Groq's gpt-oss `channel`); never send them again.
REFUSED_FIELDS: set[str] = set()
REFUSED_FIELD_RE = re.compile(
    r"messages\.\d+[^']*'\s*:[^']*'?(?:property|field|parameter)\s+'(\w+)'\s+is\s+"
    r"(?:unsupported|not supported|not allowed|unknown)"
    r"|property '(\w+)' is unsupported",
    re.I,
)


def strip_refused(messages: list[dict[str, Any]]) -> bool:
  """Removes refused extra fields from every message; True if any was removed."""
  removed = False
  for message in messages:
    for name in REFUSED_FIELDS:
      if name in message:
        del message[name]
        removed = True
    for call in message.get("tool_calls") or []:
      for name in REFUSED_FIELDS:
        if name in call:
          del call[name]
          removed = True
  return removed


def merged(old: Any, new: Any, key: str = "") -> Any:
  """Merges a single delta's extra field value `new` into `old`.

  Merges dictionaries key-by-key, concatenates lists, and replaces scalars.
  Delegates `thinking_blocks` lists to `thinking_blocks()`.

  Args:
    old: Accumulated field value so far.
    new: Incoming delta field value.
    key: Field name being merged.

  Returns:
    The merged field value.
  """
  if key == "thinking_blocks" and isinstance(new, list):
    return thinking_blocks(old if isinstance(old, list) else [], new)
  if isinstance(old, dict) and isinstance(new, dict):
    return {**old, **{k: merged(old.get(k), v, k) for k, v in new.items()}}
  if isinstance(old, list) and isinstance(new, list):
    return old + new
  return new


def thinking_blocks(
    blocks: list[dict[str, Any]], new: list[Any]
) -> list[dict[str, Any]]:
  """Accumulates streamed Claude `thinking_blocks` deltas.

  Joins consecutive deltas into the current block until a `signature` closes it;
  redacted blocks (containing `data`) arrive whole and are kept separate.

  Args:
    blocks: Existing list of accumulated thinking blocks.
    new: New list of thinking block deltas from the stream chunk.

  Returns:
    Updated list of thinking block dictionaries.
  """
  out = [dict(b) for b in blocks]
  for b in new:
    if not isinstance(b, dict):
      continue
    last = out[-1] if out else None
    if (
        last is None
        or last.get("signature")
        or last.get("data")
        or b.get("data")
        or last.get("type") != b.get("type")
    ):
      out.append(dict(b))
      continue
    last["thinking"] = (last.get("thinking") or "") + (b.get("thinking") or "")
    if b.get("signature"):
      last["signature"] = b["signature"]
  return out


def signed(block: Any) -> bool:
  """Returns whether `block` has a `signature` or redacted `data` field.

  Args:
    block: Candidate thinking block dictionary.

  Returns:
    `True` if Claude will accept `block` in a subsequent turn, else `False`.
  """
  return isinstance(block, dict) and bool(
      block.get("signature") or block.get("data")
  )


def drop_thinking(
    message: dict[str, Any], unless: Any = lambda block: False
) -> dict[str, Any]:
  """Filters `thinking_blocks` in `message`, keeping blocks matching `unless`.

  Args:
    message: Assistant message dictionary to modify in place.
    unless: Predicate `unless(block)` returning `True` for blocks to keep.

  Returns:
    The modified `message` dictionary.
  """
  if isinstance(message.get("thinking_blocks"), list):
    message["thinking_blocks"] = [
        b for b in message["thinking_blocks"] if unless(b)
    ]
  fields = message.get("provider_specific_fields")
  if isinstance(fields, dict) and isinstance(
      fields.get("thinking_blocks"), list
  ):
    message["provider_specific_fields"] = {
        **fields,
        "thinking_blocks": [b for b in fields["thinking_blocks"] if unless(b)],
    }
  return message


# Claude ties a thinking block to the conversation that produced it and answers
# 400 when an earlier message was edited since.
THINKING_MISMATCH = re.compile(
    r"invalid.{0,4}signature.{0,20}thinking|bound to a different conversation",
    re.I,
)


def strip_thinking(messages: list[dict[str, Any]]) -> bool:
  """Removes every Claude thinking block; True if any was removed.

  Dropping all of them (never some) keeps the conversation valid after its
  history was shortened: later blocks are signed for the shortened one.
  """
  removed = False
  for message in messages:
    fields = message.get("provider_specific_fields")
    if message.get("thinking_blocks") or (
        isinstance(fields, dict) and fields.get("thinking_blocks")
    ):
      drop_thinking(message)
      removed = True
  return removed


# One hour, not the default 5 minutes: a tool call may run for 10 minutes, and an
# expired cache is paid for again in full on the next turn.
CACHE_CONTROL = {"type": "ephemeral", "ttl": "1h"}


def marked(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
  """Returns the messages a Chat Completions call sends.

  For Claude, this is a copy whose system prompt and newest message carry
  `cache_control` (2 of Claude's 4 cache breakpoints), so every turn reads the
  conversation so far from the cache instead of paying for all of it again.
  The stored conversation stays as it is.

  Args:
    messages: The conversation so far.

  Returns:
    `messages` itself for other models, or the marked copy for Claude.
  """
  if not CACHE_MARK:
    return messages
  out = list(messages)
  for i in {0, len(out) - 1}:
    m, content = out[i], out[i].get("content")
    if isinstance(content, str) and content:
      out[i] = {
          **m,
          "content": [{
              "type": "text",
              "text": content,
              "cache_control": CACHE_CONTROL,
          }],
      }
    elif isinstance(content, list) and content:
      last = {**content[-1], "cache_control": CACHE_CONTROL}
      out[i] = {**m, "content": content[:-1] + [last]}
    else:
      out[i] = {**m, "cache_control": CACHE_CONTROL}
  return out


def response_input(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
  """Converts Chat Completions messages into Responses API input items.

  Assistant turns produced by the Responses API are replayed using their saved
  output items (including encrypted reasoning). Each function call takes its id
  and name from the turn's stored tool call, and its arguments as
  `parse_arguments` rewrote them.

  Args:
    messages: Conversation messages in Chat Completions format.

  Returns:
    The `input` list for a Responses API call.
  """
  items = []
  for m in messages:
    if m["role"] == "tool":
      items.append({
          "type": "function_call_output",
          "call_id": m["tool_call_id"],
          "output": m["content"],
      })
    elif m["role"] != "assistant":
      content = m["content"]
      if isinstance(content, list):
        content = [
            {"type": "input_text", "text": p["text"]}
            if p["type"] == "text"
            else {"type": "input_image", "image_url": p["image_url"]["url"]}
            for p in content
        ]
      items.append({"role": m["role"], "content": content})
    elif "output_items" in m:
      calls = iter(m.get("tool_calls") or [])
      for item in m["output_items"]:
        call = None
        if item.get("type") == "function_call":
          call = next(calls, None)
        if call:
          item = {
              **item,
              "call_id": call["id"],
              "name": call["function"]["name"],
              "arguments": call["function"]["arguments"],
          }
        items.append(item)
    else:
      if m.get("content"):
        items.append({"role": "assistant", "content": m["content"]})
      items += [
          {
              "type": "function_call",
              "call_id": c["id"],
              "name": c["function"]["name"],
              "arguments": c["function"]["arguments"],
          }
          for c in m.get("tool_calls") or []
      ]
  return items


def chat_usage(usage: Any) -> Any:
  """Returns Responses API `usage` in the shape `record` and `report` read.

  Args:
    usage: A Responses API usage object, or None.

  Returns:
    An object with `prompt_tokens`, `completion_tokens` and
    `prompt_tokens_details.cached_tokens`, as Chat Completions reports them, or
    None.
  """
  if usage is None:
    return None
  details = getattr(usage, "input_tokens_details", None)
  return types.SimpleNamespace(
      prompt_tokens=usage.input_tokens or 0,
      completion_tokens=usage.output_tokens or 0,
      prompt_tokens_details=types.SimpleNamespace(
          cached_tokens=getattr(details, "cached_tokens", 0) or 0
      ),
  )


class MCPServer(taskbridge.MCPClient):
  """Client wrapper for a single task MCP server and its discovered tools."""

  def __init__(self, session: taskbridge.Session, spec: dict[str, Any]):
    super().__init__(session, spec["url"], client="custom-harness")
    self.name = spec["name"]
    self.tools: list[dict[str, Any]] = []

  async def start(self) -> None:
    """Initializes the MCP session and fetches the server's tool list."""
    await self.initialize()
    self.tools = await self.list_tools()

  async def call(self, name: str, arguments: dict[str, Any]) -> str:
    """Calls tool `name` on the MCP server and formats the result as text.

    Args:
      name: Unprefixed MCP tool name on this server.
      arguments: Tool input arguments dictionary.

    Returns:
      Formatted text output (prefixed with `error: ` if `isError` is set).
    """
    result = await self.call_tool(name, arguments)
    parts = []
    content = (
        result.get("content") if isinstance(result.get("content"), list) else []
    )
    for item in content:
      kind = item.get("type") if isinstance(item, dict) else None
      if kind == "text":
        parts.append(str(item.get("text", "")))
      elif kind == "resource":
        parts.append(json.dumps(item.get("resource"))[:TOOL_RESULT_CHARS])
      elif kind == "resource_link":  # its uri, name and mimeType
        parts.append(json.dumps(item)[:TOOL_RESULT_CHARS])
      else:
        parts.append(f"[{kind or 'unknown'} content not shown]")
    if not parts and result.get("structuredContent") is not None:
      parts.append(json.dumps(result["structuredContent"]))
    text = "\n".join(parts) or "(no content)"
    return f"error: {text}" if result.get("isError") else text


class Reply:
  """Accumulates a streamed chat-completion response and its tool calls."""

  def __init__(self):
    self.text, self.reasoning, self.calls, self.usage, self.finish = (
        "",
        "",
        {},
        None,
        None,
    )
    self.extra = {}  # fields beyond DELTA_FIELDS, sent back with the message
    self._by_index, self._by_id, self._last = {}, {}, None

  def add_call(self, part: Any) -> None:
    """Adds one streamed tool-call delta to the accumulated calls.

    Groups deltas by `index`, or by `id` when an endpoint omits or reuses
    `index`. Deltas with neither continue the most recent call unless
    `_another_call` detects a new call boundary. Preserves provider-specific
    extra fields on both the call and its `function`.

    Args:
      part: Streamed tool-call delta object from a completion chunk.
    """
    index, call_id = (
        getattr(part, "index", None),
        getattr(part, "id", None) or "",
    )
    function = getattr(part, "function", None)
    name = (getattr(function, "name", None) or "") if function else ""
    key = self._by_index.get(index) if index is not None else None
    if (
        key is not None
        and call_id
        and self.calls[key]["id"] not in ("", call_id)
    ):
      key = None
    if (
        key is not None
        and not call_id
        and name
        and self._another_call(self.calls[key], name)
    ):
      key = None
    if key is None and call_id:
      key = self._by_id.get(call_id)
    if (
        key is None
        and index is None
        and not call_id
        and self._last is not None
        and not (name and self._another_call(self.calls[self._last], name))
    ):
      key = self._last
    if key is None:
      key = len(self.calls)
      self.calls[key] = {
          "id": "",
          "name": "",
          "arguments": "",
          "extra": {},
          "function_extra": {},
      }
    if index is not None:
      self._by_index[index] = key
    if call_id:
      self._by_id[call_id] = key
    call = self.calls[key]
    call["id"] = call["id"] or call_id
    call["name"] = call["name"] or name
    call["arguments"] += (
        (getattr(function, "arguments", None) or "") if function else ""
    )
    call["extra"] = merged(call["extra"], extra_fields(part, CALL_FIELDS))
    if function:
      call["function_extra"] = merged(
          call["function_extra"], extra_fields(function, FUNCTION_FIELDS)
      )
    self._last = key

  @staticmethod
  def _another_call(call: dict[str, Any], name: str) -> bool:
    """Checks whether a nameless-ID delta for `name` starts a new tool call.

    Returns `True` when `call` already has a function name and either `name`
    differs or `call["arguments"]` is already a complete JSON object.

    Args:
      call: Currently accumulating tool-call dictionary.
      name: Function name on the incoming delta.

    Returns:
      `True` if the delta begins a separate tool call, else `False`.
    """
    if not call["name"]:
      return False
    if name != call["name"]:
      return True
    try:
      return isinstance(json.loads(call["arguments"]), dict)
    except ValueError:
      return False

  def message(self) -> dict[str, Any]:
    """Builds the assistant message dict for the conversation history.

    Preserves provider-specific fields while stripping unsigned thinking blocks
    that Claude would reject.

    Returns:
      The formatted assistant message dictionary.
    """
    message = {**self.extra, "role": "assistant", "content": self.text or None}
    if self.calls:
      message["tool_calls"] = [
          {
              **c["extra"],
              "id": c["id"],
              "type": "function",
              "function": {
                  **c["function_extra"],
                  "name": c["name"],
                  "arguments": c["arguments"],
              },
          }
          for c in self.calls.values()
      ]
    if self.reasoning:
      message["reasoning_content"] = self.reasoning
    return drop_thinking(message, unless=signed)


def prices() -> tuple[float, ...] | None:
  """Returns USD per million new input, cached input and output tokens."""
  given = os.environ.get("MODEL_PRICES", "")
  if given:
    return tuple(float(x) for x in given.split(","))
  return PRICES.get(MODEL)


def call_cost(prompt: int, cached: int, output: int) -> float:
  """Returns what one model call cost in USD, or 0 for an unknown price."""
  price = prices()
  if not price:
    return 0.0
  new = max(prompt - cached, 0) * price[0]
  if "ttl" not in CACHE_CONTROL and not os.environ.get("MODEL_PRICES"):
    new *= 0.625  # PRICES has one-hour writes (2x input); five-minute: 1.25x
  return (new + cached * price[1] + output * price[2]) / 1e6


class OutOfTime(Exception):  # pylint: disable=g-bad-exception-name
  """Raised when retrying a failed model call would exceed the time budget."""


class CutOff(asyncio.TimeoutError):  # pylint: disable=g-bad-exception-name
  """Raised when a streamed reply is cut off by its per-call deadline."""


class StreamBadRequest(openai.OpenAIError):  # pylint: disable=g-bad-exception-name
  """Raised when an SSE stream reports a non-retryable bad request error.

  OpenAI streams report errors via `type` and `code` strings (such as
  `invalid_request_error` or `context_length_exceeded`) instead of an HTTP 400
  status. Treating them as 400-equivalent allows `remedy()` to adjust the
  request rather than retrying it unchanged.
  """


# `type` or `code` values of an in-stream error that mark a bad request
BAD_REQUEST = frozenset({
    "invalid_request_error",
    "context_length_exceeded",
    "invalid_value",
    "invalid_prompt",
})


def stream_error(error: Any) -> openai.OpenAIError:
  """Classifies an in-stream error object as a bad request or a truncated stream.

  Args:
    error: Error object or dict reported inside an SSE stream.

  Returns:
    `StreamBadRequest` if the error type, code, or message indicates an invalid
    request or context overflow; otherwise `StreamCut` so the call is retried.
  """
  def field(name: str) -> Any:
    if isinstance(error, dict):
      return error.get(name)
    return getattr(error, name, None)

  message = str(field("message") or "")
  named = {field("type"), field("code")} & BAD_REQUEST
  if named or CONTEXT_FULL.search(message):
    return StreamBadRequest(message)
  return StreamCut(f"the stream reported an error: {message}")


class StreamCut(openai.OpenAIError):  # pylint: disable=g-bad-exception-name
  """Raised when an SSE stream ends before reporting a finish reason.

  Indicates a dropped connection, proxy timeout, or transient in-stream error.
  The partial response is discarded and the call is retried.
  """


def refuse_calls(reply: Any, why: str) -> list[dict[str, Any]]:
  """Returns `reply` and the answer `why` to each tool call in it."""
  for call in reply.calls.values():
    parse_arguments(call)  # makes the arguments valid JSON
  return [reply.message()] + [
      {"role": "tool", "tool_call_id": call["id"], "content": why}
      for call in reply.calls.values()
  ]


class Agent:
  """Manages the conversation, tool execution, and context compaction loop."""

  def __init__(self, session: taskbridge.Session):
    self.session = session
    self.tools = TOOLS + [IMAGE_TOOL]
    # what view_image showed since the last turn: (label, data URL)
    self.pictures: list[tuple[str, str]] = []
    self.mcp: dict[str, tuple[MCPServer, dict[str, Any]]] = {}
    self.messages: list[dict[str, Any]] = []
    self.prompt_tokens = 0
    # Each call asks for output_limit(): output_ceiling (MAX_OUTPUT_TOKENS,
    # lowered by shrink_output when the endpoint refuses that many), or less
    # when the context window has less room beside the prompt.
    self.output_ceiling = int(os.environ.get("MAX_OUTPUT_TOKENS", "32000"))
    self.context_window: int | None = None  # learned from a context-full error
    self.max_output = self.output_ceiling  # the limit the last call asked for
    # max_tokens once an endpoint refuses this one
    self.token_limit = "max_completion_tokens"
    # empty once an endpoint refuses it
    self.effort = {"reasoning_effort": EFFORT}
    # whether calls go to the Responses API rather than Chat Completions
    self.responses = MODEL.lower().startswith(RESPONSES_MODELS)
    self.finish_margin = FINISH_MARGIN_SEC
    self.spent = 0.0  # USD spent on model calls
    self.told = 0  # how many of the BUDGET_STEPS the model was told
    # finished answers sent back so far to be checked or repaired
    self.reviews = 0 if FINAL_REVIEW else MAX_REVIEWS
    self.answered = False  # whether final_message is a finished summary
    self.compact_wait = 0  # no new attempt to compact below this prompt size

  async def run(self) -> str:
    """Runs the agent tool-calling loop until the task is complete.

    Returns:
      The final summary message produced by the agent.
    """
    mcp = await self.connect_mcp()
    left = self.session.time_left()
    # time kept for the final summary: FINISH_MARGIN_SEC, or a quarter of a
    # short task's time
    self.finish_margin = (
        FINISH_MARGIN_SEC
        if left is None
        else min(FINISH_MARGIN_SEC, max(left, 0) / 4)
    )
    self.messages = [
        {
            "role": "system",
            "content": SYSTEM.format(
                workdir=self.session.workdir,
                mcp=mcp,
                minutes=int(left / 60) if left else "unlimited",
                done=DONE_MARK,
                check=CHECK_SCRIPT,
                reqs=REQUIREMENTS_FILE,
                budget=BUDGET_LINE if COST_BUDGET_USD and prices() else "",
            ),
        },
        {"role": "user", "content": self.session.instruction},
    ]
    # head: the text of an answer cut off at the output limit
    stops = 0  # consecutive replies without a tool call and without DONE_MARK
    lost = 0  # consecutive replies cut at the output limit while thinking
    nudges, head = 0, ""
    while True:
      left = self.session.time_left()
      if left is not None and left < self.finish_margin:
        return await self.finish("Time is almost up.")
      if COST_BUDGET_USD and self.spent >= COST_BUDGET_USD:
        await self.session.log(f"model budget used up: ${self.spent:.2f}")
        return await self.finish("The model budget is used up.")
      try:
        reply = await self.complete(head=head)
      except OutOfTime:
        return await self.finish(
            "Time is almost up, and the model is not answering."
        )
      # what it streamed is the answer if the summary call fails too
      except CutOff:
        return await self.finish("Time is almost up.")
      arguments = [parse_arguments(call) for call in reply.calls.values()]
      if reply.text or reply.calls:
        # A turn with neither (its output went to hidden reasoning, or a content
        # filter stopped it) is not sent back: endpoints refuse an assistant
        # message with null content and no tool calls.
        self.messages.append(reply.message())
      done = DONE_MARK in reply.text
      text = visible(head + reply.text).replace(DONE_MARK, "").strip()
      answer = done and not reply.calls
      if text and (answer or not self.answered):
        self.session.final_message = text
        self.answered = answer
      if not reply.calls:
        if visible(reply.text) and reply.finish == "length":
          # cut off at the output limit: ask for the rest, and reset the
          # empty-turn count
          nudges, head = 0, head + reply.text
          self.messages.append({
              "role": "user",
              "content": (
                  f"Your reply was cut off at the {self.max_output}-token"
                  " output limit. Continue where it stopped, and put long"
                  " content in files with write_file rather than in a reply."
              ),
          })
          continue
        if (
            reply.finish == "length"
            and not visible(reply.text)
            and lost < MAX_LOST_REPLIES
        ):
          # it was all hidden thinking, which is not kept: without a word about
          # it the model starts the same thinking again
          lost += 1
          if lost == 2 and self.effort and EFFORT in ("high", "xhigh", "max"):
            self.effort = {"reasoning_effort": "medium"}
          self.messages.append({
              "role": "user",
              "content": LOST_REPLY_PROMPT.format(limit=self.max_output),
          })
          continue
        if visible(reply.text) and not done and stops < 3:
          # an announcement ("next I will read ...") is not a final answer
          stops, nudges, head = stops + 1, 0, ""
          self.messages.append({"role": "user", "content": NOT_DONE_PROMPT})
          continue
        if (
            visible(reply.text)
            and self.reviews < MAX_REVIEWS
            and self.told < len(BUDGET_STEPS)
        ):
          failed = await self.failed_checks()
          if failed or not self.reviews:
            ask = FAILED_PROMPT if self.reviews else REVIEW_PROMPT
            if failed:
              ask += f"\n\nIt reports now:\n{failed}"
            self.messages.append(
                {"role": "user", "content": ask + self.budget_note()}
            )
            self.reviews += 1
            stops, nudges, head = 0, 0, ""
            continue
        if visible(reply.text):
          return text or self.session.final_message
        if nudges >= 2:
          return await self.finish("The run ends here.")
        nudges += 1  # only consecutive empty turns end the run
        self.messages.append({
            "role": "user",
            "content": (
                "Continue the task; when it is done, answer with "
                "your summary of the deliverables."
            ),
        })
        continue
      stops, lost, nudges, head = 0, 0, 0, ""
      for call, args in zip(reply.calls.values(), arguments):
        result = (
            await self.run_tool(call["name"], args)
            if isinstance(args, dict)
            else args
        )
        if reply.finish == "length" and isinstance(args, str):
          result += (
              f" Your reply hit the {self.max_output}-token output limit; write"
              " large files in parts."
          )
        self.messages.append(
            {"role": "tool", "tool_call_id": call["id"], "content": result}
        )
      left = self.session.time_left()
      note = "" if left is None else f"\n[{int(left // 60)} minutes left]"
      note += self.budget_note()
      if self.pictures:
        # not every endpoint takes pictures in a tool result
        parts = []
        for label, url in self.pictures:
          parts.append({"type": "text", "text": label})
          parts.append({"type": "image_url", "image_url": {"url": url}})
        parts.append({"type": "text", "text": note.strip() or "[end]"})
        self.messages.append({"role": "user", "content": parts})
        self.pictures = []
      else:
        self.messages[-1]["content"] += note
      if (
          self.prompt_tokens > max(self.compact_at(), self.compact_wait)
          and not self.closing()
      ):
        if not await self.compact():
          # do not pay for another attempt on every turn
          self.compact_wait = self.prompt_tokens + self.compact_at() // 10

  def closing(self) -> bool:
    """Returns whether the run is too near its end to shorten the context.

    Shortening pays for the rest of the prompt in full again and saves only
    cheap cached input on every later call, so it needs many later calls.
    """
    left = self.session.time_left()
    return bool(
        COST_BUDGET_USD
        and prices()
        and self.spent >= COMPACT_UNTIL * COST_BUDGET_USD
    ) or (left is not None and left < 2 * self.finish_margin)

  async def failed_checks(self) -> str:
    """Runs the model's acceptance check; returns what fails, "" if nothing."""
    output = await self.run_tool(
        "bash",
        {
            "command": f"[ ! -f {CHECK_SCRIPT} ] || python3 {CHECK_SCRIPT}",
            "timeout_sec": 600,
        },
    )
    # "FAIL: 0" is a count of nothing, not a failure
    failed = re.findall(r"^[ \t]*FAIL\b(?!\W*0\b(?!\.)).*", output, re.M)
    if not failed and output.startswith("exit code 0"):
      return ""
    return clip("\n".join(failed) or output, 4000)

  def budget_note(self) -> str:
    """Returns the budget line shown after a tool result ("" without a budget).

    Each message of BUDGET_STEPS is shown once, when its share is reached.
    """
    if not COST_BUDGET_USD or not prices():
      return ""
    share = self.spent / COST_BUDGET_USD
    note = f"\n[{share:.0%} of the model budget used]"
    due = [text for at, text in BUDGET_STEPS if share >= at]
    if len(due) > self.told:
      self.told = len(due)
      note += f"\n[{due[-1]}]"
    return note

  async def finish(self, why: str) -> str:
    """Prompts the model for a final summary without tools when time is up.

    Args:
      why: Reason string prepended to the wrap-up prompt.

    Returns:
      The final summary text, falling back to `self.session.final_message`.
    """
    self.messages.append({
        "role": "user",
        "content": (
            f"{why} Stop working now and answer with your final "
            "summary, without calling a tool: what you delivered, where, and "
            "the key results."
        ),
    })
    left = self.session.time_left()
    # the summary call gets taskbridge.time_share(left, 30) seconds, and at
    # least 5
    reserve = (
        0 if left is None else left - max(5, taskbridge.time_share(left, 30))
    )
    try:
      # A different tool_choice would make Claude miss its prompt cache and pay
      # for the whole conversation again, so it is asked not to call tools.
      choices = ("auto",) * 3 if CACHE_MARK else ("none",)
      text = ""
      for choice in choices:
        reply = await self.complete(
            tool_choice=choice, reserve=reserve, head=""
        )
        if not reply.calls:
          text = visible(reply.text).replace(DONE_MARK, "").strip()
          break
        self.messages += refuse_calls(
            reply, "Not run: the run has ended. Answer with the summary only."
        )
    except (CutOff, openai.OpenAIError, OutOfTime):
      text = ""
    return text or self.session.final_message

  async def connect_mcp(self) -> str:
    """Connects to the task's MCP servers and registers their tools.

    Exposes a small set of MCP tools directly as OpenAI functions; for larger
    tool sets, lists their names in the system prompt and exposes `mcp_find`
    and `mcp_call`.

    Returns:
      The system-prompt section describing the available MCP tools.
    """
    for spec in self.session.mcp_servers:
      server = MCPServer(self.session, spec)
      try:
        await server.start()
      except (taskbridge.TaskError, RuntimeError, ValueError) as exc:
        await self.session.log(f"MCP server {server.name} unavailable: {exc}")
        continue
      for t in server.tools:
        name = re.sub(r"[^A-Za-z0-9_-]", "_", f"{server.name}__{t['name']}")
        self.mcp[unique_name(name, self.mcp)] = (server, t)
      await self.session.log(
          f"MCP server {server.name}: {len(server.tools)} tools"
      )
    if not self.mcp:
      return ""
    functions = [
        {
            "type": "function",
            "function": {
                "name": name,
                "description": (t.get("description") or t["name"])[:1024],
                "parameters": (
                    {
                        k: v
                        for k, v in (t.get("inputSchema") or {}).items()
                        if k != "$schema"
                    }
                    or {"type": "object", "properties": {}}
                ),
            },
        }
        for name, (_, t) in self.mcp.items()
    ]
    if (
        len(json.dumps(functions)) <= DIRECT_MCP_CHARS
        and len(self.tools) + len(functions) <= MAX_TOOLS
    ):
      self.tools += functions
      return MCP_DIRECT
    self.tools += MCP_TOOLS
    servers: dict[str, list[str]] = {}
    for name, (server, _) in self.mcp.items():
      servers.setdefault(server.name, []).append(name)
    return MCP_CATALOG.format(
        catalog="\n".join(
            f"{s}: {', '.join(names)}" for s, names in servers.items()
        )
    )

  def find_mcp(self, query: str) -> str:
    """Finds MCP tools matching `query` and formats their schemas.

    Returns as many matching tool schemas as fit within `TOOL_RESULT_CHARS`
    (always at least one, without truncating any individual schema).

    Args:
      query: Tool name or search keywords.

    Returns:
      Formatted descriptions and JSON parameter schemas of matching tools.
    """
    words = [w for w in re.split(r"[^a-z0-9]+", query.lower()) if w]

    def score(item):
      name, (_, t) = item
      text = f"{name} {t.get('description') or ''}".lower()
      return (
          (query == name) * 100
          + sum(w in name.lower() for w in words) * 3
          + sum(w in text for w in words)
      )

    best = [
        item
        for item in sorted(self.mcp.items(), key=score, reverse=True)[:8]
        if score(item) > 0
    ]
    if not best:
      return (
          f"no tool matches {query!r}; the names are listed in the system"
          " prompt"
      )
    found = [
        f"{name}: {(t.get('description') or '')[:400]}\nparameters:"
        f" {json.dumps(t.get('inputSchema') or {})}"
        for name, (_, t) in best
    ]
    while len(found) > 1 and len("\n\n".join(found)) > TOOL_RESULT_CHARS:
      found.pop()
    return "\n\n".join(found)

  async def complete(
      self,
      tool_choice: str = "auto",
      reserve: float | None = None,
      head: str | None = None,
  ) -> Reply:
    """Streams one model completion with retries and context-limit recovery.

    Stops streaming `reserve` seconds before the task deadline. Automatically
    adapts token limit parameters, shrinks output ceilings, or compacts the
    conversation when the endpoint reports a context-length error.

    Args:
      tool_choice: OpenAI `tool_choice` value (`"auto"` or `"none"`).
      reserve: Seconds before the task deadline at which to cut off the call.
      head: Prefix text from a prior length-truncated reply, if continuing.

    Returns:
      The completed `Reply` object.

    Raises:
      OutOfTime: If a transient error occurs and there is not enough time left
        to wait and retry.
      CutOff: If the response is still streaming when `reserve` is reached.
      openai.APIError: If a non-retryable API error occurs or retries are
        exhausted.
      StreamCut: If every stream, retries included, ends without a finish
        reason.
    """
    reserve = self.finish_margin if reserve is None else reserve
    waits = iter(RETRY_WAITS)
    limited = 0
    bad = 0
    while True:
      try:
        reply = await self.stream(self.messages, tool_choice, reserve, head)
        if reply.finish is None:
          raise StreamCut("the stream ended without a finish reason")
        await self.record(reply)
        return reply
      except openai.APIStatusError as exc:
        if exc.status_code in (400, 413) and await self.remedy(str(exc)):
          continue
        if exc.status_code == 400 and await self.bad_generation(str(exc), bad):
          bad += 1
          continue
        if not (exc.status_code in (408, 409, 429) or exc.status_code >= 500):
          raise
        asked = rate_limit_wait(exc) if exc.status_code == 429 else None
        if asked is not None and limited < RATE_LIMIT_RETRIES:
          limited += 1
          wait = min(asked + 1, 3600)
          left = self.session.time_left()
          if left is not None and left - wait < reserve:
            raise OutOfTime(str(exc)[:300]) from exc
          await self.session.log(f"rate limited; waiting {wait:.0f}s as asked")
          await asyncio.sleep(wait)
          continue
        failure = exc
      except StreamBadRequest as exc:
        if await self.remedy(str(exc)):
          continue
        if await self.bad_generation(str(exc), bad):
          bad += 1
          continue
        raise
      # a connection error, a timeout, or a stream that errored or ended early
      except (openai.APIError, StreamCut) as exc:
        failure = exc
      wait = next(waits, None)
      if wait is None:
        raise failure
      left = self.session.time_left()
      if left is not None and left - wait < reserve:
        await self.session.log(
            f"model call failed ({str(failure)[:300]}); no time left to wait"
            f" {wait}s"
        )
        raise OutOfTime(str(failure)[:300]) from failure
      await self.session.log(
          f"model call failed ({str(failure)[:300]}); again in {wait}s"
      )
      await asyncio.sleep(wait)

  async def bad_generation(self, error: str, tries: int) -> bool:
    """True if the endpoint rejected the model's own malformed output and it
    is worth sampling again (e.g. Groq's "Failed to parse tool call arguments
    as JSON" / tool_use_failed). After two plain retries, add a short note
    asking for valid JSON arguments."""
    if not BAD_GENERATION.search(error) or tries >= BAD_GENERATION_RETRIES:
      return False
    await self.session.log(f"model produced an invalid tool call; sampling again ({tries + 1})")
    if tries == 2:
      self.messages.append({
          "role": "user",
          "content": "Your last tool call could not be parsed: its arguments were not valid JSON."
          " Call the tool again with a single valid JSON object as arguments (escape quotes and"
          " newlines; for long file contents write them in smaller parts).",
      })
    return True

  async def remedy(self, error: str) -> bool:
    """Adjusts request parameters for the next call after a bad request.

    Args:
      error: The error message returned by a 400 response or stream failure.

    Returns:
      True if the request parameters were adjusted and the call can be retried.
    """
    if "ttl" in CACHE_CONTROL and re.search(r"\bttl\b|cache_control", error):
      del CACHE_CONTROL["ttl"]
      await self.session.log("endpoint refuses the one-hour cache; using 5 min")
      return True
    refused = REFUSED_FIELD_RE.search(error)
    if refused:
      name = refused.group(1) or refused.group(2)
      if name not in REFUSED_FIELDS:
        REFUSED_FIELDS.add(name)
        await self.session.log(f"endpoint refuses message field {name!r}; dropping it")
      if strip_refused(self.messages):
        return True
    if re.search(r"image|vision|multimodal", error, re.I) and (
        self.drop_pictures()
    ):
      await self.session.log("endpoint refuses pictures; dropped them")
      return True
    if THINKING_MISMATCH.search(error) and strip_thinking(self.messages):
      await self.session.log("endpoint refuses old thinking blocks; dropped them")
      return True
    if CONTEXT_FULL.search(error):
      # The conversation does not fit. Try in this order:
      # 1. fewer output tokens, when the error shows that alone makes room
      #    (restored as the prompt shrinks);
      # 2. compact() what the model has already read;
      # 3. fewer output tokens anyway, when the error did not give the
      #    prompt's size;
      # 4. cut_unread(), the tool results the model has not read yet.
      sent, measured = self.max_output, self.learn_context(error)
      if (
          measured
          and self.room() >= MIN_OUTPUT
          and self.output_limit() < sent
      ):
        return True
      return bool(
          await self.compact(force=True)
          or (not measured and self.output_limit() < sent)
          or self.cut_unread()
      )
    return (
        self.use_responses(error)
        or self.use_max_tokens(error)
        or self.drop_effort(error)
        or self.shrink_output(error)
    )

  def drop_pictures(self) -> bool:
    """Takes all pictures out of the conversation; True if there were any."""
    found = False
    for m in self.messages:
      if picture_parts(m):
        found = True
        m["content"] = "\n".join(
            p.get("text", "[this picture could not be sent]")
            for p in m["content"]
        )
    if found:
      strip_thinking(self.messages)
      self.tools = [t for t in self.tools if t != IMAGE_TOOL]
    return found

  def use_responses(self, error: str) -> bool:
    """Switches to the Responses API if a Chat Completions 400 points there.

    Args:
      error: Error message string from a 400 `APIStatusError`.

    Returns:
      `True` if calls now go to the Responses API.
    """
    if self.responses or not RESPONSES_ONLY.search(error):
      return False
    self.responses = True
    return True

  def use_max_tokens(self, error: str) -> bool:
    """Switches to `max_tokens` if `error` rejects `max_completion_tokens`.

    Args:
      error: Error message string from a 400 `APIStatusError`.

    Returns:
      `True` if the token limit parameter was switched to `max_tokens`.
    """
    if (
        self.token_limit != "max_completion_tokens"
        or "max_completion_tokens" not in error
        or not UNSUPPORTED.search(error)
    ):
      return False
    self.token_limit = "max_tokens"
    return True

  def drop_effort(self, error: str) -> bool:
    """Stops sending `reasoning_effort` once an endpoint refuses it.

    A model without reasoning, or a server that does not know the parameter,
    answers `400` naming it (`reasoning.effort` on the Responses API).

    Args:
      error: Error message string from a 400 `APIStatusError`.

    Returns:
      `True` if `reasoning_effort` was being sent and is now dropped.
    """
    if not self.effort or not re.search(r"reasoning[._]effort", error):
      return False
    self.effort = {}
    return True

  def shrink_output(self, error: str) -> bool:
    """Lowers `output_ceiling` when `error` indicates a smaller output limit.

    Args:
      error: Error message string from a 400 `APIStatusError`.

    Returns:
      `True` if `output_ceiling` was reduced, else `False`.
    """
    if UNSUPPORTED.search(error):
      return False
    limit = re.search(r"(\d+)\s*\(exclusive\)", error)
    stated = re.search(
        r"at most (\d+)|(\d+), which is the maximum|maximum (?:allowed"
        r" )?(?:number of )?(?:output|"
        r"completion) tokens (?:is |of )?(\d+)",
        error,
        re.I,
    )
    if limit:
      new = int(limit.group(1)) - 1
    elif stated:
      new = int(next(g for g in stated.groups() if g))
    elif re.search(
        r"max_?(completion_)?tokens|maxOutputTokens|output tokens", error, re.I
    ):
      new = self.max_output // 2
    else:
      return False
    if new >= self.max_output or new < MIN_OUTPUT:
      return False
    self.output_ceiling = new
    return True

  def learn_context(self, error: str) -> bool:
    """Extracts context window and prompt token counts from `error`.

    Args:
      error: Error message string from a context-length `APIStatusError`.

    Returns:
      `True` if both `context_window` and `prompt_tokens` are now known.
    """
    window, prompt = WINDOW_RE.search(error), PROMPT_RE.search(error)
    if window:
      self.context_window = int(next(g for g in window.groups() if g))
    if prompt:
      self.prompt_tokens = int(next(g for g in prompt.groups() if g))
    return bool(prompt and self.context_window)

  def room(self) -> int | None:
    """Returns remaining output token capacity in the known context window.

    Returns:
      Available tokens beside the prompt, or `None` if the window size is
      unknown.
    """
    return (
        self.context_window - self.prompt_tokens - CONTEXT_MARGIN
        if self.context_window
        else None
    )

  def output_limit(self) -> int:
    """Computes the max output tokens to request on the next completion call.

    Returns:
      `output_ceiling`, clamped down to `room()` when known (never below
      `MIN_OUTPUT`).
    """
    room = self.room()
    return (
        self.output_ceiling
        if room is None
        else max(MIN_OUTPUT, min(self.output_ceiling, room))
    )

  def compact_at(self) -> int:
    """Returns the prompt token threshold at which to trigger compaction.

    Returns:
      `COMPACT_AT_TOKENS`, or a lower threshold when the known context window
      requires more room for output.
    """
    if not self.context_window:
      return COMPACT_AT_TOKENS
    room = min(self.output_ceiling, self.context_window // 2)
    return max(
        self.context_window // 4,
        min(COMPACT_AT_TOKENS, self.context_window - room - CONTEXT_MARGIN),
    )

  def estimate_prompt_tokens(self) -> int:
    """Estimates prompt token count at four JSON characters per token.

    A picture counts as `IMAGE_TOKENS`, whatever the size of its file. Skips
    `output_items`, which repeat a Responses API turn's text and calls
    plus encrypted reasoning whose length does not track its token count.

    Returns:
      Estimated number of tokens in `self.messages`.
    """
    size = 0
    for m in self.messages:
      pictures = picture_parts(m)
      size += len(
          json.dumps({k: v for k, v in m.items() if k != "output_items"})
      )
      size -= sum(len(p["image_url"]["url"]) for p in pictures)
      size += len(pictures) * IMAGE_TOKENS * 4
    return size // 4

  async def stream(
      self,
      messages: list[dict[str, Any]],
      tool_choice: str,
      reserve: float,
      head: str | None = None,
  ) -> Reply:
    """Streams a single chat completion call up to `reserve` seconds before end.

    If `head` is provided and the stream is cut off or cancelled, updates
    `self.session.final_message` with `visible(head + reply.text)`.

    Args:
      messages: Conversation message list to send.
      tool_choice: OpenAI `tool_choice` setting (`"auto"` or `"none"`).
      reserve: Seconds to hold back before the session deadline.
      head: Prefix text from an earlier truncated response, or `None`.

    Returns:
      The accumulated `Reply` instance.

    Raises:
      CutOff: If the stream times out at `left - reserve`.
      asyncio.CancelledError: If the task is cancelled during streaming.
    """
    left = self.session.time_left()
    self.max_output = self.output_limit()
    reply = Reply()

    async def read():
      if self.responses:
        await self.respond(reply, messages, tool_choice)
        return
      stream = await client.chat.completions.create(
          model=MODEL,
          messages=marked(messages),
          tools=self.tools,
          tool_choice=tool_choice,
          stream=True,
          stream_options={"include_usage": True},
          **self.effort,
          **{self.token_limit: self.max_output},
      )
      async for chunk in stream:
        reply.usage = chunk.usage or reply.usage
        if not chunk.choices:
          continue
        delta = chunk.choices[0].delta
        reply.finish = chunk.choices[0].finish_reason or reply.finish
        reply.text += delta.content or ""
        reply.reasoning += (
            getattr(delta, "reasoning_content", None)
            or getattr(delta, "reasoning", None)
            or ""
        )
        reply.extra = merged(reply.extra, extra_fields(delta, DELTA_FIELDS))
        for part in delta.tool_calls or []:
          reply.add_call(part)

    try:
      await asyncio.wait_for(read(), None if left is None else left - reserve)
    except (asyncio.TimeoutError, asyncio.CancelledError) as exc:
      if head is not None and not self.answered:
        self.session.final_message = (
            visible(head + reply.text) or self.session.final_message
        )
      if isinstance(exc, asyncio.CancelledError):
        raise
      raise CutOff() from None
    except openai.APIError as exc:
      # the SDK raises an error sent inside a chat stream as an APIError
      said = {
          "message": getattr(exc, "message", None) or str(exc),
          "type": getattr(exc, "type", None),
          "code": getattr(exc, "code", None),
      }
      if isinstance(exc, openai.APIStatusError) or isinstance(
          stream_error(said), StreamCut
      ):
        raise
      raise StreamBadRequest(said["message"]) from exc
    for n, call in reply.calls.items():
      call["id"] = call["id"] or f"call_{n}_{len(self.messages)}"
      # some open models leak chat-template tokens into it
      call["name"] = call["name"].split("<|")[0].strip()
    return reply

  async def respond(
      self, reply: Reply, messages: list[dict[str, Any]], tool_choice: str
  ) -> None:
    """Streams a single Responses API call into `reply`.

    Keeps the conversation in Chat Completions format and converts it on each
    call via `response_input`. Because `store=False`, each response's output
    items (including encrypted reasoning) are saved and echoed back on
    subsequent turns. If the stream ends before `response.completed` or
    `response.incomplete`, `reply.finish` remains `None` so the call is retried.

    Args:
      reply: The `Reply` to populate as events arrive.
      messages: Conversation message list to send.
      tool_choice: `"auto"` or `"none"`.

    Raises:
      StreamCut: If the stream reports a transient error.
      StreamBadRequest: If the stream reports a non-retryable bad request.
    """
    effort = self.effort.get("reasoning_effort")
    stream = await client.responses.create(
        model=MODEL,
        input=response_input(messages),
        tools=[
            {"type": "function", **t["function"], "strict": False}
            for t in self.tools
        ],
        tool_choice=tool_choice,
        stream=True,
        store=False,
        include=["reasoning.encrypted_content"],
        max_output_tokens=self.max_output,
        **({"reasoning": {"effort": effort}} if effort else {}),
    )
    async for event in stream:
      kind = getattr(event, "type", "")
      if kind == "response.output_text.delta":
        reply.text += event.delta or ""
      elif kind in ("error", "response.failed"):
        raise stream_error(
            getattr(getattr(event, "response", None), "error", None) or event
        )
      elif kind in ("response.completed", "response.incomplete"):
        done = event.response
        items = [i.model_dump(exclude_none=True) for i in done.output or []]
        reply.extra = {"output_items": items}
        reply.text = "".join(
            part.get("text", "")
            for item in items
            if item.get("type") == "message"
            for part in item.get("content") or []
            if part.get("type") == "output_text"
        )
        for item in items:
          if item.get("type") == "function_call":
            reply.calls[len(reply.calls)] = {
                "id": item.get("call_id") or "",
                "name": item.get("name") or "",
                "arguments": item.get("arguments") or "",
                "extra": {},
                "function_extra": {},
            }
        reply.usage = chat_usage(done.usage)
        reason = getattr(done.incomplete_details, "reason", None)
        if kind == "response.completed":
          reply.finish = "tool_calls" if reply.calls else "stop"
        else:
          reply.finish = reason if reason == "content_filter" else "length"

  async def record(self, reply: Reply) -> None:
    """Updates `prompt_tokens` from `reply` and reports token usage.

    Args:
      reply: Completed `Reply` from `stream()`.
    """
    if reply.usage is None:
      self.prompt_tokens = self.estimate_prompt_tokens()
      return
    self.prompt_tokens = reply.usage.prompt_tokens or 0
    await self.report(reply)

  async def report(self, reply: Reply) -> None:
    """Reports token usage from `reply` to the evaluator session if present.

    Args:
      reply: Completed `Reply` whose `usage` should be reported.
    """
    usage = reply.usage
    if usage is None:
      return
    cached = (
        getattr(
            getattr(usage, "prompt_tokens_details", None), "cached_tokens", 0
        )
        or 0
    )
    self.spent += call_cost(
        usage.prompt_tokens or 0, cached, usage.completion_tokens or 0
    )
    await self.session.usage(
        MODEL, usage.prompt_tokens or 0, usage.completion_tokens or 0, cached
    )

  async def run_tool(self, name: str, args: dict[str, Any]) -> str:
    """Dispatches a tool call by `name` and returns its clipped text output.

    Args:
      name: Tool function name (`bash`, `read_file`, `write_file`, `edit_file`,
        `mcp_find`, `mcp_call`, or a direct MCP tool name).
      args: Parsed tool arguments dictionary.

    Returns:
      The tool output or error string.
    """
    await self.session.log(f"{name} {json.dumps(args)[:400]}")
    try:
      if name == "mcp_call":
        name, args = str(args.get("tool", "")), args.get("arguments") or {}
        args = json.loads(args) if isinstance(args, str) else args
        if name not in self.mcp:
          return f"error: no tool named {name!r}; use mcp_find"
      if name in self.mcp:
        server, t = self.mcp[name]
        return clip(await server.call(t["name"], args))
      if name == "mcp_find":
        return self.find_mcp(str(args.get("query", "")))
      handler = {
          "bash": self.bash,
          "read_file": self.read_file,
          "write_file": self.write_file,
          "edit_file": self.edit_file,
          "view_image": self.view_image,
      }.get(name)
      return (
          clip(await handler(**args))
          if handler
          else f"error: there is no tool named {name}"
      )
    except taskbridge.TaskError as exc:
      return f"error: {exc}"
    except (
        AttributeError,
        KeyError,
        TypeError,
        ValueError,
        RuntimeError,
    ) as exc:
      return f"error: {type(exc).__name__}: {exc}"

  def path(self, path: str) -> str:
    """Resolves `path` relative to `self.session.workdir` if not absolute.

    Args:
      path: Absolute or workdir-relative file path.

    Returns:
      The resolved container path string.
    """
    return (
        path
        if path.startswith("/")
        else posixpath.join(self.session.workdir, path)
    )

  async def bash(self, command: str, timeout_sec: int = 120) -> str:
    """Executes `command` with bash in the task container.

    Args:
      command: Shell command string to run.
      timeout_sec: Timeout in seconds, cut to end before the time kept for the
        final summary.

    Returns:
      Formatted exit code and command output string.
    """
    cap = int(self.session.limits.get("exec_timeout_sec") or 600)
    left = self.session.time_left()
    if left is not None:
      cap = min(cap, max(1, int(left - self.finish_margin)))
    result = await self.session.exec(
        command, taskbridge.positive_int(timeout_sec, 120, cap)
    )
    note = " (timed out)" if result.get("timed_out") else ""
    return (
        "exit code"
        f" {result['exit_code']}{note}\n{result['output'] or '(no output)'}"
    )

  async def read_file(self, path: str) -> str:
    """Reads a UTF-8 text file from `path` in the task container.

    Args:
      path: File path inside the task container.

    Returns:
      Decoded file contents, or a notice if the file is binary or empty.
    """
    data = await self.session.read_file(self.path(path))
    if b"\0" in data[:8192]:
      return (
          f"{path} is a binary file ({len(data)} bytes); inspect it with bash"
          " (python3, unzip -l, ...)"
      )
    return data.decode("utf-8", "replace") or "(empty file)"

  async def view_image(
      self, path: str, page: int = 1, region: Any = None
  ) -> str:
    """Shows the model a picture or a PDF page after this turn's results.

    Args:
      path: File path inside the task container.
      page: Page of a PDF, counted from 1.
      region: `[left, top, right, bottom]` as fractions, or None for all of it.

    Returns:
      What is shown, or why it cannot be shown.
    """
    held = [p["image_url"]["url"] for m in self.messages for p in picture_parts(m)]
    held += [url for _, url in self.pictures]
    if sum(map(len, held)) > IMAGE_DATA_CHARS:
      return "error: this conversation holds as many pictures as it can"
    data = await self.session.read_file(self.path(path))
    try:
      what, url = await asyncio.to_thread(
          picture, data, taskbridge.positive_int(page, 1), region
      )
    except Exception as exc:  # pylint: disable=broad-exception-caught
      # a damaged or unknown file must not end the run
      return f"error: cannot show {path}: {type(exc).__name__}: {exc}"
    self.pictures.append((f"{path} ({what}):", url))
    return f"{path} ({what}) is shown below"

  async def write_file(
      self, path: str, content: str, append: bool = False
  ) -> str:
    """Writes or appends `content` to `path` in the task container.

    Args:
      path: Destination file path inside the task container.
      content: Text content to write.
      append: Whether to append to the file instead of overwriting.

    Returns:
      Confirmation string with the resulting file size in bytes.
    """
    size = await self.session.write_file(
        self.path(path), content, append=bool(append)
    )
    return f"{path} now holds {size} bytes"

  async def edit_file(
      self, path: str, old_text: str, new_text: str, replace_all: bool = False
  ) -> str:
    """Replaces `old_text` with `new_text` in `path` inside the task container.

    Args:
      path: Target file path inside the task container.
      old_text: Substring to search for.
      new_text: Replacement string.
      replace_all: Whether to replace all occurrences instead of requiring one.

    Returns:
      Confirmation string or an error message if `old_text` is missing or
      ambiguous.
    """
    text = (await self.session.read_file(self.path(path))).decode("utf-8")
    count = text.count(old_text) if old_text else 0
    if count == 0:
      return f"error: old_text was not found in {path}"
    if count > 1 and not replace_all:
      return (
          f"error: old_text occurs {count} times in {path}; add context to make"
          " it unique, or set replace_all"
      )
    await self.session.write_file(
        self.path(path),
        text.replace(old_text, new_text, -1 if replace_all else 1),
    )
    return f"replaced {count if replace_all else 1} occurrence(s) in {path}"

  def unread(self) -> list[dict[str, Any]]:
    """Returns tool result messages appended after the last assistant turn.

    Returns:
      List of unread `"tool"` role message dictionaries.
    """
    last = max(
        (n for n, m in enumerate(self.messages) if m["role"] == "assistant"),
        default=0,
    )
    return [m for m in self.messages[last:] if m["role"] == "tool"]

  async def compact(self, force: bool = False) -> bool:
    """Compacts conversation history without modifying unread tool results.

    First truncates older read tool outputs (keeping `KEEP_RECENT_RESULTS`
    unless `force` is `True`). If that is insufficient, summarizes older turns
    via a model call. Either edit invalidates Claude's earlier thinking blocks
    (each is bound to the conversation before it), so all of them are dropped.

    Args:
      force: Whether compaction was triggered by a context-full error.

    Returns:
      `True` if any tool results were truncated or turns were summarized.
    """
    unread = {id(m) for m in self.unread()}
    results = [
        (n, m) for n, m in enumerate(self.messages) if m["role"] == "tool"
    ]
    # with `force`, the endpoint's own count of the prompt wins when it is
    # larger: the estimate can run low
    estimate = self.estimate_prompt_tokens()
    cuts, size = [], max(estimate, self.prompt_tokens if force else 0)
    old = results if force else results[:-KEEP_RECENT_RESULTS]
    if not force:
      # Every edit makes Claude's cache useless from there on, so the rest is
      # paid for in full again. Cut old results only when that frees much;
      # otherwise the threshold is reached again within a few turns. The notes
      # call below still reads the whole conversation from the cache.
      freed = sum(
          (len(m["content"]) - 400) // 4
          for _, m in old
          if len(m["content"]) > 600 and id(m) not in unread
      )
      # both are estimates at four characters per token; the threshold counts
      # the endpoint's tokens, of which tables of numbers need twice as many
      scale = max(1.0, self.prompt_tokens / max(estimate, 1))
      if (estimate - freed) * scale > CUT_ENOUGH * self.compact_at():
        old = []
    for n, m in old:
      if force and self.context_window and size <= self.compact_at():
        break
      if len(m["content"]) > 600 and id(m) not in unread:
        size -= (len(m["content"]) - 400) // 4
        m["content"] = (
            m["content"][:400]
            + "\n[... removed to save context; run the tool again if needed"
            " ...]"
        )
        cuts.append(n)
    if cuts:
      strip_thinking(self.messages)
      await self.session.log(f"context: cut {len(cuts)} old tool results")
      self.prompt_tokens = self.estimate_prompt_tokens()
      if (
          not force
          or not self.context_window
          or self.prompt_tokens <= self.compact_at()
      ):
        return True
    cut = len(self.messages) - 6
    # the kept turns must not start with tool results whose call was replaced by
    # the notes
    while cut > 3 and self.messages[cut]["role"] == "tool":
      cut -= 1
    if cut < 10:  # too few turns to be worth a notes call
      return bool(cuts)
    asked = self.messages[:cut] + [{"role": "user", "content": SUMMARY_PROMPT}]
    try:
      for choice in ("auto", "auto") if CACHE_MARK else ("none",):
        notes = await self.stream(asked, choice, self.finish_margin)
        await self.report(notes)
        if not notes.calls:
          break
        # its text is a preamble, not notes; see finish() for the choices
        asked = asked + refuse_calls(
            notes, "Not run. Answer with the notes only, without a tool call."
        )
    # OpenAIError also covers StreamBadRequest, e.g. the history is too long
    except (openai.OpenAIError, asyncio.TimeoutError) as exc:
      await self.session.log(
          f"context: notes failed ({str(exc)[:200] or 'out of time'})"
      )
      return bool(cuts)
    if notes.calls:
      await self.session.log("context: no notes, so the turns are kept")
      return bool(cuts)
    if notes.finish is None:
      await self.session.log(
          "context: the notes were cut short, so the turns are kept"
      )
      return bool(cuts)
    text = visible(notes.text)
    if len(text) < MIN_NOTES_CHARS:
      await self.session.log(
          f"context: only {len(text)} characters of notes, so the turns are kept"
      )
      return bool(cuts)
    if notes.finish == "length":
      text += "\n[the notes were cut off at the output limit]"
    self.messages = (
        self.messages[:2]
        + [{
            "role": "user",
            "content": (
                "Your notes on the work so far (earlier "
                "turns were removed to save context):\n"
                + text
            ),
        }]
        + self.messages[cut:]
    )
    strip_thinking(self.messages)
    await self.session.log(f"context: replaced {cut - 2} messages with notes")
    self.prompt_tokens = self.estimate_prompt_tokens()
    return True

  def cut_unread(self) -> bool:
    """Truncates unread tool results as a last resort when context is full.

    Clips each unread tool output exceeding `2 * UNREAD_KEEP` to an equal share
    of the remaining context window (or halves it when the window size is
    unknown).

    Returns:
      `True` if at least one unread tool result was shortened, else `False`.
    """
    unread = [m for m in self.unread() if len(m["content"]) > 2 * UNREAD_KEEP]
    if not unread:
      return False
    share = None
    if self.context_window:
      rest = (
          self.estimate_prompt_tokens()
          - sum(len(m["content"]) for m in unread) // 4
      )
      share = (self.compact_at() - rest) * 4 // len(unread)
    for m in unread:
      size = len(m["content"])
      # a share within 100 characters of the size would barely shrink it
      keep = size // 2 if share is None or share >= size - 100 else share
      m["content"] = clip(m["content"], max(UNREAD_KEEP, keep))
    self.prompt_tokens = self.estimate_prompt_tokens()
    return True


async def solve(session: taskbridge.Session) -> str:
  """Runs `Agent` on `session` and returns the final answer.

  Args:
    session: Active task session.

  Returns:
    The final summary string returned by the agent.
  """
  print(
      f"task: workdir {session.workdir}, model {MODEL},"
      f" {len(session.mcp_servers)} MCP server(s)",
      file=sys.stderr,
  )
  return await Agent(session).run()


if __name__ == "__main__":
  taskbridge.run(solve)
