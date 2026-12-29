"""Write the limits into one tree: edit.py PROJECT ROOT (inside the container)."""
import sys
from pathlib import Path
E = {
"azure-database": [("lib/cosmos-db/cosmos-db-core.module.ts",
  [("@Global()\n@Module({})\nexport class AzureCosmosDbCoreModule",
    "/** Limits of one request to the database. The retry options only apply to \"too many requests\" (429). */\nconst connectionPolicy = {\n  requestTimeout: 5000,\n  retryOptions: { maxRetryAttemptCount: 2, fixedRetryIntervalInMilliseconds: 0, maxWaitTimeInSeconds: 30 },\n};\n\n@Global()\n@Module({})\nexport class AzureCosmosDbCoreModule"),
   ("new CosmosClient(cosmosDbOptions)", "new CosmosClient({ connectionPolicy, ...cosmosDbOptions })"),
   ("new CosmosClient(cosmosOptions)", "new CosmosClient({ connectionPolicy, ...cosmosOptions })")])],
"agenthub": [("src_ts/src/google_official/client.ts",
  [("      { signal: options.signal },\n    );\n\n    for await (const event of stream)",
    "      { signal: options.signal, timeout: 5_000, maxRetries: 0 },\n    );\n\n    for await (const event of stream)")])],
"skrun": [("packages/api/src/ratelimit/select.ts",
  [("    const redis = new Redis({ url, token });",
    "    const redis = new Redis({\n      url,\n      token,\n      retry: { retries: 0 },\n      signal: () => AbortSignal.timeout(5_000),\n    });")])],
"nexus-agents": [("packages/nexus-agents/src/adapters/gemini-adapter.ts",
  [("    this.client = new GoogleGenAI({ apiKey: config.apiKey });",
    "    this.client = new GoogleGenAI({\n      apiKey: config.apiKey,\n      httpOptions: { timeout: 5_000, retryOptions: { attempts: 1 } },\n    });")])],
"apify-mcp-server": [("src/utils/apify_docs.ts",
  [("algoliasearch(appId, apiKey);",
    "algoliasearch(appId, apiKey, {\n            timeouts: { connect: 2_000, read: 5_000, write: 5_000 },\n        });")])],
"docs-mcp-server": [("src/store/DocumentManagementClient.ts",
  [("      links: [httpBatchLink({ url: this.baseUrl })],",
    "      links: [\n        httpBatchLink({\n          url: this.baseUrl,\n          fetch: (url, options) =>\n            fetch(url, { ...options, signal: AbortSignal.timeout(5_000) } as RequestInit),\n        }),\n      ],")])],
}
name, root = sys.argv[1], Path(sys.argv[2])
for file, changes in E[name]:
    p = root / file
    t = p.read_text()
    for a, b in changes:
        assert t.count(a) == 1, (file, a, t.count(a))
        t = t.replace(a, b)
    p.write_text(t)
