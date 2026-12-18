# Policy Answer Checker

A small, dependency-free baseline for checking an AI support answer against a policy document. It splits the answer into sentence-like claims and marks each one as:

- `supported` — its main terms are covered by a reference sentence
- `not_supported` — the policy does not cover enough of the claim
- `contradicted` — the closest policy statement conflicts on a number or negation

The checker is intentionally deterministic and inspectable. It uses word overlap, a small amount of word normalization, and simple checks for conflicting numbers/negation; it does not call an API.

## Run it

Python 3.10+ is enough. No install step is needed.

```sh
python3 checker.py examples/reference.txt examples/mixed_answer.txt
```

For JSON suitable for another program:

```sh
python3 checker.py --json examples/reference.txt examples/mixed_answer.txt
```

## Test it

```sh
python3 -m unittest discover -s tests -v
```

The three authored examples are in `examples/`:

| Example | What it demonstrates |
| --- | --- |
| `supported_answer.txt` | Two claims directly supported by the policy |
| `unsupported_answer.txt` | A claim the policy never makes |
| `mixed_answer.txt` | One supported claim and one invented fee |

## Python function

```python
from checker import check_answer

verdicts = check_answer(reference_text, answer_text)
for verdict in verdicts:
    print(verdict.claim, verdict.verdict, verdict.evidence)
```

Each result is a `ClaimVerdict` with `claim`, `verdict`, `evidence`, `score`, and `reason` fields.

## Limitations / what I would change

This is a word-matching baseline, so it can miss paraphrases (for example, "a month" versus "30 days") and can be fooled by claims that reuse policy words while changing their meaning. It also only considers one reference sentence at a time. Given more time, I would add a local semantic model or carefully reviewed retrieval step, compare a claim with combinations of relevant policy sections, and add a separate check for required policy facts that an answer omitted.
# policy-answer-checker
