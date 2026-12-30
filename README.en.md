# Cautela

*[Leia em português](README.md)*

An investment agent that **does not recommend**. It answers with a measured number, cites the source
and ends by stating the limitation. When it has no number, it says it does not know.

The name is a Portuguese market term (a *cautela* is a share certificate), and the word also means
caution, which is what the system does.

```
python -m cautela.interface.cli
python -m cautela.interface.cli "o desempenho passado de um fundo de ações prediz o futuro?"
```

The question above, in Portuguese, asks whether the past performance of an equity fund predicts its
future.

## The premise

An assistant that talks about money carries a risk the others do not: a made-up number in an
authoritative tone. One that gets an exam date wrong gets in a student's way; one that gets a fund's
return wrong, or makes one up, leads someone to a decision about their money.

Hence the three rules that do not depend on the model cooperating:

**Do not recommend.** Investment recommendation in Brazil is regulated by the CVM (the Brazilian
securities commission) and requires a certified analyst. The rule is not about style, it is about not
practicing someone else's profession. The auditor blocks "buy", "sell", "I recommend" and "it is
worth investing", in Portuguese.

**Do not cite a number that did not come from the collection.** Every answer is checked against the
numbers that were given to the model. A number that is in the answer and was not in the context did
not come from the data, it came from the model, and the answer is replaced.

**Always state the limit.** A fact with no limitation does not enter the collection.

An instruction in a prompt is a request, not a guarantee. What guarantees it is code that reads the
output and rejects it.

## Where the numbers come from

No number is typed by hand. The collection is built by reading the JSON artifacts of the experiments
in the neighboring projects:

| Project | Artifact read | What goes in |
|---|---|---|
| Prumo | `prumo/resultados/persistencia.json` | persistence of fund performance, by portfolio class |
| Prumo | `prumo/resultados/taxa.json` | coverage of the management fee data |
| Anteparo | `credito-ifrs9/resultados/cartao_do_modelo.json` | sensitivity of the credit provision to the assumption |
| Decurso | `decurso/resultados/duracao.json` | duration of lawsuits, with the base and the scope |
| Verbete | `verbete/resultados/treino.json` | classification of regulatory text |
| Trato | `trato/resultados/cartao_do_dado.json` | measured effect of contact on renegotiation |

There are 17 facts in total, from six loaders.

This has a practical consequence: **if the experiment is redone and the result changes, the agent
starts answering with the new number without anyone editing text.** It has already happened in another
project of the same family: the base grew from 2,648 to 4,118 lawsuits and one finding was no longer
significant. A handwritten collection would keep stating the dead finding.

When the artifact is not there, that project's facts simply do not go in, and the agent refuses the
question. Lack of data is not permission to have an opinion.

## The graph

```
retrieve  ->  write  ->  audit  ->  deliver or replace
```

Built with LangGraph. The reason it is a graph and not a straight-line function is that the refusal
path is a real path, with its own exit, and not an `if` hidden in the middle of the writing step.
Drawn this way, you can look at it and answer "how can this agent refuse?" without reading all the
code, which is the question an auditor asks.

The audit node always runs, even when the model was not called.

## Operating modes

| Mode | When | What changes |
|---|---|---|
| Gemini | `GEMINI_API_KEY` is set | the model writes the prose around the fact |
| Local | no key, no network | the fact is transcribed the way it was measured |

The number is the same in both. The only difference is the text around it. Local mode is not a patch,
it is planned degradation: classroom demos fail and free-tier quotas run out.

## Observability

Two destinations through the same port, because they answer different questions:

**Langfuse** is specific to LLMs. It keeps the input, output and verdict of each step, and is used to
open **one** run and understand why it turned out that way. The run appears as an `agent` with three
spans inside: retrieve, write and audit.

**Datadog LLM Observability** is the overall view: how many runs, how long, how many refusals, and it
is where the alert fires when the refusal rate shifts to a new level.

The most valuable field in both is the auditor's verdict: it turns "the agent answered strangely"
into a count of how many answers were blocked and why.

Configuration, in a local `.env` that does not go to the repository:

```
LANGFUSE_PUBLIC_KEY=...
LANGFUSE_SECRET_KEY=...
LANGFUSE_HOST=https://us.cloud.langfuse.com

DD_LLMOBS_ENABLED=1
DD_LLMOBS_ML_APP=cautela
DD_API_KEY=...
```

No credential passes through the code: both SDKs read their own variables, and the project only checks
whether they exist.

Without a key, tracing turns off and the agent runs the same way. A telemetry failure never takes down
the answer of the person who asked, and each exporter is isolated from the other.

To check that the trace really arrived: `python scripts/conferir_rastro.py`.

### The defect this script found

The first version of the exporter called `start_span`, which is the method name in version 3 of the
Langfuse SDK. In version 4 it is called `start_observation`. The `try` around it, which exists so that
telemetry does not take down an answer, swallowed the `AttributeError`: the agent answered normally and
**nothing was recorded**.

It is the most dangerous failure mode in observability, and the only way to catch it is to read the
data back. That is why the script exists.

A second lesson from the same episode: after the fix, the query kept returning empty for a few minutes.
Ingestion has a delay, and an empty result right after a run does not prove that nothing was sent, it
proves that nothing has arrived yet.

The third one is the subtlest: the script started listing the observations correctly, with name, type
and time, and **every generation appeared without a model and without tokens**. The easy conclusion was
that the attributes were not being uploaded. That was not it. Version 2 of the API returns groups of
fields, the default is `core,basic`, and input, output, model, tokens and cost are left out. They come
back absent, not null. The data had been there from the start; it was the check that did not ask for it.

It is the same mistake as the other two times with the sign flipped. Before, the tool said everything
was fine and it was not; now it said data was missing and it was not. In both cases the cause is the
same: trusting the verification tool without verifying the tool.

## A defect the system found by itself

In the first run against the real artifacts, the agent **refused its own transcription**. The fact
carries the confidence interval written as `IC 95%`, local mode repeated the whole fact, and the
auditor treated the `95%` as a number made up by the model.

The fix was to correct the definition, not to loosen the rule: what counts is the number that was
**given to the model**, and the confidence interval was in the context. The case became a test.

## Running

```
python -m venv .venv
.venv\Scripts\pip install -e ".[dev]"
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
```

34 tests, none of them touching the network.
