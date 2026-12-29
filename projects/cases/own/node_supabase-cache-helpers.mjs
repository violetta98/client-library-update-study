/** psteinroe/supabase-cache-helpers: read a table with the fetcher of the project. */
import {createRequire} from 'module';
const require = createRequire(process.cwd() + '/package.json');

const {createClient} = require('@supabase/supabase-js');
const {fetcher} = await import(process.cwd() + '/dist/index.js');
const client = createClient(process.env.SERVICE_URL, 'x');
console.log(await fetcher(client.from('contact').select('id,username')));
