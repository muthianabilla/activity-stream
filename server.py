"""Stream server for the Assignment #2 remote web page.

Same endpoints as the course server (POSTECH-HIS/CSED700D_SimpleStreamServer):
    GET  /                -> the page that shows the current activity
    POST /post_activity   -> form field "activity"
    GET  /stream          -> Server-Sent Events

Two changes over the original, both needed for a live classroom demo:
  * One queue per connected browser, so several viewers each get every update.
    The original keeps a single queue, so with two browsers open each event
    reaches only one of them.
  * A keep-alive comment every 15 s, so an idle connection is not dropped by a
    proxy or a tunnel.

Run locally:            python server.py          (port 5000)
Run on a container host: PORT is read from the environment (default 7860).
"""
import os
import queue
import threading

from flask import Flask, Response, render_template, request, jsonify

app = Flask(__name__)

_lock = threading.Lock()
_clients: "set[queue.Queue]" = set()
_current = "No activity"


@app.route("/")
def root():
    return render_template("index.html")


@app.route("/post_activity", methods=["POST"])
def post_activity():
    global _current
    activity = request.form.get("activity") or request.args.get("activity") or ""
    activity = activity.strip()
    if not activity:
        return jsonify({"result": False, "error": "missing activity"}), 400
    with _lock:
        _current = activity
        targets = list(_clients)
    for q in targets:
        q.put(activity)
    return jsonify({"result": True, "activity": activity})


@app.route("/stream")
def stream():
    q: "queue.Queue[str]" = queue.Queue()
    with _lock:
        _clients.add(q)
        first = _current

    def event_stream():
        try:
            yield f"data: {first}\n\n"
            while True:
                try:
                    yield f"data: {q.get(timeout=15)}\n\n"
                except queue.Empty:
                    yield ": keep-alive\n\n"
        finally:
            with _lock:
                _clients.discard(q)

    return Response(
        event_stream(),
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 7860 if os.environ.get("SPACE_ID") else 5000))
    app.run(host="0.0.0.0", port=port, threaded=True, debug=False)
