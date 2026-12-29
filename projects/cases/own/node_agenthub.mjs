/** Prism-Shadow/agenthub: ask a Gemini model with the main client of the project. */
import {createRequire} from 'module';
const require = createRequire(process.cwd() + '/package.json');

const {AutoLLMClient} = require(process.cwd() + '/dist/index.js');
const client = new AutoLLMClient({model: 'gemini-3.8-flash', apiKey: 'x', baseUrl: process.env.SERVICE_URL});
const messages = [{role: 'user', content_items: [{type: 'text.done', text: 'Hello!'}]}];
for await (const event of client.streamingResponse({messages, config: {}})) console.log(JSON.stringify(event));
