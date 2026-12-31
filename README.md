![LS TOOL - AI Engineering Harness](https://raw.githubusercontent.com/trils12/vn-engineer-harness/media/banner.png)

# LS TOOL - AI Engineering Harness

LS TOOL entry for Physical Engineering's Last Exam. The runner uses the identifier `vn-engineer-harness`.

With Claude Opus 5.5, the harness averaged **0.44 on 18 completed development tasks**. Counting the eleven missing tasks as zero gives **0.2726 across 29**. These are local results. One sandbox export was withheld because its database dump included a private key. The mean model cost was **$3.94 per completed task**.

![How LS TOOL checks deliverables](https://raw.githubusercontent.com/trils12/vn-engineer-harness/media/fig1_architecture.png)

A single-agent harness for PLE, started from the kit's `custom-openai` sample (Apache-2.0). It is built around what we
saw in failed runs. Points were lost because a requirement was read and never written down, because a simplification in
the model's own calculation went untested, because a limit was broken in the delivered files and nobody looked, and
because the money ran out first.

**How it makes the model work**

- **Requirements file.** Before it designs or writes, the model records every rule and value that binds the project in
  `/tmp/requirements.csv`, with document and clause. Registers and checks are built from that file.
- **Acceptance check, run by the harness.** The model writes `/tmp/acceptance_check.py`, which opens only the delivered
  files and prints PASS or FAIL per requirement. When the model says it is finished, the harness runs the script itself
  and sends the failures back, up to four times (`FINAL_REVIEW=0` turns this off). Memos and letters need no script: the
  model rereads them once beside the brief and the record.
- **A plan for the money** (`COST_BUDGET_USD` per task). The share used is shown after every turn. Messages at 50, 70
  and 88% move the work from a complete first version to the check, to repairs, to the summary.
- **Eyes** (`view_image`). Pictures and PDF pages are rendered, cropped and sent to the model, so that it can read
  drawings, markups, charts and scans, and look at what it produced.
- **Engineering workflow prompt** (`SYSTEM` in `serve.py`): which document governs, reproduce the published example,
  hard requirements before economy, check the record against itself, make the call.
- **An explicit end.** Only an answer that ends with the line `WORK COMPLETE` ends the run. A reply that announces a next
  step without calling a tool is sent back to work, and a reply lost to hidden thinking is not taken for an answer.

**How it saves money and survives trouble**

- **One-hour prompt cache**: a 10-minute tool call no longer expires the default five-minute cache.
- **Context is shortened rarely and by much**: old tool results are cut only when that frees half of the threshold;
  otherwise the old turns become notes, written from the cached conversation. Cutting a little on every turn would make
  the prompt cache useless. Late in the budget nothing is shortened, because it no longer pays.
- **Provider robustness**: honours `Retry-After`, rides out a 30-minute outage, resamples malformed tool calls, drops
  thinking blocks when the history is shortened, goes on without pictures where a model takes none.

It talks to the model via the OpenAI Chat Completions API (the Responses API for OpenAI's GPT-6 models) using `MODEL_BASE_URL`, `MODEL_API_KEY`, and `MODEL_NAME`, so the same code runs against any `google-cloud/<id>` model (we declare `google-cloud/claude-opus-5-5`) and, for local runs, against OpenAI or a model you serve.

| File | Purpose |
|---|---|
| `serve.py` | Agent loop, container and MCP tools, context compaction, and deadline management |
| `taskbridge.py` | Serve protocol implementation (shared across Python samples) |
| `requirements.txt` | Pinned dependencies: `openai`, `websockets`, and `pillow` and `pypdfium2` for `view_image` |
| `submission.yaml` | Model declaration, build command, and server startup command |

## How it works

### Tools and MCP discovery
The model gets five core tools that act on the task container: `bash`,
`read_file`, `write_file` (with `append` support for large files), `edit_file`
(exact string replacement) and `view_image` (a picture file or one PDF page,
optionally one region of it, at most 2,000 pixels wide or high).

When a task provides MCP servers (documents, spreadsheets, email, CAD, etc.),
small catalogs (up to 128 total tools and under 40,000 characters of schema
JSON) are exposed directly as function tools. When the catalog is larger, the
prompt lists the available MCP servers and provides `mcp_find` and `mcp_call`
tools so the model can search and invoke them on demand without bloating every
prompt.

### GPT-6 on the Responses API
In a local run on `openai/<model>`, OpenAI's GPT-6 models (such as
`gpt-6-astra`) reject requests that combine function tools with
`reasoning_effort` on `/v1/chat/completions`, so `serve.py` calls them through
the Responses API at `max` effort (and automatically falls back to the Responses
API if any other model returns that `400`). The harness keeps its internal
message history in Chat Completions format and converts it on each call, passing
`store: false` and round-tripping output items (including encrypted reasoning
items) across turns. All other models, including `local-model`, use Chat
Completions.

### Streaming and deadline handling
Every model call is streamed. Tool calls execute and return results along with
the remaining time from `limits.agent_timeout_sec`. If a response is truncated
at the token limit or empty, the harness prompts the model to continue and
stitches truncated replies together.

`serve.py` caps every `bash` command's timeout so it ends before the wrap-up
window. Three minutes before the task deadline, it interrupts any in-flight
stream and asks the model for its final summary. If time runs out before the summary finishes,
whatever text has streamed so far is sent as `final_message`.

### Retries and context compaction
Assistant messages preserve provider-specific fields (such as Gemini thought
signatures and Claude signed thinking blocks), and Claude calls mark the system
prompt and newest message with `cache_control` for prompt caching. Timeouts,
`429` rate limits, `5xx` errors, dropped connections, mid-stream errors, and
streams that end without a finish reason are retried up to 18 times with
backoff (`RETRY_WAITS`, 5 seconds to 2 minutes, stopping before the wrap-up
window) without adding failed partial responses to the conversation. If an
endpoint rejects `max_completion_tokens`, the harness falls back to `max_tokens`
or lowers the requested limit automatically.

To keep long runs within the context window, large tool outputs are head/tail
truncated immediately. Once the prompt exceeds `COMPACT_AT_TOKENS`, the harness
trims older tool outputs if that alone halves the prompt; otherwise it asks the
model for notes, which replace the older turns. If the endpoint returns a
context-length error, it trims first and then asks for notes if needed. Claude's
thinking blocks are dropped at that point, because they are bound to the
conversation that produced them.

## Configuring the model

```yaml
model_api: google-cloud/claude-opus-5-5
```

A `google-cloud/<id>` entry contains no API key; the harness reads the key from
environment variables. To switch models, set `model_api` to another
`google-cloud/<id>` model. For a local run on your own OpenAI key, set
`model_api: openai/<model>` and put `OPENAI_API_KEY` in your environment or
`--env-file`; such an entry is not accepted for submission
(`docs/models.md` in the competition kit).

Optional settings under `env:` in `submission.yaml`:

| Variable | Default | Description |
|---|---|---|
| `MAX_OUTPUT_TOKENS` | `32000` | Max completion tokens per call (lowered automatically if the endpoint enforces a smaller cap). For GPT 6 Astra in a local run, whose reasoning counts toward it, set its maximum, `128000` |
| `COMPACT_AT_TOKENS` | `150000` | Prompt token threshold that triggers context compaction (lower it for a model with a small context window) |
| `COMPACT_UNTIL` | `0.7` | Share of `COST_BUDGET_USD` after which the context is no longer shortened (`1`: always shorten, for a model whose long prompts cost more) |
| `COST_BUDGET_USD` | `0` (no limit) | What one task may spend on model calls. Needs a price: built in for Claude Opus 5.5, `MODEL_PRICES` for others |
| `MODEL_PRICES` | | USD per million new input, cached input and output tokens, such as `8,0.2,20` |
| `REASONING_EFFORT` | the model's highest | Reasoning level sent with each call: `max` for Claude, GLM, GPT-6 and DeepSeek-V4, `high` for the others |

## Debugging on your host

To run `serve.py` directly on your host outside Docker:

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
MODEL_BASE_URL=http://localhost:4000/v1 MODEL_API_KEY=$MODEL_PROXY_KEY MODEL_NAME=claude-opus-5-5 PORT=8765 \
    .venv/bin/python serve.py
```

Then connect `eval/run.py` to it from the competition repository:

```bash
uv run python eval/run.py --url ws://127.0.0.1:8765 --name vn-engineer-harness --tasks data-center-site-model
```
