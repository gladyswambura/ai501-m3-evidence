# ai501-m3-evidence

Boda boda delivery times (made-up data): what can we honestly say about them?

## Run with Docker
    docker compose up --build

## Run without Docker (Python 3.11)
    pip install pytest pytest-cov
    python demo.py
    python crash_demo.py crash
    python crash_demo.py recover
    python -m pytest --cov=evidence
    python benchmark.py