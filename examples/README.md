# The AI Scientist v2

Start at `main(workshop_protocol, topic, archive, settings)`. Its inputs include the shared archive and the budgets, seeds and submission format for this run. [Open main in Studio](http://127.0.0.1:8000/?file=examples/ai-scientist-v2.irl)

| From | Follow the calls |
| --- | --- |
| `main`, ordinary study | `ideas.generate_idea` archives a finalized proposal. If its reflection budget expires, `main` returns `null`. Otherwise it passes the proposal and run seed to `study.conduct_study`. |
| `main`, workshop | `workshop.workshop_evaluation` arranges blind review, uses `ideas.generate_idea` for two batches, and calls `study.conduct_study` for each selected idea and seed. It returns external review outcomes and researcher assessments. |
| `study.conduct_study` | `stages.search_stage` and `nodes.evaluate_node` search each stage. An unmet objective ends the study. A qualifying result leads to selection, checkpointing and seeded replication in `replication.irl`. |
| Completed study | `figures.produce_final_figures` and `manuscript.write_manuscript` use the measured results. The study returns the manuscript and its automated review. |

`types.irl` contains the shared records. Model responses, human selections and external work such as running an experiment or fetching literature appear as red `!!` notes with typed placeholders where a value is needed.

The workshop uses 20 proposals for each “about twenty” workshop batch. A workshop run returns `null` if a batch cannot be completed or a selected idea yields no complete manuscript. The replication check requires measurements from at least two distinct replicates per observed metric and condition to estimate variation.

The reconstruction reports these stage allocations and stopping conditions.

| Stage | Node allocation | Stopping condition |
| --- | ---: | --- |
| Preliminary investigation | 21 | A minimal prototype runs successfully. |
| Hyperparameter tuning | 12 | Training curves converge and experiments succeed on at least two datasets. |
| Research agenda execution | 12 | The allocation is spent. Short runs prompt suggestions for more complex experiments. |
| Ablation studies | 12 | The allocation is spent testing components or assumptions. |

The source procedures come from `automated-research/recreate/ai-scientist-v2`.
The reconstruction leaves batch width, replication count, reflection budgets and scoring rules configurable. [Original paper](https://arxiv.org/abs/2504.08066v1)
