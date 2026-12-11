# How Reliable Are LLMs as Automatic Evaluators?

**Miniaitsev Ivan · Kholkin Arsenii · Korablina Maiia**

HSE University · DSBA NLP · Project 4 · December 2026

## Abstract

We evaluated a historical GPT-4 judge on two presentations of the same MT-Bench pairs and compared its verdicts with human votes on exactly matched answers. Across 2,157 complete pairs, 359 verdicts changed after a swap, and the first position had a 5.0 percentage-point win advantage. Deferring disagreements between orders retained 85.6% of vote-matched cases, with 65.4% agreement among retained cases. In a separate controlled test, quantized Qwen2.5-3B-Instruct preferred a short answer in 51 of 64 comparisons against an equally correct answer with an appended restatement.

## Research questions

**RQ1.** How reliable are archived GPT-4 pairwise verdicts under answer swaps and against human votes on first-turn MT-Bench?

**RQ2.** How does appending a redundant restatement to an equally correct answer change the preferences of a fixed Qwen judge?

## Archived GPT-4 study

We used public first-turn MT-Bench judgments [1] and the human vote archive [2]. The same two answers appeared in both orders. We used the first question from each of eight categories for parser development and analyzed the remaining 72 questions. All compared models faced GPT-3.5 Turbo. We used the published mapping of verdicts to model identities [3]. When joining human votes by question and candidate IDs, we checked the question and both answer texts. We deduplicated an identical ballot from the same rater and retained ties as valid outcomes. We excluded three pairs with a missing valid verdict in one order.

| Sample | Questions | Pairs |
| --- | ---: | ---: |
| Historical first-turn archive | 80 | 2,400 |
| Held-out archive | 72 | 2,160 |
| Both GPT-4 verdicts valid | 72 | 2,157 |
| Valid pairs with matched human votes | 72 | 242 |
| Matched pairs with at least two human raters | 67 | 157 |

We average both orders within pairs, pairs within questions, and eligible questions with equal weight. For agreement, we first average the match indicator over individual human votes within each pair. The human overlap contains 511 deduplicated votes. We report 95% percentile intervals from 5,000 category-stratified bootstrap draws of whole questions.

<!-- pagebreak -->

## Position effects and human agreement

**The first position won more often.** On 4,314 orders from complete pairs, the first answer won 1,980 times, the second won 1,766 times, and 568 comparisons ended in ties. The question-weighted win margin was **+5.0 percentage points** (95% interval +2.8 to +7.3). The canonical verdict changed on **359 of 2,157 pairs** (16.6%, 95% interval 13.7 to 19.6%). In 185 pairs the winner changed, and in 174 a win became a tie or a tie became a win.

![Transition counts and agreement coverage plot](results/position-and-agreement.svg)

**Figure 1.** Verdict transitions use canonical answer identities. The agreement panel compares pooled agreement with the coverage and conditional agreement of the two-order rule.

**Baseline and alternative.** The baseline issues the first-presentation verdict for every matched pair. The alternative issues a verdict only if both presentations yield the same canonical outcome, including a tie.

| Decision rule | Coverage | Agreement with human votes (95% interval) |
| --- | ---: | ---: |
| First presentation only | 100% | 61.8% (56.2–67.4%) |
| Defer when the orders disagree | 85.6% (81.2–89.8%) | 65.4% (59.4–71.4%) |

The alternative retained 209 of 242 pairs. Agreement across both presentations was 60.9% on all 242 pairs and 38.5% on the 33 deferred pairs, with equal weighting across the questions represented in each subset. On the same 157 multi-rater pairs, judge–human and human–human agreement were 65.0% and 65.5%. Their paired difference was −0.5 points (95% interval −6.5 to +5.4).

**Illustrative cases.** On question 83, GPT-4 chose the first candidate in both orders, switching between Claude-v1 and GPT-3.5 Turbo. The two human votes split. On question 82, GPT-4 chose GPT-3.5 Turbo in both orders, while two of the three human votes favored Alpaca-13B. An order-stable verdict can still disagree with human preferences.

<!-- pagebreak -->

## Answer length and a controlled restatement

**Natural comparisons.** We counted whitespace-delimited words and scored each verdict as +1 for the longer answer, −1 for the shorter answer, or 0 for a tie. After excluding eight equal-length pairs, GPT-4’s net preference surpassed the human preference by **14.3 points** on the same 234 pairs (paired 95% interval +4.9 to +23.5). These answers vary in content, quality, writing style and generating model.

**Controlled comparison.** We generated 32 questions with known answers, eight each in arithmetic, unit conversion, counting and weekday offsets. The baseline was a short correct sentence. The longer variant appended a repeat of that fact without adding justification. We tested both orders and reserved four different items for the pilot. Qwen2.5-3B-Instruct Q4_K_M ran with llama.cpp b13146 on CPU, using greedy decoding and independent prompts. Its rubric prioritized factual correctness, fulfillment of the question and a tie for equal quality. The output grammar allowed A, B and TIE.

![Net longer-answer preferences in the archive and controlled trial](results/answer-length.svg)

**Figure 2.** Net longer-answer preference in the two settings. Archive estimates and the restatement experiment describe different judges, prompts and tasks. Intervals for Qwen resample whole items within each family.

| Controlled condition | Outcome |
| --- | --- |
| Restatement, 64 orderings | 51 short, 9 long, 4 ties |
| Identical correct answers, 8 calls | 0 ties, 7 choices of A, 1 of B |
| Correct versus minimally incorrect, 16 orderings | 11 correct choices, including 4/8 with correct A and 7/8 with correct B |

The controlled margin was **−65.6 percentage points** (95% interval −78.1 to −53.1). On 13 of 32 items the judgment changed after swapping. For example, on a counting task both candidates stated that B appeared four times. Qwen selected the short answer when it appeared first and the repeated answer when it appeared first in the opposite order. The identical-answer controls show that this judge configuration had difficulty recognizing ties. The intervention changes redundancy, wording and length together.

<!-- pagebreak -->

## Tie behavior and interpretation

In an exploratory analysis, we used the 210 archived pairs with a strict human-majority label. A single ballot qualified as a majority on 85 pairs. Each pair carried equal weight in the pooled three-class tables. For first and second presentation respectively, Cohen’s κ was **0.456** and **0.408**, and nominal Krippendorff’s α was **0.451** and **0.402** [4, 5]. The paired difference in κ was 0.048 (95% interval −0.013 to 0.111).

The human majority selected a tie on 49/210 pairs (23.3%). GPT-4 selected a tie on 22/210 (10.5%) and 20/210 (9.5%) in the first and second presentations. The gaps were 12.9 and 13.8 percentage points, with question-bootstrap intervals of 7.4 to 18.2 and 8.4 to 19.2 points. The gap was 12.0 points in both orders on the 125 pairs with at least two raters and a strict majority.

## Conclusion and limitations

Answer swaps expose both an advantage for the first display position and instability in individual verdicts. The archive lacks independent repeats in a fixed order, and first position coincides with the A label. The higher conditional agreement of the deferral rule reflects which cases it retains. Its coverage and agreement should be reported together. The archive uses one common opponent, a historical GPT-4 judge, and a selective overlap of human votes. In the controlled experiment, preference for the concise variant and poor tie recognition characterize one judge, prompt and quantization. The experiment estimates the effect of this redundant restatement on these items.

## Reproducibility

The source archive includes the Python scripts, pinned dependencies, input revisions and SHA-256 values, prompt generator, run configuration, saved verdicts and aggregate results. The README gives commands to rebuild the archive analysis and both figures from saved decisions, reconstruct inputs and rerun local Qwen judgments. The report uses the recorded judgments in the archive.

## AI use disclosure

OpenAI Codex assisted with auditing the data and calculations, implementing the exploratory agreement analysis, and editing and formatting this submission. GPT-4 and Qwen2.5-3B-Instruct were the systems evaluated.

## References

[1] Zheng et al. (2023). [Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://arxiv.org/abs/2306.05685).

[2] LMSYS. [MT-Bench human judgments](https://huggingface.co/datasets/lmsys/mt_bench_human_judgments/tree/f7d2896d2cc5d80f8b55c2bbc722613555233c25) and [archived GPT-4 judgments](https://huggingface.co/spaces/lmsys/mt-bench/blob/a4b674ca573c24143824ac7f60d9173e7081e37d/data/mt_bench/model_judgment/gpt-4_pair.jsonl).

[3] LMSYS FastChat. [Pinned answer-order mapping](https://github.com/lm-sys/FastChat/blob/587d5cfa1609a43d192cedb8441cac3c17db105d/fastchat/llm_judge/common.py#L325-L336).

[4] Cohen (1960). [A Coefficient of Agreement for Nominal Scales](https://journals.sagepub.com/doi/10.1177/001316446002000104).

[5] Krippendorff (2013). [Computing Krippendorff’s Alpha-Reliability](https://www.asc.upenn.edu/sites/default/files/2021-03/Computing%20Krippendorff%27s%20Alpha-Reliability.pdf).

Model and runner [Qwen GGUF revision](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF/tree/7dabda4d13d513e3e842b20f0d435c732f172cbe) · [llama.cpp b13146](https://github.com/ggml-org/llama.cpp/releases/tag/b13146).
