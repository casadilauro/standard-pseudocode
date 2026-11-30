---
title: "Pseudocode Standards"
source: https://chatgpt.com/c/6b070d16-df08-83eb-a520-450a4a343767
author: ChatGPT
model: gpt-6-2-thinking
created: 2026-11-25T16:30:15.391Z
exported: 2026-11-28T08:56:28.825Z
---

# Pseudocode Standards

#### You:
is there a pseudocode standard language like

while the run is active:
    observe the world and read my private plan

    if my goal is missing, finished, or no longer worthwhile:
        choose a new goal if there is a good opportunity

    while I have a goal worth working on this cycle:
        choose the next useful action
        try it using a saved skill or new code
        check what changed in the world

        if the routine worked and seems useful again:
            save it as a skill

        use the evidence to keep, revise, or retire the goal
        if this is a good point to pause:
            break

    save what I learned and any intended next action
    finish this decision cycle
    if the run is still active:
        wait one second, then wake again

#### ChatGPT:
Yes. There are several established pseudocode conventions and specification languages, although **there is no universally adopted pseudocode standard** in the same sense that Python or SQL is standardized.

What you've written is particularly interesting because it combines natural-language instructions with formal control flow. It sits somewhere between pseudocode, a behavioral specification, and an executable agent policy.

## Languages and conventions worth considering

| Language / convention | Style | Best for |
|---|---|---|
| **Structured English** | Natural language + control flow | Human- and LLM-readable instructions |
| **Program Design Language (PDL)** | Structured natural language | Software specifications |
| **Cambridge pseudocode** | Pascal-like syntax | Standardized algorithm descriptions |
| **PlusCal** | Formal pseudocode | Verifiable concurrent algorithms |
| **Guarded Command Language** | Conditional actions | Nondeterministic systems |
| **Abstract State Machines (ASM)** | Rules and state transitions | Modeling autonomous systems |
| **AgentSpeak** | Beliefs, desires and intentions | Autonomous agent behavior |
| **Controlled Natural Language (CNL)** | Restricted natural language | Reducing semantic ambiguity |

## 1. Structured English / PDL

This is almost exactly what you've written. Program Design Language combines the logical structure of programming languages with the expressiveness of natural language. <Cite ref="turn736871search38"/>

Your example, using a more conventional PDL notation:

```text
WHILE the run is active DO
    Observe the world
    Read private plan

    IF goal is missing, finished, or no longer worthwhile THEN
        Choose a new goal if a good opportunity exists
    END IF

    WHILE current goal is worth pursuing DO
        Choose next useful action
        Execute action using existing skill or new code
        Observe changes in the world

        IF routine succeeded AND is reusable THEN
            Save routine as skill
        END IF

        Revise, retain, or retire goal based on evidence

        IF appropriate to pause THEN
            BREAK
        END IF
    END WHILE

    Persist learned information
    Persist intended next action
    Finish decision cycle

    IF run is active THEN
        WAIT 1 second
    END IF
END WHILE
```

There is no requirement to use capital letters or explicit closing statements. Your indentation-based approach is equally valid as an informal PDL dialect.

## 2. PlusCal

[PlusCal](https://lamport.azurewebsites.net/tla/tutorial/intro.html), developed by Leslie Lamport, was explicitly designed to replace informal pseudocode with a formally defined algorithm language. It translates into TLA+, allowing algorithms to be model-checked. <Cite refs={["turn736871search0","turn736871search1"]}/>

A simplified abstraction of your algorithm might look like this:

```text
while active do
    ObserveWorld();
    ReadPrivatePlan();

    if GoalInvalid(goal) then
        goal := ChooseGoal(world);
    end if;

    while WorthPursuing(goal) do
        action := ChooseAction(goal, world);
        result := Execute(action);
        world := ObserveWorld();

        if Reusable(result) then
            SaveSkill(action);
        end if;

        goal := Reevaluate(goal, result);

        if ShouldPause() then
            goto Persist;
        end if;
    end while;

    Persist:
        SaveState();
end while;
```

This is illustrative PlusCal-style notation rather than a complete, model-checkable specification. The advantage would be formally verifying properties of your agent's control loop.

## 3. A hybrid language for LLM agents

For your particular use case, I would consider using **Structured English with formally defined control flow and semantic natural-language expressions**.

The idea is that the runtime interprets the control structures deterministically, while the LLM interprets the semantic instructions.

```text
WHILE run.active:
    world = OBSERVE world
    plan = READ private plan

    IF goal is no longer worthwhile:
        goal = DECIDE which opportunity to pursue

    WHILE goal is worth pursuing:
        action = DECIDE next useful action
        result = EXECUTE action
        evidence = OBSERVE consequences

        IF routine is successful and reusable:
            SAVE routine AS skill

        goal = REVISE goal based on evidence

        IF this is a good point to pause:
            BREAK

    PERSIST state
    WAIT 1 second
```

You could divide the language into three categories:

| Category | Keywords | Interpreter |
|---|---|---|
| Control flow | `IF`, `WHILE`, `FOR`, `BREAK`, `RETURN` | Deterministic runtime |
| Cognitive operations | `DECIDE`, `REVISE`, `PLAN`, `EVALUATE`, `REFLECT` | LLM |
| Environmental operations | `OBSERVE`, `EXECUTE`, `READ`, `SAVE`, `WAIT` | Tools and runtime |

<box border radius="lg" padding={3} gap={2}>
  <svg viewBox="0 0 340 240" width="100%">
    <rect x="80" y="8" width="180" height="40" rx="6" fill="#64748b" fillOpacity=".12" stroke="#64748b"/>
    <text x="170" y="25" fontSize="11" fontWeight="600" fill="currentColor" textAnchor="middle">Structured English policy</text>
    <text x="170" y="38" fontSize="9" fill="currentColor" textAnchor="middle">Agent program</text>
    <path d="M170 48 V75 M165 69 L170 75 L175 69" stroke="currentColor" strokeWidth="1.4" fill="none"/>
    <rect x="80" y="76" width="180" height="45" rx="6" fill="#64748b" fillOpacity=".12" stroke="#64748b"/>
    <text x="170" y="94" fontSize="12" fontWeight="600" fill="currentColor" textAnchor="middle">Deterministic interpreter</text>
    <text x="170" y="109" fontSize="10" fill="currentColor" textAnchor="middle">Control flow and state</text>
    <path d="M115 121 V151 H78 V174 M73 168 L78 174 L83 168 M225 121 V151 H262 V174 M257 168 L262 174 L267 168" fill="none" stroke="currentColor" strokeWidth="1.4"/>
    <text x="80" y="145" fontSize="9" fill="currentColor" textAnchor="middle">Semantic</text>
    <text x="263" y="145" fontSize="9" fill="currentColor" textAnchor="middle">Operational</text>
    <rect x="5" y="175" width="146" height="54" rx="6" fill="#8b5cf6" fillOpacity=".10" stroke="#8b5cf6"/>
    <text x="78" y="193" fontSize="12" fontWeight="600" fill="currentColor" textAnchor="middle">LLM</text>
    <text x="78" y="208" fontSize="10" fill="currentColor" textAnchor="middle">Reasoning and decisions</text>
    <text x="78" y="220" fontSize="9" fill="currentColor" textAnchor="middle">DECIDE · EVALUATE</text>
    <rect x="189" y="175" width="146" height="54" rx="6" fill="#0d9488" fillOpacity=".10" stroke="#0d9488"/>
    <text x="262" y="193" fontSize="12" fontWeight="600" fill="currentColor" textAnchor="middle">Environment</text>
    <text x="262" y="208" fontSize="10" fill="currentColor" textAnchor="middle">Tools, memory and actions</text>
    <text x="262" y="220" fontSize="9" fill="currentColor" textAnchor="middle">OBSERVE · EXECUTE</text>
    <path d="M151 202 H189 M156 198 L151 202 L156 206 M184 198 L189 202 L184 206" stroke="currentColor" strokeWidth="1.2" fill="none" strokeDasharray="3 2"/>
  </svg>
  <caption>Hybrid symbolic and semantic program execution.</caption>
</box>

This would effectively be a domain-specific language (DSL) for autonomous agents, where natural-language expressions are evaluated by an LLM rather than a conventional expression evaluator. It is a proposed design, not an existing standard.

**Structured English (PDL) is the term you're looking for** if your goal is simply to describe these algorithms. If you intend to actually execute these descriptions as agent programs, a semantic DSL based on Structured English would be an interesting direction.

#### You:
i prefer gerkin / cucumber and this style


while I have a comparison to run and experiments left:
    ask the model to write the code change for this comparison
    check the edits, run the experiment, and record what happened

    while the run failed and I have repairs left:
        ask the model to fix the code using the error from this run
        check the edits, run it again, and record the new attempt

    if the run still failed, leave the experiment loop
    ask the model what the measurements show against the baseline
        and whether a specific follow-up would help answer the question
    save its finding alongside the measurements
    if it has no follow-up, leave the experiment loop
    use the follow-up as the next comparison

#### ChatGPT:
What you're gravitating toward is **Controlled Natural Language (CNL) with indentation-based control flow**. It shares the philosophy of Gherkin (Cucumber), but describes procedures rather than behavioral scenarios.

Your style has several desirable properties:

- Natural English rather than artificial function names.
- Explicit control flow through indentation.
- Declarative conditions rather than implementation details.
- Instructions that describe intent rather than implementation.
- Readable by humans, LLMs, and potentially a dedicated interpreter.

I would preserve your style rather than adopt a more rigid pseudocode language.

## A Gherkin-inspired procedural language

Gherkin provides `Given`, `When`, `Then`, `And`, and `But`. You could extend that philosophy with a small procedural vocabulary.

| Keyword | Meaning |
|---|---|
| `given` | Establish initial context |
| `while` | Repeat while a condition holds |
| `until` | Repeat until a condition holds |
| `for each` | Iterate over a collection |
| `if` | Conditionally perform instructions |
| `otherwise` | Alternative branch |
| `ask` | Delegate a cognitive task |
| `check` | Verify a condition or result |
| `record` | Record an observation |
| `leave` | Exit the enclosing or named loop |
| `return` | Finish the procedure |
| `ensure` | Required postcondition |

Your example could be expressed almost unchanged:

```text
procedure: iterative experiment

given a baseline and a research question
given an initial comparison
given an experiment budget and a repair budget

while I have a comparison to run and experiments left:
    ask the model to write the code change for this comparison
    check the edits
    run the experiment
    record what happened

    while the run failed and I have repairs left:
        ask the model to fix the code using the error from this run
        check the edits
        run the experiment again
        record the new attempt

    if the run still failed:
        leave the experiment loop

    ask the model what the measurements show against the baseline
        and whether a specific follow-up would help answer the question

    save its finding alongside the measurements

    if it has no follow-up:
        leave the experiment loop

    use the follow-up as the next comparison

ensure all attempts and findings are recorded
```

## Existing languages with similar philosophies

| Language | Similarity to your style |
|---|---|
| Gherkin | Natural-language behavioral specifications |
| Inform 7 | Natural-language executable programming |
| Attempto Controlled English | Formally interpretable English |
| AppleScript | English-like procedural programming |
| Robot Framework | Readable, extensible procedural automation |
| Structured English | Natural language with explicit control flow |
| LMQL | Language model programming with control flow and constraints |

## Suggested design principles

If you're using this to specify agentic workflows, I would establish a few conventions:

**Control flow is explicit. Intent is natural language. Implementation is unspecified.**

For example, prefer:

```text
if the evidence does not support the hypothesis:
    revise the hypothesis using the available findings
```

Over:

```python
if not evaluate_evidence(evidence, hypothesis):
    hypothesis = revise_hypothesis(evidence, hypothesis)
```

The former communicates meaning without prematurely committing to a particular implementation.

I would also allow multiline semantic instructions:

```text
ask the model to propose a follow-up that:
    isolates the most likely cause of the improvement
    changes only one independent variable
    fits within the remaining experiment budget
```

And reusable named procedures:

```text
procedure: repair failed experiment

while the experiment failed and repairs remain:
    examine the error
    ask the model to correct the underlying cause
    check the changes
    rerun the experiment

return the latest result
```

Which can be invoked naturally:

```text
if the experiment failed:
    perform repair failed experiment
```

I would call this **Procedural English** or **Structured Procedural English**. Those are descriptive names rather than a specific established standard.

Essentially, you're describing what Gherkin might look like if it had been designed for specifying agent behavior and algorithms instead of acceptance tests.

#### You:
[https://en.wikipedia.org/wiki/Simplified_Technical_English](https://en.wikipedia.org/wiki/Simplified_Technical_English)

lets use this as a baseline as well

#### ChatGPT:
Yes. **Simplified Technical English (STE) + Gherkin + indentation-based control flow** is a good foundation for a consistent pseudocode language.

Each contributes a distinct feature:

| Foundation | What to adopt |
|---|---|
| Simplified Technical English | Vocabulary, clarity, sentence construction, and consistency |
| Gherkin | Declarative context, readable conditions, and expected outcomes |
| Python-style pseudocode | Indentation, loops, branching, and procedural composition |

The objective should be to make the instructions unambiguous without making them look like conventional source code.

## 1. Adopt the STE writing rules

The ASD-STE100 standard, Issue 9, published in January 2025, contains 53 writing rules and approximately 900 approved words. <Cite ref="turn103321search13"/>

I would adopt the following principles for our pseudocode convention:

- Use active voice.
- Express actions as direct commands.
- Limit instructions to 20 words.
- Express one action per instruction.
- Use consistent terminology.
- Avoid idioms, metaphors, and ambiguous expressions.
- Prefer simple verb tenses.
- Use complete sentences rather than abbreviated fragments.
- Give each word a consistent meaning.
- Permit domain-specific technical terms.

I would not enforce the entire STE dictionary because we need vocabulary specific to software, research, and autonomous agents.

## 2. Establish a minimal control-flow vocabulary

| Keyword | Purpose |
|---|---|
| `given` | Establish initial state or context |
| `while` | Repeat while a condition is true |
| `until` | Repeat until a condition is true |
| `for each` | Repeat for each item |
| `if` | Evaluate a condition |
| `otherwise` | Execute an alternative |
| `leave` | Exit a loop |
| `continue` | Start the next iteration |
| `return` | End the procedure with a result |

Everything else should remain ordinary English. Words such as `ask`, `record`, `run`, and `check` are verbs, not reserved language keywords.

## 3. Apply the convention to your example

```text
given a research question
given a baseline
given an initial comparison
given an experiment budget
given a repair budget

while a comparison exists and experiments remain:
    ask the model to write the code for the comparison
    check the code changes
    run the experiment
    record the result

    while the experiment failed and repairs remain:
        ask the model to repair the code using the latest error
        check the code changes
        run the experiment
        record the result

    if the experiment still failed:
        leave the experiment loop

    ask the model to compare the measurements with the baseline
    ask the model if another comparison can help answer the research question

    record the findings

    if the model does not propose another comparison:
        leave the experiment loop

    use the proposed comparison as the next comparison
```

## 4. Prefer consistent semantic expressions

| Avoid | Prefer |
|---|---|
| Figure out what went wrong | Identify the cause of the failure |
| Give it another shot | Run the experiment again |
| See if it worked | Check the result |
| Ditch the current goal | Retire the current goal |
| Do something useful | Select an action that advances the goal |
| Keep track of stuff | Record the observations |
| If things look good | If the result meets the acceptance criteria |
| Get the agent up to speed | Read the saved state |

## 5. Preserve natural-language reasoning

Unlike conventional programming languages, conditions do not have to be mechanically evaluable.

These are both valid:

```text
if the experiment budget is zero:
    return the findings
```

```text
if the evidence does not support the hypothesis:
    revise the hypothesis
```

The former is a deterministic condition. The latter requires semantic judgment.

We should allow both without requiring different syntax or explicit markers for LLM operations.

## 6. Core style specification

I would establish the following as the baseline specification for future pseudocode:

<WritingBlock id="83621" variant="document"># Structured Procedural English

## Purpose

Describe algorithms, procedures, and agent behavior in clear and structured natural language.

## Language

- Use Simplified Technical English (ASD-STE100) as the writing baseline.
- Use Gherkin as inspiration for declarative statements.
- Use indentation to define the scope of instructions.
- Use lowercase control-flow keywords.
- Use simple, complete, and direct expressions.
- Use consistent terminology throughout a procedure.
- Permit technical vocabulary when necessary.
- Do not use programming syntax when natural language is sufficient.

## Instructions

- Start each action with an imperative verb.
- Express one action per instruction.
- Prefer instructions of 20 words or fewer.
- Specify the object of each action.
- Describe the intended operation rather than its implementation.
- Distinguish actions, conditions, and initial states.
- State constraints explicitly.

## Control flow

- Use `given` to establish context.
- Use `while` and `until` to define repetition.
- Use `for each` to iterate over items.
- Use `if` and `otherwise` to define branches.
- Use `leave` to exit a loop.
- Use `continue` to start the next iteration.
- Use `return` to terminate a procedure.
- Use a colon before an indented block.

## Semantics

- Permit deterministic and semantic conditions.
- Permit operations that require human or model judgment.
- Refer to state and objects by consistent natural-language names.
- Make dependencies between operations clear.
- Do not introduce implementation details unless they affect the behavior of the procedure.

## Formatting

- Use four spaces for each indentation level.
- Use blank lines to separate logical groups of instructions.
- Do not use semicolons, braces, or unnecessary punctuation.
- Do not use function notation or symbolic expressions when English is sufficient.

## Design principle

The procedure must describe what happens, under which conditions it happens, and in which order it happens.

The implementation remains independent of the description.</WritingBlock>

This is an STE-inspired convention, not a fully compliant implementation of ASD-STE100. The official standard is available [here](https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf).

The important distinction is that we are establishing a **writing standard for pseudocode, not inventing a programming language**. That keeps it lightweight, expressive, and suitable for both human and agent consumption.

#### You:
perfect. is there a type of procedure / documentation of a business process that industry uses widely

#### ChatGPT:
Yes. The most widely used industry equivalent is the **Standard Operating Procedure (SOP)**, supported by several established business process modeling and documentation standards.

There is an important distinction between documenting **what a process does**, **how someone performs it**, and **how the process is governed**.

| Standard or document type | Purpose |
|---|---|
| **SOP — Standard Operating Procedure** | Specify how to perform a recurring process |
| **BPMN — Business Process Model and Notation** | Formally model workflows, decisions, events, and participants |
| **Work Instruction (WI)** | Specify how to perform an individual task |
| **DMN — Decision Model and Notation** | Define business decisions and decision rules |
| **SIPOC** | Define suppliers, inputs, processes, outputs, and customers |
| **Runbook** | Specify operational procedures, particularly in IT |
| **Playbook** | Provide procedures for situations that require judgment |
| **RACI** | Define responsibilities and accountability |

For your Structured Procedural English convention, I would primarily draw from **SOPs and BPMN**.

## 1. Standard Operating Procedures (SOP)

SOPs are common across manufacturing, healthcare, finance, laboratories, aviation, logistics and IT.

A typical SOP contains:

| Section | Description |
|---|---|
| Purpose | Why the procedure exists |
| Scope | When and where it applies |
| Responsibilities | Who performs each activity |
| Prerequisites | What must be available before starting |
| Inputs | Information and resources required |
| Procedure | The sequence of activities |
| Exceptions | How to handle abnormal situations |
| Acceptance criteria | How to determine success |
| Outputs | What the procedure produces |
| Records | What information must be retained |
| Revision history | Changes to the procedure |

This structure is consistent with established SOP guidance, such as the [EPA's guidance for preparing SOPs](https://nepis.epa.gov/Exe/ZyPURL.cgi?Dockey=P1008GTX.TXT). <Cite refs={["turn296727search6","turn296727search7"]}/>

## 2. Business Process Model and Notation (BPMN)

BPMN is an international standard (ISO/IEC 19510) and the de facto standard for graphical business process modeling. <Cite ref="turn296727search0"/>

<box border radius="lg" padding={3}>
  <svg viewBox="0 0 340 350" width="100%">
    <defs>
      <marker id="arr" markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto"><path d="M0 0 L6 3 L0 6" fill="none" stroke="currentColor"/></marker>
    </defs>
    <g stroke="currentColor" strokeWidth="1.3" fill="none" markerEnd="url(#arr)">
      <path d="M138 36 V55"/>
      <path d="M138 91 V108"/>
      <path d="M138 144 V161"/>
      <path d="M168 191 H253 V214"/>
      <path d="M253 250 V265 H321 V73 H211"/>
      <path d="M138 221 V251"/>
      <path d="M138 287 V311"/>
    </g>
    <circle cx="138" cy="22" r="13" stroke="#16a34a" strokeWidth="1.7" fill="#16a34a" fillOpacity=".08"/>
    {#each [{y:55,t:"Prepare code change"},{y:108,t:"Run experiment"},{y:251,t:"Record findings"}] as node}
      <rect x="65" y={node.y} width="146" height="36" rx="6" fill="#64748b" fillOpacity=".09" stroke="#64748b"/>
      <text x="138" y={node.y+22} fontSize="11" fill="currentColor" textAnchor="middle">{node.t}</text>
    {/each}
    <path d="M138 161 L168 191 L138 221 L108 191 Z" fill="#eab308" fillOpacity=".12" stroke="#ca8a04"/>
    <text x="138" y="188" textAnchor="middle" fontSize="9" fill="currentColor">Run</text>
    <text x="138" y="199" textAnchor="middle" fontSize="9" fill="currentColor">failed?</text>
    <text x="191" y="184" fontSize="10" fill="currentColor">Yes</text>
    <text x="145" y="238" fontSize="10" fill="currentColor">No</text>
    <rect x="193" y="214" width="120" height="36" rx="6" fill="#64748b" fillOpacity=".09" stroke="#64748b"/>
    <text x="253" y="236" textAnchor="middle" fontSize="11" fill="currentColor">Repair code</text>
    <circle cx="138" cy="325" r="13" stroke="currentColor" strokeWidth="3" fill="none"/>
  </svg>
  <caption>Illustrative BPMN-style representation of an experiment workflow, simplified to omit budget checks.</caption>
</box>

BPMN has established semantics for activities, events, gateways, subprocesses, participants, messages, timers, errors and parallel execution.

You could borrow these semantics without adopting the graphical notation itself.

## 3. Semantics of Business Vocabulary and Business Rules (SBVR)

This is particularly relevant to what we are developing.

[SBVR](https://www.omg.org/spec/SBVR/) is an OMG standard for expressing business vocabulary and rules using controlled natural language that humans and computers can interpret. <Cite ref="turn296727search38"/>

For example, illustrative SBVR-style rules could be:

```text
Each experiment must have a baseline.

Each experiment must produce a result.

It is obligatory that every experiment attempt is recorded.

It is prohibited to start an experiment when the
experiment budget is exhausted.
```

Whereas our Structured Procedural English describes **behavior**, SBVR describes **rules and constraints**.

## 4. Case Management Model and Notation (CMMN)

CMMN is particularly interesting for autonomous agents.

Unlike BPMN, which is primarily concerned with predefined workflows, CMMN addresses activities whose order and necessity depend on an evolving situation. <Cite ref="turn296727search5"/>

| BPMN | CMMN |
|---|---|
| Predetermined workflow | Adaptive workflow |
| Defined execution sequence | Situation-dependent execution |
| Process-driven | Knowledge-driven |
| Routine operations | Research and investigation |
| Follow the procedure | Select appropriate activities |

An autonomous research agent could have a predefined experimental procedure but dynamically select which experiments to conduct. That combines both approaches.

## 5. Combine these into one documentation standard

I would establish the following foundations for your own process documentation convention:

<box border radius="lg" padding={3} gap={3}>
  {#each [
    ["SOP","Document structure","Purpose, scope, inputs, outputs and responsibilities"],
    ["ASD-STE100","Language","Clear, consistent technical English"],
    ["Gherkin","Behavior specification","Context, conditions and expected outcomes"],
    ["BPMN","Process semantics","Activities, branches, loops and events"],
    ["SBVR","Rules and constraints","Obligations, prohibitions and definitions"],
    ["CMMN","Adaptive behavior","Discretionary and situation-dependent activities"],
    ["Structured Procedural English","Procedure notation","Readable, indentation-based procedural instructions"]
  ] as item,i}
    {#if i>0}<divider/>{/if}
    <row align="start">
      <box flex={1} gap=0>
        **{item[0]}**
        <caption>{item[2]}</caption>
      </box>
      <box width="35%">
        <text color="secondary" size="sm">{item[1]}</text>
      </box>
    </row>
  {/each}
</box>

## 6. Example of the resulting documentation

<WritingBlock id="73921" variant="document"># SOP-001: Iterative Experimentation

**Version:** 1.0

## Purpose

Investigate a research question through iterative experiments and comparisons.

## Scope

Apply this procedure when a baseline exists and further experiments can produce useful evidence.

## Inputs

- Research question
- Baseline
- Initial comparison
- Experiment budget
- Repair budget

## Outputs

- Experiment measurements
- Experiment history
- Research findings

## Rules

- Record every experiment attempt.
- Do not exceed the experiment budget.
- Do not exceed the repair budget.
- Compare successful experiments with the baseline.
- Base findings on recorded evidence.

## Procedure

    given a research question and a baseline
    given an initial comparison
    given an experiment budget and a repair budget

    while a comparison exists and experiments remain:
        ask the model to write the code for the comparison
        check the code changes
        run the experiment
        record the result

        while the experiment failed and repairs remain:
            ask the model to repair the code using the latest error
            check the code changes
            run the experiment
            record the result

        if the experiment still failed:
            leave the experiment loop

        ask the model to compare the measurements with the baseline
        ask the model if another comparison can answer the research question

        record the findings

        if the model does not propose another comparison:
            leave the experiment loop

        use the proposed comparison as the next comparison

## Completion criteria

- All experiment attempts are recorded.
- All available measurements are saved.
- All findings reference their supporting evidence.
- The reason for termination is recorded.</WritingBlock>

This is a proposed hybrid convention, not a formally recognized industry standard.

However, its components are grounded in established industry practices. It also gives you a single documentation format that can be used for human employees, autonomous agents, research workflows, software systems and business operations without distinguishing between them unnecessarily.

I would call the documents **Standard Operating Procedures**, and call the notation used within their procedure sections **Structured Procedural English (SPE)**.

#### You:
give me examples of

**CMMN**
Discretionary and situation-dependent activities
Adaptive behavior

#### ChatGPT:
**Case Management Model and Notation (CMMN)** is designed for processes where the objective is known, but the activities needed to achieve it cannot be fully determined in advance.

Unlike a conventional workflow, a case worker—whether a human or an autonomous agent—selects activities based on the current state of the case, available evidence, and professional judgment.

Typical applications include scientific research, medical diagnosis, legal investigations, fraud detection, incident response, and complex customer support.

## 1. Insurance claim investigation

A classic CMMN use case. Every insurance claim is different, so prescribing an exact sequence of investigative activities is impractical.

<box border radius="lg" padding={3} gap={2}>
  <title size="md">Case: Insurance claim</title>
  <box background="surface-secondary" radius="md" padding={2}>
    **Case file**

    <caption>Claim, policy, evidence, photographs, correspondence</caption>
  </box>
  <box border radius="md" padding={3} gap={2}>
    **Stage: Investigation**
    <grid columns={2} gap={2}>
      {#each ["Verify policy","Review claim","Assess damages","Determine liability"] as task}
        <grid-item>
          <box border radius="md" padding={2} minHeight="55px" justify="center">
            <text textAlign="center" size="sm">{task}</text>
          </box>
        </grid-item>
      {/each}
      {#each ["Interview witness","Request documents","Hire specialist","Investigate fraud"] as task}
        <grid-item>
          <box border={{size:1,color:"#888888",style:"dashed"}} radius="md" padding={2} minHeight="55px" justify="center">
            <text textAlign="center" size="sm">{task}</text>
          </box>
        </grid-item>
      {/each}
    </grid>
  </box>
  <row justify="center"><icon name="arrow-down" color="secondary"/></row>
  <box border radius="full" padding={2}>
    <text textAlign="center" weight="medium">Milestone: Claim resolved</text>
  </box>
  <row align="center" justify="center" wrap="wrap">
    <svg viewBox="0 0 24 16" width="24px"><rect x="1" y="1" width="22" height="14" rx="3" stroke="currentColor" fill="none"/></svg>
    <caption>Required activity</caption>
    <svg viewBox="0 0 24 16" width="24px"><rect x="1" y="1" width="22" height="14" rx="3" stroke="currentColor" strokeDasharray="3 2" fill="none"/></svg>
    <caption>Discretionary activity</caption>
  </row>
</box>

The investigator may request documents, interview witnesses, or hire specialists. None of those discretionary activities necessarily has to occur, and their sequence is determined at runtime.

CMMN formally represents discretionary tasks using dashed borders and organizes activities available for runtime selection in planning tables. <Cite refs={["turn794084search4","turn794084search5"]}/>

## 2. Scientific research

This is particularly relevant to autonomous research agents.

```text
case: investigate a hypothesis

objective:
    determine whether the evidence supports the hypothesis

case file:
    research question
    hypothesis
    available literature
    experimental results
    research budget
    unresolved questions

required activities:
    define the hypothesis
    evaluate the evidence
    document the findings

discretionary activities:
    review additional literature
    conduct an experiment
    replicate a previous experiment
    perform an ablation study
    revise the hypothesis
    collect additional data
    consult a specialist
    investigate an unexpected result

completion criteria:
    the evidence is sufficient to reach a conclusion
    or the research budget is exhausted
```

Notice that there is **no prescribed execution order** for the discretionary activities.

An agent could run five experiments, revise its hypothesis, review literature, perform an ablation study, and then return to the original experiment.

The research process emerges from the state of the case.

## 3. Software development

```text
case: resolve a software defect

objective:
    correct the defect without introducing regressions

case file:
    defect report
    source code
    execution logs
    test results
    attempted repairs

required activities:
    investigate the defect
    implement a correction
    verify the correction

discretionary activities:
    reproduce the defect
    add diagnostic logging
    inspect previous commits
    investigate dependencies
    consult documentation
    request clarification
    refactor the affected component
    create additional tests
    revert a previous change

completion criteria:
    the defect is resolved
    all acceptance criteria are satisfied
```

This allows a software engineering agent to determine its own approach without prescribing a rigid debugging algorithm.

## 4. Cybersecurity incident response

```text
case: investigate a security incident

objective:
    contain the incident and restore secure operations

case file:
    security alerts
    system logs
    affected resources
    collected evidence
    incident history

required activities:
    assess the incident
    contain the threat
    document the incident

discretionary activities:
    isolate an affected system
    revoke credentials
    inspect network traffic
    collect forensic evidence
    restore a backup
    patch a vulnerability
    escalate to a specialist

completion criteria:
    the threat is contained
    affected systems are secure
    the incident is documented
```

## 5. Business development

```text
case: develop a commercial relationship

objective:
    establish a mutually beneficial commercial agreement

case file:
    organization profile
    contacts
    correspondence
    commercial opportunities
    previous interactions

required activities:
    qualify the opportunity
    record the outcome

discretionary activities:
    enrich the organization profile
    identify a decision maker
    contact a decision maker
    request an introduction
    schedule a meeting
    prepare a proposal
    conduct a demonstration
    negotiate commercial terms
    follow up with a contact

completion criteria:
    an agreement is established
    or the opportunity is no longer worthwhile
```

## The formal concepts behind CMMN

CMMN provides considerably more than optional tasks.

| Concept | Meaning |
|---|---|
| Case | An instance of work directed toward an outcome |
| Case file | The information and evolving state of the case |
| Task | An activity that can be performed |
| Discretionary task | An activity that can be added to the plan at runtime |
| Stage | A group of related activities |
| Milestone | An achieved outcome or significant state |
| Sentry | An event or condition controlling entry or exit |
| Planning table | Activities available for discretionary selection |
| Applicability rule | Conditions under which discretionary activities may be selected |
| Repetition rule | Conditions under which an activity can be repeated |
| Required rule | Conditions under which an activity must be completed |
| Manual activation rule | Whether an activity requires explicit activation |

<Cite refs={["turn794084search0","turn794084search3","turn794084search10"]}/>

## Combining CMMN with our Structured Procedural English

I think the most valuable addition to our convention would be to distinguish **procedures from cases**.

A procedure defines an execution sequence:

```text
procedure: run an experiment

prepare the experiment
run the experiment
record the measurements
compare the measurements with the baseline
```

A case defines a space of permissible activities:

```text
case: investigate a research question

objective:
    answer the research question

activities:
    run an experiment
    review literature
    revise a hypothesis
    analyze measurements
    replicate a finding

rules:
    record all evidence
    do not exceed the research budget

completion criteria:
    the research question is answered
    or the research budget is exhausted
```

Each activity can reference a separate procedure.

<box border radius="lg" padding={3} gap={2}>
  <svg viewBox="0 0 340 280" width="100%">
    <defs>
      <marker id="arrow" markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto"><path d="M0 0 L6 3 L0 6" fill="none" stroke="currentColor"/></marker>
    </defs>
    <rect x="80" y="5" width="180" height="43" rx="6" fill="#64748b" fillOpacity=".10" stroke="currentColor"/>
    <text x="170" y="22" fontSize="12" fontWeight="600" textAnchor="middle" fill="currentColor">Case</text>
    <text x="170" y="36" fontSize="10" textAnchor="middle" fill="currentColor">Objective · State · Rules</text>
    <path d="M170 48 V72" stroke="currentColor" markerEnd="url(#arrow)"/>
    <rect x="80" y="73" width="180" height="45" rx="6" fill="#64748b" fillOpacity=".10" stroke="currentColor"/>
    <text x="170" y="91" fontSize="12" fontWeight="600" fill="currentColor" textAnchor="middle">Decision maker</text>
    <text x="170" y="106" fontSize="10" fill="currentColor" textAnchor="middle">Select an applicable activity</text>
    <g fill="none" stroke="currentColor" markerEnd="url(#arrow)">
      <path d="M170 118 V140 H55 V155"/>
      <path d="M170 118 V155"/>
      <path d="M170 140 H285 V155"/>
    </g>
    {#each [{x:5,t:"Experiment"},{x:120,t:"Review"},{x:235,t:"Analysis"}] as n}
      <rect x={n.x} y="156" width="100" height="44" rx="5" stroke="currentColor" strokeDasharray="4 3" fill="#64748b" fillOpacity=".07"/>
      <text x={n.x+50} y="173" fontSize="10" fontWeight="600" textAnchor="middle" fill="currentColor">{n.t}</text>
      <text x={n.x+50} y="188" fontSize="9" textAnchor="middle" fill="currentColor">Procedure</text>
      <path d={`M${n.x+50} 200 V218 H170`} stroke="currentColor" fill="none"/>
    {/each}
    <path d="M170 218 V233" stroke="currentColor" markerEnd="url(#arrow)"/>
    <rect x="90" y="234" width="160" height="37" rx="5" fill="#64748b" fillOpacity=".1" stroke="currentColor"/>
    <text x="170" y="256" fontSize="11" textAnchor="middle" fill="currentColor">Update case file</text>
    <path d="M90 253 H-1 V26 H80" fill="none" stroke="currentColor" strokeDasharray="3 3" markerEnd="url(#arrow)"/>
  </svg>
  <caption>Adaptive case management with reusable procedural activities.</caption>
</box>

The runtime for an autonomous case worker could then be described in our notation:

```text
while the case is active:
    read the case file
    check the completion criteria

    if the completion criteria are satisfied:
        complete the case
        leave the case loop

    identify the applicable activities
    select the activity that best advances the objective
    perform the selected activity
    update the case file with the result

    if no useful activity remains:
        suspend the case
        leave the case loop
```

These textual examples are CMMN-inspired, not official CMMN syntax.

**The fundamental distinction is that a procedure specifies how to do work, whereas a case specifies what work can be done, why it is done, and when it is finished.**

That is a powerful abstraction for designing autonomous agents without hardcoding their entire behavior.

#### You:
got it. ok well. lets go back to


```
given a research question and a baseline
given an initial comparison
given an experiment budget and a repair budget

while a comparison exists and experiments remain:
    ask the model to write the code for the comparison
    check the code changes
    run the experiment
    record the result

    while the experiment failed and repairs remain:
        ask the model to repair the code using the latest error
        check the code changes
        run the experiment
        record the result

    if the experiment still failed:
        leave the experiment loop

    ask the model to compare the measurements with the baseline
    ask the model if another comparison can answer the research question

    record the findings

    if the model does not propose another comparison:
        leave the experiment loop

    use the proposed comparison as the next comparison

```

#### ChatGPT:
Let's use this as our reference example for **Structured Procedural English (SPE)**.

We'll retain the following conventions:

- `given` establishes the initial context.
- `while` and `if` define control flow.
- Indentation defines scope.
- Each instruction starts with an imperative verb.
- Conditions can require either deterministic evaluation or semantic judgment.
- `leave` exits a named loop.
- Natural language describes behavior without specifying implementation.
- Simplified Technical English guides vocabulary and sentence construction.
- Gherkin guides readability and declarative context.

No additional SOP sections, case management constructs, formal types, or programming syntax unless explicitly needed.

The example you provided is the baseline.

#### You:
and could this be parsed into a bpmn chart in theory

#### ChatGPT:
Yes. Your Structured Procedural English (SPE) could be **parsed deterministically into a BPMN process model**, without requiring an LLM to interpret the control flow.

This works because your notation already has explicit structural semantics: indentation, sequential activities, conditional branches, loops, and termination.

The natural-language content can remain opaque to the parser. For example, the parser does not need to understand what "experiments remain" means to represent it as a gateway condition.

## 1. SPE to BPMN mapping

| SPE construct | BPMN element |
|---|---|
| `given` | Input data / preconditions |
| Sequential instruction | Task |
| Next instruction | Sequence flow |
| `if` | Exclusive gateway |
| `otherwise` | Alternative sequence flow |
| `while` | Exclusive gateway with a backward sequence flow |
| `leave` | Sequence flow to the loop exit |
| `return` | End event, potentially with output data |
| Indented block | Scope of a control-flow construct |
| `wait` | Intermediate timer event, if the duration is specified |

## 2. Your example as a process diagram

```mermaid
flowchart TD
    S((Start)) --> A{Comparison exists and experiments remain?}
    A -->|No| Z((End))
    A -->|Yes| B(Ask model to write code)
    B --> C(Check code changes)
    C --> D(Run experiment)
    D --> E(Record result)
    E --> F{Experiment failed and repairs remain?}
    F -->|Yes| G(Ask model to repair code)
    G --> H(Check code changes)
    H --> I(Run experiment again)
    I --> J(Record result)
    J --> F
    F -->|No| K{Experiment still failed?}
    K -->|Yes| Z
    K -->|No| L(Ask model to compare measurements with baseline)
    L --> M(Ask model to propose another comparison)
    M --> N(Record findings)
    N --> O{Model proposed another comparison?}
    O -->|No| Z
    O -->|Yes| P(Use proposed comparison)
    P --> A
```

This is a BPMN-style flowchart rendered using Mermaid, rather than a native BPMN diagram. The same graph could be exported as valid BPMN 2.0 XML using tasks, exclusive gateways, events, and sequence flows. <Cite refs={["turn232168search12","turn232168search13"]}/>

## 3. The parsing pipeline

<box border radius="lg" padding={3} gap={1}>
  {#each [
    ["file-text","Structured Procedural English","Human-readable source"],
    ["code","Lexer and parser","Identify keywords, indentation and instructions"],
    ["git-branch","Abstract syntax tree (AST)","Represent the nested control structures"],
    ["workflow","Control flow graph (CFG)","Resolve branches, loops and exits"],
    ["file-code","BPMN 2.0 XML","Generate a standard process definition"],
    ["network","BPMN visualization","Render an interactive process diagram"]
  ] as item,i}
    <row align="center" gap={3}>
      <box background="surface-secondary" radius="md" size="44px" align="center" justify="center">
        <icon name={item[0]} size="xl"/>
      </box>
      <box gap=0>
        **{item[1]}**
        <caption>{item[2]}</caption>
      </box>
    </row>
    {#if i<5}
      <box padding={{left:"14px"}}>
        <icon name="arrow-down" color="secondary"/>
      </box>
    {/if}
  {/each}
</box>

## 4. A very simple grammar

You could define the language using EBNF:

```ebnf
procedure   = { given }, block ;

given       = "given", text, NEWLINE ;

block       = { statement } ;

statement   = action
            | while_loop
            | if_branch
            | leave
            | continue
            | return ;

action      = text, NEWLINE ;

while_loop  = "while", text, ":", NEWLINE,
              INDENT, block, DEDENT ;

if_branch   = "if", text, ":", NEWLINE,
              INDENT, block, DEDENT,
              [ "otherwise", ":", NEWLINE,
                INDENT, block, DEDENT ] ;

leave       = "leave", text, NEWLINE ;

continue    = "continue", NEWLINE ;

return      = "return", [ text ], NEWLINE ;
```

This is an illustrative grammar; newline handling, multiline instructions, reserved keywords, and named loop resolution would need precise definitions.

Crucially, `text` is arbitrary natural language. The parser does not need to understand it.

## 5. Visualization versus execution

There are three different levels of interpretation:

| Capability | Requires an LLM? |
|---|---|
| Parse the procedure | No |
| Generate the BPMN diagram | No |
| Validate indentation and control flow | No |
| Detect invalid loop exits | No |
| Evaluate deterministic conditions | No, if bound to executable expressions |
| Evaluate natural-language conditions | Potentially |
| Execute natural-language instructions | Potentially |

This separation is particularly powerful. You can have a formally defined control structure with semantically flexible activities.

## 6. Existing libraries you could leverage

| Library | Purpose |
|---|---|
| [Lark](https://github.com/lark-parser/lark) | Python grammar parser |
| [NetworkX](https://networkx.org/) | Control flow graph representation |
| [bpmn-moddle](https://github.com/bpmn-io/bpmn-moddle) | BPMN XML generation and parsing |
| [bpmn-js](https://bpmn.io/toolkit/bpmn-js/) | Interactive BPMN visualization and editing |
| [bpmn-auto-layout](https://github.com/bpmn-io/bpmn-auto-layout) | Automatic diagram layout |
| [SpiffWorkflow](https://github.com/sartography/SpiffWorkflow) | Python BPMN workflow execution |

**I would make SPE the canonical source format and BPMN a compiled representation.**

That would allow you to write something as simple as:

```text
while the research budget permits another experiment:
    identify the most useful comparison
    run the experiment
    record the findings

    if the evidence supports the hypothesis:
        return the findings
```

And automatically generate a standardized, inspectable process model.

You would essentially have a lightweight, text-based authoring language for BPMN, with the readability of Gherkin and the writing discipline of Simplified Technical English.

#### You:
ok we will start with defining the grammar, the parser, then the visualizer. write out tasks / a plan for my coding agent to do this

#### ChatGPT:
<WritingBlock id="85317" variant="document"># Structured Procedural English (SPE)
## MVP Implementation Plan

### 1. Objective

Develop a lightweight, text-based notation for describing procedures, algorithms, and agentic workflows in structured natural language.

The notation must be readable by humans and language models, deterministically parsable, and convertible into BPMN process diagrams.

The language draws inspiration from:

- **ASD-STE100:** Simplified Technical English.
- **Gherkin:** Declarative, natural-language specifications.
- **Python:** Indentation-based control flow.
- **BPMN 2.0:** Standard process modeling semantics.

SPE is the canonical source format. BPMN is a generated representation.

### 2. Scope

Implement three components in order:

1. Language specification and grammar.
2. Parser and abstract syntax tree.
3. BPMN compiler and visualizer.

Do not implement workflow execution, LLM integration, condition evaluation, or agent orchestration in this version.

Natural-language instructions and conditions must remain opaque to the parser.

### 3. Reference procedure

Use the following procedure as the primary integration test throughout development.

```text
given a research question and a baseline
given an initial comparison
given an experiment budget and a repair budget

while a comparison exists and experiments remain:
    ask the model to write the code for the comparison
    check the code changes
    run the experiment
    record the result

    while the experiment failed and repairs remain:
        ask the model to repair the code using the latest error
        check the code changes
        run the experiment
        record the result

    if the experiment still failed:
        leave the experiment loop

    ask the model to compare the measurements with the baseline
    ask the model if another comparison can answer the research question

    record the findings

    if the model does not propose another comparison:
        leave the experiment loop

    use the proposed comparison as the next comparison
```

---

# Milestone 1: Language specification

## Task 1.1 — Define the writing standard

Create `docs/style-guide.md`.

Define the following conventions:

- Use Simplified Technical English as the writing baseline.
- Use natural-language instructions.
- Start actions with imperative verbs.
- Prefer one action per instruction.
- Prefer instructions of 20 words or fewer.
- Use consistent terminology.
- Use lowercase control-flow keywords.
- Use four spaces for each indentation level.
- Use a colon to introduce a block.
- Use blank lines to separate logical groups.
- Avoid programming syntax when natural language is sufficient.

Distinguish between syntactic requirements and stylistic recommendations.

The parser must enforce syntax but must not enforce English vocabulary, sentence length, or grammatical correctness.

## Task 1.2 — Define the language constructs

Create `docs/language-specification.md`.

Support the following constructs:

| Construct | Semantics |
|---|---|
| `given` | Establish initial context |
| action | Perform an activity |
| `while` | Repeat while a condition is true |
| `until` | Repeat while a condition is false |
| `for each` | Repeat for each item in a collection |
| `if` | Evaluate a condition |
| `otherwise` | Execute an alternative branch |
| `leave` | Exit an enclosing loop |
| `continue` | Start the next iteration |
| `return` | Terminate the procedure |

Document the syntax, scope, semantics, and examples of each construct.

### Initial context

```text
given a research question
given an experiment budget
```

### Sequential actions

```text
prepare the experiment
run the experiment
record the result
```

### Conditional branches

```text
if the experiment succeeded:
    record the measurements
otherwise:
    record the error
```

### Loops

```text
while experiments remain:
    run the experiment
    record the result
```

### Iteration

```text
for each experiment in the experiment history:
    inspect the measurements
    record any anomalies
```

### Termination

```text
if the evidence is sufficient:
    return the findings
```

## Task 1.3 — Define loop identification and resolution

Determine how `leave` and `continue` identify their target loops.

Support an implicit reference to the nearest enclosing loop:

```text
while experiments remain:
    run the experiment

    if the experiment succeeded:
        leave
```

Support explicit loop identifiers for nested loops:

```text
while experiments remain as experiment loop:
    while repairs remain as repair loop:
        repair the experiment

        if the experiment cannot be repaired:
            leave the experiment loop
```

The phrase `as experiment loop` is proposed syntax and must be reviewed before finalizing the grammar.

The reference procedure uses `leave the experiment loop` without an explicit declaration. Determine whether to support this through deterministic name inference or require an explicit loop identifier.

Do not silently guess the target of an ambiguous loop exit.

## Task 1.4 — Define multiline instructions

Support natural-language instructions that span multiple physical lines.

Example:

```text
ask the model what the measurements show against the baseline
    and whether a follow-up would help answer the question
```

Distinguish a continuation line from a nested statement block.

A statement that does not introduce a block may accept indented continuation lines. A recognized block header ending with a colon introduces a statement block.

Define how continuation lines are normalized into a single instruction.

## Task 1.5 — Write the formal grammar

Create `grammar/spe.lark` and document the grammar in EBNF.

Use the following as a conceptual starting point:

```ebnf
document      = { given }, block ;

given         = "given", text, NEWLINE ;

block         = statement, { statement } ;

statement     = action
              | while_loop
              | until_loop
              | for_each_loop
              | if_branch
              | leave
              | continue
              | return ;

action        = text, NEWLINE,
                [ continuation ] ;

while_loop    = "while", text, ":",
                NEWLINE, INDENT, block, DEDENT ;

until_loop    = "until", text, ":",
                NEWLINE, INDENT, block, DEDENT ;

for_each_loop = "for each", text, ":",
                NEWLINE, INDENT, block, DEDENT ;

if_branch     = "if", text, ":",
                NEWLINE, INDENT, block, DEDENT,
                [ otherwise_branch ] ;

otherwise_branch
              = "otherwise", ":",
                NEWLINE, INDENT, block, DEDENT ;

leave         = "leave", [ text ], NEWLINE ;

continue      = "continue", [ text ], NEWLINE ;

return        = "return", [ text ], NEWLINE ;
```

This is an initial grammar, not a complete lexer specification.

Resolve keyword boundaries, indentation, blank lines, continuation lines, and loop identifiers.

### Acceptance criteria

- The language specification defines every supported construct.
- Each construct has valid and invalid examples.
- The grammar is deterministic.
- Natural-language content does not require semantic interpretation.
- The reference procedure can be represented without changing its intended behavior.

---

# Milestone 2: Parser

## Task 2.1 — Initialize the project

Use Python 3.12 or later.

Use Lark for grammar parsing and pytest for testing.

Suggested repository structure:

```text
spe/
    pyproject.toml
    README.md

    grammar/
        spe.lark

    docs/
        style-guide.md
        language-specification.md

    src/
        spe/
            __init__.py
            ast.py
            parser.py
            validation.py
            errors.py
            cli.py
            bpmn/
                compiler.py
                layout.py

    examples/
        experimentation.spe
        conditionals.spe
        nested-loops.spe

    tests/
        test_parser.py
        test_validation.py
        test_bpmn.py

    viewer/
```

Do not introduce a database, web framework, or external service.

## Task 2.2 — Define the abstract syntax tree

Implement typed Python dataclasses representing the language constructs.

Required node types:

```text
Document
Given
Action
While
Until
ForEach
If
Leave
Continue
Return
```

A document contains initial context and an ordered sequence of statements.

Control-flow nodes contain nested statements.

Every node must retain its source location.

An example representation of a parsed document:

```json
{
  "type": "document",
  "given": [
    {
      "type": "given",
      "text": "an experiment budget"
    }
  ],
  "body": [
    {
      "type": "while",
      "condition": "experiments remain",
      "body": [
        {
          "type": "action",
          "text": "run the experiment"
        },
        {
          "type": "action",
          "text": "record the result"
        },
        {
          "type": "if",
          "condition": "the experiment succeeded",
          "body": [
            {
              "type": "leave"
            }
          ]
        }
      ]
    }
  ]
}
```

The JSON example omits source locations for readability.

## Task 2.3 — Implement lexical analysis and indentation

Support:

- Four-space indentation.
- Nested blocks.
- Blank lines.
- Multiline instructions.
- Windows and Unix line endings.
- Files with or without a final newline.
- Reserved control-flow keywords.

Recognize keywords only at valid statement boundaries.

For example:

```text
ask the model if another experiment would help
```

This is an action, not an `if` statement.

## Task 2.4 — Implement the parser

Expose a minimal public API:

```python
from spe import parse

document = parse(source)
```

The parser must:

- Parse initial context.
- Parse sequential instructions.
- Parse nested control structures.
- Preserve natural-language text.
- Produce typed AST nodes.
- Retain source locations.
- Report syntax errors.

Do not call an LLM during parsing.

## Task 2.5 — Implement structural validation

Validate the parsed AST.

Detect:

- Empty control-flow blocks.
- Invalid indentation.
- Missing block delimiters.
- Unexpected `otherwise` statements.
- `leave` outside a loop.
- `continue` outside a loop.
- Invalid or ambiguous loop references.
- Misplaced `given` statements.

Resolve loop references before BPMN compilation.

Do not evaluate natural-language conditions.

## Task 2.6 — Implement diagnostics

Errors must include:

- Filename, if available.
- Line number.
- Column number.
- Error description.
- Relevant source text.

Example:

```text
experiment.spe:12:5

    leave the repair loop
    ^

No enclosing loop named "repair loop" exists.
```

## Task 2.7 — Implement AST serialization

Support JSON serialization for inspection, debugging, and future integrations.

Expose a command-line interface:

```bash
spe validate experimentation.spe
spe parse experimentation.spe
spe parse experimentation.spe --output ast.json
```

## Task 2.8 — Write parser tests

Test every grammar construct independently.

Include tests for:

- Sequential actions.
- Initial context.
- Conditional branches.
- Nested conditions.
- Nested loops.
- Loop termination.
- Explicit loop references.
- Multiline instructions.
- Unicode text.
- Invalid syntax.
- Source locations.

Add the complete reference procedure as an integration fixture.

### Acceptance criteria

- All valid examples parse into the expected AST.
- Invalid examples produce actionable diagnostics.
- The parser resolves control-flow scope deterministically.
- Parsing requires no external services or model inference.
- The AST can be serialized as JSON.

---

# Milestone 3: BPMN compiler

## Task 3.1 — Define the SPE-to-BPMN mapping

Create `docs/bpmn-mapping.md`.

| SPE construct | BPMN representation |
|---|---|
| Document | Process |
| `given` | Process documentation or input data |
| Action | Task |
| Sequential actions | Sequence flows |
| `if` | Exclusive gateway |
| `otherwise` | Alternative gateway branch |
| `while` | Exclusive gateway and backward flow |
| `until` | Exclusive gateway with inverted continuation condition |
| `for each` | Sequential multi-instance subprocess |
| `leave` | Flow to the target loop exit |
| `continue` | Flow to the target loop's next iteration |
| `return` | End event |

Preserve the natural-language text as task names and gateway conditions.

The BPMN representation is descriptive, not executable.

## Task 3.2 — Generate the control-flow graph

Compile the validated AST into an intermediate control-flow graph.

Represent:

- Start nodes.
- End nodes.
- Activities.
- Decision gateways.
- Merge gateways.
- Sequence flows.
- Loop entry points.
- Loop exit points.

Resolve all `leave`, `continue`, and `return` statements into graph connections.

Example:

```text
while experiments remain:
    run the experiment

    if the experiment succeeded:
        leave

    record the error
```

The resulting graph must preserve:

- The condition evaluated before each iteration.
- The exit when the loop condition is false.
- The immediate exit when the experiment succeeds.
- The backward flow after recording the error.

## Task 3.3 — Generate BPMN 2.0 XML

Compile the control-flow graph into BPMN XML.

Support standard BPMN elements:

- `bpmn:definitions`
- `bpmn:process`
- `bpmn:startEvent`
- `bpmn:endEvent`
- `bpmn:task`
- `bpmn:exclusiveGateway`
- `bpmn:sequenceFlow`
- `bpmn:subProcess`

Requirements:

- Generate unique, deterministic element identifiers.
- Preserve task descriptions.
- Preserve gateway conditions as natural-language labels.
- Include initial context as process documentation.
- Set `isExecutable` to false.
- Escape XML content correctly.
- Produce standards-compliant BPMN XML.

Expose a public API:

```python
from spe import parse
from spe.bpmn import compile_bpmn

document = parse(source)
xml = compile_bpmn(document)
```

Expose a CLI command:

```bash
spe compile experimentation.spe --output experimentation.bpmn
```

## Task 3.4 — Implement diagram layout

Generate BPMN Diagram Interchange information.

Include:

- `bpmndi:BPMNDiagram`
- `bpmndi:BPMNPlane`
- `bpmndi:BPMNShape`
- `bpmndi:BPMNEdge`
- Node bounds.
- Edge waypoints.

Use an existing automatic layout library where practical.

Evaluate `bpmn-auto-layout` before implementing a custom layout algorithm.

Prioritize:

- Consistent process direction.
- Readable task labels.
- Clear conditional branches.
- Visible backward loop connections.
- Minimal edge crossings.
- No overlapping activities.

## Task 3.5 — Validate generated BPMN

Test that:

- Generated XML is well formed.
- BPMN elements conform to the BPMN 2.0 schema.
- Sequence flows reference existing elements.
- Diagram elements reference existing BPMN elements.
- All reachable process paths have valid successors or termination.
- Loop exits and continuation paths target the correct locations.

Use standard BPMN tooling to verify interoperability.

### Acceptance criteria

- The reference procedure compiles into BPMN XML.
- Nested loops and conditional branches have correct graph semantics.
- The generated BPMN can be imported into a standard BPMN viewer.
- Identical SPE input produces identical BPMN output.
- No LLM is required during compilation.

---

# Milestone 4: Visualizer

## Task 4.1 — Initialize the visualizer

Create a lightweight browser-based application using:

- TypeScript.
- Vite.
- `bpmn-js`.

Use existing BPMN rendering components. Do not develop a custom diagram rendering engine.

## Task 4.2 — Implement the interface

Create a split-screen interface.

The left panel contains the SPE source.

The right panel contains the generated BPMN diagram.

Support:

- Source editing.
- Diagram rendering.
- Zooming and panning.
- Fit diagram to viewport.
- Parser diagnostics.
- Example loading.
- BPMN XML export.
- SVG export.

The SPE source remains authoritative.

Do not support editing BPMN diagrams or converting diagram edits back into SPE in the MVP.

## Task 4.3 — Connect the compiler

Expose the Python parser and compiler through a minimal local HTTP interface.

Example request:

```http
POST /compile
Content-Type: application/json
```

```json
{
  "source": "while experiments remain:\n    run the experiment"
}
```

Example response:

```json
{
  "bpmn": "...",
  "diagnostics": []
}
```

When compilation fails, return structured diagnostics.

Do not replace the last valid diagram with a partially compiled diagram.

## Task 4.4 — Implement source-to-diagram navigation

Preserve the association between AST source locations and generated BPMN identifiers.

When the user selects a BPMN activity, highlight the corresponding SPE instruction.

When the user selects an SPE instruction, highlight the corresponding BPMN activity when one exists.

Account for constructs that generate multiple BPMN elements.

## Task 4.5 — Implement live compilation

Recompile the source after edits with a short debounce interval.

Display syntax errors without interrupting source editing.

Retain the last valid diagram until the source becomes valid again.

### Acceptance criteria

- A user can paste an SPE procedure and visualize it.
- Valid source changes update the diagram.
- Invalid source changes display useful diagnostics.
- The diagram supports navigation and zoom.
- The generated diagram can be exported as BPMN XML and SVG.
- No external account or service is required.

---

# Milestone 5: Integration and documentation

## Task 5.1 — Create example procedures

Include examples for:

- Iterative experimentation.
- Software defect resolution.
- Business development.
- Data ingestion.
- Autonomous agent decision cycles.
- Nested retry loops.
- Conditional approval workflows.

Use these examples as regression tests.

## Task 5.2 — Document usage

The README must explain:

- What SPE is.
- Its relationship to STE, Gherkin, and BPMN.
- Installation.
- Language syntax.
- Python API.
- CLI usage.
- BPMN compilation.
- Visualizer usage.
- Current limitations.

## Task 5.3 — Run end-to-end verification

Execute the following workflow:

```text
given a valid SPE document

parse the document
validate the abstract syntax tree
generate the control-flow graph
compile the graph into BPMN
validate the BPMN document
render the BPMN diagram
check the diagram against the source procedure
```

## Task 5.4 — Finalize the MVP

Deliver:

- Language specification.
- Style guide.
- Formal grammar.
- Python parser.
- Typed abstract syntax tree.
- Structural validator.
- CLI.
- BPMN compiler.
- Browser-based visualizer.
- Automated tests.
- Example procedures.

---

# Development rules

- Keep the implementation small.
- Do not introduce abstractions without a current requirement.
- Treat SPE as the canonical source.
- Use deterministic parsing and compilation.
- Preserve natural-language instructions.
- Do not infer semantic meaning from instruction text.
- Use existing BPMN tooling wherever possible.
- Keep parsing, validation, compilation, and rendering separate.
- Complete and test each milestone before starting the next.
- Record unresolved language-design decisions in the specification.

# Explicitly out of scope

- Workflow execution.
- LLM-based interpretation.
- Agent orchestration.
- Semantic condition evaluation.
- Strict ASD-STE100 vocabulary validation.
- Variables and formal type systems.
- Parallel execution.
- Distributed execution.
- Persistent workflow state.
- CMMN support.
- Reverse compilation from BPMN to SPE.

These capabilities may be considered after the core notation and compilation pipeline are stable.</WritingBlock>

## Intended architecture

<box border radius="lg" padding={3} gap={1}>
  {#each [
    ["SPE source",".spe file","Structured natural language"],
    ["Parser","Lark","Syntax and indentation"],
    ["Abstract syntax tree","Python dataclasses","Structured representation"],
    ["Structural validator","Python","Scope and loop resolution"],
    ["Control-flow graph","Python","Branches and execution paths"],
    ["BPMN compiler","BPMN 2.0 XML","Standard process representation"],
    ["Automatic layout","BPMN DI","Node positions and edge routing"],
    ["Visualizer","bpmn-js","Interactive process diagram"]
  ] as item,i}
    <row align="center" gap={3}>
      <box width="32px" align="center">
        <text color="secondary" weight="medium">{String(i+1).padStart(2,"0")}</text>
      </box>
      <box flex={1} gap=0>
        **{item[0]}**
        <caption>{item[2]}</caption>
      </box>
      <caption>{item[1]}</caption>
    </row>
    {#if i<7}
      <box padding={{left:"9px"}}>
        <icon name="arrow-down" color="secondary" size="sm"/>
      </box>
    {/if}
  {/each}
</box>

## Intended visualizer

<box border radius="lg" clip={true} gap=0>
  <row background="surface-secondary" padding={2} align="center">
    <icon name="workflow"/>
    **SPE Studio**
    <spacer/>
    <caption>experimentation.spe</caption>
  </row>
  <divider/>
  <grid columns={2} gap={0}>
    <grid-item>
      <box padding={2} gap={2}>
        <caption>SOURCE</caption>
        <text size="xs" preserveWhitespace={true}>{`given an experiment budget

while experiments remain:
    run the experiment
    record the result

    if the experiment succeeded:
        return the findings

    revise the comparison`}</text>
      </box>
    </grid-item>
    <grid-item>
      <box border={{left:{size:1,color:"subtle"}}} padding={1} gap=1>
        <caption>PROCESS DIAGRAM</caption>
        <svg viewBox="0 0 220 335" width="100%">
          <defs>
            <marker id="spearr" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto"><path d="M0 0 L5 3 L0 6" fill="none" stroke="currentColor"/></marker>
          </defs>
          <circle cx="92" cy="17" r="10" stroke="currentColor" fill="none"/>
          <g stroke="currentColor" strokeWidth="1" fill="none" markerEnd="url(#spearr)">
            <path d="M92 27 V39"/>
            <path d="M92 89 V105"/>
            <path d="M92 137 V150"/>
            <path d="M92 182 V196"/>
            <path d="M92 246 V270"/>
            <path d="M92 302 V318 H13 V64 H57"/>
            <path d="M127 64 H185 V264"/>
            <path d="M127 221 H169 V274 H174"/>
          </g>
          <path d="M92 39 L127 64 L92 89 L57 64Z" fill="#eab308" fillOpacity=".08" stroke="currentColor"/>
          <text x="92" y="61" fontSize="8" textAnchor="middle" fill="currentColor">Experiments</text>
          <text x="92" y="71" fontSize="8" textAnchor="middle" fill="currentColor">remain?</text>
          {#each [{y:105,t:"Run experiment"},{y:150,t:"Record result"},{y:270,t:"Revise comparison"}] as n}
            <rect x="34" y={n.y} width="116" height="32" rx="5" stroke="currentColor" fill="#64748b" fillOpacity=".1"/>
            <text x="92" y={n.y+19} fontSize="9" fill="currentColor" textAnchor="middle">{n.t}</text>
          {/each}
          <path d="M92 196 L127 221 L92 246 L57 221Z" stroke="currentColor" fill="#eab308" fillOpacity=".08"/>
          <text x="92" y="218" textAnchor="middle" fontSize="8" fill="currentColor">Experiment</text>
          <text x="92" y="228" textAnchor="middle" fontSize="8" fill="currentColor">succeeded?</text>
          <circle cx="185" cy="275" r="11" stroke="currentColor" strokeWidth="2.5" fill="none"/>
          <text x="185" y="299" fontSize="8" textAnchor="middle" fill="currentColor">End</text>
          <g fill="currentColor" fontSize="8">
            <text x="98" y="99">Yes</text>
            <text x="140" y="59">No</text>
            <text x="133" y="216">Yes</text>
            <text x="98" y="259">No</text>
          </g>
        </svg>
      </box>
    </grid-item>
  </grid>
  <divider/>
  <row padding={2} align="center">
    <icon name="check-circle" color="success" size="sm"/>
    <caption>Valid procedure</caption>
    <spacer/>
    <caption>Export: BPMN · SVG</caption>
  </row>
</box>
<caption>Conceptual interface mockup, not an implemented application.</caption>

The only significant language-design decision I would resolve before implementation is **named loop references**. Everything else can remain exceptionally simple.

The proposed technology choices are defaults, not requirements you explicitly specified. In particular, Lark, Python, and bpmn-js can be replaced without affecting the language itself. The proposed grammar also needs implementation-level testing before being considered definitive.

