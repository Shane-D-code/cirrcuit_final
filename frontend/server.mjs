// Serves the built frontend and forwards /api/* to the backend, so the browser
// sees one origin and the login cookie works.
import { createReadStream, statSync } from 'node:fs';
import { createServer, request as httpRequest } from 'node:http';
import { request as httpsRequest } from 'node:https';
import { extname, join, normalize, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('./dist', import.meta.url));
const backend = new URL(process.env.BACKEND_URL ?? 'http://localhost:8000');
const send = backend.protocol === 'https:' ? httpsRequest : httpRequest;
const types = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.ico': 'image/x-icon',
  '.woff': 'font/woff',
  '.woff2': 'font/woff2',
};

function proxy(req, res) {
  const upstream = send(
    {
      protocol: backend.protocol,
      hostname: backend.hostname,
      port: backend.port,
      method: req.method,
      path: req.url,
      headers: { ...req.headers, host: backend.host },
    },
    (reply) => {
      res.writeHead(reply.statusCode ?? 502, reply.headers);
      res.flushHeaders(); // live updates (SSE) must not wait for a first chunk
      reply.pipe(res);
    },
  );
  upstream.on('error', () => {
    if (!res.headersSent) res.writeHead(502, { 'content-type': 'application/json' });
    res.end('{"error":{"code":"bad_gateway","message":"Backend unavailable."}}');
  });
  res.on('close', () => upstream.destroy());
  req.pipe(upstream);
}

function isFile(path) {
  try {
    return statSync(path).isFile();
  } catch {
    return false;
  }
}

createServer((req, res) => {
  if (req.url.startsWith('/api/')) return proxy(req, res);
  if (req.url === '/healthz') return res.end('ok');

  const path = req.url.split('?')[0];
  let file = join(root, normalize(path));
  if (!file.startsWith(root + sep) || !isFile(file)) {
    if (path.startsWith('/assets/')) return res.writeHead(404).end();
    file = join(root, 'index.html'); // client-side routes
  }
  res.writeHead(200, {
    'content-type': types[extname(file)] ?? 'application/octet-stream',
    'cache-control': path.startsWith('/assets/')
      ? 'public, max-age=31536000, immutable'
      : 'no-cache',
  });
  createReadStream(file).pipe(res);
}).listen(process.env.PORT ?? 3000, '0.0.0.0');
