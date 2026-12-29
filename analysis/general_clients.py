"""Share of changed updates with and without general HTTP clients, which belong to no single service.

Usage: python general_clients.py [FOLDER OF THE PAPER]
"""
import csv
import sys
from pathlib import Path

from summary import wilson

GENERAL = {
    "python": "aiohttp azure-core httplib2 httpx microsoft-kiota-http pycurl requests urllib3",
    "node": "@apollo/client @azure/core-rest-pipeline @hapi/wreck @trpc/client @urql/core axios cross-fetch gaxios got graphql-request jayson ky make-fetch-happen minipass-fetch needle node-fetch "
            "node-fetch-native ofetch openapi-fetch superagent teeny-request typed-rest-client undici",
    "java": "com.azure:azure-core-http-netty com.google.http-client:google-http-client com.konghq:unirest-java-core com.squareup.okhttp3:okhttp "
            "io.github.openfeign:feign-core io.ktor:ktor-client-cio-jvm io.micronaut:micronaut-http-client io.projectreactor.netty:reactor-netty io.vertx:vertx-web-client org.apache.cxf:cxf-rt-rs-client "
            "org.apache.httpcomponents.client5:httpclient5 org.asynchttpclient:async-http-client org.eclipse.jetty:jetty-client "
            "org.glassfish.jersey.core:jersey-client org.jboss.resteasy:resteasy-client org.springframework:spring-web",
    "go": "github.com/Azure/azure-sdk-for-go/sdk/azcore github.com/go-resty/resty/v2 github.com/hashicorp/go-retryablehttp github.com/hasura/go-graphql-client github.com/imroc/req github.com/valyala/fasthttp",
}
rows = list(csv.DictReader(open(Path(__file__).parent.parent / "data/publishers.csv")))
known = {(r["language"], r["library"]) for r in rows}
wrong = [(l, n) for l, names in GENERAL.items() for n in names.split() if (l, n) not in known]
if wrong:
    print("not in the study:", wrong)
numbers = {}
for name, wanted in (("nGeneral", True), ("nService", False)):
    part = [r for r in rows if (r["library"] in GENERAL[r["language"]].split()) == wanted]
    changed, updates = (sum(int(r[k]) for r in part) for k in ("changed", "updates"))
    low, high = wilson(changed, updates)
    print(f"{name}: {len(part)} libraries, {sum(int(r['changed']) > 0 for r in part)} changed, {changed} of {updates} updates, {100 * changed / updates:.1f}% ({100 * low:.1f}-{100 * high:.1f})")
    numbers |= {name: len(part), name + "Pct": f"{100 * changed / updates:.1f}", name + "Changed": changed, name + "Updates": f"{updates:,}"}
if len(sys.argv) > 1:
    (Path(sys.argv[1]) / "numbers_general.tex").write_text("% Written by analysis/general_clients.py\n" + "".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in numbers.items()))
