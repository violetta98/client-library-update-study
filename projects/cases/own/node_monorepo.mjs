/** pkishorez/monorepo: run a small program that counts one event, with the telemetry layer of the project. */
import {createRequire} from 'module';
const {makeTelemetryLayer} = await import(process.cwd() + '/dist/telemetry/index.js');
const require = createRequire(process.cwd() + '/package.json');
const {Effect, Metric} = await import(require.resolve('effect'));

const counter = Metric.counter('events', {incremental: true});
await Effect.runPromise(Metric.update(counter, 1).pipe(
  Effect.provide(makeTelemetryLayer({endpoint: process.env.SERVICE_URL, serviceName: 'a'}))));
