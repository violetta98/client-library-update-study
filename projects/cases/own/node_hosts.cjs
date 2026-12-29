/** For projects with a fixed https address: the name leads to this computer, where TLS ends and the bytes go on to SERVICE_URL. */
const dns = require('dns');
const fs = require('fs');
const net = require('net');
const tls = require('tls');

const port = Number(new URL(process.env.SERVICE_URL).port);
const address = `127.${port >> 8}.${port & 255}.1`;  // one address per run, because all runs need port 443
const lookup = dns.lookup;
dns.lookup = (host, options, done = options) => {
  if (!new RegExp(process.env.OWN_HOSTS).test(host)) return lookup(host, options, done);
  process.nextTick(() => options.all ? done(null, [{address, family: 4}]) : done(null, address, 4));
};
const files = {key: fs.readFileSync('/tmp/own.key'), cert: fs.readFileSync('/tmp/own.crt')};
tls.createServer(files, client => {
  const service = net.connect(port, '127.0.0.1');
  client.pipe(service).pipe(client);
  service.on('error', () => client._parent.resetAndDestroy());
  client.on('error', () => service.destroy()).on('close', () => service.destroy());
  client._parent.unref();
  service.unref();
}).listen(443, address).unref();
