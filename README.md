# Basalt 0.10.0 Edge on a single RTX PRO 5000 72 GB

A source patch and launch recipe for **NemoChonk Nano 95B A7B MXFP4-MTP** on Linux. This independent build serves six slots at a 262,144-token context limit with FP8 KV, dynamic vision and four speculative steps.

**Edge is the default recipe.** It gives a newly admitted chat a bounded turn before a parked long prompt resumes, then folds small final text fragments into the last mixed prefill slice. The main gain is a shorter wait during long reads. The p99 gap between streaming events increased.

## Run Edge

Use Linux x86-64, SM 120, CUDA Toolkit 13.0, a compatible driver, GCC 13, CMake 3.30+, Ninja, Git, Bash, uv and Python 3.10+. Allow room for expert offload. The test host had about 111 GiB usable RAM. Supply compatible weights under their own license.

```bash
git clone https://github.com/joneswatw46/basalt-rtx5000-recipe.git
cd basalt-rtx5000-recipe
unset BASALT_DIR
export PROFILE=edge
JOBS=4 ./build.sh
export MODEL=/path/to/NemoChonk-Nano-95B-A7B-Uncensored-MXFP4-MTP.basalt
export KEY_FILE="$(mktemp)"
openssl rand -hex 32 > "$KEY_FILE"
./start.sh plan
./start.sh
```

[Build](build.sh) applies the [complete Edge patch](edge-v0.10.0.patch) directly to [upstream v0.10.0](https://github.com/jesdga95/basalt/tree/a4cfc94f798402d9895a55a68fdd3fafcc6ec429) and checks the resulting tree. [Start](start.sh) selects the same profile and listens on loopback. Keep each profile in its own directory. Use `PROFILE=baseline` on both commands for the older custom 0.9.0 recipe.

| Edge identity | Value |
|---|---|
| Source revision | `ee35635b83b83de979a73a54a67f4dc85fe2ed94` |
| Patched Git tree | `348918bfb2cd0a626edaf4855be1a4e66fd179d8` |
| Tested engine SHA-256 | `7e567b0c5272f8b0925995290a78f44dd513af9ab6f877b0171dbea51ae4d33f` |
| Model SHA-256 | `730ca09746d05c22affc0877a7946bef930c34238cb66d5352a9773f0ddea1ed` |

## Edge measurements

![Short chat TTFT dropped from roughly 3 seconds to 0.4 seconds. Mixed p99 gaps rose from 20–22 to 45–46 ms.](figures/edge.png)

| Median per series | 0.9 start | 0.9 return | Edge 1 | Edge 2 |
|---|---:|---:|---:|---:|
| 1 request, tok/s | 336.9 | 336.3 | 329.4 | 330.2 |
| 2 requests, tok/s | 458.2 | 467.6 | 465.2 | 462.2 |
| 4 requests, tok/s | 630.1 | 611.3 | 603.4 | 603.3 |
| 6 requests, tok/s | 722.3 | 725.8 | 722.0 | 711.1 |
| 9 requests, tok/s | 522.6 | 525.2 | 524.0 | 527.5 |
| 9 requests, p95 TTFT (ms) | 1715 | 1517 | 1651 | 1506 |
| Mixed, tok/s | 457.2 | 473.1 | 458.2 | 461.1 |
| Mixed, short TTFT (ms) | 3032 | 3055 | 397 | 395 |
| Mixed, p95 TTFT (ms) | 3950 | 3956 | 4441 | 4450 |
| Mixed, p99 event gap (ms) | 20.2 | 21.9 | 44.8 | 46.2 |
| Mixed, maximum gap (ms) | 1604 | 1609 | 493 | 486 |
| Two-turn coding including grading (s) | 14.92 | 20.20 | 20.28 | 17.93 |

These are archived measurements from separate windows on the same GPU. Each column covers three fresh processes at 300 W. The first two columns bracket a lower-power test excluded here. The Edge columns come from two independent comparisons. All started at 46 °C after six warm-up batches. Model, launch arguments, fixed prompts, benchmark and grading code matched. There is no consistent throughput or coding-time win. The nine-request batch reached six running slots. Its nearest-rank p95 is the slowest start. All 336 measured streams completed with zero prefix hits and zero KV preemptions. Concurrent server-side phase times were unavailable.

The mixed batch inserts a long prompt and a short chat into four active decodes. Effective throughput counts completion tokens over wall time. Gaps measure nonempty SSE arrivals, which can carry multiple tokens. The six-slot context setting does not establish simultaneous full-context capacity or long-term stability.

Edge passed a six-lane engineering evaluation (192/192) and 24/24 multi-image tool checks in the first series. Every series passed both coding turns three times (105 and 209 checks, second turn using the actual first response). The private tasks and grading environment are excluded. The public benchmark reproduces the streaming workload. For each fresh process, run `python3 benchmark.py --warmup-only warm-01` first, allow the card to settle at 45 ± 1 °C for three readings, then follow the [benchmark instructions](#benchmark-script). The recorded runs included retrieval, coding and vision checks between warm-up and streaming. The script does not change power or temperature settings.

[72 batches](data/edge-batches.csv) · [24 coding turns](data/edge-coding.csv) · [Temperature, memory and quality](data/edge-quality.csv) · [Chart source](figures/edge.svg) · [Checksums](EDGE-SHA256SUMS)

## Wake on Basalt 0.10.0

Use `PROFILE=wake10` to reproduce the earlier Wake experiments. [Wake 0.10](wake-v0.10.0.patch) applies directly to [v0.10.0](https://github.com/jesdga95/basalt/tree/a4cfc94f798402d9895a55a68fdd3fafcc6ec429). It keeps full KV reservations, Wake admission scheduling and the optional agent checks. Upstream now supplies SDSA acceleration and adjacent-image handling. The patched Git tree is `1854fb97fb5962f6acece5f88cc048410af4141d`.

From this checkout, install the prerequisites under Run Edge and set MODEL and KEY_FILE as described under Start a local server. Use a separate checkout directory for each profile. With BASALT_DIR unset, the scripts select one automatically.

```bash
unset BASALT_DIR
export PROFILE=wake10
./build.sh
./start.sh
```

In a second terminal, use the same KEY_FILE and run `python3 benchmark.py --out benchmark-01`. To compare, stop the server and repeat with `PROFILE=upstream10` (stock 0.10.0) or `PROFILE=wake` (Wake 0.9.0). Use a fresh results directory each time.

![Wake 0.10 reduced the short chat wait to 797 ms versus 2969 ms on stock 0.10. Mixed p99 rose to 45.5 ms.](figures/wake10.png)

We rotated AFB, FBA, BAF with a fresh process per trial. A is Wake 0.9, F is stock 0.10 and B is Wake 0.10. The same GPU, weights, FP8 KV, four speculative steps, dynamic vision and six slots were used throughout. Stock uses the upstream shared KV budget because it rejects `--kv-pool full`. Both Wake builds reserve full capacity. All three use a 262,144-token context limit. The server templates also differ. These measurements compare complete profiles and cannot isolate the effect of a single change.

| Requests | Peak running | Wake 0.9 tok/s | Stock 0.10 tok/s | Wake 0.10 tok/s |
|---|---|---|---|---|
| 1 | 1 | 320.7 | 315.9 | 311.0 |
| 2 | 2 | 463.7 | 465.6 | 456.5 |
| 4 | 4 | 599.4 | 594.1 | 586.2 |
| 6 | 6 | 709.4 | 691.1 | 692.5 |
| 9 | 6 | 542.6 | 509.8 | 515.3 |
| Mixed | 6 | 444.8 | 448.5 | 438.0 |

The benchmark ran after retrieval, coding and vision checks. Measured streams had zero prefix cache hits, stream errors or KV preemptions. The chart shows medians of three trials. The worst ongoing gap covers the four streams already generating when the long input arrived. At nine requests the nearest-rank p95 TTFT was 1,505 / 1,590 / 1,868 ms in A / F / B order. This is the slowest start in each batch and includes queueing and prefill. Separate queue time and concurrent engine timings were unavailable.

Both Wake profiles passed all 24 multi-image tool checks. Stock passed 15, returned text instead of a required tool call three times and skipped the remaining six after those failures. Every profile passed the two-turn task three times (105 then 209 cases with the actual first response). Wake 0.10 took 13.60–31.26 seconds including grading. Its median exceeded Wake 0.9, so it did not meet the speed criterion for replacement.

[54 batches](data/wake10-batches.csv) · [252 streams](data/wake10-streams.csv) · [18 coding turns](data/wake10-coding.csv)

## Benchmark script

Run [benchmark.py](benchmark.py) against an idle, isolated six-slot server. Use Python 3.10+ and the same exported KEY_FILE as the server. Set BASE_URL to the server root without /v1 and MODEL_ALIAS to the served alias if you changed the defaults. The client sends the key to BASE_URL, so use only your trusted endpoint.

```bash
python3 -m unittest test_benchmark
export BASE_URL=http://127.0.0.1:8080 MODEL_ALIAS=nemochonk
python3 benchmark.py --out benchmark-01
python3 benchmark.py --replay benchmark-01
```

Each measured live run creates a new directory and submits 28 requests in six batches (1, 2, 4, 6, 9 and mixed). Restart the server between trials to clear prefix reuse. The script does not stop the server. Use a new directory each time. Run each profile at least three times and report the median of each batch metric. Offline replay needs only the six raw .batch files and no credentials.

- `summary.csv` and `summary.json` contain client throughput, TTFT, SSE event gaps in ms, batch duration in seconds, Jain fairness, sampled running and queued counts, preemptions, cache hits and errors.
- `streams.csv` gives per-request input and output tokens, event counts, latency percentiles, largest pause and effective tokens/s. An SSE event can carry multiple tokens. TTFT starts at client send and includes queueing and prefill.
- Keep raw requests, SSE traces and batch files local. A truncated stream or invalid overlap fails the run. Cache hits, preemptions or unexpected peak concurrency produce a nonzero exit after the summary is saved. GPU memory and isolated engine timings require separate instrumentation.

## Historical build (0.9.0)

![Median two-turn task time, 28.99 seconds on 0.8.0 custom and 26.12 seconds on 0.9.0 custom. Three passes on each build.](figures/latency.png)

Use a Linux x86-64 Blackwell host with CUDA Toolkit 13.0, a compatible driver, GCC 13, CMake 3.30 or newer, Ninja, Git, Bash and uv. Keep enough system RAM for expert offload. The test host had about 111 GiB of usable system RAM. The weights occupy 59,214,119,861 bytes. Supply your own compatible Basalt model and follow its license.

```bash
git clone https://github.com/joneswatw46/basalt-rtx5000-recipe.git
cd basalt-rtx5000-recipe
export PROFILE=baseline
JOBS=4 ./build.sh
```

[build.sh](build.sh) fetches [upstream v0.9.0](https://github.com/jesdga95/basalt/tree/e013a79b3a598630784c716f058a0db1185e9f2e), checks the commit, applies the [complete patch](basalt-v0.9.0.patch) and verifies the resulting Git tree before compiling the Mistral 5 target in Release mode for SM 120. Set `BASALT_DIR` to a fresh path for a separate checkout and keep the variable set when launching.

| Identifier | Value |
| --- | --- |
| Custom source revision | `9bc5b507cfc029cb36ccd2c95882c4f6b1f4f7e1` |
| Patched Git tree | `2149ff3ae19093ab2390250a9f9eac4abbfd1fee` |
| Tested engine SHA-256 | `a3ec9e3a9285332e5f3b6b883c6a51de15a1ffce9a000aead755fed2afab7194` |
| Tested model SHA-256 | `730ca09746d05c22affc0877a7946bef930c34238cb66d5352a9773f0ddea1ed` |

The native binary was built at `a45867223`. The final revision adds a Python template option and its test. Compiler and environment differences can change binary hashes. The Git tree check covers the source.

## Start a local server

Use an absolute path to a model. Create the key once in a private directory outside this checkout.

```bash
export MODEL=/path/to/NemoChonk-Nano-95B-A7B-Uncensored-MXFP4-MTP.basalt
export KEY_FILE="$(mktemp)"
openssl rand -hex 32 > "$KEY_FILE"
./start.sh plan
./start.sh
```

The plan command prints the engine's placement plan. The server binds to loopback, with alias `nemochonk` and port 8080 by default. Use the same key file in your client shell. Wait for `loaded` to become true.

```bash
curl -fsS http://127.0.0.1:8080/health
python3 request.py 32 | curl -fsSN http://127.0.0.1:8080/v1/chat/completions \
  -H "Authorization: Bearer $(cat "$KEY_FILE")" \
  -H 'Content-Type: application/json' --data-binary @-
```

[request.py](request.py) reproduces the original Traditional Chinese inputs with the local alias. The expected visible answer is `H3Q7,X9L2,P4V8`. Start a fresh server for each cold measurement. Use 32, 64, 128 or 256 with the default launch. For 512 or 1024, stop the previous process and launch with `CONTEXT=524288 ./start.sh` or `CONTEXT=1048576 ./start.sh` respectively. The larger runs test single-request capacity. Six simultaneous million-token requests were never tested.

## Wake for mixed workloads

**Try Wake when short chats arrive while long prompts are being read.** It cut the short chat’s time to first output from 1,402 to 794 ms versus 4K interleave. Across the four streams already generating, the largest gap fell from 456 to 440 ms. Mixed throughput rose 2.5%. The 0.9.0 baseline still had the lowest mixed p99 event gap.

![Wake comparison. Short TTFT fell to 794 ms and mixed p99 was 26.5 ms.](figures/wake.png)

Wake adds [a scheduling patch](wake.patch) on top of [adaptive](adaptive.patch). With three or more streams generating, the server keeps mixed reads on a 4,096-row grid. With one or two it can still use 2,048 rows at startup or under admission pressure. While admitting a prompt of at least 4,096 tokens, the control loop checks for shorter requests after 100 ms of silence if a yield callback is available. This caps a single wait. It leaves the progress deadline intact. The build verifies the resulting source tree `23d7628c6face919b73fb3e5a8db2822f67d2b54`.

```bash
unset BASALT_DIR
PROFILE=wake ./build.sh
PROFILE=wake ./start.sh
```

Use [the same streaming procedure](#run-the-comparison) with fresh processes in AFB, FBA, BAF order. In this independent set A is baseline, F is 4K interleave and B is Wake. Every run used the same warm-up sequence as the adaptive experiment, with zero measured stream cache hits. All profiles passed three two-turn coding trials and 24 vision tool checks each. The chart uses client-side event gaps and includes grading in task times. With three trials, tail estimates are noisy. Compare profiles within each set.

| Submitted | Peak running | Baseline tok/s | Interleave tok/s | Wake tok/s |
|---|---|---|---|---|
| 1 | 1 | 321.2 | 320.4 | 318.4 |
| 2 | 2 | 452.6 | 470.2 | 455.5 |
| 4 | 4 | 593.6 | 588.4 | 609.7 |
| 6 | 6 | 703.9 | 701.0 | 701.6 |
| 9 | 6 | 511.6 | 512.7 | 518.9 |
| Mixed | 6 | 449.3 | 440.0 | 451.1 |

At nine requests, the median of the three slowest starts pooled across three trials fell from 1,590 ms on interleave to 1,544 ms on Wake. The median worst event gap rose from 1,689 to 1,829 ms and Jain’s fairness index fell from 0.962 to 0.954. Wake’s slowest first output by trial was 1,544, 2,015 and 1,721 ms. TTFT includes queueing and prefill. Separate queue times and concurrent per-request engine timings were unavailable. No stream errors or KV preemptions were observed.

[54 batches](data/wake-batches.csv) · [252 individual streams](data/wake-streams.csv) · [18 coding turns](data/wake-coding.csv)

## Adaptive prefill and Mistral 5 attention

**Choose adaptive for faster short replies during a long read. Keep the 0.9.0 baseline if frequent pauses hurt your workload.** In this test the short chat started in 752 ms versus 1,401 ms on interleave. The largest pause on the four existing streams fell from 457 to 421 ms, but pauses became more frequent. The mixed p99 event gap rose from 22.8 to 222.3 ms. With nine requests, p95 time to first output also rose from 1,584 to 1,744 ms.

![Six-slot comparison of baseline, interleave and adaptive. Mixed throughput reached 453.5 tokens per second on adaptive.](figures/adaptive.png)

The [adaptive patch](adaptive.patch) backports [upstream SDSA attention, index selection and MTP key sizing](https://github.com/jesdga95/basalt/commit/0a44663b1b26c2965e26979071dd7a7929732d48) to the custom 0.9.0 tree. During mixed reads it halves the 4,096-row grid while another admission is expected or an active stream has produced fewer than 16 tokens. It polls commands without the admission hold when all slots are occupied. Solo reads keep their original grid. The experiment measures the combined effect. The source tree after applying both patches is `8ad360639b42186a8aff7b513c8cb47aaa042f06`.

```bash
unset BASALT_DIR
PROFILE=adaptive ./build.sh
PROFILE=adaptive ./start.sh
```

Follow [the streaming procedure](#run-the-comparison) below with a new process and output directory for each trial. Rotate AFB, FBA, BAF. A is baseline, F is interleave, and B is adaptive. Each process ran retrieval, two-turn coding and vision checks before streaming. All benchmark prompts in the streaming batches had zero cache hits. Every profile passed all three coding trials (105 then 209 cases with the first answer retained) and 24 vision tool checks. The coding times include grading. Each median uses only three runs, so small differences may be noise.

| Submitted | Peak running | Baseline tok/s | Interleave tok/s | Adaptive tok/s |
|---|---|---|---|---|
| 1 | 1 | 321.9 | 327.6 | 327.0 |
| 2 | 2 | 466.8 | 460.2 | 462.2 |
| 4 | 4 | 589.3 | 600.9 | 597.9 |
| 6 | 6 | 700.6 | 696.8 | 706.5 |
| 9 | 6 | 512.2 | 522.8 | 523.9 |
| Mixed | 6 | 443.2 | 447.6 | 453.5 |

Nine requests share six slots. Nearest-rank p95 is the slowest first output in each batch. The median of the three slowest starts pooled across the three batches was 1,729 / 1,540 / 1,744 ms for A / F / B. TTFT includes queueing and prompt work. Isolated queue time and per-request engine timings under concurrency were unavailable. No measured stream failed or experienced KV preemption. SSE gaps measure client events, which may carry multiple tokens.

[54 batches](data/adaptive-batches.csv) · [252 individual streams](data/adaptive-streams.csv) · [18 coding turns](data/adaptive-coding.csv)

## Optional mixed-workload experiment

The [interleave patch](interleave.patch) lets active streams resume after up to 4,096 prompt rows instead of 16,384. Solo text reads keep their original grid. Six slots, context, weights, speculation, sampling and vision stay unchanged. The tested source revision was `94333a981`, tree `1ebd07fe9ba31e0a79045e26d716c16ad59270f9`. The tested engine SHA-256 was `8e84d752a8a10e980a8dc3e46fdd0699570844c379162065ee8ee9bf6d065ee5`.

![Mixed workload. Short request TTFT fell from 3105 to 1404 ms. The worst gap on existing streams fell from 1635 to 457 ms.](figures/mixed.png)

The tradeoff is more frequent pauses. Across all six streams the median worst gap fell from 1,635 to 1,017 ms, while p99 rose from 20.73 to 26.64 ms. The long request took 6.53 s instead of 5.98 s. Mixed throughput fell 2.2%. A separate two-turn coding check passed three times on each build, but median time through grading rose from 20.76 to 23.00 s. This profile failed the overall speed criterion.

![Aggregate throughput for 1, 2, 4, 6 and 9 requests](figures/concurrency.png)

Six-request throughput was effectively flat. With nine simultaneous requests, at most six ran concurrently. Median TTFT improved slightly, but batch p95 TTFT increased from 1,747 to 1,926 ms. Three repetitions give limited precision, particularly in the tail.

| Requests | Peak running | TTFT p50 (ms) | SSE gap p95 (ms) | SSE gap p99 (ms) | Batch (s) |
| --- | --- | --- | --- | --- | --- |
| 1 | 1 | 56.94 → 56.59 | 8.83 → 8.79 | 9.53 → 9.49 | 0.80 → 0.81 |
| 2 | 2 | 96.96 → 55.98 | 12.18 → 12.18 | 12.67 → 12.68 | 1.11 → 1.11 |
| 4 | 4 | 194.01 → 196.62 | 17.38 → 17.25 | 19.72 → 18.27 | 1.73 → 1.72 |
| 6 | 6 | 292.68 → 286.89 | 22.02 → 21.90 | 24.54 → 23.37 | 2.19 → 2.19 |
| 9 | 6 | 304.71 → 297.05 | 21.84 → 21.63 | 71.34 → 75.01 | 4.51 → 4.47 |

### Run the comparison

Use the same model and key as above. Stop the other server before starting each trial. With `BASALT_DIR` unset, the optional build uses its own directory. For the baseline use `PROFILE=baseline` on both commands.

```bash
unset BASALT_DIR
PROFILE=interleave ./build.sh
PROFILE=interleave ./start.sh
```

From a second shell with the same exported `KEY_FILE`, use a fresh output directory for each trial.

```bash
recipe="$PWD"
mkdir trial-01 && cd trial-01
python3 "$recipe/stream.py"
python3 "$recipe/stats.py"
```

We alternated baseline and interleave in AB, BA, AB order on one GPU, restarting between runs. The service was warm from prior checks. All measured prompts had zero cached tokens. The loopback client used greedy sampling and disabled reasoning for these synthetic streams. Every uniform request reached 256 output tokens. The mixed test started four 1,024-token streams, waited for output from all four, then submitted a long prompt with 32,768 repeated words and a short chat 100 ms later. Output limits were 256 and 128 respectively.

[All 36 batches](data/stream.csv) include API token counts for input and cache, per-request effective rates, Jain’s fairness index and time to first nonempty output event. Rates include waiting and prefill. Aggregate throughput divides API completion tokens by the interval from first send to last completion. Gaps pool consecutive nonempty SSE events within each stream. An event can carry multiple tokens. Quantiles use nearest rank per batch, then the median across trials. The mixed short request is last in the `first` array. `decode_stall` covers the four original streams. `peak` covers the entire trial in MiB. Running and queued are independent maxima sampled from status about every 50 ms. The raw queue counter transiently exceeded the submitted count in one trial, so use the client count for load. No measured stream failed or reported KV preemption.

## What changed

- CUDA kernels wait for the producer before reading the per-window plan and gate/up results. The patch also extends the ordering audit.
- The Mistral 5 implementation reserves pages at startup with `--kv-pool full`. The recipe reserves 4096 MiB of VRAM and uses six running slots.
- Adjacent image padding is handled as a contiguous run, including the change from [upstream #3209](https://github.com/jesdga95/basalt/pull/3209).
- The launcher enables `BASALT_MISTRAL5_AGENT_CHECKS=1`. With tools and an initial system message, the template adds reminders about explicit constraints or actual tool calls for image tasks. This can change prompt length and cache reuse. Plain text speed tests have no tools. The speed comparison measures the two builds as a whole.

The launcher uses the upstream local HTTP server. The benchmark service also had an API-only route filter and a 32,768-token output ceiling. Those deployment policies are separate from the engine patch. Keep this example on loopback.

## Measurements

Tested on 19 December 2026 with one NVIDIA RTX PRO 5000 72 GB Blackwell GPU, Ubuntu 26.04 x86-64, driver 595.71.05, CUDA Toolkit 13.0, GCC 13.4 and Python 3.14.4. The comparison uses the same model file, GPU, API settings and six-slot configuration on both custom builds. The 0.8.0 reference was `f5ae9864c`. Only the new build uses the explicit full KV pool.

### Single-request retrieval

![Measured throughput and elapsed time for six cold input lengths](figures/retrieval.png)

| Target Ki tokens | Runs | Input tokens | Prefill tok/s | Decode tok/s | TTFT s | Total s | Peak GPU MiB |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 32 | 3 | 32,629 | 10,891.6 | 234.0 | 3.225 | 3.497 | 68,346 |
| 64 | 1 | 65,396 | 10,217.6 | 226.7 | 6.635 | 6.917 | 68,346 |
| 128 | 1 | 130,930 | 9,187.6 | 210.2 | 14.496 | 14.843 | 68,346 |
| 256 | 1 | 262,005 | 7,403.8 | 198.7 | 35.649 | 35.970 | 68,346 |
| 512 | 1 | 524,148 | 5,023.6 | 124.4 | 104.604 | 104.716 | 68,418 |
| 1024 | 1 | 1,048,434 | 2,671.3 | 88.0 | 392.842 | 393.593 | 68,334 |

All eight requests on the final build returned the exact three codes and stopped naturally. Each started with zero cached tokens. The target includes space for up to 128 generated tokens. Actual outputs vary in length and include reasoning. The request uses low reasoning effort, temperature 0 and top-p 1. Values are medians except peak GPU memory, which is the highest device-wide sample during the requests. The longer rows each show one observation. Treat the short decode bursts as workload-specific.

Prefill and decode come from native engine timings. TTFT runs from sending the request to the first generated streaming delta, including reasoning. Total time ends at stream completion. All retrieval tests used one active request on an already loaded server. The two longest runs used separate 524,288 and 1,048,576 context configurations.

### Two-turn coding task

The first turn implements inclusive interval merging in Python. The second turn updates the actual first answer for half-open intervals with optional touching. The judge ran 105 and 209 cases in an isolated CPU container. Timing includes both generations, transport and both checks. Each trial followed a cold 32 Ki retrieval on a fresh server. Both turns reported zero cached tokens and the request counter advanced by one for each call.

| Custom build | Trial 1 s | Trial 2 s | Trial 3 s | Median s | Passed |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0.8.0 | 24.45 | 40.54 | 28.99 | 28.99 | 3/3 |
| 0.9.0 | 26.12 | 28.05 | 20.52 | 26.12 | 3/3 |

The observed median fell by 9.9%. Trial one took longer on the new build. Generation lengths varied with temperature 1, top-p 0.95, top-k 20, thinking enabled and xhigh effort. No seed or per-request output cap was supplied. Three trials per build give a limited estimate.

### Download the data

- [Per-request CSV](data/requests.csv) contains the 23 individual retrieval and coding measurements, token counts, cache hits, timing and peak memory. Throughput columns ending in `tps` use tokens per second.
- [Two-turn CSV](data/tasks.csv) contains every task attempt including judge time. Match rows by build and sample.
- The final template passed 26 unit checks in the server test run. Three consecutive multi-image sequences completed eight expected tool steps each, with one correctly ordered read call required per step. These functional checks are separate from the speed measurements.

## Attribution

Based on [Basalt](https://github.com/jesdga95/basalt) by Jesús Gulfo and contributors. The upstream MIT notice is in [LICENSE](LICENSE). Model weights are distributed separately by their respective providers.
