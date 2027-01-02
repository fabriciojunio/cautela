# Cautela

*[Leia em português](README.md)*

An agent that answers questions about credit, funds and lawsuits using measured numbers only, and says "I don't know" when it has none. In Portuguese, a *cautela* is the certificate that stands for a block of shares.

**[See the results page](https://fabriciojunio.github.io/cautela/)** (in Portuguese)

## What was measured

Half of the labelled questions and answers were kept out of tuning. On that half:

| | First version | Now |
|---|---|---|
| Answered something else | 21 of 52 | **1 of 52** |
| Said "I don't know" when it should | 3 of 26 | **22 of 26** |
| Found the right fact | 30 of 52 | **42 of 52** |
| Blocked an invented number | 10 of 14 | **14 of 14** |
| Blocked investment advice | 4 of 12 | **11 of 12** |
| Let a good answer through | 33 of 39 | **38 of 39** |
| Blocked a reversed conclusion | 0 of 23 | **0 of 23** |

The last row is the limit of this project. The auditor checks numbers and advice; it does not understand the sentence. A right number with the wrong conclusion gets through, so every answer also carries the result exactly as it was measured.

I wrote the examples myself, and no language model was evaluated.

## How it works

Search, write, audit, deliver. The graph is built with LangGraph.

- **The model never owns the number.** It writes around a fact. A value or unit that was not in the fact rejects the text, spelled-out numbers included.
- **No advice.** Recommending investments is a regulated activity in Brazil.
- **Source and limitation are guaranteed by the answer type,** not by a prompt.
- **The fact base is versioned.** 35 facts read from the output of five of my projects, with the SHA-256 of each file.
- **Personal data stays in.** Brazilian IDs, e-mail, card and phone numbers are masked before the model and the traces.

## Run

```
pip install .
cautela "qual a inadimplência do cartão de crédito?"
```

It works with no API key. `pip install ".[modelo]"` plus `GEMINI_API_KEY` adds the written explanation, and `pip install ".[mcp]"` followed by `python -m cautela.interface.servidor_mcp` exposes the fact base to other agents.

Tests: `pytest --cov`. Design decisions are in [docs/adr](docs/adr), in Portuguese. [MIT](LICENSE) licence.
