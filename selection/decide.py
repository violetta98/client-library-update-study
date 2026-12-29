"""Record the manual selection decisions (rules 4-6) with one reason per package."""
import csv
import sys

sys.path.insert(0, "../harness")
from adapters import OPERATIONS

PILOT = set("""requests urllib3 httpx aiohttp openai anthropic groq cohere mistralai stripe slack-sdk elasticsearch
opensearch-py botocore pygithub python-gitlab hvac kubernetes docker qdrant-client meilisearch influxdb-client
huggingface-hub google-cloud-storage azure-storage-blob datadog redis notion-client""".split())

REASONS = {
    "rule 6: wrapper of a pilot or selected library": """boto3 s3transfer aiobotocore s3fs litellm awscli awswrangler
        redshift-connector pyathena watchtower supabase elastic-transport pandas-gbq sqlalchemy-bigquery dbt-bigquery adlfs
        langchain-google-vertexai langchain-aws openai-agents instructor bedrock-agentcore google-cloud-aiplatform
        apache-airflow-providers-slack apache-airflow-providers-cncf-kubernetes dagster-aws databricks-agents
        aws-encryption-sdk azure-mgmt-core google-api-core google-cloud-core google-auth-httplib2 blobfile strands-agents
        pydantic-ai-slim pydantic-ai-harness dspy langchain-core langchain-community langchain-classic llama-index-core
        daytona aws-xray-sdk""",
    "rule 4: application, framework, or developer tool": """mcp jupyter-client ipykernel dulwich modal poetry pip-audit
        testcontainers fastapi-cloud-cli jupyter-server terminado jupyterlab jupyterlab-server notebook dbt-common spacy dbt-core
        mlflow semgrep papermill weasel markitdown streamlit sphinx wandb great-expectations ray mkdocs-material swebench twine
        mini-swe-agent locust google-adk harbor browser-harness flower prefect dash cookiecutter aws-sam-translator
        django-oauth-toolkit dlt docling-core diffusers gradio webdriver-manager pyhanko schemathesis bokeh checkov
        ultralytics bc-detect-secrets livekit-agents policy-sentry dagster-cloud-cli cloudsplaining docling-slim mitmproxy
        distributed openapi-python-client acryl-datahub kfp gguf rapidocr mistral-common fastembed trafilatura""",
    "rule 4: helper without its own service call": """types-requests responses moto respx cachecontrol requests-cache
        requests-aws4auth google-auth-oauthlib pydata-google-auth aiohttp-socks aioresponses safehttpx httpx-ws
        microsoft-kiota-authentication-azure pyhanko-certvalidator prance social-auth-core courlan htmldate
        genai-prices azure-monitor-opentelemetry logfire-sdk""",
    "rule 4: service address is fixed or needs HTTPS": """msal azure-identity azure-keyvault-secrets azure-keyvault-keys
        azure-keyvault-certificates azure-search-documents azure-monitor-query azure-batch azure-ai-projects tldextract
        tiktoken youtube-transcript-api yfinance edge-tts fastapi-sso geoip2 auth0-python firebase-admin
        cloud-sql-python-connector azure-kusto-data pywebpush""",
    "not plain HTTP request and response": """realtime azure-servicebus azure-eventhub gremlinpython cdp-use
        launchdarkly-eventsource databricks-sql-connector clickhouse-connect a2a-sdk""",
    "eligible, no adapter built": """langfuse apprise dagster-graphql braintrust daytona-api-client daytona-api-client-async
        daytona-toolbox-api-client daytona-toolbox-api-client-async daytona-analytics-api-client
        daytona-analytics-api-client-async lance-namespace-urllib3-client browser-use-sdk kestra""",
}
# Candidates named before the screening script existed. The dependency filter misses them: three use sockets
# directly, and sendgrid depends on its own small HTTP package.
ADDED = ["httplib2", "tornado", "pycurl", "sendgrid"]


def main():
    reason_of = {name: reason for reason, names in REASONS.items() for name in names.split()}
    counts = {}
    with open("../data/screening_auto.csv") as f, open("../data/screening_manual.csv", "w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["rank", "package", "decision", "reason", "summary"])
        for row in csv.DictReader(f):
            name = row["package"]
            if row["decision"] != "manual" and name not in ADDED:
                continue
            if name in OPERATIONS:
                decision, reason = "selected", "added by hand: missed by the dependency filter" if name in ADDED else ""
            elif name in PILOT:
                decision, reason = "pilot", ""
            elif name in reason_of:
                decision, reason = "excluded", reason_of[name]
            elif "grpcio" in row["network"].split():
                decision, reason = "excluded", "not plain HTTP: gRPC"
            else:
                decision, reason = "UNDECIDED", ""
                print("undecided:", name)
            counts[decision, reason] = counts.get((decision, reason), 0) + 1
            writer.writerow([row["rank"], name, decision, reason, row["summary"]])
    for key, count in sorted(counts.items()):
        print(count, *key)
    ranked = {r["package"] for r in csv.DictReader(open("../data/screening_auto.csv"))}
    print("selected but not in ranks 1-2000 or renamed:", sorted(set(OPERATIONS) - ranked))


if __name__ == "__main__":
    main()
