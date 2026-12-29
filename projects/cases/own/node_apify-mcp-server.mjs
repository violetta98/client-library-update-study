/** apify/apify-mcp-server: search the documentation with the function of the project. node_hosts.cjs leads its fixed host to the test server. */
const {searchDocsBySource} = await import(process.cwd() + '/dist/utils/apify_docs.js');
console.log(await searchDocsBySource('apify', 'actor'));
