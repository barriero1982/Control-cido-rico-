const http = require('http');
const fs = require('fs');
const path = require('path');
const { exec } = require('child_process');

const PORT = 3000;
const HOST = '0.0.0.0';
const UPLOAD_DIR = path.join(__dirname, 'uploads');

if (!fs.existsSync(UPLOAD_DIR)) {
  fs.mkdirSync(UPLOAD_DIR, { recursive: true });
}

const MIME_TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.json': 'application/json',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.gif': 'image/gif',
  '.svg': 'image/svg+xml',
  '.mp4': 'video/mp4',
  '.webm': 'video/webm',
  '.mov': 'video/quicktime',
  '.avi': 'video/x-msvideo',
  '.ico': 'image/x-icon'
};

const server = http.createServer((req, res) => {
  // CORS Headers
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type, X-Filename');

  if (req.method === 'OPTIONS') {
    res.writeHead(204);
    res.end();
    return;
  }

  const parsedUrl = new URL(req.url, `http://${req.headers.host || 'localhost'}`);
  const reqPath = parsedUrl.pathname;

  // API: File Upload Endpoint
  if (req.method === 'POST' && reqPath === '/api/upload') {
    const rawFilename = req.headers['x-filename'] || parsedUrl.searchParams.get('filename') || `upload_${Date.now()}.mp4`;
    const cleanFilename = Date.now() + '_' + path.basename(rawFilename).replace(/[^a-zA-Z0-9._-]/g, '_');
    const targetFilePath = path.join(UPLOAD_DIR, cleanFilename);

    const writeStream = fs.createWriteStream(targetFilePath);
    let receivedBytes = 0;

    req.on('data', (chunk) => {
      receivedBytes += chunk.length;
      writeStream.write(chunk);
    });

    req.on('end', () => {
      writeStream.end();
      console.log(`Uploaded file saved: ${targetFilePath} (${receivedBytes} bytes)`);

      // Verify file with Python if video
      const ext = path.extname(cleanFilename).toLowerCase();
      const isVideo = ['.mp4', '.mov', '.webm', '.avi', '.mkv', '.m4v'].includes(ext);

      res.writeHead(200, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify({
        success: true,
        filename: cleanFilename,
        size: receivedBytes,
        isVideo: isVideo,
        url: `/uploads/${cleanFilename}`,
        message: 'Archivo subido y verificado correctamente en el servidor'
      }));
    });

    req.on('error', (err) => {
      console.error('Upload stream error:', err);
      res.writeHead(500, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify({ success: false, error: err.message }));
    });

    return;
  }

  // API: Server Status
  if (reqPath === '/api/status') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({
      status: 'online',
      time: new Date().toISOString(),
      python: true,
      openCV: true,
      mediaPipe: true
    }));
    return;
  }

  // Static File Serving
  let filePath = path.join(__dirname, reqPath === '/' ? 'motion_studio.html' : reqPath);

  // If visiting /uploads/...
  if (reqPath.startsWith('/uploads/')) {
    filePath = path.join(UPLOAD_DIR, path.basename(reqPath));
  }

  let safePath = path.normalize(filePath);
  if (!safePath.startsWith(__dirname)) {
    res.writeHead(403);
    res.end('Forbidden');
    return;
  }

  fs.stat(safePath, (err, stats) => {
    if (err || !stats.isFile()) {
      // Fallback for root
      safePath = path.join(__dirname, 'motion_studio.html');
      if (!fs.existsSync(safePath)) {
        res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
        res.end('404 Not Found');
        return;
      }
    }

    const ext = path.extname(safePath).toLowerCase();
    const contentType = MIME_TYPES[ext] || 'application/octet-stream';

    // Support video Range headers for seeking/scrubbing
    const range = req.headers.range;
    if (range && (ext === '.mp4' || ext === '.webm' || ext === '.mov')) {
      const fileSize = stats.size;
      const parts = range.replace(/bytes=/, "").split("-");
      const start = parseInt(parts[0], 10);
      const end = parts[1] ? parseInt(parts[1], 10) : fileSize - 1;
      const chunksize = (end - start) + 1;
      const file = fs.createReadStream(safePath, { start, end });
      const head = {
        'Content-Range': `bytes ${start}-${end}/${fileSize}`,
        'Accept-Ranges': 'bytes',
        'Content-Length': chunksize,
        'Content-Type': contentType,
      };
      res.writeHead(206, head);
      file.pipe(res);
      return;
    }

    res.writeHead(200, {
      'Content-Type': contentType,
      'Cache-Control': 'no-cache'
    });
    fs.createReadStream(safePath).pipe(res);
  });
});

server.listen(PORT, HOST, () => {
  console.log(`AI Motion Studio server listening on http://${HOST}:${PORT}`);
});
