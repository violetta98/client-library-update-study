/** arabold/docs-mcp-server: search the stored documentation with the client of the project. */
const {DocumentManagementClient} = await import(process.cwd() + '/own-build/DocumentManagementClient.js');
console.log(await new DocumentManagementClient(process.env.SERVICE_URL + '/api').searchStore('react', '18.0.0', 'hooks', 5));
