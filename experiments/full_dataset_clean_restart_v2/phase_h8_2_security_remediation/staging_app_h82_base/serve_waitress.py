import os
from waitress import serve
from app import app, get_service


def main():
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "5000"))
    threads = int(os.environ.get("WAITRESS_THREADS", "4"))
    # Preload model/service once per process before serving.
    get_service()
    print(f"Serving VisionScreen integrated_app with Waitress on http://{host}:{port} (threads={threads})", flush=True)
    serve(app, host=host, port=port, threads=threads, ident="visionscreen-waitress")


if __name__ == "__main__":
    main()
