# ModelManager example

Run from the workspace root with:

```sh
uv run --package models python packages/models/examples/example.py
```

The manager loads `.env.dev` by default. Set `BASIDEX_ENV_FILE` to use a
different dotenv file. The example demonstrates a direct LLM call, query
embedding, and an agent with a small local tool.