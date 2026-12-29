/** nexus-substrate/nexus-agents: ask a Gemini model with the adapter of the project. The library reads the address from its environment variable. */
process.env.GOOGLE_GEMINI_BASE_URL = process.env.SERVICE_URL;
const {createGeminiAdapter} = await import(process.cwd() + '/own-build/gemini-adapter.js');
const adapter = createGeminiAdapter({modelId: 'gemini-2.5-flash', apiKey: 'x'});
const result = await adapter.complete({messages: [{role: 'user', content: 'Hello!'}]});
if (!result.ok) throw result.error;
console.log(result.value);
