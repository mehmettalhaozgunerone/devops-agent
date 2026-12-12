import subprocess
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = 9200


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.stdout.strip()


def collect():
    names = run(["docker", "ps", "-a", "--format", "{{.Names}}"]).splitlines()
    lines = [
        "# HELP devops_restart_count Konteynerin yeniden baslama sayisi",
        "# TYPE devops_restart_count gauge",
        "# HELP devops_running Konteyner calisiyor mu (1/0)",
        "# TYPE devops_running gauge",
        "# HELP devops_healthy Saglik durumu (1 healthy, 0 unhealthy, -1 yok)",
        "# TYPE devops_healthy gauge",
    ]
    for name in names:
        info = run(["docker", "inspect", "--format",
                    "{{.RestartCount}}|{{.State.Running}}|"
                    "{{if .State.Health}}{{.State.Health.Status}}{{else}}yok{{end}}",
                    name])
        try:
            restarts, running, health = info.split("|")
        except ValueError:
            continue
        healthy = {"healthy": 1, "unhealthy": 0}.get(health, -1)
        label = f'{{name="{name}"}}'
        lines.append(f"devops_restart_count{label} {restarts}")
        lines.append(f"devops_running{label} {1 if running == 'true' else 0}")
        lines.append(f"devops_healthy{label} {healthy}")
    return "\n".join(lines) + "\n"


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/metrics":
            self.send_response(404)
            self.end_headers()
            return
        body = collect().encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; version=0.0.4")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print(f"Exporter calisiyor: http://localhost:{PORT}/metrics")
    HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()