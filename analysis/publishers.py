"""Who decides how a library behaves? Libraries of one publisher often share code or a common decision.

The list below joins the libraries of one company or project across languages; clients written by the community stay on their own.
It was written by hand from the owners of the repositories and of the package names. Every other library is its own publisher.
Usage: python3 publishers.py     Output: ../data/publishers.csv and the shares when whole publishers are drawn again
"""
import collections
import csv
import re

PUBLISHERS = {
    "Amazon": r"botocore|aws|amazon", "Microsoft": r"azure|microsoft|msgraph|typed-rest-client",
    "Google": r"google|gaxios|teeny-request|googleapis", "Elastic": r"elastic", "OpenTelemetry": r"opentelemetry",
    "Anthropic": r"anthropic", "OpenAI": r"^openai$|com\.openai|github\.com/openai/", "Stripe": r"stripe", "Svix": r"svix",
    "Twilio": r"twilio|sendgrid|segment", "Slack": r"slack-sdk|@slack/|com\.slack", "Sentry": r"sentry", "Mistral": r"mistralai",
    "E2B": r"^e2b$", "LangChain": r"langsmith|langgraph", "PostHog": r"posthog", "Mixpanel": r"mixpanel", "Datadog": r"datadog",
    "ElevenLabs": r"elevenlabs", "Pinecone": r"pinecone", "Exa": r"^exa-", "Firecrawl": r"firecrawl", "WorkOS": r"workos",
    "Supabase": r"supabase|^postgrest$|^storage3$", "HubSpot": r"hubspot", "MinIO": r"minio",
    "Redis": r"^redis$|ioredis|jedis|lettuce|go-redis", "Meilisearch": r"meilisearch", "InfluxData": r"influxdb",
    "ClickHouse": r"clickhouse", "Snowflake": r"snowflake", "Docker": r"^docker$|github\.com/docker/",
    "Kubernetes": r"^kubernetes$|@kubernetes/|io\.kubernetes|k8s\.io", "Bugsnag": r"bugsnag", "Cloudflare": r"cloudflare",
    "LiveKit": r"livekit", "Groq": r"^groq", "Ollama": r"^ollama$|github\.com/ollama", "Hugging Face": r"huggingface|gradio",
    "HashiCorp": r"hashicorp", "Alibaba": r"alibaba|aliyun", "Qiniu": r"qiniu", "Tencent": r"tencent", "Resend": r"^resend$",
    "OpenSearch": r"opensearch", "Databricks": r"databricks|mlflow", "Vercel": r"@vercel/", "Okta": r"auth0|openfga",
    "Oracle": r"^oci$|oci-go-sdk", "Mailgun": r"mailgun", "LangChain4j": r"langchain4j", "Contentful": r"contentful",
}


def publisher(language, library):
    if library.endswith("snowplow-tracker"):
        return library
    for name, pattern in PUBLISHERS.items():
        if re.search(pattern, library):
            return name
    return f"{language} {library}"


def join(groups):
    """{(language, library): (hits, all)} as {publisher: [hits, all]}"""
    joined = collections.defaultdict(lambda: [0, 0])
    for (language, library), (hits, total) in groups.items():
        joined[publisher(language, library)][0] += hits
        joined[publisher(language, library)][1] += total
    return joined


def main():
    import resample
    updates = resample.changed_updates()
    with open("../data/publishers.csv", "w", newline="") as f:
        table = csv.writer(f)
        table.writerow(("publisher", "language", "library", "changed", "updates"))
        table.writerows(sorted((publisher(*key), *key, *counts) for key, counts in updates.items()))
    for name, groups in (("changed updates", updates), ("cases named in the notes", resample.named_cases())):
        joined = join(groups)
        largest = max(joined, key=lambda p: joined[p][0 if name.startswith("changed") else 1])
        rest = [c for p, c in joined.items() if p != largest]
        print(name, len(joined), "publishers, interval %.3f - %.3f" % resample.interval(list(joined.values())),
              "| without", largest, joined[largest], "%.3f, %.3f - %.3f" % (sum(a for a, _ in rest) / sum(n for _, n in rest), *resample.interval(rest)))


if __name__ == "__main__":
    main()
