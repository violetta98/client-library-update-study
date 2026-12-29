"""Collect what a software engineer could have read about each release that changed the behaviour.

For the exact release of every change, and for one control (the release just before it), save: the text of the
GitHub release, the lines added to change logs, commit titles, and added lines about retries or time limits in the
documentation and in the code. Nothing is judged here.
Usage: python3 collect_notes.py LANGUAGE     Input: ../data/LANGUAGE_exact.csv     Output: ../data/notes_LANGUAGE.jsonl
Finished releases are skipped, so the script can be started again.
"""
import csv
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPOS = Path("/tmp/notes_repos")
LOG = re.compile(r"(^|/)[^/]*(change[-_]?s?(log)?|history|news|release[-_]?notes?|releases|whats[-_]?new|upgrad\w*|migrat\w*)[^/]*(\.(md|rst|txt|asciidoc|adoc|mdx|yml|yaml|json))?$|(^|/)(changes?|changelog\.d|\.changeset)/", re.I)
DOC = re.compile(r"\.(md|rst|txt|asciidoc|adoc|mdx)$", re.I)
CODE = re.compile(r"\.(py|js|mjs|cjs|ts|java|kt|go)$")
TEST = re.compile(r"(^|/)(tests?|__tests__|testing|spec|examples?|samples?|vendor|dist)(/|$)|_test\.|\.(test|spec)\.|(^|/)test_", re.I)
WORDS = re.compile(r"retr(y|ies|ied|ying)|attempt|back[-_ ]?off|time[-_ ]?out|deadline|keep[-_ ]?alive", re.I)
LIMIT = 1_000_000  # the longest notes have several hundred thousand characters
# Repositories that the registry does not name, or where the older releases were made.
OTHER = {
    "storage3": "supabase/storage-py", "supabase-functions": "supabase/functions-py",
    "exa-py": "exa-labs/exa-py", "postgrest": "supabase/postgrest-py", "gaxios": "googleapis/gaxios", "@netlify/blobs": "netlify/blobs", "web3": "ethereum/web3.py", "voyageai": "voyage-ai/voyageai-python", "databricks-sdk": "databricks/databricks-sdk-py", "kubernetes-asyncio": "tomplus/kubernetes_asyncio",
    "google-cloud-storage": "googleapis/python-storage", "google-cloud-bigquery": "googleapis/python-bigquery", "langsmith": "langchain-ai/langsmith-sdk",
    "microsoft-kiota-http": "microsoft/kiota-python", "@google-cloud/storage": "googleapis/nodejs-storage", "@google-cloud/bigquery": "googleapis/nodejs-bigquery",
    "org.apache.cxf:cxf-rt-rs-client": "apache/cxf", "org.apache.solr:solr-solrj": "apache/solr", "org.keycloak:keycloak-admin-client": "keycloak/keycloak",
    "com.alibaba:dashscope-sdk-java": "dashscope/dashscope-sdk-java", "code.gitea.io/sdk/gitea": "https://gitea.com/gitea/go-sdk",
    **{f"software.amazon.awssdk:{name}": "aws/aws-sdk-java-v2" for name in ("s3", "sqs", "ses", "dynamodb", "sns")},
}
# Tags with the right number that belong to another package of the same repository (found with check_tags.py).
FOREIGN = {("langsmith", "0.2.3", "langchain-ai/langsmith-sdk"), ("com.google.cloud:google-cloud-bigquery", "2.68.0", "googleapis/google-cloud-java"),
           ("storage3", "0.5.0", "supabase/supabase-py"), ("storage3", "0.5.1", "supabase/supabase-py"), ("storage3", "0.5.2", "supabase/supabase-py"),
           ("storage3", "0.5.3", "supabase/supabase-py"), ("supabase-functions", "0.4.7", "supabase/supabase-py"),
           ("supabase-functions", "0.5.0", "supabase/supabase-py")}


def get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "research-fetch/1.0"})
    for _ in range(40):
        try:
            with urllib.request.urlopen(request, timeout=60) as reply:
                return reply.read().decode(errors="replace")
        except urllib.error.HTTPError as error:
            if error.code not in (403, 429) or "api.github.com" not in url:
                return None  # 404: this release has no page
            reset = int(error.headers.get("X-RateLimit-Reset") or time.time() + 120)
            time.sleep(max(5, min(reset - time.time() + 5, 3700)))
        except OSError:
            time.sleep(10)
    return None


def number(version):
    return tuple(int(x) for x in re.findall(r"\d+", version)[:4])


def stable(version):
    return re.fullmatch(r"v?\d+(\.\d+){1,3}([.-](final|release|post\d+|jre\d*))?(\+incompatible)?", version, re.I)


def registry(language, library):
    """Repository address and all stable versions."""
    if language == "python":
        data = json.loads(get(f"https://pypi.org/pypi/{library}/json"))
        urls = " ".join([data["info"].get("home_page") or "", *(data["info"].get("project_urls") or {}).values()])
        versions = data["releases"]
    elif language == "node":
        data = json.loads(get("https://registry.npmjs.org/" + library.replace("/", "%2f")))
        repository = data.get("repository") or {}
        urls = (repository if isinstance(repository, str) else repository.get("url", "")) + " " + str(data.get("homepage"))
        versions = data["versions"]
    elif language == "java":
        group, name = library.split(":")
        base = f"https://repo1.maven.org/maven2/{group.replace('.', '/')}/{name}/"
        versions = re.findall(r"<version>([^<]+)</version>", get(base + "maven-metadata.xml"))
        last = max(filter(stable, versions), key=number)
        urls, pom = "", get(f"{base}{last}/{name}-{last}.pom") or ""
        for _ in range(4):  # the address may be given only in a parent file
            urls += " ".join(re.findall(r"<(?:url|connection)>([^<]+)<", pom)) + " "
            parent = re.search(r"<parent>(.*?)</parent>", pom, re.S)
            if "github.com" in urls or not parent:
                break
            g, a, v = (re.search(rf"<{t}>([^<]+)<", parent[1])[1].strip() for t in ("groupId", "artifactId", "version"))
            pom = get(f"https://repo1.maven.org/maven2/{g.replace('.', '/')}/{a}/{v}/{a}-{v}.pom") or ""
    else:
        module = re.sub(r"=.*", "", library)
        urls, versions = module, (get(f"https://proxy.golang.org/{re.sub('[A-Z]', lambda m: '!' + m[0].lower(), module)}/@v/list") or "").split()
        if not module.startswith("github.com/"):
            urls = get(f"https://{module}?go-get=1") or ""
    match = re.search(r"github\.com[/:]([\w.-]+/[\w.-]+?)(?:\.git)?(?=[/\s\"'#?<]|$)", urls)
    return (match[1] if match else None), sorted(filter(stable, versions), key=number)


def release_text(repository, tag, tags, texts):
    """Text of a GitHub release. One request can list 100 releases, so small repositories are read as a list."""
    if len(tags) < 500 and not texts:
        for page in range(1, len(tags) // 100 + 2):
            part = json.loads(get(f"https://api.github.com/repos/{repository}/releases?per_page=100&page={page}") or "[]")
            texts.update({r["tag_name"]: r.get("body") or "" for r in part})
            if len(part) < 100:
                break
        texts.setdefault("", "")
    if len(tags) < 500:
        return texts.get(tag)
    page = get(f"https://api.github.com/repos/{repository}/releases/tags/{tag}")
    return (json.loads(page).get("body") or "") if page else None


def git(repo, *command):
    return subprocess.run(["git", "-C", str(repo), *command], capture_output=True, text=True, errors="replace", timeout=900).stdout


def clone(repository):
    """Name, local folder, tags, and an empty store for the release texts."""
    repo = REPOS / re.sub(r"\W+", "_", repository)
    if not repo.exists():
        address = repository if "://" in repository else f"https://github.com/{repository}"
        subprocess.run(["git", "clone", "-q", "--bare", "--filter=blob:none", address, str(repo)],
                       env={"PATH": "/usr/bin:/bin", "GIT_TERMINAL_PROMPT": "0"}, timeout=1800)
    return repository, repo, git(repo, "tag").splitlines(), {}


def find_tag(tags, library, version):
    """The tag of this version; in a repository with many packages, the one that names the package."""
    plain = re.escape(version.lstrip("v").replace("+incompatible", "")).replace(r"\.post", r"\.?post")
    fitting = [t for t in tags if re.search(rf"(^|[^\d.]){plain}(\.final|\.release)?$", t, re.I)]
    words = [w for w in re.split(r"[^a-z0-9]+", library.lower()) if w not in ("com", "org", "io", "github", "go", "v2", "v7", "v9")]
    named = [t for t in fitting if re.search(r"[a-z]{3}", re.sub(r"(?i)release|version|final|post\d+", "", t))]
    if library == "pinecone":  # tags pinecone-client-v... belong to an old name of the package and are younger
        named = []
        fitting = [t for t in fitting if "client" not in t]
    if named:
        best = max(named, key=lambda t: (sum(w in t.lower() for w in words), -len(t)))
        last = re.split(r"[/:]", re.sub(r"/v\d+$", "", library))[-1].lower()
        prefix = re.split(r"\d", best.lower())[0]
        known = [w for w in re.findall(r"[a-z]{3,}", prefix) if w not in ("release", "releases", "version", "rel")]
        if re.sub(r"[^a-z0-9]", "", last) in re.sub(r"[^a-z0-9]", "", best.lower()) or known and all(w in library.lower() or w == "lucene" for w in known):
            return best
    simple = [t for t in fitting if t not in named]
    return min(simple, key=len) if simple else None


def package_folder(repo, tag, library, language):
    """The folder of the package in a repository with many packages, or everything."""
    name = re.split(r"[/:]", re.sub(r"/v\d+$", "", library))[-1]
    names = git(repo, "ls-tree", "-r", "--name-only", tag).splitlines()
    manifest = {"python": r"(setup\.py|pyproject\.toml)", "node": r"package\.json", "java": r"(pom\.xml|build\.gradle(\.kts)?)", "go": r"go\.mod"}[language]
    prefix = "(google-cloud-)?" if "google" in library else ""
    if name == "keycloak-admin-client":  # the JavaScript client has the same name
        names = [n for n in names if not n.startswith("js/")]
    folders = [n.rsplit("/", 1)[0] for n in names if re.search(rf"(^|/){prefix}{re.escape(name)}/{manifest}$", n)]
    if not folders and language == "go" and library.count("/") > 2:
        inner = re.sub(r"/v\d+$", "", "/".join(library.split("/")[3:]))
        folders = [inner] if any(n.startswith(inner + "/") for n in names) else []
    packages = sum(bool(re.search(rf"(^|/){manifest}$", n)) for n in names)
    many = 25 if language == "java" else 1  # a small Java repository is one library in several modules
    return min(folders, key=len) if folders and packages > many else ""


def added(repo, old, new, folder):
    logs, docs, code, name = [], [], [], ""
    where = [folder] if folder else ["."]
    changed = git(repo, "diff", "--name-only", old, new).splitlines()
    top = [n for n in changed if LOG.search(n) and "/" not in n]  # a common change log lies in the root
    text = git(repo, "diff", "-U0", "--no-color", old, new, "--", *where, *top)
    for line in text.splitlines():
        if line.startswith("+++ "):
            name = line[6:]
        elif line.startswith("+") and name and not TEST.search(name):
            line = line[1:].strip()[:400]
            if LOG.search(name) and not CODE.search(name):
                logs.append(line)
            elif WORDS.search(line):
                (docs if DOC.search(name) else code if CODE.search(name) else []).append(f"{name}: {line}")
    commits = git(repo, "log", "--format=%s", f"{old}..{new}", "--", *where).splitlines()
    return {"change_log": "\n".join(filter(None, logs))[:LIMIT], "docs": docs[:80], "code": code[:120], "commits": commits[:400]}


def main():
    language = sys.argv[1]
    releases = {}
    for row in csv.DictReader(open(HERE.parent / f"data/{language}_exact.csv")):
        if row["still_open"] == "0":
            releases.setdefault(row["library"], set()).add((row["last_old"], row["first_new"]))
    out = HERE.parent / f"data/notes_{language}.jsonl"
    done = {(r["library"], r["new"], r["kind"]) for r in map(json.loads, out.read_text().splitlines())} if out.exists() else set()
    REPOS.mkdir(exist_ok=True)
    for library, pairs in sorted(releases.items()):
        if all((library, new, kind) in done for _, new in pairs for kind in ("change", "control")):
            continue
        try:
            repository, versions = registry(language, library)
        except (TypeError, ValueError, AttributeError) as error:
            print(library, "registry:", error, flush=True)
            continue
        sources = [clone(name) for name in dict.fromkeys((repository, OTHER.get(library))) if name]
        for old, new in sorted(pairs):
            before = [v for v in versions if number(v) < number(old)]
            for kind, a, b in (("change", old, new), ("control", before[-1] if before else None, old)):
                if (library, new, kind) in done or a is None:
                    continue
                record = {"library": library, "kind": kind, "new": new, "from": a, "to": b}
                found = [(name, repo, tags, texts, *(None if (library, v, name) in FOREIGN else find_tag(tags, library, v) for v in (a, b))) for name, repo, tags, texts in sources]
                if found:
                    name, repo, tags, texts, tag_a, tag_b = max(found, key=lambda f: bool(f[4]) + bool(f[5]))
                    record.update(repository=name, tag_from=tag_a, tag_to=tag_b)
                    if tag_b and "://" not in name:
                        text = release_text(name, tag_b, tags, texts)
                        record["release_text"] = text and text[:LIMIT]
                    if tag_a and tag_b:
                        try:
                            folder = package_folder(repo, tag_b, library, language)
                            record.update(folder=folder, **added(repo, tag_a, tag_b, folder))
                        except subprocess.TimeoutExpired:
                            record["error"] = "time limit"
                with out.open("a") as file:
                    file.write(json.dumps(record) + "\n")
        tags = [len(s[2]) for s in sources]
        print(library, repository, len(pairs), "releases, tags", tags, flush=True)


if __name__ == "__main__":
    main()
