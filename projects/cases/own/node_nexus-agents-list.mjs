/** nexus-substrate/nexus-agents, extra run: list the models as config/model-drift-sources.ts does, the only place where the project itself uses this adapter. */
process.env.GOOGLE_GEMINI_BASE_URL = process.env.SERVICE_URL;
const {createGeminiAdapter} = await import(process.cwd() + '/own-build/gemini-adapter.js');
console.log(await createGeminiAdapter({modelId: 'gemini-2.5-flash', apiKey: 'x'}).listModels());
