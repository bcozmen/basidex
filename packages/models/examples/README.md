# ModelManager example

From the workspace root, run:

```sh
uv run --package models python packages/models/examples/example.py
```

The example calls the configured chat and embedding services, then creates a LangChain agent with a small local demo tool. It loads `.env.dev` by default; set `BASIDEX_ENV_FILE` to use another dotenv file. See the [Models package README](../README.md) for required configuration and implementation details.