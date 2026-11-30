# Repo Readiness Agent

A small release assistant for [Cortensor Hackathon #5](https://dorahacks.io/hackathon/2418/detail). It uses the OpenMinion 0.1 Python SDK to run one read-only repository inspection tool and a real model to explain the result. The tool checks whether a README, license, test file, and GitHub Actions workflow exist. It reports both the raw evidence and the model's summary so reviewers can compare them.

**Scope:** `READY` means all four file categories were found. It does **not** mean tests or CI passed, or that the repository is secure or ready to ship.

## Setup

Python 3.11 or newer is required.
The dependency is pinned to the tested OpenMinion source commit because the 0.1.24 source version used here was not yet published on PyPI when this submission was prepared.

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
```

Configure an OpenMinion model provider. The SDK's [provider examples](https://github.com/openminion/openminion/tree/main/examples/providers) describe supported providers. For a local OpenAI-compatible router, copy `config.real.json`, adjust the endpoint and model, and set the API key environment variable named by `api_key_env`. Never put the key in a config file or commit it.
`config.echo.json` is only a local SDK smoke-test example; it is not a real-model demo configuration.

## Run

```bash
OPENMINION_CONFIG=config.real.json python agent.py examples/incomplete-repo
```

Or pass any OpenMinion config with `--config` and point at another local repository:

```bash
python agent.py /path/to/repository --config /path/to/openminion-config.json
```

The checked path is resolved before the run. The tool reads **file names and metadata only**; it does not read source contents. Symlinks are ignored. The model is forced to call the tool, and the program fails if no tool call occurs. A fresh OpenMinion session is used for each run. The raw JSON is printed before model analysis.

`example-output.txt` is the captured output of a real model-backed run against the included incomplete example. It should report a present README and missing license, tests, and CI. The `examples/incomplete-repo` fixture is deliberately incomplete. An actual run against the OpenMinion source repository also found all four categories, but did not execute its tests or CI.

## Tests

```bash
python -m unittest discover -s tests -v
```

The four tests cover a complete repository, missing components, symlink rejection, and an invalid path. They do not require a model account. The real model run was tested with OpenMinion 0.1.24 on Python 3.12.16 using an OpenAI-compatible local router and the `Otak-Rem-2` model. The router is a development dependency; others may use any OpenMinion-compatible provider.

To rebuild the captioned demo from `example-output.txt`, install `demo/requirements.txt` and run `python demo/build_demo.py`. The video is a replay of captured output from a real model run, not a continuous screen recording.

## OpenMinion building blocks tested

| Block | Use | Observation |
| --- | --- | --- |
| `Agent` | Runs the model-backed report | Returned a summary for both complete and incomplete examples. |
| `@tool` | Exposes deterministic repository inspection | Tool returned bounded file names and a four-check verdict. |
| `forced_tools` | Requires inspection before summary | The inspected tool ran in both recorded real-model examples. |
| `session_id` | Isolates each run | A new ID is generated on every invocation. |
| Provider configuration | Selects an OpenAI-compatible router | Local router and model worked with OpenMinion 0.1.24. |

## What we learned

- The SDK made a one-tool workflow concise; `@tool` and `Agent` were enough for a useful first version.
- Early model-only inspection gave an incomplete answer about CI. The improved version uses a deterministic tool and prints raw evidence. **Product suggestion:** make tool execution and citations to tool results prominent in SDK examples, especially when a model is asked for a verdict.
- `forced_tools` was useful for this case. **Product suggestion:** document a short, explicit pattern for detecting a required tool that did not execute and for failing the application run.
- Presence checks are a starting point only. A future version could execute tests in a sandbox and query CI status, but that would require a clearer trust and permission model. This submission does not claim those checks.

No reproducible OpenMinion product bug is claimed. The earlier incomplete CI answer was an application design problem, not a verified SDK defect.

## Limitations and dependencies

The checker recognizes conventional top-level README and license names, test files directly under `tests/`, and YAML workflows under `.github/workflows/`. It may miss unusual layouts. The file list is capped at ten names per category. Its provider and model are external dependencies; no keys or private repository contents are included in this project. The model summary is advisory; use the printed JSON as the source of truth.

## Demo

A short captioned video is provided with the submission. It displays a captured real model-backed run and labels its limits. The raw run output is also in `example-output.txt` for exact comparison.

## License

MIT; see [LICENSE](LICENSE).
