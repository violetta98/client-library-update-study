// One read and one write per library, using its public API and default settings.
// Usage: node adapters.mjs LIBRARY URL read|write FOLDER
import fs from 'fs';
import {createRequire} from 'module';
import path from 'path';
import {pathToFileURL} from 'url';

const [, , library, url, operation, folder] = process.argv;
const write = operation === 'write';
const port = Number(url.split(':').pop());
const item = url + '/item';
const JSON_POST = {method: 'POST', body: '{"a":1}', headers: {'content-type': 'application/json'}};
const CHAT = {model: 'm', messages: [{role: 'user', content: 'a'}]};
const require = createRequire(path.join(folder, 'x.js'));
let variant = 0;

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

const main = module => module.default?.default ?? module.default ?? module;

// The public interface of some libraries was renamed. Use the first form that exists and remember which one.
function choose(...forms) {
  variant = forms.findIndex(form => form !== undefined);
  if (variant < 0) throw new Error('no known interface');
  return forms[variant];
}

async function finish(response) {
  await response.text();
  if (response.status >= 400) throw new Error('HTTP ' + response.status);
}

// Wait for a function of the form (error, response) and fail on an HTTP error.
function callback(call) {
  return new Promise((resolve, reject) => call((error, response) => {
    if (error) reject(error);
    else if (response?.statusCode >= 400) reject(new Error('HTTP ' + response.statusCode));
    else resolve(response);
  }));
}

const quiet = {debug() {}, info() {}, log() {}, warn() {}, error() {}, trace() {}};

const CALLS = {
  // HTTP clients
  async axios(m) { const c = main(m); write ? await c.post(item, {a: 1}) : await c.get(item); },
  async got(m) { const c = m.got ?? main(m); write ? await c.post(item, {json: {a: 1}}) : await c(item); },
  async ky(m) { const c = main(m); await (write ? c.post(item, {json: {a: 1}}) : c(item)).text(); },
  async 'node-fetch'(m) { await finish(await main(m)(item, write ? JSON_POST : {})); },
  async 'cross-fetch'(m) { await finish(await main(m)(item, write ? JSON_POST : {})); },
  async undici(m) {
    const r = await m.request(item, write ? JSON_POST : {});
    await r.body.text();
    if (r.statusCode >= 400) throw new Error('HTTP ' + r.statusCode);
  },
  async ofetch(m) { await (m.ofetch ?? m.$fetch)(item, write ? {method: 'POST', body: {a: 1}} : {}); },
  async superagent(m) { const c = main(m); write ? await c.post(item).send({a: 1}) : await c.get(item); },
  async needle(m) {
    const r = await (write ? m('post', item, {a: 1}, {json: true}) : m('get', item));
    if (r.statusCode >= 400) throw new Error('HTTP ' + r.statusCode);
  },
  async gaxios(m) { await m.request(write ? {url: item, method: 'POST', data: {a: 1}} : {url: item}); },
  async 'make-fetch-happen'(m) { await finish(await main(m)(item, write ? JSON_POST : {})); },
  async 'graphql-request'(m) {
    await new m.GraphQLClient(url + '/graphql').request(write ? 'mutation { a }' : '{ a }');
  },
  async '@azure/core-rest-pipeline'(m) {
    const client = m.createDefaultHttpClient();
    const request = m.createPipelineRequest({
      url: item, allowInsecureConnection: true,
      ...(write ? {method: 'POST', body: '{"a":1}', headers: m.createHttpHeaders({'content-type': 'application/json'})} : {}),
    });
    const r = await m.createPipelineFromOptions({}).sendRequest(client, request);
    if (r.status >= 400) throw new Error('HTTP ' + r.status);
  },
  // AI services
  async openai(m) {
    const c = new (m.OpenAI ?? main(m))({apiKey: 'x', baseURL: url});
    write ? await c.chat.completions.create(CHAT) : await c.models.list();
  },
  async 'groq-sdk'(m) {
    const c = new (m.Groq ?? main(m))({apiKey: 'x', baseURL: url});
    write ? await c.chat.completions.create(CHAT) : await c.models.list();
  },
  async '@anthropic-ai/sdk'(m) {
    const c = new (m.Anthropic ?? main(m))({apiKey: 'x', baseURL: url});
    write ? await c.messages.create({...CHAT, max_tokens: 1}) : await c.models.list();
  },
  async '@mistralai/mistralai'(m) {
    const C = m.Mistral ?? main(m);
    const c = m.Mistral ? new C({apiKey: 'x', serverURL: url}) : new C('x', url);
    if (write) await choose(c.chat.complete && (() => c.chat.complete(CHAT)), () => c.chat(CHAT))();
    else await choose(c.models?.list && (() => c.models.list()), () => c.listModels())();
  },
  async '@google/genai'(m) {
    const c = new m.GoogleGenAI({apiKey: 'x', httpOptions: {baseUrl: url}});
    write ? await c.models.generateContent({model: 'm', contents: 'a'}) : await c.models.list();
  },
  async langsmith(m) {
    const c = new m.Client({apiUrl: url, apiKey: 'x'});
    if (write) await c.createDataset('a');
    else for await (const _ of c.listDatasets()) break;
  },
  async langfuse(m) {
    const c = new (m.Langfuse ?? main(m))({publicKey: 'x', secretKey: 'y', baseUrl: url});
    if (write) { c.trace({name: 'a'}); await c.flushAsync(); } else await choose(c.fetchTraces && (() => c.fetchTraces()), () => c.getTraces())();
  },
  // SaaS
  async stripe(m) {
    const S = main(m);
    let c;
    try { c = new S('x', {host: '127.0.0.1', port, protocol: 'http'}); }
    catch { c = new S('x'); c.setHost('127.0.0.1', port, 'http'); variant = 1; }
    write ? await c.customers.create({name: 'a'}) : await c.customers.list();
  },
  async '@slack/web-api'(m) {
    const c = new m.WebClient('x', {slackApiUrl: url + '/', logLevel: 'error'});
    write ? await c.chat.postMessage({channel: 'a', text: 'b'}) : await c.conversations.list();
  },
  async '@octokit/rest'(m) {
    const c = new (m.Octokit ?? main(m))({baseUrl: url, log: quiet});
    write ? await c.request('POST /repos/a/b/issues', {title: 'a'}) : await c.request('GET /repos/a/b');
  },
  async '@notionhq/client'(m) {
    const c = new m.Client({auth: 'x', baseUrl: url, logLevel: 'error'});
    write ? await c.pages.create({parent: {page_id: 'a'}, properties: {}}) : await c.users.list({});
  },
  async contentful(m) {
    const c = m.createClient({space: 's', accessToken: 'x', host: '127.0.0.1:' + port, insecure: true, logHandler() {}});
    await c.getEntries();
  },
  async twilio(m) {
    // The address is fixed in the library, so requests are redirected by its own HTTP client class.
    const T = main(m);
    const Base = require('twilio/lib/base/RequestClient');
    const C = Base.default ?? Base;
    class Local extends C {
      request(options) { return super.request({...options, uri: options.uri.replace(/^https:\/\/[^/]+/, url)}); }
    }
    const c = T('AC' + '0'.repeat(32), 'x', {httpClient: new Local()});
    write ? await c.messages.create({to: '+1', from: '+2', body: 'a'}) : await c.messages.list({limit: 1});
  },
  async '@sendgrid/mail'(m) {
    const {Client} = require('@sendgrid/client');
    const client = new Client();
    client.setApiKey('SG.x');
    client.setDefaultRequest('baseUrl', url + '/');
    const c = new m.MailService();
    c.setClient(client);
    await c.send({to: 'a@example.com', from: 'b@example.com', subject: 'a', text: 'b'});
  },
  async resend(m) {
    process.env.RESEND_BASE_URL = url;
    const c = new m.Resend('re_x');
    const r = write ? await c.emails.send({from: 'a@example.com', to: 'b@example.com', subject: 'a', html: 'b'})
      : await c.domains.list();
    if (r.error) throw new Error(JSON.stringify(r.error));
  },
  async 'posthog-node'(m) {
    const C = m.PostHog ?? main(m);
    const c = new C('x', {host: url, flushAt: 1});
    if (write) { c.capture({distinctId: 'a', event: 'b'}); await choose(c.shutdown && (() => c.shutdown()), () => c.shutdownAsync())(); }
    else await c.getAllFlags('a');
  },
  async algoliasearch(m) {
    const hosts = [{url: '127.0.0.1:' + port, accept: 'readWrite', protocol: 'http'}];
    if (m.algoliasearch) {
      const c = m.algoliasearch('A', 'x', {hosts});
      write ? await c.saveObject({indexName: 'a', body: {objectID: '1'}}) : await c.searchSingleIndex({indexName: 'a'});
    } else {
      variant = 1;
      const index = main(m)('A', 'x', {hosts}).initIndex('a');
      write ? await index.saveObject({objectID: '1'}) : await index.search('');
    }
  },
  async '@hubspot/api-client'(m) {
    const c = new m.Client({accessToken: 'x', basePath: url});
    if (write) await c.crm.contacts.basicApi.create({properties: {}, associations: []});
    else await c.crm.contacts.basicApi.getPage();
  },
  async '@linear/sdk'(m) {
    const c = new m.LinearClient({apiKey: 'x', apiUrl: url + '/graphql'});
    write ? await c.client.rawRequest('mutation { a }') : await c.client.rawRequest('{ a }');
  },
  async svix(m) {
    const c = new m.Svix('x', {serverUrl: url});
    write ? await c.application.create({name: 'a'}) : await c.application.list();
  },
  async jsforce(m) {
    const J = m.Connection ? m : main(m);
    const c = new J.Connection({instanceUrl: url, accessToken: 'x'});
    write ? await c.sobject('A').create({Name: 'a'}) : await c.query('SELECT Id FROM A');
  },
  async postmark(m) {
    const c = new m.ServerClient('x', {requestHost: '127.0.0.1:' + port, useHttps: false});
    write ? await c.sendEmail({From: 'a@example.com', To: 'b@example.com', TextBody: 'a'}) : await c.getServer();
  },
  async '@workos-inc/node'(m) {
    const c = new m.WorkOS('x', {apiHostname: '127.0.0.1', port, https: false});
    write ? await c.organizations.createOrganization({name: 'a'}) : await c.organizations.listOrganizations();
  },
  async '@sanity/client'(m) {
    const c = (m.createClient ?? main(m))({
      projectId: 'p', dataset: 'd', apiHost: url, useProjectHostname: false, apiVersion: '2021-03-25', useCdn: false, token: 'x',
    });
    write ? await c.create({_type: 'a'}) : await c.fetch('*');
  },
  async '@datadog/datadog-api-client'(m) {
    const {client, v1} = m;
    const c = client.createConfiguration({authMethods: {apiKeyAuth: 'x', appKeyAuth: 'y'},
      baseServer: new client.BaseServerConfiguration(url, {})});
    if (write) await new v1.EventsApi(c).createEvent({body: {title: 'a', text: 'b'}});
    else await new v1.MonitorsApi(c).listMonitors();
  },
  async '@discordjs/rest'(m) {
    const c = new m.REST(m.DefaultRestOptions?.version ? {api: url, version: '10'} : {api: url}).setToken('x');
    write ? await c.post('/channels/1/messages', {body: {content: 'a'}}) : await c.get('/users/@me');
  },
  async googleapis(m) {
    const c = m.google.drive({version: 'v3', auth: 'x', rootUrl: url + '/'});
    write ? await c.files.create({requestBody: {name: 'a'}}) : await c.files.list();
  },
  // Cloud, storage and data services
  async '@aws-sdk/client-sqs'(m) {
    const c = new m.SQSClient({region: 'us-east-1', endpoint: url, credentials: {accessKeyId: 'x', secretAccessKey: 'y'}});
    await c.send(write ? new m.SendMessageCommand({QueueUrl: url + '/q', MessageBody: 'a'}) : new m.ListQueuesCommand({}));
  },
  async '@aws-sdk/client-s3'(m) {
    const c = new m.S3Client({region: 'us-east-1', endpoint: url, forcePathStyle: true,
      credentials: {accessKeyId: 'x', secretAccessKey: 'y'}});
    await c.send(write ? new m.PutObjectCommand({Bucket: 'b', Key: 'k', Body: 'a'}) : new m.HeadObjectCommand({Bucket: 'b', Key: 'k'}));
  },
  async 'aws-sdk'(m) {
    const c = new m.SQS({region: 'us-east-1', endpoint: url, accessKeyId: 'x', secretAccessKey: 'y'});
    write ? await c.sendMessage({QueueUrl: url + '/q', MessageBody: 'a'}).promise() : await c.listQueues().promise();
  },
  async '@google-cloud/storage'(m) {
    const options = {apiEndpoint: url, projectId: 'p', useAuthWithCustomEndpoint: false};
    if (version()[0] >= 9) {  // always asks for credentials
      variant = 1;
      options.authClient = new (require('google-auth-library').OAuth2Client)();
      options.authClient.setCredentials({access_token: 'x', expiry_date: Date.now() + 3600000});
    }
    const c = new m.Storage(options);
    write ? await c.createBucket('b') : await c.bucket('b').getMetadata();
  },
  async '@azure/storage-blob'(m) {
    const c = new m.BlobServiceClient(url + '/acc').getContainerClient('c');
    write ? await c.getBlockBlobClient('b').upload('a', 1) : await c.getProperties();
  },
  async '@vercel/blob'(m) {
    process.env.VERCEL_BLOB_API_URL = url;
    const token = 'vercel_blob_rw_x_y';
    write ? await m.put('a.txt', 'a', {access: 'public', token}) : await m.list({token});
  },
  async '@supabase/supabase-js'(m) {
    const table = m.createClient(url, 'x', {auth: {autoRefreshToken: false, persistSession: false}}).from('a');
    const r = write ? await table.insert({a: 1}) : await table.select();
    if (r.error) throw new Error(JSON.stringify(r.error).slice(0, 200));
  },
  async '@elastic/elasticsearch'(m) {
    const c = new m.Client({node: url});
    const type = version()[0] < 7 ? {type: '_doc'} : {};  // required before 7.0
    write ? await c.index({index: 'a', body: {a: 1}, document: {a: 1}, ...type}) : await c.get({index: 'a', id: '1', ...type});
  },
  async '@opensearch-project/opensearch'(m) {
    const c = new m.Client({node: url});
    write ? await c.index({index: 'a', body: {a: 1}}) : await c.get({index: 'a', id: '1'});
  },
  async meilisearch(m) {
    const c = new (m.MeiliSearch ?? m.Meilisearch ?? main(m))({host: url, apiKey: 'x'});
    write ? await c.createIndex('a') : await c.getVersion();
  },
  async '@clickhouse/client'(m) {
    const c = m.createClient({host: url});
    if (write) await c.insert({table: 'a', values: [{a: 1}], format: 'JSONEachRow'});
    else await (await c.query({query: 'SELECT 1', format: 'JSON'})).text();
  },
  async '@upstash/redis'(m) {
    const c = new m.Redis({url, token: 'x'});
    write ? await c.incr('a') : await c.get('a');
  },
  async '@libsql/client'(m) {
    const c = m.createClient({url});
    await c.execute(write ? 'INSERT INTO a VALUES (1)' : 'SELECT 1');
  },
  async '@kubernetes/client-node'(m) {
    const config = new m.KubeConfig();
    config.loadFromOptions({clusters: [{name: 'c', server: url, skipTLSVerify: true}], users: [{name: 'u'}],
      contexts: [{name: 'x', cluster: 'c', user: 'u'}], currentContext: 'x'});
    const c = config.makeApiClient(m.CoreV1Api);
    const body = {metadata: {name: 'a'}};
    if (!write) return void await c.listNamespace();
    // From 1.0 the calls take one object instead of a list of arguments.
    if (version()[0] >= 1) {
      await c.createNamespace({body});
    } else { variant = 1; await c.createNamespace(body); }
  },
  async dockerode(m) {
    const c = new (main(m))({protocol: 'http', host: 'http://127.0.0.1', port});
    write ? await c.createVolume({Name: 'a'}) : await c.listVolumes();
  },
  async '@opentelemetry/exporter-trace-otlp-http'(m) {
    const sdk = require('@opentelemetry/sdk-trace-base');
    const spans = [];
    const holder = {export(s, done) { spans.push(...s); done({code: 0}); }, async shutdown() {}};
    const processor = new sdk.SimpleSpanProcessor(holder);
    let provider;
    try { provider = new sdk.BasicTracerProvider({spanProcessors: [processor]}); } catch { provider = new sdk.BasicTracerProvider(); }
    if (provider.addSpanProcessor) provider.addSpanProcessor(processor);
    provider.getTracer('t').startSpan('a').end();
    await new Promise(resolve => setTimeout(resolve, 20));
    spans.splice(1);  // some versions register the processor twice
    const exporter = new m.OTLPTraceExporter({url: url + '/v1/traces'});
    const result = await new Promise(resolve => exporter.export(spans, resolve));
    if (result.code) throw result.error ?? new Error('export failed');
  },
  // More HTTP and RPC clients
  async phin(m) {
    const r = await (m.defaults ? m : main(m))(write ? {url: item, method: 'POST', data: {a: 1}} : {url: item});
    if (r.statusCode >= 400) throw new Error('HTTP ' + r.statusCode);
  },
  async bent(m) { await (write ? m(url, 'POST', 'json', 200)('/item', {a: 1}) : m(url, 'json', 200)('/item')); },
  async '@cypress/request'(m) { await callback(done => m({url: item, ...(write && {method: 'POST', json: {a: 1}})}, done)); },
  async 'postman-request'(m) { await callback(done => m({url: item, ...(write && {method: 'POST', json: {a: 1}})}, done)); },
  async 'teeny-request'(m) {
    await callback(done => m.teenyRequest({uri: item, ...(write && {method: 'POST', json: {a: 1}})}, done));
  },
  async '@hapi/wreck'(m) { write ? await m.post(item, {payload: '{"a":1}'}) : await m.get(item); },
  async 'typed-rest-client'(m) {
    const {RestClient} = require('typed-rest-client/RestClient');
    const c = new RestClient('test', url);
    write ? await c.create('/item', {a: 1}) : await c.get('/item');
  },
  async '@actions/http-client'(m) {
    const c = new m.HttpClient('test');
    const r = await (write ? c.post(item, '{"a":1}') : c.get(item));
    await r.readBody();
    if (r.message.statusCode >= 400) throw new Error('HTTP ' + r.message.statusCode);
  },
  async 'minipass-fetch'(m) { await finish(await main(m)(item, write ? JSON_POST : {})); },
  async 'node-fetch-native'(m) { await finish(await (m.fetch ?? main(m))(item, write ? JSON_POST : {})); },
  async 'openapi-fetch'(m) {
    const c = main(m)({baseUrl: url});
    const r = await choose(c.GET && (() => (write ? c.POST('/item', {body: {a: 1}}) : c.GET('/item', {}))),
      () => (write ? c.post('/item', {body: {a: 1}}) : c.get('/item', {})))();
    if (r.error) throw new Error(JSON.stringify(r.error));
  },
  async '@apollo/client'(m) {
    const core = await load('@apollo/client/core').catch(() => m);
    const c = new core.ApolloClient({cache: new core.InMemoryCache(), link: new core.HttpLink({uri: url + '/graphql'})});
    write ? await c.mutate({mutation: core.gql('mutation { a }')}) : await c.query({query: core.gql('{ a }')});
  },
  async '@urql/core'(m) {
    const exchanges = m.fetchExchange ? [m.fetchExchange] : undefined;
    const c = (m.createClient ?? (options => new m.Client(options)))({url: url + '/graphql', exchanges, preferGetMethod: false});
    const r = await (write ? c.mutation('mutation { a }', {}) : c.query('{ a }', {})).toPromise();
    if (r.error) throw r.error;
  },
  async '@trpc/client'(m) {
    const link = choose(m.httpLink)({url});
    const c = (m.createTRPCProxyClient ?? m.createTRPCClient)({links: [link], url});
    if (!m.createTRPCProxyClient) {  // before 10.0
      variant = 1;
      write ? await c.mutation('item', {a: 1}) : await c.query('item');
    } else write ? await c.item.mutate({a: 1}) : await c.item.query();
  },
  async jayson(m) {
    const c = m.client.http({host: '127.0.0.1', port, path: '/rpc'});
    await callback(done => c.request(write ? 'add' : 'get', [1], done));
  },
  async viem(m) {
    const c = m.createPublicClient({transport: m.http(url)});
    write ? await c.request({method: 'eth_sendRawTransaction', params: ['0x1']}) : await c.getBlockNumber();
  },
  async ethers(m) {
    const ethers = m.ethers ?? m;
    const P = choose(ethers.JsonRpcProvider, ethers.providers?.JsonRpcProvider);
    const network = variant ? {chainId: 1, name: 'x'} : ethers.Network.from(1);
    const c = new P(url, network, ...(variant ? [] : [{staticNetwork: network}]));
    write ? await c.send('eth_sendRawTransaction', ['0x1']) : await c.send('eth_blockNumber', []);
  },
  // More AI services
  async ollama(m) {
    const c = new m.Ollama({host: url});
    write ? await c.generate({model: 'm', prompt: 'a'}) : await c.list();
  },
  async '@google/generative-ai'(m) {
    const c = new m.GoogleGenerativeAI('x').getGenerativeModel({model: 'm'}, {baseUrl: url});
    write ? await c.generateContent('a') : await c.countTokens('a');
  },
  async '@elevenlabs/elevenlabs-js'(m) {
    const c = new m.ElevenLabsClient({apiKey: 'x', baseUrl: url, environment: url});
    write ? await c.textToSpeech.convert('v', {text: 'a'}) : await c.models.list();
  },
  async 'exa-js'(m) { await new (m.Exa ?? main(m))('x', url).search('a'); },
  async '@mendable/firecrawl-js'(m) {
    const c = new (main(m))({apiKey: 'fc-x', apiUrl: url});
    const r = await choose(c.scrape && (() => c.scrape('http://example.com')), () => c.scrapeUrl('http://example.com'))();
    if (r?.success === false) throw new Error(r.error);
  },
  async e2b(m) {
    process.env.E2B_API_URL = url;
    process.env.E2B_API_KEY = 'e2b_' + '0'.repeat(40);
    if (write) return void await m.Sandbox.create();
    const list = await m.Sandbox.list();
    if (list.nextItems) await list.nextItems();
  },
  async '@openrouter/sdk'(m) {
    const c = new m.OpenRouter({apiKey: 'x', serverURL: url});
    if (!write) return void await c.models.list();
    const chat = {model: 'm', messages: [{role: 'user', content: 'a'}]};
    if (version()[1] >= 4) await c.chat.send({chatGenerationParams: chat, chatRequest: chat});
    else { variant = 1; await c.chat.send(chat); }
  },
  async '@deepgram/sdk'(m) {
    if (m.createClient) {
      const c = m.createClient('x', {global: {url, fetch: {options: {url}}}});
      const r = write ? await c.listen.prerecorded.transcribeUrl({url: 'http://example.com/a.wav'}, {model: 'm'})
        : await c.manage.getProjects();
      if (r.error) throw r.error;
      return;
    }
    variant = 1;
    const c = new m.DeepgramClient({apiKey: 'x', baseUrl: url, environment: {base: url, production: url, agent: url}});
    write ? await c.listen.v1.media.transcribeUrl({url: 'http://example.com/a.wav', model: 'm'}) : await c.manage.v1.projects.list();
  },
  async '@browserbasehq/sdk'(m) {
    const c = new (m.Browserbase ?? main(m))({apiKey: 'x', projectId: 'p', baseURL: url});
    if (!c.sessions) {  // before 2.0
      variant = 1;
      return void await (write ? c.createSession({projectId: 'p'}) : c.listSessions());
    }
    write ? await c.sessions.create({projectId: 'p'}) : await c.projects.list();
  },
  async '@pinecone-database/pinecone'(m) {
    const c = new m.Pinecone({apiKey: 'x', controllerHostUrl: url});
    if (write) await c.createIndex({name: 'a', dimension: 2, metric: 'cosine', spec: {serverless: {cloud: 'aws', region: 'us-east-1'}}});
    else await c.listIndexes();
  },
  // More SaaS
  async 'mailgun.js'(m) {
    const c = new (main(m))(globalThis.FormData).client({username: 'api', key: 'x', url});
    if (write) await c.messages.create('d', {from: 'a@example.com', to: 'b@example.com', subject: 'a', text: 'b'});
    else await c.domains.list();
  },
  async cloudflare(m) {
    const C = m.Cloudflare ?? main(m);
    const c = new C({apiToken: 'x', baseURL: url});
    write ? await c.zones.create({account: {id: 'a'}, name: 'example.com'}) : await c.zones.get({zone_id: 'z'});
  },
  async 'notifications-node-client'(m) {
    const id = '11111111-1111-1111-1111-111111111111';
    const c = new m.NotifyClient(url, `k-${id}-${id}`);
    write ? await c.sendEmail(id, 'a@example.com', {}) : await c.getNotificationById(id);
  },
  async mixpanel(m) {
    const c = m.init('x', {host: '127.0.0.1:' + port, protocol: 'http'});
    await new Promise((resolve, reject) => c.track('a', {distinct_id: 'b'}, error => error ? reject(error) : resolve()));
  },
  async '@slack/webhook'(m) { await new m.IncomingWebhook(url + '/hook').send({text: 'a'}); },
  async plaid(m) {
    const c = new m.PlaidApi(new m.Configuration({basePath: url, baseOptions: {headers: {'PLAID-CLIENT-ID': 'x', 'PLAID-SECRET': 'y'}}}));
    write ? await c.itemPublicTokenExchange({public_token: 'a'}) : await c.categoriesGet({});
  },
  async '@segment/analytics-node'(m) {
    const c = new m.Analytics({writeKey: 'x', host: url});
    const failed = [];
    c.on('error', error => failed.push(error));
    c.track({userId: 'a', event: 'b'});
    await c.closeAndFlush({timeout: 900000});
    if (failed.length) throw new Error(JSON.stringify(failed[0]).slice(0, 200));
  },
  async '@amplitude/analytics-node'(m) {
    m.init('x', {serverUrl: url + '/2/httpapi'});
    const r = await m.track('a', {}, {user_id: 'user-1'}).promise;
    if (r.code >= 300) throw new Error('code ' + r.code + ' ' + r.message);
  },
  async '@sentry/node'(m) {
    m.init({dsn: `http://x@127.0.0.1:${port}/1`, sendClientReports: false, autoSessionTracking: false});
    m.captureMessage('a');
    if (!await m.flush(600000)) throw new Error('not flushed');
  },
  async '@bugsnag/node'(m) {
    const c = main(m).createClient({apiKey: '0'.repeat(32), autoTrackSessions: false, logger: null,
      endpoints: {notify: url + '/notify', sessions: url + '/sessions'}});
    await new Promise((resolve, reject) => c.notify(new Error('a'), () => true, error => error ? reject(error) : resolve()));
  },
  async 'contentful-management'(m) {
    const c = m.createClient({accessToken: 'x', host: '127.0.0.1:' + port, insecure: true, logHandler() {}}, {type: 'plain'});
    write ? await c.space.create({}, {name: 'a'}) : await c.space.get({spaceId: 's'});
  },
  async pusher(m) {
    const c = new m({appId: '1', key: 'x', secret: 'y', host: '127.0.0.1', port, useTLS: false});
    write ? await c.trigger('a', 'b', {c: 1}) : await c.get({path: '/channels'});
  },
  async ably(m) {
    const c = new m.Rest({key: 'a.b:c', tls: false, port, useBinaryProtocol: false, logLevel: 0, logHandler() {},
      ...(version()[0] >= 2 && version()[1] >= 10 ? {endpoint: '127.0.0.1'} : {restHost: '127.0.0.1'})});
    const channel = c.channels.get('a');
    if (version()[0] < 2) {
      variant = 1;
      await callback(done => write ? channel.publish('b', 'c', done) : channel.history(done));
    } else write ? await channel.publish('b', 'c') : await channel.history();
  },
  async 'azure-devops-node-api'(m) {
    const {RestClient} = require('typed-rest-client/RestClient');
    const c = new m.WebApi(url, m.getPersonalAccessTokenHandler('x'));
    write ? await c.rest.create(item, {a: 1}) : await c.rest.get(item);
  },
  async '@gitbeaker/rest'(m) {
    const c = new m.Gitlab({host: url, token: 'x'});
    write ? await c.Issues.create(1, 'a') : await c.Projects.show(1);
  },
  async 'livekit-server-sdk'(m) {
    const c = new m.RoomServiceClient(url, 'key', 'secret');
    write ? await c.createRoom({name: 'a'}) : await c.listRooms();
  },
  async '@microsoft/microsoft-graph-client'(m) {
    const c = m.Client.init({baseUrl: url, customHosts: new Set(['127.0.0.1']), authProvider: done => done(null, 'x')});
    write ? await c.api('/items').post({a: 1}) : await c.api('/items').get();
  },
  async '@openfga/sdk'(m) {
    const c = new m.OpenFgaClient({apiUrl: url, apiScheme: 'http', apiHost: '127.0.0.1:' + port, storeId: '01ARZ3NDEKTSV4RRFFQ69G5FAV'});
    write ? await c.createStore({name: 'a'}) : await c.listStores();
  },
  async inngest(m) {
    process.env.INNGEST_DEV = '0';
    const c = new m.Inngest({id: 'a', name: 'a', eventKey: 'x', baseUrl: url, inngestBaseUrl: url + '/', isDev: false});
    await c.send({name: 'a', data: {}});
  },
  async '@netlify/blobs'(m) {
    const c = m.getStore({name: 's', siteID: 'x', token: 'y', edgeURL: url, uncachedEdgeURL: url});
    write ? await c.set('k', 'a') : await c.get('k');
  },
  // More cloud, storage and data services
  async '@aws-sdk/client-dynamodb'(m) {
    const c = new m.DynamoDBClient({region: 'us-east-1', endpoint: url, credentials: {accessKeyId: 'x', secretAccessKey: 'y'}});
    await c.send(write ? new m.PutItemCommand({TableName: 'a', Item: {a: {S: 'b'}}}) : new m.GetItemCommand({TableName: 'a', Key: {a: {S: 'b'}}}));
  },
  async '@aws-sdk/client-sns'(m) {
    const c = new m.SNSClient({region: 'us-east-1', endpoint: url, credentials: {accessKeyId: 'x', secretAccessKey: 'y'}});
    await c.send(write ? new m.PublishCommand({TopicArn: 'arn:a', Message: 'a'}) : new m.ListTopicsCommand({}));
  },
  async '@google-cloud/bigquery'(m) {
    const {OAuth2Client, GoogleAuth} = require('google-auth-library');
    let authClient = new OAuth2Client();
    authClient.setCredentials({access_token: 'x', expiry_date: Date.now() + 3600000});
    const [major, minor] = version();
    if (major < 5 || (major === 5 && minor < 12)) {  // these accept only a GoogleAuth object
      const auth = new GoogleAuth({projectId: 'p'});
      auth.cachedCredential = authClient;
      authClient = auth;
    }
    const c = new m.BigQuery({apiEndpoint: url, projectId: 'p', authClient});
    write ? await c.createDataset('d') : await c.getDatasets({autoPaginate: false});
  },
  async '@azure/cosmos'(m) {
    const [major, minor] = version();
    const plain = major === 3 && minor < 11 ? {agent: new (require('http').Agent)({keepAlive: true})} : {};
    const c = new m.CosmosClient({...plain, endpoint: url, key: 'eA==', connectionPolicy: {enableEndpointDiscovery: false}});
    write ? await c.databases.create({id: 'a'}) : await c.databases.readAll().fetchAll();
  },
  async minio(m) {
    const c = new m.Client({endPoint: '127.0.0.1', port, useSSL: false, accessKey: 'x', secretKey: 'y', region: 'us-east-1'});
    write ? await c.putObject('buc', 'k', 'a') : await c.statObject('buc', 'k');
  },
  async typesense(m) {
    const c = new (m.Client ?? main(m).Client)({nodes: [{host: '127.0.0.1', port, protocol: 'http'}], apiKey: 'x', logLevel: 'silent'});
    write ? await c.collections('a').documents().create({a: 1}) : await c.collections('a').retrieve();
  },
  async '@neondatabase/serverless'(m) {
    m.neonConfig.fetchEndpoint = () => url + '/sql';
    const sql = m.neon('postgresql://u:p@a.example.com/d');
    const text = write ? 'INSERT INTO a VALUES (1)' : 'SELECT 1';
    await choose(sql.query && (() => sql.query(text)), () => sql(text))();
  },
  async '@vercel/edge-config'(m) { await m.createClient(`${url}/ecfg_x?token=y`).get('a'); },
  async '@opentelemetry/exporter-metrics-otlp-http'(m) {
    const exporter = new m.OTLPMetricExporter({url: url + '/v1/metrics'});
    const {resourceFromAttributes, Resource} = require('@opentelemetry/resources');
    const resource = resourceFromAttributes ? resourceFromAttributes({}) : new Resource({});
    const r = await new Promise(resolve => exporter.export({resource, scopeMetrics: []}, resolve));
    if (r.code) throw r.error ?? new Error('export failed');
  },
  async 'selenium-webdriver'(m) {
    const {HttpClient, Executor} = require('selenium-webdriver/http');
    const {Command, Name} = require('selenium-webdriver/lib/command');
    const run = new Executor(new HttpClient(url));
    const command = new Command(write ? Name.GET : Name.GET_CURRENT_URL).setParameter('sessionId', 's');
    await run.execute(write ? command.setParameter('url', 'http://example.com') : command);
  },
  async nano(m) {
    const c = m(url).use('d');
    write ? await c.insert({a: 1}) : await c.get('k');
  },
  async airtable(m) {
    const c = new m({apiKey: 'x', endpointUrl: url}).base('b')('t');
    write ? await c.create({a: 1}) : await c.find('rec1');
  },
  async chromadb(m) {
    const c = new m.ChromaClient(version()[0] >= 3 ? {host: '127.0.0.1', port, ssl: false} : {path: url});
    write ? await c.createCollection({name: 'abc', embeddingFunction: {generate: async () => [[0]]}}) : await c.listCollections();
  },
  async ioredis(m) {
    const c = new (main(m))({port});
    c.on('error', () => {});
    write ? await c.incr('a') : await c.get('a');
  },
  async redis(m) {
    if (version()[0] < 4) {  // before 4.0: callbacks, connects by itself
      variant = 1;
      const c = m.createClient(port);
      c.on('error', () => {});
      const done = resolve => (error, value) => resolve(error ?? value);
      const result = await new Promise(resolve => write ? c.incr('a', done(resolve)) : c.get('a', done(resolve)));
      if (result instanceof Error) throw result;
      return;
    }
    const c = m.createClient({socket: {host: '127.0.0.1', port}});
    c.on('error', () => {});
    await c.connect();
    write ? await c.incr('a') : await c.get('a');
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
