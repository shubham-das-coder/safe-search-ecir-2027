# Hugging Face models

Use the same E5-small revision for cohort selection across all runs. Record immutable commit IDs in configurations/default.json for repeat runs. The first run resolves main and records encoder commits in result configurations.

| Stage | Hugging Face identifier | Use |
| --- | --- | --- |
| Preliminary | [intfloat/e5-small-v2](https://huggingface.co/intfloat/e5-small-v2) | Question similarity and lightweight dense retrieval |
| Main comparison | [intfloat/e5-base-v2](https://huggingface.co/intfloat/e5-base-v2) | Dense retrieval and RRF with BM25 |

BM25 runs locally. RRF combines ranked lists. Neither needs a generative model.

## Optional LLM follow-up

| Size | Hugging Face identifier |
| --- | --- |
| Small | [Qwen/Qwen2.5-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct) |
| Mid | [Qwen/Qwen2.5-7B-Instruct](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct) |
| Large | [Qwen/Qwen2.5-32B-Instruct](https://huggingface.co/Qwen/Qwen2.5-32B-Instruct) |

Start with the small model if testing standalone rewrites later. Give each model only the current question and preceding questions. Freeze the prompt, revision, decoding settings and token budget. Have reviewers check meaning preservation before comparing retrieval. These are optional research suggestions and are outside the automated baseline runs.
