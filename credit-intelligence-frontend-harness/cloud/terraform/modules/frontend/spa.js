// Viewer request only. Adapt this allowlist to the frontend's actual routes.
// Keep missing assets missing, and do not log OAuth query parameters.
function handler(event) {
  var request = event.request;
  var uri = request.uri;
  var detail = /^\/proposals\/[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\/?$/;
  if (request.method === 'GET' || request.method === 'HEAD') {
    if (uri === '/' || uri === '/login' || uri === '/login/' ||
        uri === '/auth/callback' || uri === '/auth/callback/' ||
        uri === '/proposals' || uri === '/proposals/' ||
                    uri === '/proposals/new' || uri === '/proposals/new/' ||
                    uri === '/new' || uri === '/new/' ||
        detail.test(uri)) {
      request.uri = '/index.html';
    }
  }
  return request;
}
