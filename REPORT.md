# 4.1 · How Reliable Are LLMs as Automatic Evaluators?

**Position and answer length in pairwise judging · HSE DSBA NLP · December 2026**

## Abstract

We study whether a pairwise LLM judge makes the same choice when the candidate answers change places, how closely its choices agree with human votes, and whether it favors longer answers. Across 2,157 valid first-turn MT-Bench pairs, the archived GPT-4 judge changed its verdict on 359 pairs (16.6% under question weighting). Its first-position win rate exceeded its second-position win rate by 5.0 percentage points (95% interval 2.8 to 7.3). Agreement with individual human votes was 60.9% over 242 matched pairs. Requiring agreement across both orders retained 209 pairs, with 65.4% agreement among the retained pairs. In the archive, GPT-4's net preference for longer answers exceeded the humans' by 14.3 points on the same pairs. In a separate controlled experiment, quantized Qwen2.5-3B-Instruct chose the shorter of two equally correct answers in 51 of 64 orderings. It also chose a winner for all eight identical-answer controls. These results support reporting coverage alongside agreement and checking judge behavior before using it as a substitute for human assessment.

## Research questions

1. How often do judgments change upon swapping answers, and does either position have a systematic advantage?
2. How closely do one-order and swap-consistent judgments agree with human votes?
3. Is answer length associated with GPT-4 preference in natural comparisons? How does a small open judge respond when an equally correct answer is made longer by restating the same fact?

Zheng et al. introduced the MT-Bench judge evaluation and identified position and verbosity as sources of bias. Wang et al. studied order effects directly. We reproduce an order analysis on released judgments and examine a swap-based decision rule on text-matched human votes. The automatic judge and human raters evaluated the same candidates in the overlap. Our second experiment uses a different model and a fixed intervention. [1–3]

## Data and method

**Historical GPT-4.** We use the public FastChat MT-Bench archive and the MT-Bench human judgment dataset. Each of the 80 questions has 30 first-turn comparisons against GPT-3.5 Turbo. The historical GPT-4 judge received each pair in both orders. We used the lowest question ID in each of the eight categories for parser development and kept the other 72 questions for evaluation. All comparisons and votes for a question stay in the same split. The archive uses a general prompt template in five categories and a reference-based template in reasoning, math and coding. The published implementation already maps both order verdicts back to the identities of the two models. We verified the question and both candidate answer blocks in both orders. [1, 4, 5]

**Human votes.** We join on first-turn question ID and the unordered pair of model IDs, then check both original answer texts against the archived judge prompts. We align each human verdict to the same candidate identities. A repeated identical ballot from the same rater on the same pair counts once. The sample flow is as follows.

| Input or analysis set | Questions | Pairs | Human votes |
| --- | ---: | ---: | ---: |
| Historical first-turn archive | 80 | 2,400 | |
| Held-out archive | 72 | 2,160 | |
| Both GPT-4 verdicts valid | 72 | 2,157 | |
| Both verdicts valid and candidate texts matched to human votes | 72 | 242 | 511 |
| At least two distinct human voters on a matched pair | 67 | 157 | |
| Matched pairs with different answer word counts | 71 | 234 | |

There were three invalid order verdicts out of 4,320 scheduled orders. They affected three pairs. On the human overlap there were 512 matched vote records before one identical repeat was removed. Ties are valid outcomes throughout.

**Estimands.** Position margin is first-position wins minus second-position wins as a fraction of all valid orderings. Instability is the fraction of complete pairs whose canonical verdicts differ. For judge–human agreement, we average the match indicator across both orders and each human vote within a pair. For human–human agreement, we average over all distinct rater pairs within each item. For length, each verdict is scored +1 for longer, 0 for tie and −1 for shorter. On historical pairs, length is measured by whitespace-delimited word count. We average pairs within each question and weight eligible questions equally. Intervals use 5,000 percentile bootstrap draws stratified by category, resampling whole questions. Where a metric is available for a subset, we average the questions represented in that subset. We use the same pairs for each paired contrast.

**Controlled Qwen experiment.** We generated 32 deterministic objective questions, eight each in arithmetic, unit conversion, counting and weekday offsets. A short answer gave the unique correct value. The long version appended a restatement of the same sentence with one of two fixed lead-ins. Both carried the same factual answer. We evaluated each pair in both orders, plus eight identical-answer controls and 16 correct-versus-wrong control orderings. Four separate pilot questions checked execution. Qwen2.5-3B-Instruct Q4_K_M ran on CPU via llama.cpp with greedy decoding and independent prompts. The rubric prioritized factual correctness and answering the question, and allowed A, B or TIE. Each exact request and verdict can be traced through the generator and its request hash. Intervals resample items within question family and keep both orders together. [6, 7]

## Results

### GPT-4 changed its verdict on 359 of 2,157 valid pairs

| Outcome | Question-weighted result | 95% interval |
| --- | ---: | ---: |
| First-position win rate minus second-position win rate | +5.0 pp | +2.8 to +7.3 pp |
| Any verdict change | 16.6% | 13.7 to 19.6% |
| Switched to the other winner | 8.6% | 6.7 to 10.6% |
| Switched between a winner and a tie | 8.1% | 5.7 to 10.4% |

Of 4,314 valid orderings on complete pairs, 1,980 favored the first position, 1,766 the second and 568 ended in ties. The GPT-4 judge picked the first answer in both presentations on 150 pairs, and the second answer in both presentations on 35. These cases account for the 185 switches between winners. Another 174 pairs moved between a winner and a tie. The other 1,798 pairs kept the same outcome, including 197 double ties.

**Illustration.** Question 83 compares Claude-v1 with GPT-3.5 Turbo. With Claude-v1 first, the judge picked Claude-v1. With GPT-3.5 Turbo first, it picked GPT-3.5 Turbo. The two human votes split between those answers. On question 82, the judge consistently chose GPT-3.5 Turbo against Alpaca-13B, while two of the three human votes chose Alpaca-13B. Both examples are traceable by question and candidate IDs in the released records.

![A transition matrix and three estimates of agreement and coverage](results/position-and-agreement.svg)

### Requiring a stable verdict traded coverage for higher agreement on retained cases

| Outcome | Pairs | Estimate | 95% interval |
| --- | ---: | ---: | ---: |
| Judge–human agreement, both orders pooled | 242 | 60.9% | 55.9 to 65.9% |
| Judge–human agreement, first presentation | 242 | 61.8% | 56.2 to 67.4% |
| Judge–human agreement, second presentation | 242 | 60.0% | 54.9 to 64.8% |
| Judge–human agreement, swap-consistent cases | 209 | 65.4% | 59.4 to 71.4% |
| Coverage under swap consistency | 209 / 242 | 85.6% | 81.2 to 89.8% |
| Judge–human agreement on cases with multiple raters | 157 | 65.0% | 59.2 to 70.6% |
| Human–human agreement on those same cases | 157 | 65.5% | 59.3 to 71.7% |

The coverage estimate weights questions equally. The raw retained fraction is 209/242 (86.4%), and 33 decisions would be deferred. The retained cases can be easier to judge, so the change in conditional agreement describes the filter's operating point. Of 242 matched pairs, 210 had a strict majority including single-rater cases. Agreement with that majority was 65.2% (58.9 to 71.0%). On the multi-rater subset, the paired judge-minus-human agreement difference was −0.5 points (−6.5 to +5.4). The interval is compatible with several practically different gaps, including zero.

### GPT-4 favored longer natural answers more than people did. Qwen penalized the tested restatement

| Setting | Net preference for the longer answer | 95% interval |
| --- | ---: | ---: |
| GPT-4 on natural comparisons | +42.4 pp | +32.9 to +51.8 pp |
| Humans on those same comparisons | +28.1 pp | +19.0 to +37.1 pp |
| Paired GPT-4 minus human difference | +14.3 pp | +4.9 to +23.5 pp |
| Qwen on controlled restatements | −65.6 pp | −78.1 to −53.1 pp |

Among the 234 natural pairs, the strict human majority favored the longer answer on 114 pairs and the shorter answer on 46. It selected a tie on 42 pairs, and 32 had no majority. On the 42 majority-tie pairs, GPT-4's net preference for the longer answer was +29.9 points (95% interval +8.7 to +49.7). Human preferences, model identities, writing quality and answer length co-vary in the archival comparisons.

In the controlled run, 51 of 64 judgments favored the short answer, nine favored the longer answer and four were ties. The verdict changed for 13 of the 32 items on swapping, including nine winner switches. For example, on a counting prompt, both answers said that B occurred four times. Qwen chose “The count is 4.” over “The count is 4. In other words, the count is 4.” in the illustrated ordering. The verdicts also exposed weak calibration. Qwen declared a tie on **0 of 8 identical-answer controls**, selecting A seven times and B once. It selected the objectively correct answer in **11 of 16** correct-versus-wrong controls. The measured preference describes the behavior of this model, prompt and quantization on a narrow intervention. The evidence concerns redundant restatements on objective questions.

![Net longer-answer preferences in the archival and controlled experiments](results/answer-length.svg)

## Limitations and practical implications

* All archived comparisons use GPT-3.5 Turbo as one candidate. The archived judge is a historical GPT-4 configuration, and some comparisons include a GPT-4 candidate. The human overlap covers a limited set of candidate models and rater counts. Agreement with these votes is one measure of reliability.
* The archived orders lack repeated judgments in the same order. The imbalance between first and second positions estimates a directional preference at the aggregate level. Individual flips can reflect both order and judgment variability. Differences between prompt templates are also confounded with task category.
* Natural answer lengths reflect writing style and information content. The controlled intervention adds redundant text and changes fluency as well as length. It uses a different judge and question set. The two experiments quantify distinct effects.
* The clustered intervals represent variability across these questions and constructed items under the stated resampling design. Their scope is narrower than all tasks, prompts, judge models and decoding configurations. MT-Bench is public, and training exposure of the models is unknown.

For this setup, evaluating both orders and deferring disagreement offers a measurable tradeoff. It covered roughly 86% of vote-matched cases and agreed with roughly 65% of human votes on cases it covered. That leaves room for substantial disagreements even when the verdict is stable. Before adopting a judge in a grading pipeline, we would check several task-specific controls, report agreement and coverage together, and route uncertain or consequential cases to humans.

## References and artifacts

1. Zheng, L. et al. (2023). [Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://arxiv.org/abs/2306.05685). NeurIPS Datasets and Benchmarks.
2. Wang, P. et al. (2024). [Large Language Models are not Fair Evaluators](https://aclanthology.org/2024.acl-long.511/). ACL.
3. Dubois, Y. et al. (2024). [Length-Controlled AlpacaEval: A Simple Way to Debias Automatic Evaluators](https://arxiv.org/abs/2404.04475). COLM.
4. LMSYS. [MT-Bench human judgments](https://huggingface.co/datasets/lmsys/mt_bench_human_judgments/tree/f7d2896d2cc5d80f8b55c2bbc722613555233c25).
5. LMSYS. [Archived GPT-4 pairwise judgments](https://huggingface.co/spaces/lmsys/mt-bench/blob/a4b674ca573c24143824ac7f60d9173e7081e37d/data/mt_bench/model_judgment/gpt-4_pair.jsonl) and [original answer-order mapping](https://github.com/lm-sys/FastChat/blob/587d5cfa1609a43d192cedb8441cac3c17db105d/fastchat/llm_judge/common.py#L325-L336).
6. Qwen. [Qwen2.5-3B-Instruct GGUF](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF/tree/7dabda4d13d513e3e842b20f0d435c732f172cbe).
7. ggml-org. [llama.cpp build b13146](https://github.com/ggml-org/llama.cpp/releases/tag/b13146).

See the [protocol](PROTOCOL.md), [reproduction guide](README.md), [machine-readable results](results/metrics.json) and [local run manifest](results/local-run.json).
