# Third-party content

Each exercise folder (`wordy/`, `affine-cipher/`; and `pov/`, `rest-api/` for the hard extension, amendment A4) holds files copied unchanged from the Aider polyglot benchmark,
https://github.com/Aider-AI/polyglot-benchmark, commit 7e0611e77b54e2dea774cdc0aa00cf9f7ed6144f, directory
`python/exercises/practice/<exercise>/`. The mapping is:

- `<module>.py` (stub) and `<module>_test.py` (official tests): copied byte for byte.
- `reference_example.py`: `.meta/example.py`, copied byte for byte.
- `instructions.md`: `.docs/instructions.md` followed by `.docs/instructions.append.md`, joined by one blank line.

That repository states: "All exercise content is copyright © Exercism. These exercises are used in accordance with
Exercism's open source licenses." The Exercism Python track (https://github.com/exercism/python) is published under
the MIT License.

The official tests are hidden from the models: they see only their output, through run_tests, at most twice.
`reference_example.py` is used only to validate the grader before any paid run and is never shown to the models.
