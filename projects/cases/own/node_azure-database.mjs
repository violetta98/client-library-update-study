/** nestjs/azure-database: start an application with the module of the project, which connects to its database. */
import {createRequire} from 'module';
const require = createRequire(process.cwd() + '/package.json');

require('reflect-metadata');
const {NestFactory} = require('@nestjs/core');
const {AzureCosmosDbModule} = require(process.cwd() + '/dist');
const app = await NestFactory.createApplicationContext(
  AzureCosmosDbModule.forRoot({dbName: 'a', endpoint: process.env.SERVICE_URL, key: 'eA=='}));
await app.close();
