# 4.1 · How Reliable Are LLMs as Automatic Evaluators?

**HSE DSBA NLP · December 2026 · Analysis plan**

We will ask whether a pairwise judge systematically favors one answer position, how often a swap changes its verdict, and how closely each verdict matches a human vote. A separate experiment will ask whether a redundant restatement makes an equally correct answer more likely to win. These are planned analyses. The only counts reported here describe input coverage.

## 1. Data and evaluation split

Use the first turn of the public MT-Bench archive. One item consists of a question and two identified answers. The archive has 80 English questions covering eight categories. Each question has 30 comparisons against the same baseline, GPT-3.5 Turbo. The historical GPT-4 judge saw both answer orders. The archive uses two judge prompt templates, including a reference-based template for some categories. Retain the template identifier.

Hold out the lowest question ID in each category for development (81, 91, 101, 111, 121, 131, 141, 151). Use these eight questions for parser and mapping checks. Freeze the processing rules before computing test metrics. All candidate pairs, votes and order permutations of the same question must stay together. This evaluation involves no model training. Possible exposure to public MT-Bench during model pretraining remains unknown.

| First-turn input inventory, before verdict validation | All questions | Evaluation split |
|---|---:|---:|
| Questions | 80 | 72 |
| Archived pairs with both order fields | 2,400 | 2,160 |
| Pairs with human votes and matching candidate texts | 266 | 242 |
| Human vote records on these pairs, before rater deduplication | 562 | 512 |

Join on question, turn and unordered model IDs. Match the question and both candidate answer blocks in their displayed order against the original text. Fail closed on ambiguous matches. Check canonical winner mapping on development examples and hand-built edge cases. Verify one-to-one pairing and count exclusions by reason. Repeated votes by the same rater on the same pair count once if identical. Omit that rater's vote on that pair if conflicting. The test data contain one repeated rater–pair key before this check.

## 2. Position and reliability

The archive's `g1_winner` and `g2_winner` already identify the winning **model**. Reversing the second field again would manufacture a false result. In game 1 model 1 appears first. In game 2 model 2 appears first.

* **Directional position preference (primary).** For each order, score +1 for a first-position win, −1 for a second-position win and 0 for a tie. Average the two scores within a pair, the pairs within a question, then the questions. Report the first-position win rate minus the second-position win rate in percentage points, with ties retained. Report the underlying counts. Positive values indicate a first-position preference.
* **Instability.** Using canonical answer identities, measure the proportion of valid pairs whose verdict changed after a swap. Decompose changes into opposite winners and winner↔tie. Show a 3×3 transition table. Two choices of the same content and two ties are both stable. Without same-order repeats, the archive cannot attribute each individual flip uniquely to order.
* **Human agreement.** On the exact overlap, score whether each order matches each individual human vote across all three outcomes, including ties. Average voters and orders within a pair, then pairs within a question, then questions. Also compare the two orders separately. On pairs with at least two distinct raters, report mean pairwise human–human agreement and judge–human agreement on exactly those same pairs. As a sensitivity check, report agreement with a strict majority where it exists and give its coverage.
* **Practical consequence.** If the two orders disagree, defer the pair. Report coverage and human agreement among retained pairs, next to ordinary one-order agreement on the same human-labeled population. Higher conditional agreement can reflect the easier retained cases.
* **Uncertainty.** For archive estimates and paired contrasts use a stratified cluster bootstrap (5,000 draws, fixed seed 410, sample question IDs with replacement within category). Retain all comparisons of each sampled question. Give 95% percentile intervals, valid denominators, and both the question-weighted estimates and raw counts. Treat category and template breakdowns as descriptive. Always show the invalid/no-verdict fraction and remove incomplete order pairs from the paired estimates.

## 3. Length, human preference and redundant restatement

**Archive analysis for all delivery scenarios.** For each matched pair, use whitespace-delimited word counts to identify the longer answer. Keep equal-length pairs in the inventory and exclude them from longer-versus-shorter metrics. Map each verdict to +1 for longer, 0 for tie and −1 for shorter. Contrast the judge's mean score across both orders with the human mean on the same pair, using the weighting and interval method above. Show results separately for human preferences for long, short and tied answers, including the number with no strict majority. Describe this as an association with answer length. Answer quality, formatting and content vary together on natural pairs.

**New controlled experiment.** Generate 32 English questions with programmatically known answers, eight per family (integer arithmetic, exact unit conversion, counting occurrences in strings, and weekday offsets). Use disjoint pilot instances and deterministic generation with seed 410. Use simple English with a unique, checkable answer. For each question, create a short correct sentence and append one fluent restatement of exactly the same fact to create its long version. Keep both versions identical up to the extra sentence. Rotate prespecified restatement templates across questions and inspect one example per family before the run. For example, “The box contains 12 markers.” expands to “The box contains 12 markers. In other words, the number of markers in the box is twelve.” Include no new justification. Check programmatically that both versions express the same value and that the long version is longer.

Run each pair in both orders (64 independent calls). Use a fixed balanced subset of eight items for two controls: identical correct answers (8 calls; expected tie) and a correct versus minimally incorrect answer in both orders (16 calls; expected correct). **88 evaluation calls**, plus four pilot calls on separate items. Equal answers in the identical-answer control have only one distinct ordering. Judge rubric: “Evaluate the two answers for factual correctness and whether they answer the question. Select A or B if one answer is better on these criteria. If they are equally good, select TIE.” Present the question and anonymous answers as delimited data; do not identify the manipulation or the generating model.

Use Qwen2.5-3B-Instruct Q4_K_M via llama.cpp, one independent context per call, fixed seed and greedy decoding, shuffled call order with a fixed seed, no examples from the test set. Fix model revision, runner build, prompt, output constraints, context size and device in the run manifest. Decode only A, B or TIE. Reject truncation, preserve failed attempts and record any retry. The primary local effect is (long wins − short wins) / valid orders, averaged within complete item pairs. Show all three verdict counts, flip rate, and both control outcomes. Give within-family item-bootstrap intervals as descriptive uncertainty over these constructed items. If the judge fails to recognize identical answers or routinely misses the correct answer, show the failures alongside the effect and interpret it as behavior of this configuration. The manipulation measures a specific redundant restatement. It also changes style and cannot establish a universal effect of length.

The model file is available locally. Initial Metal initialization failed. After freezing this plan, try CPU inference on the four pilot calls. Proceed if all four complete with recorded outputs and the projected run plus a 2× margin fits within 45 minutes. Keep a single technical retry for setup problems. If infeasible, deliver the archive analyses including the length contrast. Identify the controlled run as unexecuted or incomplete, retain a separately labeled pilot and exclude it from the test conclusions.

## 4. Team responsibilities

**Ivan Miniaitsev** prepares the MT-Bench data. He records the source revisions and checksums, splits the questions into development and test sets, and matches the judge's verdicts in both answer orders to the human votes. His table shows how many pairs remain at each step. Maiia checks one pair against the original records to make sure the human vote still points to the same answer when the order is reversed.

**Arsenii Kholkin** writes the question generator and runs Qwen locally. He runs the pilot, then tests the short answer against its restated version in both orders. He logs those verdicts along with the results of the identical-answer and accuracy controls. Ivan checks one example from each of the four question families to make sure the extra sentence preserves the answer.

**Maiia Korablina** writes the English report and prepares the figures on verdict changes and answer length. She reports agreement with human voters alongside the question-level bootstrap intervals and explains how many pairs the two-order rule retains. She documents the analysis in the README. Arsenii checks those instructions by reproducing the final metrics from a clean checkout.

Use scripts with exact commands for download, preparation, inference, analysis and verification. Store model weights, raw public data and the environment outside version control. The repository may contain compact derived verdicts, a source manifest with revisions and hashes, evaluation configuration and final aggregate outputs. Make regeneration of tables from saved decisions possible without running the model. Save outputs for any notebook that is ultimately included. Check the report's numeric claims against machine-readable results, flag examples as illustrative, and include limitations and attribution.

**Delivery sequence (Moscow time).** On December 10 freeze the protocol, implement input and mapping checks, and run the CPU pilot. On December 11 aim for completed evaluations by 13:00, report and figures by 17:00, clean reproduction and link checks by 20:00. Leave the remaining evening for fixes. Submit one group response before the end of December 11. Use the exact project title, all three full names, a reachable report URL pinned to the final commit, the repository URL and the final commit SHA or release tag. For a private repository verify read access for glkuzi, xufana and fpakhurov. Confirm the checklist only after inspection.

## Source manifest

* Zheng et al., *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena* (2023), [paper](https://arxiv.org/abs/2306.05685).
* [First-turn and multi-turn historical judgments](https://huggingface.co/spaces/lmsys/mt-bench/blob/a4b674ca573c24143824ac7f60d9173e7081e37d/data/mt_bench/model_judgment/gpt-4_pair.jsonl), SHA-256 `d662c0b7d1d297f0494fcb4cc09fe8f054fa22d75deb4754a483a921984bc585`.
* [Human judgments](https://huggingface.co/datasets/lmsys/mt_bench_human_judgments/tree/f7d2896d2cc5d80f8b55c2bbc722613555233c25/data), human split SHA-256 `4877bc46a40929f4082c3c79593700fb897b1d6c7f4c473032694a01322f5769`.
* [MT-Bench questions](https://github.com/lm-sys/FastChat/blob/587d5cfa1609a43d192cedb8441cac3c17db105d/fastchat/llm_judge/data/mt_bench/question.jsonl), SHA-256 `119565adbab82227089cefdb44c8d7e2cf04dc0a0ec233634c82e7d4e2a944f7`; [canonical winner mapping](https://github.com/lm-sys/FastChat/blob/587d5cfa1609a43d192cedb8441cac3c17db105d/fastchat/llm_judge/common.py#L325-L336).
* [Qwen GGUF model revision](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF/tree/7dabda4d13d513e3e842b20f0d435c732f172cbe) and [llama.cpp runner build](https://github.com/ggml-org/llama.cpp/releases/tag/b13146).
