"""Test web sites (port 80) and a forward proxy that ignores logins, like proxy-service (port 3128)."""
import http.server
import threading
import time
import urllib.request


class Site(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        host = self.headers['Host']
        proxied = 'X-Test-Proxy' in self.headers
        if self.path == '/slow':
            time.sleep(8)
        # walled.test accepts only the proxy; refused*.test accept nobody.
        refused = host.startswith('refused') or (host == 'walled.test' and not proxied)
        body = f'<html><title>{host}</title><body><h1>{"Forbidden" if refused else "Welcome"}</h1>'
        body += '<p>Plain text of a test page.</p>' * 40 + '<script>document.body.dataset.js = "ran"</script></body></html>'
        self.send_response(403 if refused else 200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body.encode())


class Proxy(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        request = urllib.request.Request(self.path, headers={'X-Test-Proxy': '1'})
        try:
            reply = urllib.request.urlopen(request, timeout=20)
        except urllib.error.HTTPError as error:
            reply = error
        body = reply.read()
        self.send_response(reply.status)
        self.send_header('Content-Type', reply.headers['Content-Type'])
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)


threading.Thread(target=http.server.ThreadingHTTPServer(('', 3128), Proxy).serve_forever, daemon=True).start()
http.server.ThreadingHTTPServer(('', 80), Site).serve_forever()
