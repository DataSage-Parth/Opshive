# Native Meko integration experiment

## Stage 1: capability and retrieval validation

From the repository root, with the existing virtual environment:

```powershell
python -m pytest tests/ -q
python -m benchmarks.native_context
python -m benchmarks.native_context --discover
python -m benchmarks.native_context --live
```

The default command is offline. Discovery initializes an MCP session and lists tool schemas without intentionally searching or writing memories. The live command creates one synthetic conversation container and performs one context_search against the configured datapack. Use the dedicated synthetic datapack only. No Gemini generation or automatic repair occurs. Provider-side accounting may still apply.

The printed live summary reports recognized source counts, response field names, match quality and measured latency. Unknown fields are not treated as empty sources. A successful call does not prove relevance or recovery correctness.

## Competition evidence plan

1. Validate live schemas and source response shapes.
2. Add explicit synthetic conversation capture and decision rationale, with stable message seeds.
3. Record actual model token usage, not estimated or fabricated observations.
4. Publish sanitized, independently verified laboratory recovery artifacts.
5. Demonstrate retrieval by a distinct agent and compare first-time and repeated incidents.
6. Evaluate native self-learning using observed weak searches and real context improvements.

No stage after stage 1 is claimed implemented by this experiment. The existing memory policy and allowlisted repair gates remain unchanged. Keep live evaluation data separate from training fixtures and avoid sending secrets or personal data.

Official reference: https://docs.mekodata.ai/reference/mcp-server/

Meko Cloud free-tier search and conversation allowances are lifetime limits; verify remaining quota before expanding the experiment.
