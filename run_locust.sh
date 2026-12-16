uv lock
uv sync --group dev
uv run locust -f load_tests/locustfile.py --host http://127.0.0.1:8000 --users 10 --spawn-rate 1 --run-time 2m --headless --stop-timeout 10 --csv load_tests/results/local