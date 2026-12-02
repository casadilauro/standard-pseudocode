# The AI Scientist v2

Follow one research topic from idea generation to a reviewed manuscript. With Studio running, open the overview and select a step in the diagram to read its procedure. [Open the example in Studio](http://127.0.0.1:8000/?file=examples/ai-scientist-v2.spe)

| Procedure | What to follow |
| --- | --- |
| [Generate an idea](01-generate-idea.spe) | Follow the nine subroutines for proposing a hypothesis, searching the literature, reflecting, scoring and archiving. |
| [Conduct a study](02-run-study.spe) | Follow the ten steps from tree initialization through automated manuscript review. |
| [Search a stage](03-search-stage.spe) | See how a batch gets its parents, which children to queue and when a stage ends. |
| [Evaluate a node](04-evaluate-node.spe) | Inspect experiment execution, stored measurements, plotting and figure critique. |
| [Replicate an experiment](05-replicate-experiment.spe) | Rerun a selected node with new seeds and aggregate comparable measurements. |
| [Produce final figures](06-produce-final-figures.spe) | Trace a comparison to its stored data, open the [plotting prompt](06-02-write-final-plotting-script.spe), or inspect how a generated plot gets its [description](06-04-describe-final-figure.spe). |
| [Write the manuscript](07-write-manuscript.spe) | Follow the [first draft](07-01-draft-manuscript.spe) through compilation, [figure review](07-04-review-rendered-figure.spe) and [revision](07-05-reflect-on-manuscript.spe). |
| [Evaluate workshop submissions](08-workshop-evaluation.spe) | Follow the researchers’ idea selection, repeated studies, blind review and withdrawal protocol. |

The reconstruction reports these stage allocations and stopping conditions.

| Stage | Node allocation | Stopping condition |
| --- | ---: | --- |
| Preliminary investigation | 21 | A minimal prototype runs successfully. |
| Hyperparameter tuning | 12 | Training curves converge and experiments succeed on at least two datasets. |
| Research agenda execution | 12 | The allocation is spent. Short runs prompt suggestions for more complex experiments. |
| Ablation studies | 12 | The allocation is spent testing components or assumptions. |

The source procedures come from `automated-research/recreate/ai-scientist-v2`, including `idea_generation/spes`. Where the reconstruction contains plain and typed copies of a study step, this example presents one procedure with its signature and original prompt text. Records shared by different procedures live in [types.spe](types.spe). The reconstruction leaves batch width, replication count, reflection budgets and scoring rules configurable. [Original paper](https://arxiv.org/abs/2504.08066v1)
