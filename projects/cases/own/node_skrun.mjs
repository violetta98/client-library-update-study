/** skrun-dev/skrun: count one request with the rate limiter of the project (the settings of its push route).
 * The process can live longer than the call, because the library goes on in the background; the time of the call is printed. */
const {createRateLimiterFactory} = await import(process.cwd() + '/dist/ratelimit/select.js');
const make = createRateLimiterFactory({UPSTASH_REDIS_REST_URL: process.env.SERVICE_URL, UPSTASH_REDIS_REST_TOKEN: 'x'});
const start = performance.now();
const result = await make({name: 'push', windowMs: 60_000, max: 10}).check('192.0.2.1');
console.error('call returned after', ((performance.now() - start) / 1000).toFixed(2), 's', JSON.stringify(result));
