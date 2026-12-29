// The calls of adapters.mjs with a time limit of 5 seconds and 2 retries (or none, see RETRIES), set through the public options of each library.
// Usage: node explicit.mjs LIBRARY URL read|write FOLDER
// Command line and output are the same as in adapters.mjs. Where a library has no option for the limit or for the
// number of retries, that part is left out. See ../../data/explicit_node_notes.csv.
import fs from 'fs';
import {createRequire} from 'module';
import path from 'path';
import {pathToFileURL} from 'url';

const [, , library, url, operation, folder] = process.argv;
const write = operation === 'write';
const port = Number(url.split(':').pop());
const item = url + '/item';
const require = createRequire(path.join(folder, 'x.js'));
const variant = 0;
const LIMIT = 5000;  // milliseconds
const RETRIES = Number(process.env.RETRIES ?? 2);  // 0 in the second run

async function load(name) {
  try {
    return require(name);
  } catch (error) {
    // Packages that can only be imported: find the entry file in package.json.
    const home = path.join(folder, 'node_modules', name);
    const info = JSON.parse(fs.readFileSync(path.join(home, 'package.json')));
    let entry = info.exports?.['.'] ?? info.exports ?? info.main ?? 'index.js';
    while (typeof entry === 'object') {
      entry = Array.isArray(entry) ? entry[0] : entry.node ?? entry.import ?? entry.default ?? Object.values(entry)[0];
    }
    return import(pathToFileURL(path.join(home, entry)));
  }
}

function version() {
  const file = path.join(folder, 'node_modules', library, 'package.json');
  return JSON.parse(fs.readFileSync(file)).version.split('.').map(Number);
}

const quiet = {debug() {}, info() {}, log() {}, warn() {}, error() {}, trace() {}};
const main = module => module.default?.default ?? module.default ?? module;

const CALLS = {
  async '@discordjs/rest'(m) {
    const options = {timeout: LIMIT, retries: RETRIES};
    if (!RETRIES) options.rejectOnRateLimit = () => true;  // a 429 is not counted as a retry; this option ends the call instead
    const c = new m.REST(m.DefaultRestOptions?.version ? {api: url, version: '10', ...options} : {api: url, ...options}).setToken('x');
    write ? await c.post('/channels/1/messages', {body: {content: 'a'}}) : await c.get('/users/@me');
  },
  async '@google-cloud/bigquery'(m) {
    const {OAuth2Client, GoogleAuth} = require('google-auth-library');
    const client = new OAuth2Client();
    client.setCredentials({access_token: 'x', expiry_date: Date.now() + 3600000});
    const authClient = new GoogleAuth({projectId: 'p'});  // both versions accept only a GoogleAuth object
    authClient.cachedCredential = client;
    const c = new m.BigQuery({apiEndpoint: url, projectId: 'p', authClient, timeout: LIMIT, maxRetries: RETRIES,
      ...(!RETRIES && {autoRetry: false})});  // the documented switch; like maxRetries it does not reach the HTTP layer
    write ? await c.createDataset('d') : await c.getDatasets({autoPaginate: false});
  },
  async '@google-cloud/storage'(m) {
    const c = new m.Storage({apiEndpoint: url, projectId: 'p', useAuthWithCustomEndpoint: false,
      // maxRetries: 0 is read as "not set" (3), so retries are switched off with autoRetry.
      timeout: LIMIT, retryOptions: RETRIES ? {maxRetries: RETRIES} : {autoRetry: false}});
    write ? await c.createBucket('b') : await c.bucket('b').getMetadata();
  },
  async '@google/genai'(m) {
    // "attempts" includes the first call.
    const c = new m.GoogleGenAI({apiKey: 'x', httpOptions: {baseUrl: url, timeout: LIMIT, retryOptions: {attempts: RETRIES + 1}}});
    write ? await c.models.generateContent({model: 'm', contents: 'a'}) : await c.models.list();
  },
  async '@pinecone-database/pinecone'(m) {
    const c = new m.Pinecone({apiKey: 'x', controllerHostUrl: url, maxRetries: RETRIES});
    if (write) await c.createIndex({name: 'a', dimension: 2, metric: 'cosine', spec: {serverless: {cloud: 'aws', region: 'us-east-1'}}});
    else await c.listIndexes();
  },
  async '@upstash/redis'(m) {
    // 1.5 has no retries and ignores this. In 1.6 "retry: false" still makes two attempts, "retries: 0" makes one.
    const c = new m.Redis({url, token: 'x', retry: {retries: RETRIES}});
    write ? await c.incr('a') : await c.get('a');
  },
  async '@workos-inc/node'(m) {
    // 10.7 ignores maxRetries.
    const c = new m.WorkOS('x', {apiHostname: '127.0.0.1', port, https: false, timeout: LIMIT, maxRetries: RETRIES});
    write ? await c.organizations.createOrganization({name: 'a'}) : await c.organizations.listOrganizations();
  },
  async algoliasearch(m) {
    const hosts = [{url: '127.0.0.1:' + port, accept: 'readWrite', protocol: 'http'}];
    // "connect" is in fact the time until the response begins. 5.57 ignores maxRateLimitRetries.
    const c = m.algoliasearch('A', 'x', {hosts, timeouts: {connect: LIMIT, read: LIMIT, write: LIMIT}, maxRateLimitRetries: RETRIES});
    write ? await c.saveObject({indexName: 'a', body: {objectID: '1'}}) : await c.searchSingleIndex({indexName: 'a'});
  },
  async ethers(m) {
    const ethers = m.ethers ?? m;
    const network = ethers.Network.from(1);
    const request = new ethers.FetchRequest(url);
    request.timeout = LIMIT;
    request.setThrottleParams({maxAttempts: RETRIES + 1});  // counts all attempts
    const c = new ethers.JsonRpcProvider(request, network, {staticNetwork: network});
    write ? await c.send('eth_sendRawTransaction', ['0x1']) : await c.send('eth_blockNumber', []);
  },
  async jsforce(m) {
    // No options for the limit or the retries of a query.
    const J = m.Connection ? m : main(m);
    const c = new J.Connection({instanceUrl: url, accessToken: 'x'});
    write ? await c.sobject('A').create({Name: 'a'}) : await c.query('SELECT Id FROM A');
  },
  async ky(m) {
    const c = main(m);
    const options = {timeout: LIMIT, retry: {limit: RETRIES}};
    await (write ? c.post(item, {json: {a: 1}, ...options}) : c(item, options)).text();
  },
  async langfuse(m) {
    const c = new (m.Langfuse ?? main(m))({publicKey: 'x', secretKey: 'y', baseUrl: url,
      requestTimeout: LIMIT, fetchRetryCount: RETRIES});
    if (write) { c.trace({name: 'a'}); await c.flushAsync(); } else await c.fetchTraces();
  },
  async 'livekit-server-sdk'(m) {
    // No options for the limit or the retries.
    const c = new m.RoomServiceClient(url, 'key', 'secret');
    write ? await c.createRoom({name: 'a'}) : await c.listRooms();
  },
  async svix(m) {
    // 2.8 reads numRetries: 0 as "not set" (2); an empty schedule means no retries in both versions.
    const c = new m.Svix('x', {serverUrl: url, requestTimeout: LIMIT, ...(RETRIES ? {numRetries: RETRIES} : {retryScheduleInMs: []})});
    write ? await c.application.create({name: 'a'}) : await c.application.list();
  },
  async typesense(m) {
    // numRetries: 0 is read as "not set" (one retry for one node); there is no other option.
    const c = new (m.Client ?? main(m).Client)({nodes: [{host: '127.0.0.1', port, protocol: 'http'}], apiKey: 'x', logLevel: 'silent',
      connectionTimeoutSeconds: LIMIT / 1000, numRetries: RETRIES});
    write ? await c.collections('a').documents().create({a: 1}) : await c.collections('a').retrieve();
  },
  // Second round
  async '@amplitude/analytics-node'(m) {
    // No option for the limit. flushMaxRetries counts all attempts (0 would mean the default, 12).
    m.init('x', {serverUrl: url + '/2/httpapi', flushMaxRetries: RETRIES + 1});
    const r = await m.track('a', {}, {user_id: 'user-1'}).promise;
    if (r.code >= 300) throw new Error('code ' + r.code + ' ' + r.message);
  },
  async '@aws-sdk/client-dynamodb'(m) {
    // Without throwOnRequestTimeout a reached requestTimeout is only logged. maxAttempts counts all attempts.
    const c = new m.DynamoDBClient({region: 'us-east-1', endpoint: url, credentials: {accessKeyId: 'x', secretAccessKey: 'y'},
      requestHandler: {requestTimeout: LIMIT, throwOnRequestTimeout: true}, maxAttempts: RETRIES + 1});
    await c.send(write ? new m.PutItemCommand({TableName: 'a', Item: {a: {S: 'b'}}}) : new m.GetItemCommand({TableName: 'a', Key: {a: {S: 'b'}}}));
  },
  async '@azure/core-rest-pipeline'(m) {
    const client = m.createDefaultHttpClient();
    const request = m.createPipelineRequest({
      url: item, allowInsecureConnection: true, timeout: LIMIT,
      ...(write ? {method: 'POST', body: '{"a":1}', headers: m.createHttpHeaders({'content-type': 'application/json'})} : {}),
    });
    const r = await m.createPipelineFromOptions({retryOptions: {maxRetries: RETRIES}}).sendRequest(client, request);
    if (r.status >= 400) throw new Error('HTTP ' + r.status);
  },
  async '@azure/cosmos'(m) {
    const plain = version()[0] === 3 ? {agent: new (require('http').Agent)({keepAlive: true})} : {};
    // All three retry values are required by the types; the last two are the defaults.
    const c = new m.CosmosClient({...plain, endpoint: url, key: 'eA==', connectionPolicy: {enableEndpointDiscovery: false, requestTimeout: LIMIT,
      retryOptions: {maxRetryAttemptCount: RETRIES, fixedRetryIntervalInMilliseconds: 0, maxWaitTimeInSeconds: 30}}});
    write ? await c.databases.create({id: 'a'}) : await c.databases.readAll().fetchAll();
  },
  async '@azure/storage-blob'(m) {
    // maxTries counts all attempts. tryTimeoutInMs is only sent to the server as "?timeout=5"; the client does not measure it.
    const c = new m.BlobServiceClient(url + '/acc', undefined, {retryOptions: {tryTimeoutInMs: LIMIT, maxTries: RETRIES + 1}}).getContainerClient('c');
    write ? await c.getBlockBlobClient('b').upload('a', 1) : await c.getProperties();
  },
  async '@clickhouse/client'(m) {
    const c = m.createClient({host: url, request_timeout: LIMIT});  // no retries of failed requests
    if (write) await c.insert({table: 'a', values: [{a: 1}], format: 'JSONEachRow'});
    else await (await c.query({query: 'SELECT 1', format: 'JSON'})).text();
  },
  async '@elastic/elasticsearch'(m) {
    const c = new m.Client({node: url, requestTimeout: LIMIT, maxRetries: RETRIES});
    write ? await c.index({index: 'a', body: {a: 1}, document: {a: 1}}) : await c.get({index: 'a', id: '1'});
  },
  async '@hubspot/api-client'(m) {
    // No option for the limit. numberOfApiCallRetries counts all attempts.
    const c = new m.Client({accessToken: 'x', basePath: url, numberOfApiCallRetries: RETRIES + 1});
    if (write) await c.crm.contacts.basicApi.create({properties: {}, associations: []});
    else await c.crm.contacts.basicApi.getPage();
  },
  async '@kubernetes/client-node'(m) {
    // No options for the limit or the retries.
    const config = new m.KubeConfig();
    config.loadFromOptions({clusters: [{name: 'c', server: url, skipTLSVerify: true}], users: [{name: 'u'}],
      contexts: [{name: 'x', cluster: 'c', user: 'u'}], currentContext: 'x'});
    const c = config.makeApiClient(m.CoreV1Api);
    write ? await c.createNamespace({body: {metadata: {name: 'a'}}}) : await c.listNamespace();
  },
  async '@libsql/client'(m) {
    // No options for the limit or the retries.
    const c = m.createClient({url});
    await c.execute(write ? 'INSERT INTO a VALUES (1)' : 'SELECT 1');
  },
  async '@octokit/rest'(m) {
    // No retries. 19.0.4 uses the fetch of Node.js, which ignores the timeout.
    const c = new (m.Octokit ?? main(m))({baseUrl: url, log: quiet, request: {timeout: LIMIT}});
    write ? await c.request('POST /repos/a/b/issues', {title: 'a'}) : await c.request('GET /repos/a/b');
  },
  async '@openfga/sdk'(m) {
    const c = new m.OpenFgaClient({apiUrl: url, apiScheme: 'http', apiHost: '127.0.0.1:' + port, storeId: '01ARZ3NDEKTSV4RRFFQ69G5FAV',
      baseOptions: {timeout: LIMIT}, retryParams: m.GetDefaultRetryParams(RETRIES)});
    write ? await c.createStore({name: 'a'}) : await c.listStores();
  },
  async '@openrouter/sdk'(m) {
    // Retries can be limited by time or switched off, but not by number.
    const c = new m.OpenRouter({apiKey: 'x', serverURL: url, timeoutMs: LIMIT, ...(!RETRIES && {retryConfig: {strategy: 'none'}})});
    if (!write) return void await c.models.list();
    const chat = {model: 'm', messages: [{role: 'user', content: 'a'}]};
    await c.chat.send({chatGenerationParams: chat, chatRequest: chat});
  },
  async '@opentelemetry/exporter-metrics-otlp-http'(m) {
    const exporter = new m.OTLPMetricExporter({url: url + '/v1/metrics', timeoutMillis: LIMIT});  // for all attempts together
    const {resourceFromAttributes, Resource} = require('@opentelemetry/resources');
    const resource = resourceFromAttributes ? resourceFromAttributes({}) : new Resource({});
    const r = await new Promise(resolve => exporter.export({resource, scopeMetrics: []}, resolve));
    if (r.code) throw r.error ?? new Error('export failed');
  },
  async '@opentelemetry/exporter-trace-otlp-http'(m) {
    const sdk = require('@opentelemetry/sdk-trace-base');
    const spans = [];
    const holder = {export(s, done) { spans.push(...s); done({code: 0}); }, async shutdown() {}};
    const provider = new sdk.BasicTracerProvider({spanProcessors: [new sdk.SimpleSpanProcessor(holder)]});
    provider.getTracer('t').startSpan('a').end();
    await new Promise(resolve => setTimeout(resolve, 20));
    const exporter = new m.OTLPTraceExporter({url: url + '/v1/traces', timeoutMillis: LIMIT});  // for all attempts together
    const result = await new Promise(resolve => exporter.export(spans, resolve));
    if (result.code) throw result.error ?? new Error('export failed');
  },
  async '@sanity/client'(m) {
    const c = (m.createClient ?? main(m))({
      projectId: 'p', dataset: 'd', apiHost: url, useProjectHostname: false, apiVersion: '2021-03-25', useCdn: false, token: 'x',
      timeout: LIMIT, maxRetries: RETRIES,
    });
    write ? await c.create({_type: 'a'}) : await c.fetch('*');
  },
  async '@segment/analytics-node'(m) {
    const c = new m.Analytics({writeKey: 'x', host: url, httpRequestTimeout: LIMIT, maxRetries: RETRIES});
    const failed = [];
    c.on('error', error => failed.push(error));
    c.track({userId: 'a', event: 'b'});
    await c.closeAndFlush({timeout: 900000});
    if (failed.length) throw new Error(JSON.stringify(failed[0]).slice(0, 200));
  },
  async '@slack/web-api'(m) {
    const c = new m.WebClient('x', {slackApiUrl: url + '/', logLevel: 'error', timeout: LIMIT, retryConfig: {retries: RETRIES}});
    write ? await c.chat.postMessage({channel: 'a', text: 'b'}) : await c.conversations.list();
  },
  async '@slack/webhook'(m) {
    await new m.IncomingWebhook(url + '/hook', {timeout: LIMIT, retryConfig: {retries: RETRIES}}).send({text: 'a'});
  },
  async '@supabase/supabase-js'(m) {
    // 2.101 has no retries. 2.102 can switch them off, but has no option for their number.
    const table = m.createClient(url, 'x', {auth: {autoRefreshToken: false, persistSession: false}, db: {timeout: LIMIT}}).from('a');
    let request = write ? table.insert({a: 1}) : table.select();
    if (!RETRIES && request.retry) request = request.retry(false);
    const r = await request;
    if (r.error) throw new Error(JSON.stringify(r.error).slice(0, 200));
  },
  async '@vercel/blob'(m) {
    // No options for the limit or the retries.
    process.env.VERCEL_BLOB_API_URL = url;
    const token = 'vercel_blob_rw_x_y';
    write ? await m.put('a.txt', 'a', {access: 'public', token}) : await m.list({token});
  },
  async contentful(m) {
    const c = m.createClient({space: 's', accessToken: 'x', host: '127.0.0.1:' + port, insecure: true, logHandler() {},
      timeout: LIMIT, retryLimit: RETRIES, retryOnError: RETRIES > 0});  // 9.1.4 does not count a 429
    await c.getEntries();
  },
  async e2b(m) {
    process.env.E2B_API_URL = url;
    process.env.E2B_API_KEY = 'e2b_' + '0'.repeat(40);
    const options = {requestTimeoutMs: LIMIT, retries: RETRIES};
    if (write) return void await m.Sandbox.create(options);
    const list = await m.Sandbox.list(options);
    if (list.nextItems) await list.nextItems();
  },
  async 'exa-js'(m) { await new (m.Exa ?? main(m))('x', url).search('a'); },  // no options for the limit or the retries
  async 'graphql-request'(m) {
    // No retries. 2.0.0 hands the options to the fetch of Node.js, which ignores the timeout.
    await new m.GraphQLClient(url + '/graphql', {timeout: LIMIT}).request(write ? 'mutation { a }' : '{ a }');
  },
  async ioredis(m) {
    // socketTimeout is for one connection, commandTimeout would be for the whole command.
    const c = new (main(m))({port, socketTimeout: LIMIT, maxRetriesPerRequest: RETRIES});
    c.on('error', () => {});
    write ? await c.incr('a') : await c.get('a');
  },
  async langsmith(m) {
    const c = new m.Client({apiUrl: url, apiKey: 'x', timeout_ms: LIMIT, callerOptions: {maxRetries: RETRIES}});
    if (write) await c.createDataset('a');
    else for await (const _ of c.listDatasets()) break;
  },
  async 'mailgun.js'(m) {
    const c = new (main(m))(globalThis.FormData).client({username: 'api', key: 'x', url, timeout: LIMIT});  // no retries
    if (write) await c.messages.create('d', {from: 'a@example.com', to: 'b@example.com', subject: 'a', text: 'b'});
    else await c.domains.list();
  },
  async minio(m) {
    // No option for the limit. 8.0.4 has no retries and ignores the option.
    const c = new m.Client({endPoint: '127.0.0.1', port, useSSL: false, accessKey: 'x', secretKey: 'y', region: 'us-east-1',
      retryOptions: RETRIES ? {maximumRetryCount: RETRIES} : {disableRetry: true}});
    write ? await c.putObject('buc', 'k', 'a') : await c.statObject('buc', 'k');
  },
  async ofetch(m) {
    // These versions have no option for the limit.
    await (m.ofetch ?? m.$fetch)(item, {retry: RETRIES, ...(write && {method: 'POST', body: {a: 1}})});
  },
  async 'posthog-node'(m) {
    const c = new (m.PostHog ?? main(m))('x', {host: url, flushAt: 1, requestTimeout: LIMIT, fetchRetryCount: RETRIES,
      featureFlagsRequestTimeoutMs: LIMIT, featureFlagsRequestMaxRetries: RETRIES});
    if (write) { c.capture({distinctId: 'a', event: 'b'}); await c.shutdown(); }
    else await c.getAllFlags('a');
  },
  async postmark(m) {
    const c = new m.ServerClient('x', {requestHost: '127.0.0.1:' + port, useHttps: false, timeout: LIMIT / 1000});  // no retries
    write ? await c.sendEmail({From: 'a@example.com', To: 'b@example.com', TextBody: 'a'}) : await c.getServer();
  },
  async stripe(m) {
    const c = new (main(m))('x', {host: '127.0.0.1', port, protocol: 'http', timeout: LIMIT, maxNetworkRetries: RETRIES});
    write ? await c.customers.create({name: 'a'}) : await c.customers.list();
  },
};

setInterval(() => {}, 1000);  // a real service does not end while a call is open
process.on('unhandledRejection', () => {});
process.on('uncaughtException', () => {});
let start = Date.now();
let error = '';
try {
  const module = await load(library);
  start = Date.now();
  await CALLS[library](module);
} catch (problem) {
  error = `${problem?.constructor?.name ?? ''}: ${problem?.message ?? problem}`.slice(0, 300);
}
fs.writeSync(1, '\n@@' + JSON.stringify({start: start / 1000, seconds: (Date.now() - start) / 1000, error, variant}) + '\n');
process.exit(0);
