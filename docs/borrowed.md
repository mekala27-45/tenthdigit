> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# Borrowed files and patterns

Every file or pattern taken from another repository, with the commit read, its licence and what
changed. Licence notices are kept in NOTICE.

## Readback

github.com/mekala27-45/readback at 9902448, Apache 2.0. My own earlier project. Ported with their
tests, not rewritten.

| Tenthdigit path | Readback path | What changed |
|---|---|---|
| packages/core/src/tenthdigit_core/model.py | packages/core/src/readback_core/model.py | names only |
| packages/core/src/tenthdigit_core/hashing.py | packages/core/src/readback_core/hashing.py | names only |
| packages/core/src/tenthdigit_core/formats.py | packages/core/src/readback_core/formats.py | housing and flight formats left out; days0 added |
| packages/core/src/tenthdigit_core/manifest.py | packages/core/src/readback_core/manifest.py | figures left out; sources are Tenthdigit sources; a table cannot be written twice |
| packages/core/src/tenthdigit_core/statements.py | packages/core/src/readback_core/statements.py | the Tenthdigit statement, the importer name, the simulated label, the advice refusal |
| packages/render/src/tenthdigit_render/render.py | packages/render/src/readback_render/render.py | figure helpers left out; done and open items read the done.items table; importer and simulated label added |
| packages/render/src/tenthdigit_render/targets.py | packages/render/src/readback_render/targets.py | names only |
| scripts/_files.py | scripts/_files.py | unchanged |
| scripts/check_no_em_dash.py | scripts/check_no_em_dash.py | unchanged |
| scripts/check_vocabulary.py | scripts/check_vocabulary.py | marketing list extended from SPEC section 24; a second list of loaded policy words; docs/SPEC.md excluded |
| scripts/check_statement.py | scripts/check_statement.py | Tenthdigit documents and globs |
| scripts/scan_for_planted_identifiers.py | scripts/scan_for_planted_identifiers.py | housing columns and headers left out; tax identifier pattern added; author address allowed only in docs/SPEC.md |
| scripts/check_published_numbers.py | scripts/check_published_numbers.py | names only |
| tests/gates/test_text_gates.py | tests/gates/test_text_gates.py | cases for loaded words, the spec exclusion, the tax identifier pattern and the author address |
| tests/render/test_claim_gate.py | tests/render/test_claim_gate.py | Tenthdigit sources |
| packages/tracing/src/tenthdigit_tracing/__init__.py | packages/tracing/src/readback_tracing/__init__.py | names; the agent span is the desk run; the gate span is the verifier span |
| packages/providers/src/tenthdigit_providers/registry.py | packages/providers/src/readback_providers/registry.py | names; the terms field covers public data and the simulated importer |
| packages/providers/src/tenthdigit_providers/router.py | packages/providers/src/readback_providers/router.py | unchanged but for names |
| packages/providers/src/tenthdigit_providers/ledger.py | packages/providers/src/readback_providers/ledger.py | unchanged but for names |
| packages/providers/src/tenthdigit_providers/cassettes.py | packages/providers/src/readback_providers/cassettes.py | names and environment variables |
| packages/providers/src/tenthdigit_providers/models.py | packages/providers/src/readback_providers/models.py | Sambanova and Ollama left out; typed chat model returns |
| providers/registry.yaml | providers/registry.yaml | Gemini, Groq and OpenRouter kept, with Tenthdigit budgets and pinned models |
| tests/providers/test_providers.py | tests/providers/test_providers.py | the provider list; the structured answer uses a local schema |
| tests/fakes.py | tests/fakes.py | unchanged |
| packages/core/src/tenthdigit_core/paths.py | packages/core/src/readback_core/paths.py | the root is found by AGENTS.md; only the folders Tenthdigit has |

## Skill eval tiers

The tier layout of awesome-llm-apps agent_skills/evals at 6927eee (Apache 2.0) shaped
packages/skills: a skill is checked first without a model and then on its behavior. No code was
copied. Tenthdigit adds grounding against the schedule text as the first tier and reads every
expected answer from the schedule, not from a model.

## BoardUI

github.com/BoardUI/boardui, read at c87984b, MIT. Installed with its command line tool, kept as
shipped under web/components/application, web/components/base, web/components/foundations,
web/hooks, web/utils and web/styles (globals.css, theme.css, typography.css). Free items only. The
dashboard sidebar is installed but not rendered (see DECISIONS.md).

## Reference repositories read, not yet copied

| Repository | Commit | Licence | Used for |
|---|---|---|---|
| github.com/Shubhamsaboo/awesome-llm-apps | 6927eee | Apache 2.0 | patterns for the canvas agent, release radar, typed RAG, corrective RAG, multi MCP router, skill evals |
| github.com/BoardUI/boardui | c87984b | MIT | the free component catalog and chat |
| github.com/mekala27-45/goodhart | 16ab70d | his own | the Kaggle run pattern for free GPU jobs |
| github.com/mekala27-45/hardcase | 7e4fa66 | his own | hard negative mining for the retriever |
