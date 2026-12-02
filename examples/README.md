# The AI Scientist v2

Open the overview and choose a path. One follows a research topic from idea generation to a reviewed manuscript. The other follows the workshop evaluation across topics and study seeds. Select a linked step to read its procedure, including the branches that end a search, return a buggy node or stop manuscript revisions. [Open the example in Studio](http://127.0.0.1:8000/?file=examples/ai-scientist-v2.spe)

| Procedure | What to follow |
| --- | --- |
| [Generate an idea](01-generate-idea.spe) | Follow the nine subroutines for proposing a hypothesis, searching the literature, reflecting, scoring and archiving. |
| [Conduct a study](02-run-study.spe) | Follow the ten steps from tree initialization through automated manuscript review. |
| [Search a stage](03-search-stage.spe) | Inspect [parent selection](03-01-plan-stage-batch.spe), tuning and ablation choices, parallel evaluation and the stopping conditions for each stage. |
| [Evaluate a node](04-evaluate-node.spe) | Follow script generation, execution, plotting and [visual review](04-04-review-node-figures.spe). Execution and plotting errors both return the buggy node. |
| [Replicate an experiment](05-replicate-experiment.spe) | Follow each seeded rerun, the [comparison of available measurements](05-02-collect-replicate-measurements.spe), and the calculation of means and standard deviations. |
| [Produce final figures](06-produce-final-figures.spe) | Trace a comparison to its stored data, open the [plotting prompt](06-02-write-final-plotting-script.spe), or inspect how a generated plot gets its [description](06-04-describe-final-figure.spe). |
| [Write the manuscript](07-write-manuscript.spe) | Follow the [first draft](07-01-draft-manuscript.spe) through compilation, [figure review](07-04-review-rendered-figure.spe) and [revision](07-05-reflect-on-manuscript.spe). |
| [Evaluate workshop submissions](08-workshop-evaluation.spe) | Follow the two idea batches, the [selection of a manuscript per idea](08-04-select-workshop-manuscript.spe), external review, withdrawal and the researchers’ inspection of the submitted code. |

The reconstruction reports these stage allocations and stopping conditions.

| Stage | Node allocation | Stopping condition |
| --- | ---: | --- |
| Preliminary investigation | 21 | A minimal prototype runs successfully. |
| Hyperparameter tuning | 12 | Training curves converge and experiments succeed on at least two datasets. |
| Research agenda execution | 12 | The allocation is spent. Short runs prompt suggestions for more complex experiments. |
| Ablation studies | 12 | The allocation is spent testing components or assumptions. |

The source procedures come from `automated-research/recreate/ai-scientist-v2`, including `idea_generation/spes`. The numbered children of phases 03–08 break those source procedures into smaller steps for this example. Each original prompt lives with the step that uses it. Records shared by different procedures live in [types.spe](types.spe). The reconstruction leaves batch width, replication count, reflection budgets and scoring rules configurable. [Original paper](https://arxiv.org/abs/2504.08066v1)
